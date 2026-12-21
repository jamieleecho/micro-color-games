"""Level 5: Lunar Lander.

The MC-10 original is a text game with one moving picture: the lander starts
at 88,888 feet and the keys 0-9 fire the engine.  Every tick gravity adds
G^2 (G = 5.36233) to the speed of descent, and thrust R takes off R * 32.17;
below 1,000 feet the engine works differently, taking a tenth of the speed
times R^2 off.  Over 400 the heat shields burn, over 500 the lander burns up,
and it must touch down at 50 or less.

Here the physics is the original's, tick for tick, but the throttle stays
where it is set (the original read one key per tick), the lander falls
smoothly between ticks, its height on the screen is a cubic scale of its
altitude so that the last thousand feet take a third of the screen, running
out of fuel stops the engine, and a landing scores the fuel that is left plus
a bonus for touching down gently.
"""

import math
import os

from PIL import ImageDraw

from mcglib import (CAM_X, paste_sprite, CAM_Y, OBJ_DIR, SCREEN_H, SCREEN_W, Palette, Sheet,
                    c, draw_text, draw_text_centered, outline_text,
                    save_image, screen_to_world, text_width, write_header,
                    write_level, write_tileset)
from games.shared import (DIGIT_BIG, DIGIT_SMALL, GROUP_DIGIT, GROUP_DIGITSM, GROUP_FONT,
                          text_objects)

LEVEL = 5
TILESET = 5
GROUP_CONTROL = 12
GROUP_PROP = 13

PAL = Palette([
    ("black", c(0, 0, 0)),
    ("white", c(3, 3, 3)),
    ("grey", c(2, 2, 2)),
    ("dkgrey", c(1, 1, 1)),
    ("gold", c(3, 2, 0)),
    ("dkgold", c(2, 1, 0)),
    ("yellow", c(3, 3, 1)),
    ("orange", c(3, 1, 0)),
    ("red", c(3, 0, 0)),
    ("blue", c(0, 1, 3)),
    ("green", c(1, 2, 0)),
    ("navy", c(0, 0, 1)),
    ("cyan", c(0, 3, 3)),
    ("lamp", c(0, 3, 0)),
    ("steel", c(1, 1, 2)),
    ("pale", c(2, 2, 3)),
])

VIEW_W = 224  # the window onto space; the instrument panel is to its right
SURF_Y = 178  # the landing pad's top
SKY_TOP = 22
LANDER_W, LANDER_H = 20, 20
LANDER_X = 102  # centred on the pad
PAD_X0, PAD_X1 = 92, 132
ROWS = SURF_Y - LANDER_H - SKY_TOP  # screen rows the descent spans
START_ALT = 88888

PANEL_X = VIEW_W + 4
LABEL_X = PANEL_X + 6
ALT_Y, VEL_Y, FUEL_Y, THR_Y = 36, 72, 108, 144
SCORE_Y, HI_Y = 176, 188
DIG_X = PANEL_X + 12  # first of the five altitude digits

MSG_Y1 = 84
MSG_Y2 = 102
PROPS = ["Flame1", "Flame2", "Flame3", "Flame1b", "Flame2b", "Flame3b",
         "Glow", "Boom1", "Boom2", "Boom3", "Dust", "Flag", "Up", "Down"]
TEXT_SLOTS = 26  # letters in each of the two message lines


def alt_rows():
    """The altitude, in feet, at which the lander's top is at each row below
    SKY_TOP: a cubic scale, so that it moves fastest on the screen near the
    ground, where it matters."""
    return [int(START_ALT * (1 - r / ROWS) ** 3) for r in range(ROWS + 1)]


def stars(d, box, n, seed):
    x0, y0, x1, y1 = box
    for i in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = x0 + (seed >> 8) % (x1 - x0)
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = y0 + (seed >> 8) % (y1 - y0)
        col = ("white", "grey", "pale", "dkgrey")[(seed >> 4) & 3]
        d.point((x, y), fill=PAL[col])


def earth(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PAL["blue"])
    # continents
    for (x, y, w, h) in ((-6, -8, 9, 7), (2, -2, 7, 10), (-10, 2, 6, 5)):
        d.ellipse((cx + x, cy + y, cx + x + w, cy + y + h), fill=PAL["green"])
    # clouds
    for (x, y, w) in ((-12, -4, 8), (-2, 6, 10), (4, -10, 6)):
        d.line((cx + x, cy + y, cx + x + w, cy + y), fill=PAL["white"])
    # night side
    for y in range(-r, r + 1):
        half = int(math.sqrt(max(0, r * r - y * y)))
        for x in range(half // 3, half + 1):
            if (x + y) % 2 == 0 or x > half * 2 // 3:
                d.point((cx + x, cy + y), fill=PAL["navy"])


def surface(d):
    # Grey hills, then the flat ground with craters and the lit landing pad.
    for x in range(VIEW_W):
        h = int(SURF_Y - 14 + 6 * math.sin(x / 17.0) + 4 * math.sin(x / 7.0 + 2))
        d.line((x, h, x, SURF_Y), fill=PAL["dkgrey"])
        d.point((x, h), fill=PAL["grey"])
    d.rectangle((0, SURF_Y, VIEW_W - 1, SCREEN_H - 1), fill=PAL["grey"])
    for x in range(0, VIEW_W, 2):
        d.point((x + (x // 2) % 2, SURF_Y + 6 + (x * 5) % 13), fill=PAL["dkgrey"])
    for cx, cy, r in ((24, 186, 8), (180, 190, 10), (64, 194, 5), (206, 182, 4)):
        d.ellipse((cx - r, cy - r // 2, cx + r, cy + r // 2), fill=PAL["dkgrey"])
        d.arc((cx - r, cy - r // 2, cx + r, cy + r // 2), 180, 360, fill=PAL["white"])
    d.rectangle((PAD_X0, SURF_Y, PAD_X1, SURF_Y + 3), fill=PAL["pale"])
    d.line((PAD_X0, SURF_Y + 4, PAD_X1, SURF_Y + 4), fill=PAL["dkgrey"])
    for x in (PAD_X0, PAD_X0 + 10, PAD_X1 - 10, PAD_X1):
        d.rectangle((x - 1, SURF_Y - 2, x, SURF_Y - 1), fill=PAL["lamp"])


def panel(d):
    x0 = VIEW_W
    d.rectangle((x0, 0, SCREEN_W - 1, SCREEN_H - 1), fill=PAL["steel"])
    d.line((x0, 0, x0, SCREEN_H - 1), fill=PAL["pale"])
    d.line((x0 + 1, 0, x0 + 1, SCREEN_H - 1), fill=PAL["dkgrey"])
    for x, y in ((x0 + 4, 4), (SCREEN_W - 6, 4), (x0 + 4, SCREEN_H - 6), (SCREEN_W - 6, SCREEN_H - 6)):
        d.rectangle((x, y, x + 1, y + 1), fill=PAL["dkgrey"])

    def window(y, ndig, label, unit=None):
        draw_text(d, LABEL_X, y - 10, label, PAL["cyan"])
        w = 6 * DIGIT_BIG[0] + 4
        d.rectangle((PANEL_X + 2, y - 2, PANEL_X + 2 + w + 4, y + DIGIT_BIG[1] + 1),
                    fill=PAL["black"], outline=PAL["dkgrey"])
        if unit:
            draw_text(d, SCREEN_W - 4 - text_width(unit), y + 22 - 10 + 2, unit, PAL["pale"])

    window(ALT_Y, 5, "ALTITUDE")
    window(VEL_Y, 3, "VELOCITY")
    window(FUEL_Y, 3, "FUEL")
    # the fuel gauge's decimal point
    # (on the row below the digits: drawn level with their bottoms it was
    # wiped out in play, though no digit's cell reaches it)
    d.rectangle((DIG_X + 2 * DIGIT_BIG[0] + 1, FUEL_Y + 15, DIG_X + 2 * DIGIT_BIG[0] + 2, FUEL_Y + 16),
                fill=PAL["white"])
    draw_text(d, LABEL_X, THR_Y - 10, "THRUST", PAL["cyan"])
    d.rectangle((PANEL_X + 2, THR_Y - 2, PANEL_X + 2 + 16, THR_Y + DIGIT_BIG[1] + 1),
                fill=PAL["black"], outline=PAL["dkgrey"])
    draw_text(d, PANEL_X + 24, THR_Y + 1, "0-9", PAL["pale"])
    draw_text(d, PANEL_X + 24, THR_Y + 9, "KEYS", PAL["pale"])
    draw_text(d, LABEL_X, SCORE_Y, "SCORE", PAL["cyan"])
    draw_text(d, LABEL_X, HI_Y, "BEST", PAL["cyan"])


def screen():
    img = PAL.new_image(SCREEN_W, SCREEN_H, "black")
    d = ImageDraw.Draw(img)
    stars(d, (0, 0, VIEW_W, SURF_Y - 20), 110, 17)
    earth(d, 176, 46, 16)
    surface(d)
    panel(d)
    # title on the black sky
    title = "LUNAR LANDER"
    draw_text(d, 6, 4, title, PAL["white"], (1, 2))
    return img


# --- sprites -----------------------------------------------------------------

def lander(hot=False, wreck=False):
    def draw(d, img):
        W = LANDER_W
        if wreck:
            # the descent stage on its side, legs splayed, ascent stage beside
            d.polygon([(2, 14), (12, 10), (16, 19), (4, 19)], fill=PAL["dkgold"])
            d.line((2, 14, 12, 10), fill=PAL["gold"])
            for dx in (0, 1):
                d.line((0 + dx, 19, 5 + dx, 13), fill=PAL["grey"])
                d.line((13, 12 + dx, 19, 16 + dx), fill=PAL["grey"])
            d.rectangle((14, 15, 19, 19), fill=PAL["dkgrey"])
            d.point((16, 16), fill=PAL["red"])
            return
        body = "orange" if hot else "gold"
        dark = "red" if hot else "dkgold"
        top = "yellow" if hot else "grey"
        # ascent stage
        d.polygon([(6, 1), (13, 1), (15, 4), (15, 8), (4, 8), (4, 4)], fill=PAL[top])
        d.line((6, 1, 13, 1), fill=PAL["white"])
        d.rectangle((7, 3, 9, 5), fill=PAL["navy"])  # window
        d.point((7, 3), fill=PAL["cyan"])
        d.line((10, 0, 10, 1), fill=PAL["white"])  # antenna
        # descent stage
        d.rectangle((3, 9, 16, 13), fill=PAL[body])
        d.line((3, 9, 16, 9), fill=PAL["yellow"])
        d.line((3, 13, 16, 13), fill=PAL[dark])
        # engine bell
        d.polygon([(8, 14), (11, 14), (12, 16), (7, 16)], fill=PAL["dkgrey"])
        # legs and pads
        # (doubled, so that a diagonal leg is joined edge to edge: the
        # sprite builder does not count corners as touching)
        for dx in (0, 1):
            d.line((3 + dx, 11, 0 + dx, 18), fill=PAL["white"])
            d.line((16 - dx, 11, 19 - dx, 18), fill=PAL["white"])
            d.line((5 + dx, 13, 2 + dx, 18), fill=PAL["grey"])
            d.line((14 - dx, 13, 17 - dx, 18), fill=PAL["grey"])
        d.line((0, 19, 3, 19), fill=PAL["grey"])
        d.line((16, 19, 19, 19), fill=PAL["grey"])
    return draw


def control_sheet():
    sh = Sheet(PAL)
    sh.add("Lander", LANDER_W, LANDER_H, lander())
    sh.add("LanderHot", LANDER_W, LANDER_H, lander(hot=True))
    sh.add("Wreck", LANDER_W, LANDER_H, lander(wreck=True))
    return sh


def flame(n, alt):
    """Exhaust below the bell: n = 1..3 for low, middle and high thrust."""
    def draw(d, img):
        h = 3 + 4 * n
        w = 2 + n
        cx = 4
        d.polygon([(cx - w // 2 - 1, 0), (cx + w // 2 + 1, 0), (cx, h)], fill=PAL["orange"])
        d.polygon([(cx - w // 2, 0), (cx + w // 2, 0), (cx, h - 2 - (1 if alt else 0))],
                  fill=PAL["yellow"])
        d.line((cx - 1, 0, cx + 1, 0), fill=PAL["white"])
        if alt:
            d.point((cx + 1, h - 1), fill=PAL["red"])
    return draw


def glow(d, img):
    # A shell of heat round the lander's underside, for the shields burning.
    d.arc((0, 4, 25, 29), 20, 160, fill=PAL["orange"])
    d.arc((2, 6, 23, 27), 30, 150, fill=PAL["red"])
    d.arc((1, 5, 24, 28), 10, 170, fill=PAL["yellow"])


def boom(r):
    def draw(d, img):
        cx = cy = 12
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PAL["orange"])
        d.ellipse((cx - r * 2 // 3, cy - r * 2 // 3, cx + r * 2 // 3, cy + r * 2 // 3), fill=PAL["yellow"])
        d.ellipse((cx - r // 3, cy - r // 3, cx + r // 3, cy + r // 3), fill=PAL["white"])
        # flying debris: rays out of the fireball, two pixels wide so that
        # each one is joined to it edge to edge
        for k in range(8):
            a = k * math.pi / 4 + r
            x = cx + int((r + 3) * math.cos(a))
            y = cy + int((r + 3) * math.sin(a))
            d.line((cx, cy, x, y), fill=PAL["red"])
            d.line((cx + 1, cy, x + 1, y), fill=PAL["red"])
    return draw


def dust(d, img):
    for k, (x, w) in enumerate(((0, 12), (8, 14), (26, 12), (34, 10))):
        d.ellipse((x, 3 - k % 2, x + w, 8), fill=PAL["pale"])
    d.line((2, 8, 44, 8), fill=PAL["grey"])


def flag(d, img):
    d.line((0, 0, 0, 13), fill=PAL["white"])
    d.rectangle((1, 0, 9, 5), fill=PAL["red"])
    d.rectangle((1, 0, 4, 2), fill=PAL["blue"])
    for y in (1, 3, 5):
        d.line((5, y, 9, y), fill=PAL["white"])


def arrow(up):
    def draw(d, img):
        if up:
            d.polygon([(4, 0), (8, 5), (6, 5), (6, 9), (2, 9), (2, 5), (0, 5)], fill=PAL["lamp"])
        else:
            d.polygon([(4, 9), (8, 4), (6, 4), (6, 0), (2, 0), (2, 4), (0, 4)], fill=PAL["orange"])
    return draw


def prop_sheet():
    sh = Sheet(PAL)
    for alt in (False, True):
        for n in (1, 2, 3):
            sh.add(f"Flame{n}" + ("b" if alt else ""), 9, 16, flame(n, alt))
    sh.add("Glow", 26, 30, glow)
    for i, r in enumerate((4, 7, 9)):
        sh.add(f"Boom{i + 1}", 25, 25, boom(r))
    sh.add("Dust", 48, 9, dust)
    sh.add("Flag", 10, 14, flag)
    sh.add("Up", 9, 10, arrow(True))
    sh.add("Down", 9, 10, arrow(False))
    assert [i[0] for i in sh.items] == PROPS
    return sh


def loading_image():
    img = PAL.new_image(160, 116, "black")
    d = ImageDraw.Draw(img)
    stars(d, (0, 16, 160, 90), 50, 3)
    earth(d, 124, 36, 13)
    for x in range(160):
        h = int(88 + 4 * math.sin(x / 11.0) + 3 * math.sin(x / 5.0))
        d.line((x, h, x, 103), fill=PAL["dkgrey"])
    d.rectangle((0, 96, 159, 103), fill=PAL["grey"])
    paste_sprite(img, PAL, LANDER_W, LANDER_H, lander(), (40, 30), (2, 2))
    paste_sprite(img, PAL, 9, 16, flame(3, False), (50, 62), (2, 2))
    title = "LUNAR LANDER"
    draw_text_centered(d, 80, 0, title, PAL["white"], (1, 2))
    draw_text_centered(d, 80, 107, "0-9 SET THE THRUST", PAL["grey"])
    return img


def generate():
    world = screen_to_world(screen(), PAL, "black")
    tiles = write_tileset(TILESET, "lander", PAL, world)
    control_sheet().write(GROUP_CONTROL, "lander", TILESET)
    props = prop_sheet()
    props.write(GROUP_PROP, "lndprop", TILESET)

    BW = DIGIT_BIG[0]
    objects = []
    # Readouts: BCD in the per-game globals (offset 16 on): altitude in
    # game[0..2] (six digits, five shown), speed game[3..4] (three of four),
    # fuel game[5..6] (three of four, in tenths), thrust game[7] (one).
    for k in range(5):
        objects.append((f"alt {k}", GROUP_DIGIT, 3, CAM_X + DIG_X + k * BW, CAM_Y + ALT_Y,
                        [16, 1 + k, 1 if k < 4 else 0]))
    for k in range(3):
        objects.append((f"vel {k}", GROUP_DIGIT, 3, CAM_X + DIG_X + (k + 2) * BW, CAM_Y + VEL_Y,
                        [19, 1 + k, 1 if k < 2 else 0]))
    for k in range(3):
        objects.append((f"fuel {k}", GROUP_DIGIT, 3,
                        CAM_X + DIG_X + k * BW + (4 if k == 2 else 0), CAM_Y + FUEL_Y,
                        [21, 1 + k, 1 if k < 1 else 0]))
    objects.append(("thrust", GROUP_DIGIT, 3, CAM_X + PANEL_X + 4, CAM_Y + THR_Y, [23, 1, 0]))
    for k in range(4):
        objects.append((f"score {k}", GROUP_DIGITSM, 3,
                        CAM_X + SCREEN_W - 8 - (4 - k) * DIGIT_SMALL[0], CAM_Y + SCORE_Y - 1,
                        [24, k, 1 if k < 3 else 0]))
        objects.append((f"best {k}", GROUP_DIGITSM, 3,
                        CAM_X + SCREEN_W - 8 - (4 - k) * DIGIT_SMALL[0], CAM_Y + HI_Y - 1,
                        [5 + 2 * 3, k, 1 if k < 3 else 0]))
    p = {n: i for i, n in enumerate(PROPS)}
    objects += text_objects(2, TEXT_SLOTS)
    objects += [
        ("sign", GROUP_PROP, 1, CAM_X + DIG_X + 4, CAM_Y + VEL_Y + 3, [p["Down"], 1]),
        ("glow", GROUP_PROP, 1, 0, 0, [p["Glow"], 1]),
        ("flame", GROUP_PROP, 1, 0, 0, [p["Flame1"], 1]),
        ("dust", GROUP_PROP, 1, CAM_X + LANDER_X - 14, CAM_Y + SURF_Y - 8, [p["Dust"], 1]),
        ("flag", GROUP_PROP, 1, CAM_X + LANDER_X + 24, CAM_Y + SURF_Y - 14, [p["Flag"], 1]),
        ("boom", GROUP_PROP, 1, 0, 0, [p["Boom1"], 1]),
        ("lander, which runs the game", GROUP_CONTROL, 3, CAM_X + LANDER_X, CAM_Y + SKY_TOP, [0]),
    ]
    write_level(LEVEL, "lander", "Lunar Lander", "Down from 88,888 feet",
                [GROUP_DIGIT, GROUP_DIGITSM, GROUP_CONTROL, GROUP_PROP, GROUP_FONT],
                TILESET, "lander", objects)

    rows = alt_rows()
    write_header(os.path.join(OBJ_DIR, "lander_data.h"), "_lander_data_h", [
        ("LND_SKY_TOP", CAM_Y + SKY_TOP),
        ("LND_SURF_Y", CAM_Y + SURF_Y),
        ("LND_X", CAM_X + LANDER_X),
        ("LND_W", LANDER_W),
        ("LND_H", LANDER_H),
        ("LND_ROWS", ROWS),
        ("LND_START_ALT", START_ALT),
        ("LND_MSG_CX", VIEW_W // 2 + CAM_X),
        ("LND_MSG_Y1", MSG_Y1 + CAM_Y),
        ("LND_MSG_Y2", MSG_Y2 + CAM_Y),
        ("LND_TEXT_SLOTS", TEXT_SLOTS),
        ("// altitude / 2 at which the lander's top reaches each row", None),
        ("lnd_alt_rows", [a // 2 for a in rows]),
        ("lnd_prop_dx", [props.offset(n)[0] for n in PROPS]),
        ("lnd_prop_dy", [props.offset(n)[1] for n in PROPS]),
    ] + [(f"LND_SPR_{n.upper()}", i) for i, n in enumerate(PROPS)])
    save_image("05-lander.png", loading_image())
    return tiles
