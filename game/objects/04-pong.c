#ifdef __cplusplus
extern "C" {
#endif

#include "04-pong.h"
#include "../shared/mcg.h"
#include "../shared/prop_state.h"
#include "pong_data.h"
#include "sounds.h"

/* The engine allocates exactly DynospriteObject_DataSize bytes of state, and
 * an object that writes past them corrupts the next one.  This fails to
 * compile if the struct and the header's number ever disagree. */
typedef char pong_state_size_check[sizeof(PongObjectState) == 52 ? 1 : -1];

/*
 * The rules are the MC-10 original's: walls top and bottom, a paddle at each
 * end, a point whenever the ball gets past one, first to 15.  Every return
 * picks a new angle, and now and then the ball comes back fast -- the
 * original doubled its speed at random on one hit in two, which is what made
 * it hard.  Here the fast return is a little gentler and a long rally speeds
 * the ball up as well.
 *
 * Speeds are in sixteenths of a pixel per 60Hz field, and the update steps
 * once per field that has passed, so the game runs at the same speed whether
 * the engine manages 60 frames a second or 30.
 */

#define ST_CHOOSE 0
#define ST_SERVE 1
#define ST_PLAY 2
#define ST_POINT 3
#define ST_OVER 4

#define WIN_SCORE 0x15 /* BCD */
#define SPEED_SLOW 22
#define SPEED_FAST 34
#define SPEED_MAX 44
#define PADDLE_SPEED 40
#define CPU_SPEED 23

#define FP(v) ((int)(v) << 4)

#ifdef __APPLE__
void PongClassInit() {
}
#endif

static McgGlobals *g;

void PongInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    PongObjectState *s = (PongObjectState *)(cob->statePtr);
    mcgClear(s, sizeof(PongObjectState));
    mcgStart(LEVEL_PONG);
    g = mcg();
    s->spriteIdx = 0;
    s->state = ST_CHOOSE;
    s->timer = 0;
    s->players = 0;
    s->armed = 0;
    s->found = 0;
    s->ly = FP(PONG_FIELD_TOP + 66);
    s->ry = FP(PONG_FIELD_TOP + 66);
    s->x = FP(PONG_MID_X - PONG_BALL / 2);
    s->y = FP(PONG_FIELD_TOP + 77);
    s->serveDir = rnd() & 1;
    cob->active = OBJECT_UPDATE_ACTIVE;
}

byte PongReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

static void findProps(PongObjectState *s) {
    DynospriteCOB *o = findObjectByGroup(0, 5);
    s->trail2 = o;
    s->trail1 = o = findObjectByGroup(o + 1, 5);
    s->padL = o = findObjectByGroup(o + 1, 5);
    s->padR = o = findObjectByGroup(o + 1, 5);
    s->msg1 = o = findObjectByGroup(o + 1, 5);
    s->msg2 = findObjectByGroup(o + 1, 5);
    s->found = 1;
}

static void showMsg(DynospriteCOB *m, byte idx) {
    ((PropObjectState *)m->statePtr)->spriteIdx = idx;
    m->globalX = PONG_MSG_X + pong_prop_dx[idx];
    m->active = OBJECT_ACTIVE;
}

static void resetScores(void) {
    g->game[0] = 0;
    g->game[1] = 0;
    g->game[2] = 0;
    g->game[3] = 0;
}

/* Puts the ball in the middle and sends it towards whoever lost the point. */
static void serve(PongObjectState *s) {
    byte r = rnd();
    s->x = FP(PONG_MID_X - PONG_BALL / 2);
    s->y = FP(PONG_FIELD_TOP + 40) + ((int)(r & 0x7f) << 4) / 2;
    s->vx = s->serveDir ? SPEED_SLOW : -SPEED_SLOW;
    s->vy = (int)((r >> 4) & 7) + 4;
    if (r & 1) {
        s->vy = -s->vy;
    }
    s->rally = 0;
    s->hpos = 0;
    {
        byte i;
        for (i = 0; i < 4; i++) {
            s->hx[i] = s->x;
            s->hy[i] = s->y;
        }
    }
    s->cpuAim = (signed char)(rndRange(20)) - 10;
    PlaySound(SOUND_SERVE);
}

/*
 * The ball has reached a paddle's face.  It goes back with an angle that
 * depends on where it struck -- the ends of the paddle send it steeply --
 * and a little randomness, as the original had nothing but randomness.
 */
static void returnBall(PongObjectState *s, int paddleY, signed char dir) {
    int off = (s->y >> 4) + PONG_BALL / 2 - ((paddleY >> 4) + PONG_PADDLE_H / 2);
    int speed;
    s->vy = off + (off >> 1) + (int)(rnd() & 7) - 3;
    if (s->vy > 30) s->vy = 30;
    if (s->vy < -30) s->vy = -30;
    s->rally++;
    speed = (rnd() & 1) ? SPEED_FAST : SPEED_SLOW;
    speed += s->rally >> 1;
    if (speed > SPEED_MAX) speed = SPEED_MAX;
    s->vx = dir > 0 ? speed : -speed;
    s->cpuAim = (signed char)(rndRange(36)) - 18;
    PlaySound(SOUND_PADDLE);
}

static byte addPoint(byte *score) {
    score[1] = toBCD((byte)(((score[1] >> 4) * 10 + (score[1] & 15)) + 1));
    return score[1] >= WIN_SCORE;
}

static void movePaddle(int *py, signed char dir, int speed) {
    *py += dir * speed;
    if (*py < FP(PONG_FIELD_TOP)) *py = FP(PONG_FIELD_TOP);
    if (*py > FP(PONG_FIELD_BOT - PONG_PADDLE_H)) *py = FP(PONG_FIELD_BOT - PONG_PADDLE_H);
}

/* One 60Hz field of play.  Returns 1 if the ball got past a paddle. */
static byte step(PongObjectState *s) {
    int bx, by, prevx;
    signed char d;

    /* Paddles first, so a ball arriving this field meets them where the
     * player has just put them. */
    d = 0;
    if (keyDown(K_W) || (s->players == 1 && keyDown(K_UP))) d = -1;
    if (keyDown(K_Z) || (s->players == 1 && keyDown(K_DOWN))) d = 1;
    movePaddle(&s->ly, d, PADDLE_SPEED);
    if (s->players == 2) {
        d = 0;
        if (keyDown(K_P)) d = -1;
        if (keyDown(K_SLASH)) d = 1;
        movePaddle(&s->ry, d, PADDLE_SPEED);
    } else {
        /* The computer follows the ball when it is coming, and drifts back to
         * the middle when it is not.  It aims to meet the ball at a slightly
         * different spot on its paddle every return, so it misses now and then
         * when the ball is fast and steep. */
        int target, cy;
        if (s->vx > 0 && (s->x >> 4) > PONG_MID_X - 48) {
            target = s->y + FP(PONG_BALL / 2) + ((int)s->cpuAim << 4);
        } else {
            target = FP((PONG_FIELD_TOP + PONG_FIELD_BOT) / 2);
        }
        cy = s->ry + FP(PONG_PADDLE_H / 2);
        if (cy < target - 24) {
            movePaddle(&s->ry, 1, CPU_SPEED);
        } else if (cy > target + 24) {
            movePaddle(&s->ry, -1, CPU_SPEED);
        }
    }

    if (s->state != ST_PLAY) {
        return 0;
    }

    prevx = s->x >> 4;
    s->x += s->vx;
    s->y += s->vy;
    by = s->y >> 4;
    if (by < PONG_FIELD_TOP) {
        s->y = FP(PONG_FIELD_TOP) + (FP(PONG_FIELD_TOP) - s->y);
        s->vy = -s->vy;
        PlaySound(SOUND_WALL);
    } else if (by > PONG_FIELD_BOT - PONG_BALL) {
        s->y = FP(PONG_FIELD_BOT - PONG_BALL) - (s->y - FP(PONG_FIELD_BOT - PONG_BALL));
        s->vy = -s->vy;
        PlaySound(SOUND_WALL);
    }
    bx = s->x >> 4;
    by = s->y >> 4;

    if (s->vx < 0) {
        int face = PONG_PADDLE_LX + PONG_PADDLE_W;
        if (bx <= face && prevx > face - 4) {
            int py = s->ly >> 4;
            if (by + PONG_BALL > py && by < py + PONG_PADDLE_H) {
                s->x = FP(face);
                returnBall(s, s->ly, 1);
                s->flashL = 6;
            }
        }
        if ((s->x >> 4) < PONG_FIELD_X0) {
            return 1;
        }
    } else {
        int face = PONG_PADDLE_RX - PONG_BALL;
        if (bx >= face && prevx < face + 4) {
            int py = s->ry >> 4;
            if (by + PONG_BALL > py && by < py + PONG_PADDLE_H) {
                s->x = FP(face);
                returnBall(s, s->ry, -1);
                s->flashR = 6;
            }
        }
        if ((s->x >> 4) > PONG_FIELD_X1 - PONG_BALL) {
            return 1;
        }
    }
    return 0;
}

byte PongUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    PongObjectState *s = (PongObjectState *)(cob->statePtr);
    signed char mf = DynospriteDirectPageGlobalsPtr->Obj_MotionFactor;
    byte fields = mf < 0 ? 1 : (byte)(mf + 1);
    byte i, k;

    if (!s->found) {
        findProps(s);
    }
    rndStir();
    mcgTick();
    if (keyDown(K_BREAK)) {
        return LEVEL_LOBBY;
    }
    /* A prompt only listens once its keys have been let go, so the key that
     * answered the last one cannot answer this one too. */
    if (!s->armed && !keyDown(K_SPACE) && digitKey() == 0xff) {
        s->armed = 1;
    }

    switch (s->state) {
    case ST_CHOOSE:
        showMsg(s->msg1, PONG_SPR_MSGPLAYERS);
        showMsg(s->msg2, PONG_SPR_MSGGETREADY);
        if (s->armed) {
            k = digitKey();
            if (k == 1 || k == 2) {
                s->players = k;
                resetScores();
                s->state = ST_SERVE;
                s->timer = 60;
                PROP_HIDE(s->msg1);
                PROP_HIDE(s->msg2);
                PlaySound(SOUND_PICK);
            }
        }
        break;
    case ST_SERVE:
        if (s->timer > fields) {
            s->timer -= fields;
        } else {
            serve(s);
            s->state = ST_PLAY;
        }
        break;
    case ST_POINT:
        if (s->timer > fields) {
            s->timer -= fields;
        } else {
            s->state = ST_SERVE;
            s->timer = 40;
        }
        break;
    case ST_OVER:
        if (s->armed && keyDown(K_SPACE)) {
            PROP_HIDE(s->msg1);
            PROP_HIDE(s->msg2);
            s->state = ST_CHOOSE;
            s->armed = 0;
        }
        break;
    }

    for (i = 0; i < fields; i++) {
        if (step(s)) {
            /* Whoever let it past loses the point; the next serve goes to
             * them.  A long rally is this game's high score. */
            byte over;
            byte rallyBCD[2];
            rallyBCD[0] = 0;
            rallyBCD[1] = toBCD(s->rally);
            mcgHighScore(0, rallyBCD);
            if (s->vx < 0) {
                over = addPoint(&g->game[2]);
                s->serveDir = 0;
            } else {
                over = addPoint(&g->game[0]);
                s->serveDir = 1;
            }
            PlaySound(SOUND_MISS);
            if (over) {
                byte leftWon = s->vx > 0;
                s->state = ST_OVER;
                s->armed = 0;
                if (s->players == 1) {
                    showMsg(s->msg1, leftWon ? PONG_SPR_MSGYOUWIN : PONG_SPR_MSGCPUWINS);
                } else {
                    showMsg(s->msg1, leftWon ? PONG_SPR_MSGLEFTWINS : PONG_SPR_MSGRIGHTWINS);
                }
                showMsg(s->msg2, PONG_SPR_MSGAGAIN);
                if (leftWon || s->players == 2) {
                    PlaySound(SOUND_WIN);
                }
            } else {
                s->state = ST_POINT;
                s->timer = 50;
            }
            break;
        }
    }
    g->game[4] = s->state;
    g->game[5] = s->rally;

    /* The trail: where the ball was two and four fields ago. */
    s->hpos = (s->hpos + 1) & 3;
    s->hx[s->hpos] = s->x;
    s->hy[s->hpos] = s->y;
    if (s->state == ST_PLAY) {
        k = (s->hpos + 2) & 3; /* two frames back */
        PROP_SHOW(s->trail1, PONG_SPR_TRAIL1, (unsigned)(s->hx[k] >> 4) + 1,
                  (unsigned)(s->hy[k] >> 4) + 1);
        k = (s->hpos + 1) & 3; /* three frames back */
        PROP_SHOW(s->trail2, PONG_SPR_TRAIL2, (unsigned)(s->hx[k] >> 4) + 2,
                  (unsigned)(s->hy[k] >> 4) + 2);
        cob->globalX = (unsigned)(s->x >> 4);
        cob->globalY = (unsigned)(s->y >> 4);
        cob->active = OBJECT_ACTIVE;
    } else {
        PROP_HIDE(s->trail1);
        PROP_HIDE(s->trail2);
        cob->active = OBJECT_UPDATE_ACTIVE;
    }

    s->padL->globalY = (unsigned)(s->ly >> 4);
    s->padR->globalY = (unsigned)(s->ry >> 4);
    ((PropObjectState *)s->padL->statePtr)->spriteIdx =
        s->flashL ? PONG_SPR_PADDLELFLASH : PONG_SPR_PADDLEL;
    ((PropObjectState *)s->padR->statePtr)->spriteIdx =
        s->flashR ? PONG_SPR_PADDLERFLASH : PONG_SPR_PADDLER;
    if (s->flashL) s->flashL--;
    if (s->flashR) s->flashR--;
    return 0;
}

RegisterObject(PongClassInit, PongInit, 1, PongReactivate, PongUpdate, NULL,
               sizeof(PongObjectState));

#ifdef __cplusplus
}
#endif
