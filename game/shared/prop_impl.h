/*
 * A prop: a sprite that does nothing by itself.  Each game's controller
 * object finds its props in the object table and moves them, switches their
 * sprite and turns them on and off.  That keeps a game's rules in one file
 * rather than spread across objects that would have to talk to each other.
 *
 * Every sprite sheet is its own object group, and every group needs its own
 * object type, so each game has a two-line NN-xxprop.c that defines PROP_NAME
 * and includes this.
 *
 * Init data: the sprite to start on, and whether to start active (3) or
 * hidden (1).
 */

#include "../shared/mcg.h"

#define PROP_CAT2(a, b) a##b
#define PROP_CAT(a, b) PROP_CAT2(a, b)
#define PROP_FN(x) PROP_CAT(PROP_NAME, x)

#ifdef __APPLE__
void PROP_FN(ClassInit)() {
}
#endif

void PROP_FN(Init)(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    PropObjectState *s = (PropObjectState *)(cob->statePtr);
    s->spriteIdx = initData[0];
    cob->active = initData[1];
}

byte PROP_FN(Reactivate)(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte PROP_FN(Update)(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

RegisterObject(PROP_FN(ClassInit), PROP_FN(Init), 2, PROP_FN(Reactivate),
               PROP_FN(Update), NULL, sizeof(PropObjectState));
