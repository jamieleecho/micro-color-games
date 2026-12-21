#ifdef __cplusplus
extern "C" {
#endif

#include "06-breakout.h"
#include "../shared/tile_state.h"
#include "../shared/mcg.h"
#include "../shared/prop_state.h"
#include "breakout_data.h"
#include "sounds.h"

typedef char breakout_state_size_check[sizeof(BreakoutObjectState) == 43 ? 1 : -1];

/*
 * The MC-10 original, sideways as it was: the paddle guards the left edge,
 * the wall is seven columns of twelve on the right, a column scores more the
 * farther it is from the paddle, five balls, and a new wall when one is
 * cleared.  As in the original, after twenty bricks a return may come back at
 * double speed.  A ball now bounces off a brick the way it struck it, rather
 * than always straight back, so it can tunnel through and rattle around
 * behind the wall.
 */

#define ST_START 0
#define ST_READY 1
#define ST_PLAY 2
#define ST_LOST 3
#define ST_OVER 4
#define ST_WALL 5

#define BALLS 5
#define SPEED 20
#define SPEED_FAST 32
#define PADDLE_SPEED 40
#define BURST_FRAMES 9

#define FP(v) ((int)(v) << 4)
#define MIN_VY 5 /* a ball never runs dead level: it would never come back */

static int clampVy(int vy) {
    if (vy > 32) return 32;
    if (vy < -32) return -32;
    if (vy >= 0 && vy < MIN_VY) return MIN_VY;
    if (vy < 0 && vy > -MIN_VY) return -MIN_VY;
    return vy;
}

static McgGlobals *g;

#ifdef __APPLE__
void BreakoutClassInit() {
}
#endif

void BreakoutInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    BreakoutObjectState *s = (BreakoutObjectState *)(cob->statePtr);
    mcgClear(s, sizeof(BreakoutObjectState));
    mcgStart(LEVEL_BREAKOUT);
    g = mcg();
    s->spriteIdx = 0;
    s->state = ST_START;
    s->armed = 0;
    s->paddle = 0;
    s->py = FP(BRK_FIELD_TOP + 70);
    g->game[3] = 1;
}

byte BreakoutReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

static void findProps(BreakoutObjectState *s) {
    DynospriteCOB *o;
    s->bricks = findObjectByGroup(0, 8);
    o = findObjectByGroup(0, 7);
    s->burst = o;
    s->paddle = o = findObjectByGroup(o + 1, 7);
    s->msg1 = o = findObjectByGroup(o + 1, 7);
    s->msg2 = findObjectByGroup(o + 1, 7);
}

static void showMsg(DynospriteCOB *m, byte idx) {
    ((PropObjectState *)m->statePtr)->spriteIdx = idx;
    m->globalX = BRK_MSG_X + brk_prop_dx[idx];
    m->active = OBJECT_ACTIVE;
}

static void hideMsgs(BreakoutObjectState *s) {
    PROP_HIDE(s->msg1);
    PROP_HIDE(s->msg2);
}

/** Puts every brick back. */
static void buildWall(BreakoutObjectState *s) {
    byte i;
    DynospriteCOB *b = s->bricks;
    for (i = 0; i < 11; i++) {
        s->alive[i] = 0xff;
    }
    for (i = 0; i < BRK_BRICKS; i++, b++) {
        TILE_SET(b, i / BRK_ROWS);
    }
    s->broken = 0;
    g->game[5] = BRK_BRICKS;
}

static void newGame(BreakoutObjectState *s) {
    g->game[0] = 0;
    g->game[1] = 0;
    g->game[3] = 1;
    s->fast = 0;
    buildWall(s);
}

static void ready(BreakoutObjectState *s, byte frames) {
    s->state = ST_READY;
    s->timer = frames;
    showMsg(s->msg1, BRK_SPR_MSGGETREADY);
    PROP_HIDE(s->msg2);
}

/* As in the original, the ball comes in from in front of the wall, heading
 * for the paddle at a random height. */
static void serve(BreakoutObjectState *s) {
    byte r = rnd();
    s->x = FP(BRK_SERVE_X);
    s->y = FP(BRK_FIELD_TOP + 30) + ((int)rndRange(100) << 4);
    s->vx = -SPEED;
    s->vy = (int)(r & 15) + 4;
    if (r & 0x80) {
        s->vy = -s->vy;
    }
    hideMsgs(s);
    s->state = ST_PLAY;
    PlaySound(SOUND_SERVE);
}

static byte brickAt(BreakoutObjectState *s, int px, int py) {
    int dx = px - BRK_X0;
    int dy = py - BRK_Y0;
    byte col, row, i;
    if (dx < 0 || dy < 0) return 0xff;
    col = (byte)(dx / BRK_PX);
    row = (byte)(dy / BRK_PY);
    if (col >= BRK_COLS || row >= BRK_ROWS) return 0xff;
    if (dx - (int)col * BRK_PX >= BRK_W) return 0xff;
    if (dy - (int)row * BRK_PY >= BRK_H) return 0xff;
    i = col * BRK_ROWS + row;
    if (s->alive[i >> 3] & (1 << (i & 7))) return i;
    return 0xff;
}

static void breakBrick(BreakoutObjectState *s, byte i) {
    DynospriteCOB *b = s->bricks + i;
    byte col = i / BRK_ROWS;
    s->alive[i >> 3] &= ~(1 << (i & 7));
    TILE_SET(b, BRK_GONE);
    bcdAdd(&g->game[0], 0, brk_points[col]);
    s->broken++;
    g->game[5]--;
    if (s->broken >= 20) {
        s->fast = 1;
    }
    s->burstX = b->globalX;
    s->burstY = b->globalY;
    s->burstT = BURST_FRAMES;
    PlaySound(SOUND_BRICK1 + col);
}

/* One 60Hz field.  Returns 1 when the ball is lost. */
static byte step(BreakoutObjectState *s) {
    int ox, oy, bx, by;
    byte hit;
    signed char d = 0;

    if (keyDown(K_W) || keyDown(K_UP)) d = -1;
    if (keyDown(K_Z) || keyDown(K_DOWN)) d = 1;
    s->py += d * PADDLE_SPEED;
    if (s->py < FP(BRK_FIELD_TOP)) s->py = FP(BRK_FIELD_TOP);
    if (s->py > FP(BRK_FIELD_BOT - BRK_PADDLE_H)) s->py = FP(BRK_FIELD_BOT - BRK_PADDLE_H);

    if (s->state != ST_PLAY) {
        return 0;
    }
    ox = s->x;
    oy = s->y;
    s->x += s->vx;
    s->y += s->vy;
    by = s->y >> 4;
    if (by < BRK_FIELD_TOP) {
        s->y = FP(BRK_FIELD_TOP) + (FP(BRK_FIELD_TOP) - s->y);
        s->vy = -s->vy;
        PlaySound(SOUND_WALL);
    } else if (by > BRK_FIELD_BOT - BRK_BALL) {
        s->y = FP(BRK_FIELD_BOT - BRK_BALL) - (s->y - FP(BRK_FIELD_BOT - BRK_BALL));
        s->vy = -s->vy;
        PlaySound(SOUND_WALL);
    }
    bx = s->x >> 4;
    if (bx > BRK_FIELD_RIGHT - BRK_BALL) {
        s->x = FP(BRK_FIELD_RIGHT - BRK_BALL) - (s->x - FP(BRK_FIELD_RIGHT - BRK_BALL));
        s->vx = -s->vx;
        PlaySound(SOUND_WALL);
    }
    bx = s->x >> 4;
    by = s->y >> 4;

    /* Bricks: whichever corner of the ball is in one breaks it.  If the ball
     * was already level with the brick's column before this step it came in
     * through the top or bottom, otherwise through a side. */
    hit = brickAt(s, bx, by);
    if (hit == 0xff) hit = brickAt(s, bx + BRK_BALL - 1, by);
    if (hit == 0xff) hit = brickAt(s, bx, by + BRK_BALL - 1);
    if (hit == 0xff) hit = brickAt(s, bx + BRK_BALL - 1, by + BRK_BALL - 1);
    if (hit != 0xff) {
        int left = (int)s->bricks[hit].globalX;
        int prevx = ox >> 4;
        breakBrick(s, hit);
        if (prevx + BRK_BALL > left && prevx < left + BRK_W) {
            s->vy = -s->vy;
        } else {
            s->vx = -s->vx;
        }
        /* and a nudge, as the original's random rebound had, so the ball
         * never settles into a loop */
        s->vy = clampVy(s->vy + (int)(rnd() & 7) - 3);
        s->x = ox;
        s->y = oy;
        return 0;
    }

    if (s->vx < 0) {
        int face = BRK_PADDLE_X + BRK_PADDLE_W;
        if (bx <= face && (ox >> 4) > face - 4) {
            int p = s->py >> 4;
            if (by + BRK_BALL > p && by < p + BRK_PADDLE_H) {
                int off = by + BRK_BALL / 2 - (p + BRK_PADDLE_H / 2);
                s->x = FP(face);
                s->vy = clampVy(off + (off >> 1) + (int)(rnd() & 3) - 1);
                s->vx = (s->fast && (rnd() & 1)) ? SPEED_FAST : SPEED;
                s->flash = 6;
                PlaySound(SOUND_PADDLE);
            }
        }
        if (bx < BRK_MISS_X) {
            return 1;
        }
    }
    return 0;
}

byte BreakoutUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    BreakoutObjectState *s = (BreakoutObjectState *)(cob->statePtr);
    signed char mf = DynospriteDirectPageGlobalsPtr->Obj_MotionFactor;
    byte fields = mf < 0 ? 1 : (byte)(mf + 1);
    byte i;

    if (!s->paddle) {
        findProps(s);
        buildWall(s);
    }
    rndStir();
    mcgTick();
    if (keyDown(K_BREAK)) {
        return LEVEL_LOBBY;
    }
    if (!s->armed && !keyDown(K_SPACE) && !keyDown(K_ENTER)) {
        s->armed = 1;
    }

    switch (s->state) {
    case ST_START:
        showMsg(s->msg1, BRK_SPR_MSGSTART);
        if (s->armed && (keyDown(K_SPACE) || keyDown(K_ENTER))) {
            newGame(s);
            ready(s, 60);
        }
        break;
    case ST_READY:
        if (s->timer > fields) {
            s->timer -= fields;
        } else {
            serve(s);
        }
        break;
    case ST_LOST:
        if (s->timer > fields) {
            s->timer -= fields;
        } else if (g->game[3] >= BALLS) {
            byte best = mcgHighScore(1, &g->game[0]);
            s->state = ST_OVER;
            s->armed = 0;
            showMsg(s->msg1, best ? BRK_SPR_MSGHIGH : BRK_SPR_MSGGAMEOVER);
            showMsg(s->msg2, BRK_SPR_MSGAGAIN);
            PlaySound(best ? SOUND_WIN : SOUND_GAMEOVER);
        } else {
            g->game[3]++;
            ready(s, 50);
        }
        break;
    case ST_WALL:
        if (s->timer > fields) {
            s->timer -= fields;
        } else {
            buildWall(s);
            ready(s, 40);
        }
        break;
    case ST_OVER:
        if (s->armed && (keyDown(K_SPACE) || keyDown(K_ENTER))) {
            s->armed = 0;
            newGame(s);
            ready(s, 60);
        }
        break;
    }

    for (i = 0; i < fields; i++) {
        if (step(s)) {
            s->state = ST_LOST;
            s->timer = 60;
            PlaySound(SOUND_MISS);
            break;
        }
        if (s->state == ST_PLAY && g->game[5] == 0) {
            s->state = ST_WALL;
            s->timer = 90;
            showMsg(s->msg1, BRK_SPR_MSGWALL);
            PlaySound(SOUND_WIN);
            break;
        }
    }
    /* For the playtest driver, which cannot always see the object table. */
    g->game[4] = s->state;
    g->game[6] = (byte)(s->y >> 4);
    g->game[7] = (byte)(s->py >> 4);
    g->game[8] = s->broken;
    g->game[9] = s->fast;
    g->game[10] = (byte)(s->x >> 5);

    if (s->state == ST_PLAY) {
        cob->globalX = (unsigned)(s->x >> 4);
        cob->globalY = (unsigned)(s->y >> 4);
        cob->active = OBJECT_ACTIVE;
    } else {
        cob->active = OBJECT_UPDATE_ACTIVE;
    }

    if (s->burstT) {
        byte idx = BRK_SPR_BURST1 + (BURST_FRAMES - s->burstT) / 3;
        PROP_SHOW(s->burst, idx, s->burstX + brk_prop_dx[idx], s->burstY + brk_prop_dy[idx]);
        s->burstT--;
    } else {
        PROP_HIDE(s->burst);
    }

    s->paddle->globalY = (unsigned)(s->py >> 4);
    ((PropObjectState *)s->paddle->statePtr)->spriteIdx =
        s->flash ? BRK_SPR_PADDLEFLASH : BRK_SPR_PADDLE;
    if (s->flash) s->flash--;
    return 0;
}

RegisterObject(BreakoutClassInit, BreakoutInit, 1, BreakoutReactivate, BreakoutUpdate, NULL,
               sizeof(BreakoutObjectState));

#ifdef __cplusplus
}
#endif
