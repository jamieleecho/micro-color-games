#ifdef DynospriteObject_DataDefinition

/** sizeof(HorseObjectState) */
#define DynospriteObject_DataSize 36

#define DynospriteObject_InitSize 1

#else

#ifndef _15_horse_h
#define _15_horse_h

#include "dynosprite.h"

/** The chosen-horse pointer, which also runs the races. */
typedef struct HorseObjectState {
    byte spriteIdx; /* must be first */
    byte state;
    byte timer;
    byte armed;
    byte pick;      /* the horse bet on, 0-4 */
    byte repeat;    /* key repeat for the stake */
    byte winner;
    byte flash;
    byte pos[5];    /* steps from the gate */
    byte stride[5]; /* gallop frame counters */
    byte odds[5];   /* to 1 */
    byte pad;
    unsigned bank;
    unsigned bet;
    DynospriteCOB *horses, *msg1, *msg2, *win;
} HorseObjectState;

#endif /* _15_horse_h */

#endif /* DynospriteObject_DataDefinition */
