#ifdef __cplusplus
extern "C" {
#endif

#include <coco.h>

#include "dynosprite.h"
#include "../shared/mcg.h"

/* Horse Race does not scroll; the pointer object runs the game. */

void HorseInit(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
}

byte HorseCalculateBkgrndNewXY(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
    return 0;
}

RegisterLevel(HorseInit, HorseCalculateBkgrndNewXY);

#ifdef __cplusplus
}
#endif
