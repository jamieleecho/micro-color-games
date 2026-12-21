#ifdef __cplusplus
extern "C" {
#endif

#include "15-horse.h"
#include "../shared/mcg.h"
#include "../shared/prop_state.h"
#include "../shared/text.h"
#include "horse_data.h"
#include "sounds.h"

typedef char horse_state_size_check[sizeof(HorseObjectState) == 36 ? 1 : -1];

/*
 * The original: each tick one horse, picked at random, moves a step, and the
 * first to the post wins.  Here the pick is weighted by each horse's odds for
 * the race (hrs_weights, found by simulation in scripts/games/horse.py) so a
 * horse wins about as often as its odds say, and there is money on it.
 */

#define ST_BET 0
#define ST_BUGLE 1
#define ST_RACE 2
#define ST_RESULT 3

#define STAKE_STEP 5
#define STAKE_MAX 500
#define LOAN 100
#define BANK_MAX 9999

static McgGlobals *g;
static char line[28];

#ifdef __APPLE__
void HorseClassInit() {
}
#endif

/* --- money --------------------------------------------------------------- */

static unsigned fromBcd(byte *v) {
    return (unsigned)(v[0] >> 4) * 1000 + (unsigned)(v[0] & 15) * 100 +
           (unsigned)(v[1] >> 4) * 10 + (unsigned)(v[1] & 15);
}

static void toBcd4(unsigned v, byte *out) {
    byte d[4], i;
    for (i = 4; i-- > 0;) {
        d[i] = (byte)(v % 10);
        v /= 10;
    }
    out[0] = (byte)((d[0] << 4) | d[1]);
    out[1] = (byte)((d[2] << 4) | d[3]);
}

static void saveBank(HorseObjectState *s) {
    toBcd4(s->bank, g->hiScore[4]);
}

/* --- building a line of text ---------------------------------------------- */

static byte put(byte n, const char *str) {
    while (*str && n < sizeof(line) - 1) line[n++] = *str++;
    line[n] = 0;
    return n;
}

static byte putNum(byte n, unsigned v) {
    char digits[6];
    byte k = 0;
    do {
        digits[k++] = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    while (k && n < sizeof(line) - 1) line[n++] = digits[--k];
    line[n] = 0;
    return n;
}

static void say(DynospriteCOB *ln, unsigned y) {
    textShow(ln, HRS_TEXT_SLOTS, line, HRS_MSG_CX, y);
}

/* "NO.3  BET $25  PAYS $100": at most 25 letters */
static void showBet(HorseObjectState *s) {
    byte n = put(0, "NO.");
    n = putNum(n, (unsigned)s->pick + 1);
    n = put(n, "  BET $");
    n = putNum(n, s->bet);
    n = put(n, "  PAYS $");
    putNum(n, s->bet * (unsigned)(s->odds[s->pick] + 1));
    say(s->msg2, HRS_MSG_Y2);
}

/* --- the race ------------------------------------------------------------- */

static void placeHorses(HorseObjectState *s) {
    byte i;
    DynospriteCOB *h = s->horses;
    for (i = 0; i < HRS_LANES; i++, h++) {
        static const byte frames[4] = {0, 2, 1, 2};
        h->globalX = HRS_GATE_X + (unsigned)s->pos[i] * HRS_STEP;
        ((PropObjectState *)h->statePtr)->spriteIdx = (byte)(i * 3 + frames[(s->stride[i] >> 2) & 3]);
    }
}

/* New odds, horses back in the gate. */
static void newRace(HorseObjectState *s) {
    byte i, j, t;
    for (i = 0; i < HRS_LANES; i++) {
        s->odds[i] = hrs_odds[i];
        s->pos[i] = 0;
        s->stride[i] = 0;
        s->horses[i].active = OBJECT_ACTIVE;
    }
    for (i = HRS_LANES - 1; i > 0; i--) {
        j = rndRange((byte)(i + 1));
        t = s->odds[i];
        s->odds[i] = s->odds[j];
        s->odds[j] = t;
    }
    for (i = 0; i < HRS_LANES; i++) {
        g->game[i] = s->odds[i];
    }
    placeHorses(s);
    textHide(s->win, HRS_WIN_SLOTS);
    s->state = ST_BET;
    s->armed = 0;
    if (s->bank < STAKE_STEP) {
        s->bank = LOAN;
        saveBank(s);
        put(0, "THE HOUSE LENDS YOU $100");
    } else {
        put(0, "PICK 1-5, ARROWS TO BET");
    }
    say(s->msg1, HRS_MSG_Y1);
    if (s->bet > s->bank) s->bet = s->bank - s->bank % STAKE_STEP;
    if (s->bet < STAKE_STEP) s->bet = STAKE_STEP;
    showBet(s);
}

static byte weightOf(HorseObjectState *s, byte i) {
    byte k;
    for (k = 0; k < HRS_LANES; k++) {
        if (hrs_odds[k] == s->odds[i]) return hrs_weights[k];
    }
    return hrs_weights[0];
}

/* One field of racing: one horse, picked by weight, moves a step.
 * Returns the winner, or 0xff. */
static byte gallop(HorseObjectState *s) {
    unsigned r = (((unsigned)rnd() << 8) | rnd()) % HRS_WEIGHT_SUM;
    byte i;
    for (i = 0; i < HRS_LANES - 1; i++) {
        byte w = weightOf(s, i);
        if (r < w) break;
        r -= w;
    }
    s->pos[i]++;
    s->stride[i]++;
    return s->pos[i] >= HRS_STEPS ? i : 0xff;
}

static void result(HorseObjectState *s) {
    byte n;
    unsigned won;
    s->state = ST_RESULT;
    s->timer = 0;
    s->armed = 0;
    n = put(0, "NUMBER ");
    n = putNum(n, (unsigned)s->winner + 1);
    put(n, " WINS!");
    say(s->msg1, HRS_MSG_Y1);
    if (s->winner == s->pick) {
        won = s->bet * (unsigned)s->odds[s->pick];
        s->bank = (s->bank + won > BANK_MAX) ? BANK_MAX : s->bank + won;
        n = put(0, "YOU WIN $");
        putNum(n, won + s->bet);
        PlaySound(SOUND_WIN);
    } else {
        s->bank -= s->bet;
        n = put(0, "YOU LOSE $");
        putNum(n, s->bet);
        PlaySound(SOUND_MISS);
    }
    saveBank(s);
    say(s->msg2, HRS_MSG_Y2);
}

/* --- the object ----------------------------------------------------------- */

void HorseInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    HorseObjectState *s = (HorseObjectState *)(cob->statePtr);
    mcgClear(s, sizeof(HorseObjectState));
    mcgStart(LEVEL_HORSE);
    g = mcg();
    s->bank = fromBcd(g->hiScore[4]);
    s->bet = 10;
}

byte HorseReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte HorseUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    HorseObjectState *s = (HorseObjectState *)(cob->statePtr);
    signed char mf = DynospriteDirectPageGlobalsPtr->Obj_MotionFactor;
    byte fields = mf < 0 ? 1 : (byte)(mf + 1);
    byte i, k, go;

    if (!s->horses) {
        s->horses = findObjectByGroup(0, 16);
        s->msg1 = textLine(0, HRS_TEXT_SLOTS);
        s->msg2 = s->msg1 + HRS_TEXT_SLOTS;
        s->win = s->msg2 + HRS_TEXT_SLOTS;
        if (s->bank == 0) {
            s->bank = LOAN; /* a first visit: the house stakes you */
            saveBank(s);
        }
        newRace(s);
    }
    rndStir();
    mcgTick();
    if (keyDown(K_BREAK)) {
        return LEVEL_LOBBY;
    }
    go = keyDown(K_SPACE) || keyDown(K_ENTER);
    if (!s->armed && !go && digitKey() == 0xff) {
        s->armed = 1;
    }

    switch (s->state) {
    case ST_BET:
        k = digitKey();
        if (k >= 1 && k <= HRS_LANES && k - 1 != s->pick) {
            s->pick = k - 1;
            PlaySound(SOUND_MOVE);
            showBet(s);
        }
        if (s->repeat) s->repeat--;
        if (keyDown(K_UP) || keyDown(K_W) || keyDown(K_RIGHT)) {
            if (!s->repeat && s->bet + STAKE_STEP <= s->bank && s->bet + STAKE_STEP <= STAKE_MAX) {
                s->bet += STAKE_STEP;
                s->repeat = 5;
                PlaySound(SOUND_MOVE);
                showBet(s);
            }
        } else if (keyDown(K_DOWN) || keyDown(K_Z) || keyDown(K_LEFT)) {
            if (!s->repeat && s->bet > STAKE_STEP) {
                s->bet -= STAKE_STEP;
                s->repeat = 5;
                PlaySound(SOUND_MOVE);
                showBet(s);
            }
        } else {
            s->repeat = 0;
        }
        if (s->armed && go) {
            s->state = ST_BUGLE;
            s->timer = 0;
            put(0, "THE HORSES ARE AT THE GATE");
            say(s->msg1, HRS_MSG_Y1);
            PlaySound(SOUND_BUGLE);
        }
        break;
    case ST_BUGLE:
        s->timer += fields;
        if (s->timer >= 170) {
            s->state = ST_RACE;
            put(0, "AND THEY'RE OFF!");
            say(s->msg1, HRS_MSG_Y1);
            PlaySound(SOUND_SERVE);
        }
        break;
    case ST_RACE:
        for (i = 0; i < fields; i++) {
            byte w = gallop(s);
            if (w != 0xff) {
                s->winner = w;
                result(s);
                break;
            }
        }
        placeHorses(s);
        break;
    case ST_RESULT:
        /* the winner flashes, with WINNER above it, as in the original */
        s->timer++;
        {
            DynospriteCOB *h = s->horses + s->winner;
            if (s->timer & 8) {
                h->active = OBJECT_ACTIVE;
                textShow(s->win, HRS_WIN_SLOTS, "WINNER", h->globalX + 14, h->globalY - 11);
            } else {
                h->active = OBJECT_UPDATE_ACTIVE;
                textHide(s->win, HRS_WIN_SLOTS);
            }
        }
        if (s->armed && go) {
            newRace(s);
        }
        break;
    }

    cob->globalY = HRS_LANE_Y0 + (unsigned)s->pick * HRS_LANE_H + 7;

    /* the playtest driver reads these */
    g->game[5] = s->state;
    g->game[6] = s->pick;
    g->game[7] = s->winner;
    g->game[8] = (byte)(s->bet >> 8);
    g->game[9] = (byte)s->bet;
    return 0;
}

RegisterObject(HorseClassInit, HorseInit, 1, HorseReactivate, HorseUpdate, NULL,
               sizeof(HorseObjectState));

#ifdef __cplusplus
}
#endif
