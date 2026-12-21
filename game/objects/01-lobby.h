#ifdef DynospriteObject_DataDefinition

/** sizeof(LobbyObjectState) */
#define DynospriteObject_DataSize 5

#define DynospriteObject_InitSize 1

#else

#ifndef _01_lobby_h
#define _01_lobby_h

#include "dynosprite.h"

/** The selection screen's cursor, which also runs the screen. */
typedef struct LobbyObjectState {
    byte spriteIdx; /* must be first */
    byte choice;    /* 0..LOBBY_GAMES-1 */
    byte repeat;    /* ticks before a held arrow moves again */
    byte phase;     /* the cursor's bob */
    byte armed;     /* set once every key has been let go */
} LobbyObjectState;

#endif /* _01_lobby_h */

#endif /* DynospriteObject_DataDefinition */
