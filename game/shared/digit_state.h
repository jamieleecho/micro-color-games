#ifdef DynospriteObject_DataDefinition

/** sizeof(DigitObjectState) */
#define DynospriteObject_DataSize 5

/** offset into UserGlobals of a two-byte BCD counter, which digit of it
 * (0 most significant), and flags */
#define DynospriteObject_InitSize 3

#else

#ifndef _digit_state_h
#define _digit_state_h

#include "dynosprite.h"

/* Flags */
#define DIGIT_BLANK_ZERO 1 /* a leading zero is not drawn (never set it on the units) */
#define DIGIT_HIDDEN 0x80

/** One digit of a BCD read-out kept in UserGlobals.  Shared by every level:
 * it is drawn in pure black and white, which sort to the same palette
 * entries whatever else a level's palette holds. */
typedef struct DigitObjectState {
    byte spriteIdx; /* must be first */
    byte offset;
    byte digit;
    byte flags;
    byte redraw; /* buffers still to be painted */
} DigitObjectState;

#endif /* _digit_state_h */

#endif /* DynospriteObject_DataDefinition */
