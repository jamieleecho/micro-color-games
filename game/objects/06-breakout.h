#ifdef DynospriteObject_DataDefinition

/** sizeof(BreakoutObjectState) */
#define DynospriteObject_DataSize 43

#define DynospriteObject_InitSize 1

#else

#ifndef _06_breakout_h
#define _06_breakout_h

#include "dynosprite.h"

/** The ball, which also runs the game. */
typedef struct BreakoutObjectState {
    byte spriteIdx; /* must be first */
    byte state;
    byte timer;
    byte armed;
    byte flash;     /* the paddle lights when it hits */
    byte fast;      /* set after 20 bricks: returns may come back fast */
    byte broken;    /* bricks broken in this wall */
    byte burstT;    /* frames of brick burst still to show */
    int x, y;       /* ball, world pixels * 16 */
    int vx, vy;     /* per 60Hz field, pixels * 16 */
    int py;         /* paddle top, world pixels * 16 */
    unsigned burstX, burstY;
    byte alive[11]; /* a bit per brick, column by column */
    DynospriteCOB *bricks, *paddle, *burst, *msg1, *msg2;
} BreakoutObjectState;

#endif /* _06_breakout_h */

#endif /* DynospriteObject_DataDefinition */
