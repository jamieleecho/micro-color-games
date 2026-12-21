#ifdef __cplusplus
extern "C" {
#endif

#include "09-eggs.h"
#include "../shared/mcg.h"
#include "../shared/prop_state.h"
#include "../shared/tile_state.h"
#include "eggs_data.h"
#include "sounds.h"

typedef char eggs_state_size_check[sizeof(EggsObjectState) == 60 ? 1 : -1];

/*
 * The MC-10 original's rules: catch an egg for 25, hit the bird with a
 * pebble for 50 (and it flees), and an egg that reaches the floor spoils its
 * square -- 10 off the first time, 5 after.  31 of 32 squares spoiled ends
 * the game.  The bird makes for clean floor, as it did in the original.
 * New: up to three eggs at once, and the pace picks up as eggs are caught.
 */

#define ST_START 0
#define ST_PLAY 1
#define ST_OVER 2

#define BASKET_SPEED 40
#define BIRD_SPEED 18
#define SHOT_SPEED 72
#define EGG_SPEED0 12
#define EGG_SPEED_MAX 34
#define GAME_OVER_AT 31

#define FP(v) ((int)(v) << 4)
#define BX_MIN FP(EGG_LEFT)
#define BX_MAX FP(EGG_RIGHT - EGG_BIRD_W)
#define KX_MIN FP(EGG_LEFT)
#define KX_MAX FP(EGG_RIGHT - EGG_BASKET_W)

static McgGlobals *g;

#ifdef __APPLE__
void EggsClassInit() {
}
#endif

void EggsInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    EggsObjectState *s = (EggsObjectState *)(cob->statePtr);
    mcgClear(s, sizeof(EggsObjectState));
    mcgStart(LEVEL_EGGS);
    g = mcg();
    s->kx = FP(cob->globalX);
    s->bx = FP(EGG_LEFT + 150);
    s->by = FP(EGG_BIRD_TOP + 10);
    s->bvx = BIRD_SPEED;
}

byte EggsReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

static void findProps(EggsObjectState *s) {
    DynospriteCOB *o;
    byte k;
    s->floor = findObjectByGroup(0, 11);
    s->splat = o = findObjectByGroup(0, 10);
    s->eggs = o = findObjectByGroup(o + 1, 10);
    for (k = 1; k < EGG_EGGS; k++) {
        o = findObjectByGroup(o + 1, 10);
    }
    s->shot = o = findObjectByGroup(o + 1, 10);
    s->bird = o = findObjectByGroup(o + 1, 10);
    s->msg1 = o = findObjectByGroup(o + 1, 10);
    s->msg2 = findObjectByGroup(o + 1, 10);
}

static void showMsg(DynospriteCOB *m, byte idx) {
    ((PropObjectState *)m->statePtr)->spriteIdx = idx;
    m->globalX = EGG_MSG_X + egg_prop_dx[idx];
    m->active = OBJECT_ACTIVE;
}

static byte isSpoiled(EggsObjectState *s, byte c) {
    return (s->spoiled[c >> 3] & (byte)(1 << (c & 7))) != 0;
}

/* A floor square for the bird to make for: a clean one if it can find one. */
static void pickTarget(EggsObjectState *s) {
    byte tries, c = 0;
    for (tries = 0; tries < 6; tries++) {
        c = rndRange(EGG_CELLS);
        if (!isSpoiled(s, c)) break;
    }
    s->target = c;
}

static void newGame(EggsObjectState *s) {
    byte i;
    g->game[0] = 0;
    g->game[1] = 0;
    for (i = 0; i < 4; i++) s->spoiled[i] = 0;
    for (i = 0; i < EGG_CELLS; i++) TILE_SET(s->floor + i, 0);
    for (i = 0; i < EGG_EGGS; i++) PROP_HIDE(s->eggs + i);
    s->eggOn = 0;
    s->cracked = 0;
    s->caught = 0;
    s->shotOn = 0;
    s->hitT = 0;
    s->layT = 60;
    s->eggVy = EGG_SPEED0;
    PROP_HIDE(s->shot);
    PROP_HIDE(s->msg1);
    PROP_HIDE(s->msg2);
    pickTarget(s);
    s->state = ST_PLAY;
    PlaySound(SOUND_SERVE);
}

static void gameOver(EggsObjectState *s) {
    byte best = mcgHighScore(2, &g->game[0]);
    s->eggOn = 0; /* the update hides them, and the pebble */
    s->shotOn = 0;
    s->state = ST_OVER;
    s->armed = 0;
    showMsg(s->msg1, best ? EGG_SPR_MSGHIGH : EGG_SPR_MSGGAMEOVER);
    showMsg(s->msg2, EGG_SPR_MSGAGAIN);
    PlaySound(best ? SOUND_WIN : SOUND_GAMEOVER);
}

/* The bird flies for its target square, bobbing up and down, and lays when
 * it is over it. */
static void moveBird(EggsObjectState *s) {
    int cx = EGG_LEFT + (int)s->target * EGG_CELL_W + EGG_CELL_W / 2;
    int tx = FP(cx - EGG_BIRD_W / 2);
    int d;
    /* The bird cannot centre itself over an edge square without leaving the
     * screen, so it gets as close as it can and the egg drops over the
     * square itself. */
    if (tx < BX_MIN) tx = BX_MIN;
    if (tx > BX_MAX) tx = BX_MAX;
    d = tx - s->bx;
    if (s->hitT) {
        return;
    }
    {
        int speed = BIRD_SPEED + (s->caught > 64 ? 16 : (s->caught >> 2));
        if (d > speed) {
            s->bvx = speed;
        } else if (d < -speed) {
            s->bvx = -speed;
        } else {
            /* Within one step: arrive exactly.  (Stepping at a speed wider
             * than the arrival window could hop either side of it forever.) */
            byte k;
            s->bx = tx;
            s->bvx = d < 0 ? -1 : 1;
            if (!s->layT) {
                for (k = 0; k < EGG_EGGS; k++) {
                    if (!(s->eggOn & (1 << k))) {
                        s->eggOn |= (byte)(1 << k);
                        s->ex[k] = FP(cx - EGG_EGG_W / 2);
                        s->ey[k] = s->by + FP(EGG_BIRD_H - 4);
                        s->layT = (byte)(s->caught < 40 ? 70 - s->caught : 30);
                        PlaySound(SOUND_LAY);
                        pickTarget(s);
                        break;
                    }
                }
            }
        }
    }
    s->bx += s->bvx;
    if (s->bx < BX_MIN) { s->bx = BX_MIN; pickTarget(s); }
    if (s->bx > BX_MAX) { s->bx = BX_MAX; pickTarget(s); }
    if ((rnd() & 31) == 0) {
        s->bvy = (int)(rnd() & 15) - 7;
    }
    s->by += s->bvy;
    if (s->by < FP(EGG_BIRD_TOP)) { s->by = FP(EGG_BIRD_TOP); s->bvy = -s->bvy; }
    if (s->by > FP(EGG_BIRD_BOT)) { s->by = FP(EGG_BIRD_BOT); s->bvy = -s->bvy; }
}

static void spoil(EggsObjectState *s, int x) {
    int c = (x - EGG_LEFT) / EGG_CELL_W;
    if (c < 0) c = 0;
    if (c >= EGG_CELLS) c = EGG_CELLS - 1;
    if (isSpoiled(s, (byte)c)) {
        bcdSub(&g->game[0], 0, 0x05);
    } else {
        s->spoiled[c >> 3] |= (byte)(1 << (c & 7));
        TILE_SET(s->floor + c, 1);
        s->cracked++;
        bcdSub(&g->game[0], 0, 0x10);
    }
    s->splatT = 20;
    PROP_SHOW(s->splat, EGG_SPR_SPLAT,
              (unsigned)(x - EGG_SPLAT_W / 2) + egg_prop_dx[EGG_SPR_SPLAT],
              (unsigned)(EGG_GROUND_Y - EGG_SPLAT_H + 1) + egg_prop_dy[EGG_SPR_SPLAT]);
    PlaySound(SOUND_SPLAT);
}

/* One 60Hz field. */
static void step(EggsObjectState *s) {
    byte k;
    int kx;
    if (keyDown(K_A) || keyDown(K_LEFT)) s->kx -= BASKET_SPEED;
    if (keyDown(K_S) || keyDown(K_RIGHT)) s->kx += BASKET_SPEED;
    if (s->kx < KX_MIN) s->kx = KX_MIN;
    if (s->kx > KX_MAX) s->kx = KX_MAX;
    if (s->state != ST_PLAY) return;

    if (s->layT) s->layT--;
    moveBird(s);
    kx = s->kx >> 4;

    for (k = 0; k < EGG_EGGS; k++) {
        int ex, ey;
        if (!(s->eggOn & (1 << k))) continue;
        s->ey[k] += s->eggVy;
        ex = (s->ex[k] >> 4) + EGG_EGG_W / 2;
        ey = (s->ey[k] >> 4) + EGG_EGG_H;
        if (ey >= EGG_BASKET_Y + 4 && ey < EGG_BASKET_Y + 10 &&
            ex >= kx + 2 && ex < kx + EGG_BASKET_W - 2) {
            s->eggOn &= (byte)~(1 << k);
            bcdAdd(&g->game[0], 0, 0x25);
            if (s->caught < 255) s->caught++;
            if (s->eggVy < EGG_SPEED_MAX && (s->caught & 3) == 0) s->eggVy++;
            PlaySound(SOUND_CATCH);
        } else if (ey >= EGG_GROUND_Y + 2) {
            s->eggOn &= (byte)~(1 << k);
            spoil(s, ex);
            if (s->cracked >= GAME_OVER_AT) {
                gameOver(s);
                return;
            }
        }
    }

    if (s->shotOn) {
        int sx, sy;
        s->sy -= SHOT_SPEED;
        sx = s->sx >> 4;
        sy = s->sy >> 4;
        if (sy < EGG_FIELD_TOP) {
            s->shotOn = 0;
        } else if (!s->hitT) {
            int bx = s->bx >> 4, by = s->by >> 4;
            if (sx >= bx + 2 && sx < bx + EGG_BIRD_W - 2 && sy >= by && sy < by + EGG_BIRD_H) {
                s->shotOn = 0;
                s->hitT = 40;
                bcdAdd(&g->game[0], 0, 0x50);
                PlaySound(SOUND_SQUAWK);
            }
        }
    }
    if (s->hitT) {
        if (--s->hitT == 0) {
            /* it flees: back in from a random spot along the top */
            s->bx = FP(EGG_LEFT) + ((int)rndRange(EGG_CELLS - 3) * FP(EGG_CELL_W));
            s->by = FP(EGG_BIRD_TOP);
            s->bvy = 4;
            pickTarget(s);
        }
    }
}

byte EggsUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    EggsObjectState *s = (EggsObjectState *)(cob->statePtr);
    signed char mf = DynospriteDirectPageGlobalsPtr->Obj_MotionFactor;
    byte fields = mf < 0 ? 1 : (byte)(mf + 1);
    byte i, space;

    if (!s->bird) {
        findProps(s);
    }
    rndStir();
    mcgTick();
    if (keyDown(K_BREAK)) {
        return LEVEL_LOBBY;
    }
    space = keyDown(K_SPACE);
    if (!s->armed && !space && !keyDown(K_ENTER)) {
        s->armed = 1;
    }

    switch (s->state) {
    case ST_START:
        showMsg(s->msg1, EGG_SPR_MSGSTART);
        if (s->armed && (space || keyDown(K_ENTER))) {
            s->armed = 0;
            newGame(s);
        }
        break;
    case ST_PLAY:
        if (s->armed && space && !s->shotOn) {
            s->armed = 0;
            s->shotOn = 1;
            s->sx = s->kx + FP(EGG_BASKET_W / 2 - 1);
            s->sy = FP(EGG_BASKET_Y - EGG_SHOT_H);
            PlaySound(SOUND_THROW);
        }
        break;
    case ST_OVER:
        if (s->armed && (space || keyDown(K_ENTER))) {
            s->armed = 0;
            newGame(s);
        }
        break;
    }

    for (i = 0; i < fields; i++) {
        step(s);
    }
    if (++s->anim >= 24) s->anim = 0;

    /* the playtest driver reads these */
    g->game[4] = s->state;
    g->game[5] = s->cracked;
    g->game[6] = (byte)((s->kx >> 4) - EGG_LEFT);
    g->game[7] = s->eggOn;
    for (i = 0; i < EGG_EGGS; i++) {
        g->game[8 + i] = (byte)((s->ex[i] >> 4) - EGG_LEFT);
    }
    g->game[11] = s->caught;
    g->game[12] = (byte)((s->bx >> 4) - EGG_LEFT);

    /* draw */
    cob->globalX = (unsigned)(s->kx >> 4);
    for (i = 0; i < EGG_EGGS; i++) {
        DynospriteCOB *e = s->eggs + i;
        if (s->eggOn & (1 << i)) {
            PROP_SHOW(e, EGG_SPR_EGG, (unsigned)(s->ex[i] >> 4), (unsigned)(s->ey[i] >> 4));
        } else {
            PROP_HIDE(e);
        }
    }
    if (s->shotOn) {
        PROP_SHOW(s->shot, EGG_SPR_SHOT, (unsigned)(s->sx >> 4), (unsigned)(s->sy >> 4));
    } else {
        PROP_HIDE(s->shot);
    }
    {
        byte f;
        if (s->hitT) {
            f = EGG_SPR_BIRDHIT;
        } else {
            static const byte beat[4] = {0, 1, 2, 1};
            f = beat[s->anim / 6] + (s->bvx < 0 ? EGG_SPR_BIRDL1 : EGG_SPR_BIRD1);
        }
        PROP_SHOW(s->bird, f, (unsigned)(s->bx >> 4) + egg_prop_dx[f],
                  (unsigned)(s->by >> 4) + egg_prop_dy[f]);
    }
    if (s->splatT) {
        if (--s->splatT == 0) PROP_HIDE(s->splat);
    }
    return 0;
}

RegisterObject(EggsClassInit, EggsInit, 1, EggsReactivate, EggsUpdate, NULL,
               sizeof(EggsObjectState));

#ifdef __cplusplus
}
#endif
