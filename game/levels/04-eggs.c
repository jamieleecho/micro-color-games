#ifdef __cplusplus
extern "C" {
#endif

#include <coco.h>

#include "dynosprite.h"
#include "../shared/mcg.h"

/* Egg Catch does not scroll; the basket object runs the game. */

void EggsInit(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
}

byte EggsCalculateBkgrndNewXY(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
    return 0;
}

RegisterLevel(EggsInit, EggsCalculateBkgrndNewXY);

#ifdef __cplusplus
}
#endif
