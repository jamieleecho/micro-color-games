"""Assets shared between levels: the digit sheet, and the MC-10's colours."""

from mcglib import Palette, Sheet, c, draw_text, FONT

# The MC-10's eight semigraphics colours, which the originals were drawn in.
MC10 = {
    "green": c(0, 3, 0),
    "yellow": c(3, 3, 0),
    "blue": c(0, 0, 3),
    "red": c(3, 0, 0),
    "buff": c(3, 3, 2),
    "cyan": c(0, 3, 3),
    "magenta": c(3, 0, 3),
    "orange": c(3, 2, 0),
}

# Groups that every level may list.
GROUP_DIGIT = 2  # big digits
GROUP_DIGITSM = 3  # small digits

GROUP_FONT = 14  # message lettering

DIGIT_BIG = (12, 16)

# The message font: one sprite per character, white on a black cell, so that
# like the digits it works with every level's palette.  A message is a row of
# these (see game/shared/text.h): a level carries one alphabet instead of a
# compiled picture of every message, which cost 3-6K of code apiece.
FONT_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!.,:-/?'$ "
FONT_CELL = (6, 9)
DIGIT_SMALL = (8, 9)


def digit_sheets(pal):
    """White digits on black.  Black and white sort to the first and last
    palette entries whatever else a palette holds, so these sheets work with
    every level's palette.  Big and small are separate groups so that a level
    only carries the code for the set it uses."""
    big_sh = Sheet(pal)
    small_sh = Sheet(pal)

    def big(ch):
        def draw(d, img):
            d.rectangle((0, 0, 11, 15), fill=pal["black"])
            draw_text(d, 1, 1, ch, pal["white"], scale=2, spacing=0)
        return draw

    def small(ch):
        def draw(d, img):
            d.rectangle((0, 0, 7, 8), fill=pal["black"])
            draw_text(d, 2, 1, ch, pal["white"], scale=1, spacing=0)
        return draw

    # Byte-aligned: half the code, and every read-out sits on an even column.
    # No erase code: they are opaque, and the digit object only paints one
    # when it changes.  Sprite 10 is the blank a hidden digit shows.
    for i in range(10):
        big_sh.add(f"Big{i}", *DIGIT_BIG, big(str(i)), single_pixel=False, save_bg=False)
    big_sh.add("BigBlank", *DIGIT_BIG, big(" "), single_pixel=False, save_bg=False)
    for i in range(10):
        small_sh.add(f"Small{i}", *DIGIT_SMALL, small(str(i)), single_pixel=False, save_bg=False)
    small_sh.add("SmallBlank", *DIGIT_SMALL, small(" "), single_pixel=False, save_bg=False)
    return big_sh, small_sh


def font_sheet(pal):
    """Opaque 6x9 cells: the 5x7 letter, a column of space after it and a
    row above and below.  Byte-aligned, with the hotspot at the cell's
    corner, so a message is laid out at a plain 6-pixel pitch."""
    sh = Sheet(pal)

    def glyph(ch):
        def draw(d, img):
            d.rectangle((0, 0, FONT_CELL[0] - 1, FONT_CELL[1] - 1), fill=pal["black"])
            draw_text(d, 0, 1, ch, pal["white"], scale=1, spacing=0)
        return draw

    for i, ch in enumerate(FONT_CHARS):
        sh.add(f"Ch{i}", *FONT_CELL, glyph(ch), single_pixel=False)
    assert all(sh.offset(f"Ch{i}") == (0, 0) for i in range(len(FONT_CHARS)))
    return sh


def text_objects(lines, slots, x=0, y=0):
    """Hidden letter objects for `lines` lines of `slots` characters each,
    to be placed by the game's controller."""
    return [(f"text {ln},{k}", GROUP_FONT, 1, 0, 0, [len(FONT_CHARS) - 1, 1])
            for ln in range(lines) for k in range(slots)]
