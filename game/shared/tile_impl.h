/*
 * The tile object (see tile_state.h).  Each sheet of tiles is its own object
 * group and so its own object type: a two-line NN-xx.c defines TILE_NAME and
 * includes this.
 */

#include "../shared/mcg.h"

#define TILE_CAT2(a, b) a##b
#define TILE_CAT(a, b) TILE_CAT2(a, b)
#define TILE_FN(x) TILE_CAT(TILE_NAME, x)

#ifdef __APPLE__
void TILE_FN(ClassInit)() {
}
#endif

void TILE_FN(Init)(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    TileObjectState *s = (TileObjectState *)(cob->statePtr);
    s->spriteIdx = initData[0];
    s->redraw = TILE_BUFFERS;
}

byte TILE_FN(Reactivate)(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte TILE_FN(Update)(DynospriteCOB *cob, DynospriteODT *odt) {
    TileObjectState *s = (TileObjectState *)(cob->statePtr);
    if (s->redraw) {
        s->redraw--;
        cob->active = OBJECT_ACTIVE;
    } else {
        cob->active = OBJECT_UPDATE_ACTIVE;
    }
    return 0;
}

RegisterObject(TILE_FN(ClassInit), TILE_FN(Init), 1, TILE_FN(Reactivate), TILE_FN(Update), NULL,
               sizeof(TileObjectState));
