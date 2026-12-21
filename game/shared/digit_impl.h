/*
 * A digit of a BCD read-out kept in UserGlobals.  Two object types share this
 * code, one per sprite set (big and small), because each sprite group is its
 * own object type; each NN-xxx.c defines DIGIT_NAME and includes this.
 */

#include "../shared/mcg.h"

#define DIGIT_CAT2(a, b) a##b
#define DIGIT_CAT(a, b) DIGIT_CAT2(a, b)
#define DIGIT_FN(x) DIGIT_CAT(DIGIT_NAME, x)

#ifdef __APPLE__
void DIGIT_FN(ClassInit)() {
}
#endif

/* Sprite 10 of each set is a blank black box, which is what a hidden or
 * leading-zero digit shows.  The digit sprites carry no erase code (they are
 * opaque over their whole footprint), so a digit is painted only when it
 * changes, once into each of the two screen buffers, and is otherwise left
 * on the screen: a score that is not changing costs nothing to display. */
#define DIGIT_BLANK 10
#define DIGIT_BUFFERS 2

void DIGIT_FN(Init)(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    DigitObjectState *s = (DigitObjectState *)(cob->statePtr);
    s->offset = initData[0];
    s->digit = initData[1];
    s->flags = initData[2];
    s->spriteIdx = DIGIT_BLANK;
    s->redraw = DIGIT_BUFFERS;
}

byte DIGIT_FN(Reactivate)(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte DIGIT_FN(Update)(DynospriteCOB *cob, DynospriteODT *odt) {
    DigitObjectState *s = (DigitObjectState *)(cob->statePtr);
    byte *v = (byte *)DynospriteGlobalsPtr + s->offset;
    byte d = bcdDigit(v, s->digit);
    byte show = d;
    byte i;

    if (s->flags & DIGIT_HIDDEN) {
        show = DIGIT_BLANK;
    } else if ((s->flags & DIGIT_BLANK_ZERO) && d == 0) {
        show = DIGIT_BLANK;
        for (i = 0; i < s->digit; i++) {
            if (bcdDigit(v, i)) {
                show = 0;
                break;
            }
        }
    }
    if (show != s->spriteIdx) {
        s->spriteIdx = show;
        s->redraw = DIGIT_BUFFERS;
    }
    if (s->redraw) {
        s->redraw--;
        cob->active = OBJECT_ACTIVE;
    } else {
        cob->active = OBJECT_UPDATE_ACTIVE;
    }
    return 0;
}

RegisterObject(DIGIT_FN(ClassInit), DIGIT_FN(Init), 3, DIGIT_FN(Reactivate),
               DIGIT_FN(Update), NULL, sizeof(DigitObjectState));
