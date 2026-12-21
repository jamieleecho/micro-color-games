#ifdef DynospriteObject_DataDefinition

/** sizeof(EggsObjectState) */
#define DynospriteObject_DataSize 60

#define DynospriteObject_InitSize 1

#else

#ifndef _09_eggs_h
#define _09_eggs_h

#include "dynosprite.h"

#define EGGS_MAX 3

/** The basket, which also runs the game. */
typedef struct EggsObjectState {
    byte spriteIdx; /* must be first */
    byte state;
    byte timer;
    byte armed;
    byte anim;      /* the bird's wingbeat */
    byte hitT;      /* frames the bird is a puff of feathers */
    byte splatT;    /* frames the splat shows */
    byte layT;      /* frames before the bird may lay again */
    byte target;    /* the floor square the bird is making for */
    byte cracked;   /* squares spoiled */
    byte caught;    /* eggs caught, which sets the pace */
    byte shotOn;
    byte eggOn;     /* a bit per egg */
    byte spoiled[4];/* a bit per floor square */
    byte pad;
    int bx, by, bvx, bvy; /* the bird, world pixels * 16 */
    int ex[EGGS_MAX], ey[EGGS_MAX];
    int sx, sy;     /* the pebble */
    int kx;         /* the basket */
    int eggVy;
    DynospriteCOB *floor, *eggs, *splat, *shot, *bird, *msg1, *msg2;
} EggsObjectState;

#endif /* _09_eggs_h */

#endif /* DynospriteObject_DataDefinition */
