#ifdef DynospriteObject_DataDefinition

#define DynospriteObject_DataSize 1
#define DynospriteObject_InitSize 2

#else

#ifndef _prop_state_h
#define _prop_state_h

#include "dynosprite.h"

typedef struct PropObjectState {
    byte spriteIdx; /* must be first */
} PropObjectState;

/** Shows a prop as the given sprite at a world position. */
#define PROP_SHOW(cob, idx, x, y)                       \
    do {                                                \
        ((PropObjectState *)((cob)->statePtr))->spriteIdx = (idx); \
        (cob)->globalX = (x);                           \
        (cob)->globalY = (y);                           \
        (cob)->active = OBJECT_ACTIVE;                  \
    } while (0)

#define PROP_HIDE(cob) ((cob)->active = OBJECT_UPDATE_ACTIVE)

#endif

#endif
