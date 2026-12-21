#ifdef __cplusplus
extern "C" {
#endif

#include <coco.h>

#include "dynosprite.h"
#include "../shared/mcg.h"

/* Breakout does not scroll; the ball object runs the game. */

void BreakoutInit(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
}

byte BreakoutCalculateBkgrndNewXY(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
    return 0;
}

RegisterLevel(BreakoutInit, BreakoutCalculateBkgrndNewXY);

#ifdef __cplusplus
}
#endif
