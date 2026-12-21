#ifdef __cplusplus
extern "C" {
#endif

#include <coco.h>

#include "dynosprite.h"
#include "../shared/mcg.h"

/* The selection screen does not scroll; its cursor object does the work. */

void SelectInit(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
}

byte SelectCalculateBkgrndNewXY(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
    return 0;
}

RegisterLevel(SelectInit, SelectCalculateBkgrndNewXY);

#ifdef __cplusplus
}
#endif
