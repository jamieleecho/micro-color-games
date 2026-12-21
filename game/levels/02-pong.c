#ifdef __cplusplus
extern "C" {
#endif

#include <coco.h>

#include "dynosprite.h"
#include "../shared/mcg.h"

/* Pong does not scroll; the ball object runs the game. */

void PongInit(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
}

byte PongCalculateBkgrndNewXY(void) {
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = CAMERA_X / 2; /* in bytes: two pixels each */
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = CAMERA_Y;
    return 0;
}

RegisterLevel(PongInit, PongCalculateBkgrndNewXY);

#ifdef __cplusplus
}
#endif
