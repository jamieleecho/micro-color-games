#ifndef _tile_state_h
#define _tile_state_h

#include "dynosprite.h"

/*
 * A tile: an opaque sprite with no erase code, painted only when it changes
 * -- once into each of the two screen buffers -- and otherwise left alone on
 * the screen.  A wall of Breakout bricks or Egg Catch's floor costs nothing
 * to display while it is not changing, and saves no background, so a level
 * can hold a hundred of them without overflowing the 4K erase buffer.
 *
 * Its sprites must be drawn with SaveBackground false, cover their whole
 * footprint, and replace one another exactly.
 *
 * A game changes a tile with TILE_SET().  Init data: the sprite to start on.
 */
typedef struct TileObjectState {
    byte spriteIdx; /* must be first */
    byte redraw;    /* buffers still to be painted */
} TileObjectState;

#define TILE_BUFFERS 2

#define TILE_SET(cob, idx)                                                 \
    do {                                                                   \
        ((TileObjectState *)(cob)->statePtr)->spriteIdx = (idx);           \
        ((TileObjectState *)(cob)->statePtr)->redraw = TILE_BUFFERS;       \
    } while (0)

#endif /* _tile_state_h */
