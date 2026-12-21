#ifdef __cplusplus
extern "C" {
#endif

#include "12-lander.h"
#include "../shared/mcg.h"
#include "../shared/prop_state.h"
#include "../shared/text.h"
#include "lander_data.h"
#include "sounds.h"

typedef char lander_state_size_check[sizeof(LanderObjectState) == 36 ? 1 : -1];

/*
 * The MC-10 original's physics, tick for tick (see scripts/games/lander.py):
 *   V += G^2;  above 1000 ft V -= R * 32.17,  below it V -= V * R^2 / 10;
 *   A -= V;  fuel -= R / 5.
 * Shields burn over 400, the lander burns up over 500, and must touch down at
 * 50 or less.  Units here are sixteenths of a foot.  A tick is TICK fields,
 * and the lander falls smoothly through the fields between.
 *
 * As in the original, where R = VAL(INKEY$) is read afresh each tick, a
 * keypress fires the engine for one tick only; holding the key does not
 * repeat it.
 */

#define ST_START 0
#define ST_FLY 1
#define ST_DONE 2

#define TICK 12
#define G2_16 460          /* 5.36233^2 * 16 */
#define GU_16 515          /* 32.174514 * 16 */
#define SHIELDS_16 (400 * 16)
#define BURN_16 (500 * 16)
#define SAFE 50
#define FUEL_FULL 999
#define LOW_ALT_16 (1000L * 16)

static McgGlobals *g;

#ifdef __APPLE__
void LanderClassInit() {
}
#endif

void LanderInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    LanderObjectState *s = (LanderObjectState *)(cob->statePtr);
    mcgClear(s, sizeof(LanderObjectState));
    mcgStart(LEVEL_LANDER);
    g = mcg();
    s->alt = (long)LND_START_ALT * 16;
    s->fuel = FUEL_FULL;
}

byte LanderReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

static void findProps(LanderObjectState *s) {
    DynospriteCOB *o;
    s->sign = o = findObjectByGroup(0, 13);
    s->glow = o = findObjectByGroup(o + 1, 13);
    s->flame = o = findObjectByGroup(o + 1, 13);
    s->dust = o = findObjectByGroup(o + 1, 13);
    s->flag = o = findObjectByGroup(o + 1, 13);
    s->boom = findObjectByGroup(o + 1, 13);
    s->msg1 = textLine(0, LND_TEXT_SLOTS);
    s->msg2 = s->msg1 + LND_TEXT_SLOTS;
}

static void say1(LanderObjectState *s, const char *str) {
    textShow(s->msg1, LND_TEXT_SLOTS, str, LND_MSG_CX, LND_MSG_Y1);
}

static void say2(LanderObjectState *s, const char *str) {
    textShow(s->msg2, LND_TEXT_SLOTS, str, LND_MSG_CX, LND_MSG_Y2);
}

/* Writes v (at most 999,999) as BCD into out[0..2]. */
static void bcd6(unsigned long v, byte *out) {
    static const unsigned long pow10[6] = {100000L, 10000L, 1000L, 100L, 10L, 1L};
    byte i, d;
    for (i = 0; i < 3; i++) out[i] = 0;
    for (i = 0; i < 6; i++) {
        d = 0;
        while (v >= pow10[i]) {
            v -= pow10[i];
            d++;
        }
        out[i >> 1] |= (i & 1) ? d : (byte)(d << 4);
    }
}

/* Writes v (at most 9,999) as BCD into out[0..1]. */
static void bcd4(unsigned v, byte *out) {
    byte tmp[3];
    bcd6((unsigned long)v, tmp);
    out[0] = tmp[1];
    out[1] = tmp[2];
}

static void readouts(LanderObjectState *s) {
    long a = s->alt >> 4;
    int v = s->vel >> 4;
    if (a < 0) a = 0;
    bcd6((unsigned long)a, &g->game[0]);
    if (v < 0) v = -v;
    if (v > 999) v = 999;
    bcd4((unsigned)v, &g->game[3]);
    bcd4((unsigned)s->fuel, &g->game[5]);
    g->game[7] = s->thrust ? s->thrust : s->burn;
}

static void reset(LanderObjectState *s) {
    s->alt = (long)LND_START_ALT * 16;
    s->vel = 0;
    s->fuel = FUEL_FULL;
    s->thrust = 0;
    s->burn = 0;
    s->held = 0xff;
    s->field = 0;
    s->row = 0;
    s->hot = 0;
    s->gone = 0;
    s->spriteIdx = 0;
    g->game[8] = 0;
    g->game[9] = 0;
    PROP_HIDE(s->dust);
    PROP_HIDE(s->flag);
    PROP_HIDE(s->boom);
    PROP_HIDE(s->glow);
    textHide(s->msg1, LND_TEXT_SLOTS);
    textHide(s->msg2, LND_TEXT_SLOTS);
    readouts(s);
}

static void finish(LanderObjectState *s, const char *msg) {
    readouts(s);
    s->state = ST_DONE;
    s->timer = 0;
    s->armed = 0;
    s->hot = 0;
    PROP_HIDE(s->glow);
    PROP_HIDE(s->flame);
    say1(s, msg);
    say2(s, "SPACE: AGAIN   BREAK: MENU");
}

/* One tick of the original's loop. */
static void tick(LanderObjectState *s) {
    byte r = s->fuel > 0 ? s->thrust : 0;
    s->thrust = 0;
    s->burn = r;
    s->vel += G2_16;
    if (s->alt < LOW_ALT_16) {
        long v = (long)s->vel * (long)(10 - (int)r * (int)r);
        s->vel = (int)(v / 10);
    } else {
        s->vel -= (int)r * GU_16;
    }
    if (r) {
        s->fuel -= 2 * r;
        if (s->fuel <= 0) {
            s->fuel = 0;
            say2(s, "OUT OF FUEL");
            PlaySound(SOUND_NOPE);
        } else {
            PlaySound(SOUND_THRUST);
        }
    }
    if (s->vel > BURN_16) {
        s->gone = 1;
        s->timer = 0;
        PROP_SHOW(s->boom, LND_SPR_BOOM1, 0, 0);
        PlaySound(SOUND_BOOM);
        finish(s, "YOU WERE BURNED UP.");
        return;
    }
    if (s->vel > SHIELDS_16) {
        if (!s->hot) {
            say1(s, "SHIELDS BURNING!");
            PlaySound(SOUND_ALARM);
        }
        s->hot = 1;
    } else if (s->hot) {
        s->hot = 0;
        textHide(s->msg1, LND_TEXT_SLOTS);
        PROP_HIDE(s->glow);
    }
}

static void touchdown(LanderObjectState *s) {
    int v = s->vel >> 4;
    s->alt = 0;
    readouts(s);
    if (v > SAFE) {
        s->spriteIdx = 2; /* the wreck */
        PROP_SHOW(s->boom, LND_SPR_BOOM1, 0, 0);
        PlaySound(SOUND_BOOM);
        finish(s, "YOU CRASHED!");
    } else {
        unsigned score = (unsigned)s->fuel + (unsigned)(SAFE - (v < 0 ? 0 : v)) * 10;
        bcd4(score, &g->game[8]);
        mcgHighScore(3, &g->game[8]);
        s->spriteIdx = 0;
        s->dust->active = OBJECT_ACTIVE;
        s->flag->active = OBJECT_ACTIVE;
        PlaySound(SOUND_WIN);
        finish(s, "SUCCESSFUL LANDING!");
    }
}

/* Screen row of the lander's top for its altitude: lnd_alt_rows falls as the
 * row number rises, and the row only ever moves a little from field to
 * field, so it is found by stepping from the last one. */
static void findRow(LanderObjectState *s) {
    unsigned half;
    long a = s->alt >> 5;
    if (a < 0) a = 0;
    half = a > 65535L ? 65535U : (unsigned)a;
    while (s->row > 0 && half > lnd_alt_rows[s->row]) s->row--;
    while (s->row < LND_ROWS && half <= lnd_alt_rows[s->row + 1]) s->row++;
}

static void step(LanderObjectState *s) {
    if (s->state != ST_FLY) return;
    /* falls smoothly through the tick: V/TICK each field */
    s->alt -= ((long)s->vel * 21L) >> 8;
    if (++s->field >= TICK) {
        s->field = 0;
        tick(s);
        if (s->state != ST_FLY) return;
        readouts(s);
    }
    if (s->alt <= 0) {
        touchdown(s);
    }
}

byte LanderUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    LanderObjectState *s = (LanderObjectState *)(cob->statePtr);
    signed char mf = DynospriteDirectPageGlobalsPtr->Obj_MotionFactor;
    byte fields = mf < 0 ? 1 : (byte)(mf + 1);
    byte i, k, lx, ly;

    if (!s->msg1) {
        findProps(s);
        reset(s);
    }
    rndStir();
    mcgTick();
    if (keyDown(K_BREAK)) {
        return LEVEL_LOBBY;
    }
    if (!s->armed && !keyDown(K_SPACE) && !keyDown(K_ENTER)) {
        s->armed = 1;
    }
    k = digitKey();

    switch (s->state) {
    case ST_START:
        if (s->timer == 0) {
            say1(s, "PRESS SPACE TO START");
            say2(s, "TAP 0-9 TO FIRE THE ENGINE");
            s->timer = 1;
        }
        if (s->armed && (keyDown(K_SPACE) || keyDown(K_ENTER))) {
            s->armed = 0;
            reset(s);
            s->state = ST_FLY;
            PlaySound(SOUND_SERVE);
        }
        break;
    case ST_FLY:
        if (k != s->held) {
            s->held = k;
            if (k != 0xff) {
                s->thrust = k;
                g->game[7] = k;
            }
        }
        break;
    case ST_DONE:
        if (s->armed && (keyDown(K_SPACE) || keyDown(K_ENTER))) {
            s->armed = 0;
            reset(s);
            s->state = ST_FLY;
            PlaySound(SOUND_SERVE);
        }
        break;
    }

    for (i = 0; i < fields; i++) {
        step(s);
    }
    s->anim++;
    findRow(s);

    lx = LND_X;
    ly = (byte)(LND_SKY_TOP + s->row);
    cob->globalX = lx;
    cob->globalY = ly;

    /* the lander itself, hot while the shields burn; gone in a burn-up */
    if ((s->gone || s->spriteIdx == 2) && s->boom->active == OBJECT_ACTIVE) {
        /* hidden behind its own fireball: it is drawn after the fireball and
         * would otherwise cover it.  A crash leaves the wreck when it clears,
         * a burn-up nothing. */
        cob->active = OBJECT_UPDATE_ACTIVE;
    } else if (s->gone) {
        cob->active = OBJECT_UPDATE_ACTIVE;
    } else {
        cob->active = OBJECT_ACTIVE;
        if (s->state == ST_FLY) s->spriteIdx = s->hot ? 1 : 0;
    }

    if (s->hot && s->state == ST_FLY) {
        byte f = LND_SPR_GLOW;
        if (s->anim & 2) {
            PROP_SHOW(s->glow, f, lx - 3 + lnd_prop_dx[f], ly - 4 + lnd_prop_dy[f]);
        } else {
            PROP_HIDE(s->glow);
        }
    }

    /* the flame: its size from the thrust, flickering */
    i = s->thrust ? s->thrust : s->burn;
    if (s->state == ST_FLY && i && s->fuel > 0) {
        byte f = (i < 4 ? LND_SPR_FLAME1 : i < 7 ? LND_SPR_FLAME2 : LND_SPR_FLAME3);
        if (s->anim & 2) f += 3;
        PROP_SHOW(s->flame, f, lx + 5 + lnd_prop_dx[f], ly + 16 + lnd_prop_dy[f]);
    } else {
        PROP_HIDE(s->flame);
    }

    /* the speed's direction */
    if (s->state == ST_FLY && (s->vel >> 4) != 0) {
        byte f = s->vel < 0 ? LND_SPR_UP : LND_SPR_DOWN;
        ((PropObjectState *)s->sign->statePtr)->spriteIdx = f;
        s->sign->active = OBJECT_ACTIVE;
    } else {
        s->sign->active = OBJECT_UPDATE_ACTIVE;
    }

    /* the explosion: three growing frames, then the wreck or nothing */
    if (s->state == ST_DONE && s->boom->active == OBJECT_ACTIVE) {
        byte f = LND_SPR_BOOM1 + (s->timer >> 3);
        if (f > LND_SPR_BOOM3) {
            PROP_HIDE(s->boom);
        } else {
            PROP_SHOW(s->boom, f, lx - 2 + lnd_prop_dx[f], ly - 2 + lnd_prop_dy[f]);
        }
    }
    if (s->state == ST_DONE && s->timer < 255) s->timer++;

    /* the playtest driver reads these */
    g->game[10] = s->state;
    g->game[11] = s->thrust;
    g->game[12] = (byte)((s->vel >> 4) >> 8);
    g->game[13] = (byte)(s->vel >> 4);
    return 0;
}

RegisterObject(LanderClassInit, LanderInit, 1, LanderReactivate, LanderUpdate, NULL,
               sizeof(LanderObjectState));

#ifdef __cplusplus
}
#endif
