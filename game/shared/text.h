#ifndef _text_h
#define _text_h

/*
 * Messages: a row of letter objects (group 14, game/objects/14-text.c), one
 * per character, each showing a sprite of the shared font.  The font is
 * white on black, so it works in every level's palette; and a level carries
 * one alphabet rather than a compiled picture of each message.
 *
 * A level lists its letter objects together, line after line, all hidden
 * (scripts/games/shared.py text_objects); textLine() finds a line's first.
 */

#include "../shared/mcg.h"
#include "../shared/prop_state.h"

#define TEXT_GROUP 14
#define TEXT_PITCH 6
#define TEXT_H 9

/* FONT_CHARS in scripts/games/shared.py: A-Z, 0-9, then these, then space. */
static const char textPunct[] = "!.,:-/?'$";
#define TEXT_SPACE (26 + 10 + 9)

static byte textGlyph(char c) {
    byte i;
    if (c >= 'A' && c <= 'Z') return (byte)(c - 'A');
    if (c >= '0' && c <= '9') return (byte)(26 + c - '0');
    for (i = 0; textPunct[i]; i++) {
        if (textPunct[i] == c) return (byte)(36 + i);
    }
    return TEXT_SPACE;
}

/** The first letter object of line n (lines of `slots` letters each). */
MAYBE_UNUSED
static DynospriteCOB *textLine(byte n, byte slots) {
    return findObjectByGroup(0, TEXT_GROUP) + (unsigned)n * slots;
}

/** Shows str centred on cx, its top at y, on the line of letter objects
 * starting at first; letters beyond the string are hidden. */
MAYBE_UNUSED
static void textShow(DynospriteCOB *first, byte slots, const char *str, unsigned cx, unsigned y) {
    byte n = 0, i;
    unsigned x;
    while (str[n] && n < slots) n++;
    x = (cx - (unsigned)n * (TEXT_PITCH / 2)) & ~1U;
    for (i = 0; i < slots; i++, first++) {
        if (i < n) {
            PROP_SHOW(first, textGlyph(str[i]), x, y);
            x += TEXT_PITCH;
        } else {
            PROP_HIDE(first);
        }
    }
}

MAYBE_UNUSED
static void textHide(DynospriteCOB *first, byte slots) {
    byte i;
    for (i = 0; i < slots; i++, first++) {
        PROP_HIDE(first);
    }
}

#endif /* _text_h */
