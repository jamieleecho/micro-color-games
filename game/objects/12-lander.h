#ifdef DynospriteObject_DataDefinition

/** sizeof(LanderObjectState) */
#define DynospriteObject_DataSize 36

#define DynospriteObject_InitSize 1

#else

#ifndef _12_lander_h
#define _12_lander_h

#include "dynosprite.h"

/** The lander, which also runs the game. */
typedef struct LanderObjectState {
    byte spriteIdx; /* must be first */
    byte state;
    byte timer;
    byte armed;
    byte thrust;    /* R for the coming tick, 0-9: one keypress, one tick */
    byte field;     /* fields into the current tick */
    byte anim;
    byte row;       /* screen rows below the top */
    byte hot;       /* shields burning */
    byte gone;      /* burned up: the lander is not drawn */
    byte held;      /* the digit key down last frame, 0xff for none */
    byte burn;      /* R the last tick burned, for the flame and readout */
    long alt;       /* feet * 16 */
    int vel;        /* feet per tick * 16, down is positive */
    int fuel;       /* tenths */
    DynospriteCOB *sign, *glow, *flame, *dust, *flag, *boom, *msg1, *msg2;
} LanderObjectState;

#endif /* _12_lander_h */

#endif /* DynospriteObject_DataDefinition */
