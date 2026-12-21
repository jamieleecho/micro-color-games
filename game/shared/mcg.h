#ifndef _mcg_h
#define _mcg_h

/*
 * Things every Micro Color Games level shares: the layout of the 32 bytes of
 * UserGlobals that survive from one level to the next, the keyboard, the
 * level numbers, and the camera.
 *
 * Each game is its own DynoSprite level.  A level leaves by having an object's
 * update (or the level's own per-frame hook) return the number of the level to
 * load next, which is how a game hands back to the selection screen and how
 * the selection screen starts a game.
 */

#include "coco.h"
#include "dynosprite.h"

/* Levels, numbered as game/levels/NN-*.json */
#define LEVEL_LOBBY 1
#define LEVEL_PONG 2
#define LEVEL_BREAKOUT 3
#define LEVEL_EGGS 4
#define LEVEL_LANDER 5
#define LEVEL_HORSE 6
#define NUM_GAMES 5

/* The world is a little larger than the 320x200 screen, as in the engine's
 * other games, and the camera sits in the middle of it.  Objects live in world
 * coordinates; SX()/SY() turn a screen position into one. */
#define CAMERA_X 8
#define CAMERA_Y 12
#define SX(x) ((unsigned)(x) + CAMERA_X)
#define SY(y) ((unsigned)(y) + CAMERA_Y)

/* UserGlobals.  The engine clears byte 0 every time a level is launched from
 * its own menu, and nothing else, so it marks a cold start.  The magic number
 * tells a level whose memory survived from one that holds garbage. */
#define MCG_MAGIC0 0x4d
#define MCG_MAGIC1 0x43

typedef struct McgGlobals {
    byte initialized; /* 0: offsets 0..3 are read by scripts/playtest.lua */
    byte magic0;
    byte magic1;
    byte level;       /* the level that is running, for the playtest driver */
    byte lastGame;    /* which game the selection screen offers first */
    byte hiScore[NUM_GAMES][2]; /* four BCD digits per game, [0] high */
    byte tick;        /* bumped by the running game every frame: it is up */
    /* 14 bytes belong to whichever game is running; zeroed at its start. */
    byte game[14];
    /* Random number state, never zeroed so the sequence carries on. */
    unsigned rngState;
} McgGlobals;

#define MCG_GAME_OFFSET 16

MAYBE_UNUSED
static McgGlobals *mcg(void) {
    return (McgGlobals *)DynospriteGlobalsPtr;
}

/** Called by each level's controller every frame.  Objects initialise
 * while the level is still loading, so this, not mcgStart(), is the sign
 * that a level is actually running. */
MAYBE_UNUSED
static void mcgTick(void) {
    mcg()->tick++;
}

/** Zeroes an object's state.  The engine does not: state comes from the heap
 * as the last level left it, and a sprite drawn from a junk position is
 * drawn off the screen, over memory, without any check. */
MAYBE_UNUSED
static void mcgClear(void *state, byte n) {
    byte *p = (byte *)state;
    while (n--) {
        *p++ = 0;
    }
}

/** Called from the first object to initialise in every level. */
MAYBE_UNUSED
static void mcgStart(byte level) {
    McgGlobals *g = mcg();
    byte i;
    if (g->magic0 != MCG_MAGIC0 || g->magic1 != MCG_MAGIC1) {
        byte *p = (byte *)g;
        for (i = 0; i < 32; i++) {
            p[i] = 0;
        }
        g->magic0 = MCG_MAGIC0;
        g->magic1 = MCG_MAGIC1;
        g->rngState = 0xace1;
    }
    for (i = 0; i < 14; i++) {
        g->game[i] = 0;
    }
    g->level = level;
    g->tick = 0;
    g->initialized = 1;
}

/*
 * Reads a key out of the scanned keyboard matrix.  The engine refreshes the
 * matrix every frame and, unlike its joystick emulation, this lets two
 * players hold keys at once.  Key codes are the KEY_* values from
 * engine/constants.asm: low nibble the column, high nibble the row.
 */
MAYBE_UNUSED
static byte keyDown(byte keyCode) {
    byte col = keyCode & 0x0f;
    byte mask = (byte)(1 << (keyCode >> 4));
    return (DynospriteDirectPageGlobalsPtr->Input_KeyMatrix[col] & mask) ? 0 : 1;
}

#define K_A 0x01
#define K_D 0x04
#define K_N 0x16
#define K_P 0x20
#define K_S 0x23
#define K_W 0x27
#define K_Y 0x31
#define K_Z 0x32
#define K_UP 0x33
#define K_DOWN 0x34
#define K_LEFT 0x35
#define K_RIGHT 0x36
#define K_SPACE 0x37
#define K_0 0x40
#define K_1 0x41
#define K_2 0x42
#define K_3 0x43
#define K_4 0x44
#define K_5 0x45
#define K_6 0x46
#define K_7 0x47
#define K_8 0x50
#define K_9 0x51
#define K_SLASH 0x57
#define K_ENTER 0x60
#define K_BREAK 0x62

/** Which digit key 0..9 is down, or 0xff for none.  Highest wins. */
MAYBE_UNUSED
static byte digitKey(void) {
    if (keyDown(K_9)) return 9;
    if (keyDown(K_8)) return 8;
    if (keyDown(K_7)) return 7;
    if (keyDown(K_6)) return 6;
    if (keyDown(K_5)) return 5;
    if (keyDown(K_4)) return 4;
    if (keyDown(K_3)) return 3;
    if (keyDown(K_2)) return 2;
    if (keyDown(K_1)) return 1;
    if (keyDown(K_0)) return 0;
    return 0xff;
}

/** Adds a packed-BCD amount (up to 9999) to a two-byte BCD counter, capping at 9999. */
MAYBE_UNUSED
static void bcdAdd(byte *v, byte hi, byte lo) {
    byte l = (v[1] & 0x0f) + (lo & 0x0f);
    byte c = 0;
    byte h;
    if (l > 9) { l -= 10; c = 1; }
    h = (v[1] >> 4) + (lo >> 4) + c;
    c = 0;
    if (h > 9) { h -= 10; c = 1; }
    v[1] = (byte)((h << 4) | l);
    l = (v[0] & 0x0f) + (hi & 0x0f) + c;
    c = 0;
    if (l > 9) { l -= 10; c = 1; }
    h = (v[0] >> 4) + (hi >> 4) + c;
    if (h > 9) {
        v[0] = 0x99;
        v[1] = 0x99;
        return;
    }
    v[0] = (byte)((h << 4) | l);
}

/** Subtracts a packed-BCD amount, stopping at zero. */
MAYBE_UNUSED
static void bcdSub(byte *v, byte hi, byte lo) {
    signed char l, h;
    byte b = 0;
    if (v[0] < hi || (v[0] == hi && v[1] <= lo)) {
        v[0] = 0;
        v[1] = 0;
        return;
    }
    l = (signed char)(v[1] & 0x0f) - (signed char)(lo & 0x0f);
    if (l < 0) { l += 10; b = 1; }
    h = (signed char)(v[1] >> 4) - (signed char)(lo >> 4) - (signed char)b;
    b = 0;
    if (h < 0) { h += 10; b = 1; }
    v[1] = (byte)((h << 4) | l);
    l = (signed char)(v[0] & 0x0f) - (signed char)(hi & 0x0f) - (signed char)b;
    b = 0;
    if (l < 0) { l += 10; b = 1; }
    h = (signed char)(v[0] >> 4) - (signed char)(hi >> 4) - (signed char)b;
    v[0] = (byte)((h << 4) | l);
}

/** Packed BCD of a value 0..99. */
MAYBE_UNUSED
static byte toBCD(byte v) {
    byte t = 0;
    while (v >= 10) {
        v -= 10;
        t++;
    }
    return (byte)((t << 4) | v);
}

/** Records score as this game's high score if it beats it; true if it did. */
MAYBE_UNUSED
static byte mcgHighScore(byte game, byte *score) {
    byte *hi = mcg()->hiScore[game];
    if (score[0] > hi[0] || (score[0] == hi[0] && score[1] > hi[1])) {
        hi[0] = score[0];
        hi[1] = score[1];
        return 1;
    }
    return 0;
}

/**
 * The nth BCD digit of a two-byte counter, 0 the most significant.
 */
MAYBE_UNUSED
static byte bcdDigit(byte *v, byte n) {
    byte p = v[n >> 1];
    return (n & 1) ? (byte)(p & 0x0f) : (byte)(p >> 4);
}

/**
 * Starting from obj, finds the next object with the given group index.
 */
MAYBE_UNUSED
static DynospriteCOB *findObjectByGroup(DynospriteCOB *obj, byte groupIdx) {
    DynospriteCOB *endObj = DynospriteDirectPageGlobalsPtr->Obj_CurrentTablePtr +
                            DynospriteDirectPageGlobalsPtr->Obj_NumCurrent;
    if (!obj) {
        obj = DynospriteDirectPageGlobalsPtr->Obj_CurrentTablePtr;
    }
    for (; obj < endObj; ++obj) {
        if (obj->groupIdx == groupIdx) {
            return obj;
        }
    }
    return 0;
}

/*
 * A 16-bit xorshift generator.  The engine's Random() wrapper hands back the
 * wrong register, and its generator is only assembled with INCLUDE_RANDOM, so
 * the games keep their own.  Its state lives in UserGlobals so every object
 * draws from one sequence.
 */
MAYBE_UNUSED
static byte rnd(void) {
    McgGlobals *g = mcg();
    unsigned x = g->rngState;
    x ^= x << 7;
    x ^= x >> 9;
    x ^= x << 8;
    g->rngState = x;
    return (byte)x;
}

/** A random number 0..n-1 (n at most 255). */
MAYBE_UNUSED
static byte rndRange(byte n) {
    return (byte)(((unsigned)rnd() * n) >> 8);
}

/** Stirs the generator with something only a human controls: how long keys
 * are held, measured in frames.  Called every frame by each game. */
MAYBE_UNUSED
static void rndStir(void) {
    if (DynospriteDirectPageGlobalsPtr->Input_NumPressedKeys) {
        rnd();
    }
}

#endif /* _mcg_h */
