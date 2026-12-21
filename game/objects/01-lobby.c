#ifdef __cplusplus
extern "C" {
#endif

#include "01-lobby.h"
#include "../shared/mcg.h"
#include "lobby_data.h"
#include "sounds.h"

/* How far the arrow bobs, in pixels, over its cycle */
static const byte bob[16] = {0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1, 0, 0};

#ifdef __APPLE__
void LobbyClassInit() {
}
#endif

void LobbyInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    LobbyObjectState *s = (LobbyObjectState *)(cob->statePtr);
    McgGlobals *g;
    mcgStart(LEVEL_LOBBY);
    g = mcg();
    s->spriteIdx = 0;
    s->choice = g->lastGame < LOBBY_GAMES ? g->lastGame : 0;
    s->repeat = 0;
    s->phase = 0;
    s->armed = 0;
}

byte LobbyReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte LobbyUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    LobbyObjectState *s = (LobbyObjectState *)(cob->statePtr);
    byte pick = 0xff;
    byte k;

    rndStir();
    mcgTick();
    s->phase = (s->phase + 1) & 15;
    cob->globalX = LOBBY_CURSOR_X + bob[s->phase];
    cob->globalY = LOBBY_ROW_Y0 + (unsigned)s->choice * LOBBY_ROW_DY;

    /* Nothing counts until every key is up: the SPACE that started the
     * level, or the BREAK that left a game, may still be held. */
    if (!s->armed) {
        if (DynospriteDirectPageGlobalsPtr->Input_NumPressedKeys == 0) {
            s->armed = 1;
        }
        return 0;
    }

    if (s->repeat) {
        s->repeat--;
    }
    if (keyDown(K_UP) || keyDown(K_W)) {
        if (!s->repeat) {
            s->choice = s->choice ? s->choice - 1 : LOBBY_GAMES - 1;
            s->repeat = 8;
            PlaySound(SOUND_MOVE);
        }
    } else if (keyDown(K_DOWN) || keyDown(K_Z)) {
        if (!s->repeat) {
            s->choice = (s->choice + 1 < LOBBY_GAMES) ? s->choice + 1 : 0;
            s->repeat = 8;
            PlaySound(SOUND_MOVE);
        }
    } else {
        s->repeat = 0;
    }

    k = digitKey();
    if (k >= 1 && k <= LOBBY_GAMES) {
        s->choice = k - 1;
        pick = s->choice;
    }
    if (keyDown(K_ENTER) || keyDown(K_SPACE)) {
        pick = s->choice;
    }
    if (pick != 0xff) {
        if (LOBBY_AVAILABLE & (1 << pick)) {
            mcg()->lastGame = pick;
            PlaySound(SOUND_PICK);
            return LEVEL_PONG + pick;
        }
        PlaySound(SOUND_NOPE);
        s->armed = 0;
    }
    return 0;
}

RegisterObject(LobbyClassInit, LobbyInit, 1, LobbyReactivate, LobbyUpdate, NULL,
               sizeof(LobbyObjectState));

#ifdef __cplusplus
}
#endif
