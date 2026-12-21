#ifdef DynospriteObject_DataDefinition

/** sizeof(PongObjectState) */
#define DynospriteObject_DataSize 52

#define DynospriteObject_InitSize 1

#else

#ifndef _04_pong_h
#define _04_pong_h

#include "dynosprite.h"

/** The ball, which also runs the game: paddles, scores, messages. */
typedef struct PongObjectState {
    byte spriteIdx; /* must be first */
    byte state;
    byte timer;
    byte players;   /* 1: the right paddle is the computer's */
    byte armed;     /* SPACE and the digits let go since the last prompt */
    byte rally;     /* paddle hits since the serve */
    byte flashL, flashR;
    signed char cpuAim; /* where on its paddle the computer means to meet the ball */
    byte serveDir;  /* 0: towards the left player */
    int x, y;       /* ball, world pixels * 16 */
    int vx, vy;     /* per 60Hz field, pixels * 16 */
    int ly, ry;     /* paddle tops, world pixels * 16 */
    int hx[4], hy[4]; /* the ball's last few positions, for its trail */
    byte hpos;
    byte found;
    DynospriteCOB *trail2, *trail1, *padL, *padR, *msg1, *msg2;
} PongObjectState;

#endif /* _04_pong_h */

#endif /* DynospriteObject_DataDefinition */
