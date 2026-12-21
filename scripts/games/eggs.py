"""Level 4: Egg Catch.

The MC-10 original: a bird flies about the top of the screen laying eggs, and
steers for the floor that is still clean.  Catch an egg in the basket (A and
S) for 25 points.  SPACE throws a pebble straight up: hit the bird for 50 and
it flees somewhere else.  An egg that reaches the floor cracks its square:
10 points off the first time a square is spoiled, 5 after that.  When 31 of
the 32 squares are spoiled the game is over.

Here it is a farmyard at sunrise: a barn, a fence, a hen that flaps, eggs
that splat, and a floor of straw that fills up with yolk.
"""

import os

from PIL import ImageDraw

from mcglib import (CAM_X, CAM_Y, OBJ_DIR, SCREEN_H, SCREEN_W, Palette, Sheet,
                    c, draw_text, draw_text_centered, outline_text,
                    save_image, screen_to_world, text_width, write_header,
                    write_level, write_tileset)
from games.shared import DIGIT_BIG, DIGIT_SMALL, GROUP_DIGIT, GROUP_DIGITSM

LEVEL = 4
TILESET = 4
GROUP_CONTROL = 9
GROUP_PROP = 10
GROUP_FLOOR = 11

PAL = Palette([
    ("black", c(0, 0, 0)),
    ("white", c(3, 3, 3)),
    ("sky", c(1, 2, 3)),
    ("skylo", c(2, 2, 3)),
    ("dawn", c(3, 2, 2)),
    ("sun", c(3, 3, 1)),
    ("yolk", c(3, 2, 0)),
    ("red", c(2, 0, 0)),
    ("brick", c(3, 1, 0)),
    ("straw", c(3, 3, 2)),
    ("dkstraw", c(2, 2, 1)),
    ("brown", c(1, 1, 0)),
    ("grass", c(1, 2, 0)),
    ("dkgreen", c(0, 1, 0)),
    ("grey", c(2, 2, 2)),
    ("pink", c(3, 1, 2)),
])

HDR_H = 20
FIELD_TOP = 22
BIRD_TOP, BIRD_BOT = 26, 96  # the bird's top edge stays in this band
GROUND_Y = 178  # top of the floor squares
CELLS = 32
CELL_W, CELL_H = 10, 10
BASKET_W, BASKET_H = 24, 14
BASKET_Y = GROUND_Y - BASKET_H
BIRD_W, BIRD_H = 22, 16
EGG_W, EGG_H = 6, 8
SHOT_W, SHOT_H = 2, 5
SPLAT_W, SPLAT_H = 14, 6
EGGS = 3

SCORE_X = 150
HI_X = 278

MSG_W = 220
MSG_Y1 = 110
MSG_Y2 = 128
PROPS = ["Bird1", "Bird2", "Bird3", "BirdL1", "BirdL2", "BirdL3", "BirdHit",
         "Egg", "Shot", "Splat",
         "MsgStart", "MsgGameOver", "MsgHigh", "MsgAgain"]
MESSAGES = {
    "MsgStart": ("PRESS SPACE TO START", "sun", "yolk"),
    "MsgGameOver": ("THE FLOOR IS A MESS!", "white", "red"),
    "MsgHigh": ("A NEW HIGH SCORE!", "sun", "yolk"),
    "MsgAgain": ("SPACE: AGAIN   BREAK: MENU", "white", "grey"),
}


def sky(d):
    # Sunrise: bands of colour, dithered where they meet.
    bands = [(FIELD_TOP, "sky"), (90, "skylo"), (132, "dawn")]
    for i, (y0, col) in enumerate(bands):
        y1 = bands[i + 1][0] if i + 1 < len(bands) else GROUND_Y
        d.rectangle((0, y0, SCREEN_W - 1, y1 - 1), fill=PAL[col])
        if i:
            prev = bands[i - 1][1]
            for y in range(y0, y0 + 4):
                for x in range((y - y0) % 2, SCREEN_W, 2 + (y - y0)):
                    d.point((x, y), fill=PAL[prev])
    # the sun, half up behind the hills
    d.ellipse((196, 112, 252, 168), fill=PAL["sun"])
    for k, y in enumerate(range(138, 168, 6)):
        d.line((196, y, 252, y), fill=PAL["dawn"])


def hills(d):
    import math
    for x in range(SCREEN_W):
        h = int(150 + 8 * math.sin(x / 23.0) + 5 * math.sin(x / 9.0 + 1))
        d.line((x, h, x, GROUND_Y - 1), fill=PAL["grass"])
        d.point((x, h), fill=PAL["dkgreen"])


def barn(d):
    x0, y0, x1 = 14, 118, 74
    # roof
    d.polygon([(x0 - 4, y0 + 14), (44, y0 - 8), (x1 + 4, y0 + 14)], fill=PAL["black"])
    d.polygon([(x0 - 1, y0 + 13), (44, y0 - 5), (x1 + 1, y0 + 13)], fill=PAL["grey"])
    # walls
    d.rectangle((x0, y0 + 14, x1, GROUND_Y - 1), fill=PAL["red"])
    for x in range(x0 + 3, x1, 5):
        d.line((x, y0 + 15, x, GROUND_Y - 1), fill=PAL["brown"])
    # door with its cross brace
    d.rectangle((32, 146, 56, GROUND_Y - 1), fill=PAL["white"])
    d.rectangle((34, 148, 54, GROUND_Y - 1), fill=PAL["red"])
    d.line((34, 148, 54, GROUND_Y - 1), fill=PAL["white"])
    d.line((54, 148, 34, GROUND_Y - 1), fill=PAL["white"])
    # loft window
    d.rectangle((38, 124, 50, 134), fill=PAL["white"])
    d.rectangle((40, 126, 48, 132), fill=PAL["black"])
    d.line((44, 126, 44, 132), fill=PAL["dkstraw"])


def fence(d):
    for y in (156, 166):
        d.rectangle((80, y, SCREEN_W - 1, y + 2), fill=PAL["white"])
        d.line((80, y + 2, SCREEN_W - 1, y + 2), fill=PAL["grey"])
    for x in range(84, SCREEN_W, 22):
        d.rectangle((x, 150, x + 3, GROUND_Y - 1), fill=PAL["white"])
        d.line((x + 3, 151, x + 3, GROUND_Y - 1), fill=PAL["grey"])
        d.point((x, 150), fill=PAL["grey"])


def clouds(d):
    for cx, cy, w in ((60, 40, 34), (150, 58, 26), (262, 34, 40), (110, 80, 22)):
        d.ellipse((cx - w // 2, cy - 5, cx + w // 2, cy + 5), fill=PAL["white"])
        d.ellipse((cx - w // 4, cy - 10, cx + w // 4, cy + 2), fill=PAL["white"])
        d.line((cx - w // 2 + 3, cy + 5, cx + w // 2 - 3, cy + 5), fill=PAL["skylo"])


def screen():
    img = PAL.new_image(SCREEN_W, SCREEN_H, "black")
    d = ImageDraw.Draw(img)
    sky(d)
    clouds(d)
    hills(d)
    barn(d)
    fence(d)
    # The floor squares are objects; under them, and below, the dirt.
    d.rectangle((0, GROUND_Y, SCREEN_W - 1, SCREEN_H - 1), fill=PAL["brown"])
    for x in range(0, SCREEN_W, 3):
        d.point((x, GROUND_Y + CELL_H + 3 + (x * 7) % 5), fill=PAL["dkstraw"])
    # header
    d.rectangle((0, 0, SCREEN_W - 1, HDR_H - 1), fill=PAL["black"])
    logo = "EGG CATCH"
    x = 6
    for i, ch in enumerate(logo):
        draw_text(d, x, 2, ch, PAL["sun" if i % 2 == 0 else "yolk"], (1, 2))
        x += 6
    draw_text(d, SCORE_X - 4 - text_width("SCORE"), 8, "SCORE", PAL["grey"])
    draw_text(d, HI_X - 4 - text_width("HI"), 8, "HI", PAL["grey"])
    draw_text(d, 70, 8, "A,S MOVE  SPACE THROW", PAL["dkstraw"]) if False else None
    return img


# --- sprites -----------------------------------------------------------------

def floor_draw(cracked):
    def draw(d, img):
        d.rectangle((0, 0, CELL_W - 1, CELL_H - 1), fill=PAL["straw"])
        for k in range(0, CELL_W, 3):
            d.line((k, 1 + k % 2, k + 2, 4 + k % 3), fill=PAL["dkstraw"])
            d.line((k + 1, 6, k, 9), fill=PAL["dkstraw"])
        d.line((0, 0, CELL_W - 1, 0), fill=PAL["dkstraw"])
        if cracked:
            d.ellipse((0, 2, 9, 9), fill=PAL["yolk"])
            d.ellipse((3, 4, 6, 7), fill=PAL["sun"])
            d.point((1, 1), fill=PAL["white"])
            d.point((8, 2), fill=PAL["white"])
            d.line((6, 0, 8, 1), fill=PAL["white"])
    return draw


def floor_sheet():
    sh = Sheet(PAL)
    sh.add("Straw", CELL_W, CELL_H, floor_draw(False), single_pixel=False, save_bg=False)
    sh.add("Yolk", CELL_W, CELL_H, floor_draw(True), single_pixel=False, save_bg=False)
    return sh


def bird(frame):
    """A hen in flight, facing right.  frame 0/1/2: wings up, level, down."""
    def draw(d, img):
        # body
        d.ellipse((3, 6, 17, 14), fill=PAL["white"])
        d.ellipse((2, 7, 6, 11), fill=PAL["white"])  # tail
        d.line((1, 6, 3, 8), fill=PAL["grey"])
        # head, comb, beak, eye
        d.ellipse((14, 3, 20, 9), fill=PAL["white"])
        d.line((15, 2, 18, 2), fill=PAL["red"])
        d.point((16, 1), fill=PAL["red"])
        d.polygon([(20, 5), (21, 6), (20, 7)], fill=PAL["yolk"])
        d.point((18, 5), fill=PAL["black"])
        d.point((17, 9), fill=PAL["red"])  # wattle
        # legs tucked
        d.line((8, 14, 7, 15), fill=PAL["yolk"])
        d.line((12, 14, 11, 15), fill=PAL["yolk"])
        # wing
        if frame == 0:
            d.polygon([(6, 8), (12, 8), (8, 0), (5, 1)], fill=PAL["grey"])
            d.line((6, 1, 8, 7), fill=PAL["white"])
        elif frame == 1:
            d.polygon([(5, 8), (13, 8), (10, 10), (4, 10)], fill=PAL["grey"])
        else:
            d.polygon([(6, 10), (12, 10), (9, 15), (5, 14)], fill=PAL["grey"])
        d.line((4, 12, 16, 12), fill=PAL["grey"])
    return draw


def mirrored(draw):
    """The same drawing, facing left."""
    from PIL import Image, ImageOps

    def draw_l(d, img):
        tmp = Image.new(img.mode, img.size)
        if img.mode == "P":
            tmp.putpalette(img.getpalette())
        tmp.paste(img)
        draw(ImageDraw.Draw(tmp), tmp)
        w, h = BIRD_W, BIRD_H
        cell = tmp.crop((0, 0, w, h))
        img.paste(ImageOps.mirror(cell), (0, 0))
    return draw_l


def bird_hit(d, img):
    # A puff of feathers where the hen was.
    pts = [(4, 3), (11, 1), (17, 4), (2, 9), (19, 10), (6, 14), (13, 14), (10, 7)]
    d.line((4, 3, 17, 4), fill=PAL["grey"])
    d.line((2, 9, 19, 10), fill=PAL["grey"])
    d.line((6, 14, 13, 14), fill=PAL["grey"])
    d.line((10, 1, 10, 14), fill=PAL["grey"])
    for x, y in pts:
        d.ellipse((x - 2, y - 1, x + 1, y + 1), fill=PAL["white"])
    d.point((10, 7), fill=PAL["red"])


def egg(d, img):
    d.ellipse((0, 0, EGG_W - 1, EGG_H - 1), fill=PAL["white"])
    d.point((1, 2), fill=PAL["white"])
    d.line((4, 3, 4, 6), fill=PAL["grey"])
    d.point((3, 7), fill=PAL["grey"])


def shot(d, img):
    d.rectangle((0, 0, SHOT_W - 1, SHOT_H - 1), fill=PAL["yolk"])
    d.point((0, 0), fill=PAL["white"])


def splat(d, img):
    d.ellipse((0, 1, SPLAT_W - 1, SPLAT_H - 1), fill=PAL["white"])
    d.ellipse((4, 2, 9, SPLAT_H - 1), fill=PAL["yolk"])
    d.point((1, 0), fill=PAL["white"])
    d.point((12, 0), fill=PAL["white"])


def basket(d, img):
    w, h = BASKET_W, BASKET_H
    # woven body, wider at the top
    d.polygon([(0, 3), (w - 1, 3), (w - 3, h - 1), (2, h - 1)], fill=PAL["brown"])
    for y in range(4, h - 1, 3):
        d.line((1 + (y > 8), y, w - 2 - (y > 8), y), fill=PAL["dkstraw"])
    for x in range(3, w - 2, 4):
        d.line((x, 4, x + (1 if x > w // 2 else 0), h - 2), fill=PAL["dkstraw"])
    # rim
    d.rectangle((0, 2, w - 1, 4), fill=PAL["yolk"])
    d.line((0, 2, w - 1, 2), fill=PAL["sun"])
    # straw poking out
    for x in (4, 9, 15, 19):
        d.line((x, 0, x + 1, 2), fill=PAL["straw"])


def message(text, colour, edge):
    def draw(d, img):
        w = text_width(text)
        x0 = (MSG_W - w) // 2
        d.rectangle((x0 - 3, 9, x0 + w + 2, 11), fill=PAL["black"])
        d.line((x0 - 2, 10, x0 + w + 1, 10), fill=PAL[edge])
        outline_text(d, x0, 1, text, PAL[colour], PAL["black"])
    return draw


def prop_sheet():
    sh = Sheet(PAL)
    for i in range(3):
        sh.add(f"Bird{i + 1}", BIRD_W, BIRD_H, bird(i))
    for i in range(3):
        sh.add(f"BirdL{i + 1}", BIRD_W, BIRD_H, mirrored(bird(i)))
    sh.add("BirdHit", BIRD_W, BIRD_H, bird_hit)
    sh.add("Egg", EGG_W, EGG_H, egg)
    sh.add("Shot", SHOT_W, SHOT_H, shot)
    sh.add("Splat", SPLAT_W, SPLAT_H, splat)
    for name in PROPS[10:]:
        text, col, edge = MESSAGES[name]
        sh.add(name, MSG_W, 12, message(text, col, edge), single_pixel=False)
    assert [i[0] for i in sh.items] == PROPS
    return sh


def control_sheet():
    sh = Sheet(PAL)
    sh.add("Basket", BASKET_W, BASKET_H, basket)
    return sh


def loading_image():
    img = PAL.new_image(160, 116, "black")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 16, 159, 99), fill=PAL["sky"])
    d.rectangle((0, 70, 159, 99), fill=PAL["dawn"])
    d.ellipse((112, 56, 152, 96), fill=PAL["sun"])
    d.rectangle((0, 90, 159, 99), fill=PAL["grass"])
    d.rectangle((0, 100, 159, 104), fill=PAL["straw"])
    # a big hen, drawn at twice size
    hen = PAL.new_image(BIRD_W, BIRD_H, "sky")
    bird(0)(ImageDraw.Draw(hen), hen)
    hen = hen.resize((BIRD_W * 3, BIRD_H * 3))
    img.paste(hen, (40, 22))
    # its eggs on the way down, and the basket
    for x, y in ((70, 74), (90, 86)):
        d.ellipse((x, y, x + 5, y + 7), fill=PAL["white"])
    bk = PAL.new_image(BASKET_W, BASKET_H, "grass")
    basket(ImageDraw.Draw(bk), bk)
    img.paste(bk, (80, 88))
    logo = "EGG CATCH"
    x = 80 - text_width(logo, (2, 2)) // 2
    for i, ch in enumerate(logo):
        draw_text(d, x, 0, ch, PAL["sun" if i % 2 == 0 else "yolk"], (2, 2))
        x += 12
    draw_text_centered(d, 80, 107, "A/S MOVE  SPACE THROWS", PAL["grey"])
    return img


def generate():
    world = screen_to_world(screen(), PAL, "black")
    tiles = write_tileset(TILESET, "eggs", PAL, world)
    control_sheet().write(GROUP_CONTROL, "eggs", TILESET)
    props = prop_sheet()
    props.write(GROUP_PROP, "eggprop", TILESET)
    floor_sheet().write(GROUP_FLOOR, "eggfloor", TILESET)

    objects = []
    for i in range(CELLS):
        objects.append((f"floor {i}", GROUP_FLOOR, 3, CAM_X + i * CELL_W, CAM_Y + GROUND_Y, [0]))
    for k in range(4):
        objects.append((f"score {k}", GROUP_DIGIT, 3, CAM_X + SCORE_X + k * DIGIT_BIG[0],
                        CAM_Y + 2, [16, k, 1 if k < 3 else 0]))
        objects.append((f"best {k}", GROUP_DIGITSM, 3, CAM_X + HI_X + k * DIGIT_SMALL[0],
                        CAM_Y + 6, [5 + 2 * 2, k, 1 if k < 3 else 0]))
    p = {n: i for i, n in enumerate(PROPS)}
    mx = CAM_X + (SCREEN_W - MSG_W) // 2
    objects += [("splat", GROUP_PROP, 1, CAM_X + 100, CAM_Y + GROUND_Y - 4, [p["Splat"], 1])]
    objects += [(f"egg {k}", GROUP_PROP, 1, CAM_X + 100, CAM_Y + 60, [p["Egg"], 1])
                for k in range(EGGS)]
    objects += [
        ("shot", GROUP_PROP, 1, CAM_X + 100, CAM_Y + 100, [p["Shot"], 1]),
        ("bird", GROUP_PROP, 3, CAM_X + 150, CAM_Y + 40, [p["Bird1"], 3]),
        ("message 1", GROUP_PROP, 1, mx, CAM_Y + MSG_Y1, [p["MsgStart"], 1]),
        ("message 2", GROUP_PROP, 1, mx, CAM_Y + MSG_Y2, [p["MsgAgain"], 1]),
        ("basket, which runs the game", GROUP_CONTROL, 3, CAM_X + 148, CAM_Y + BASKET_Y, [0]),
    ]
    write_level(LEVEL, "eggs", "Egg Catch", "Catch the eggs, save the floor",
                [GROUP_DIGIT, GROUP_DIGITSM, GROUP_CONTROL, GROUP_PROP, GROUP_FLOOR],
                TILESET, "eggs", objects)

    write_header(os.path.join(OBJ_DIR, "eggs_data.h"), "_eggs_data_h", [
        ("EGG_LEFT", CAM_X),
        ("EGG_RIGHT", CAM_X + SCREEN_W),
        ("EGG_FIELD_TOP", CAM_Y + FIELD_TOP),
        ("EGG_BIRD_TOP", CAM_Y + BIRD_TOP),
        ("EGG_BIRD_BOT", CAM_Y + BIRD_BOT),
        ("EGG_GROUND_Y", CAM_Y + GROUND_Y),
        ("EGG_CELLS", CELLS),
        ("EGG_CELL_W", CELL_W),
        ("EGG_BASKET_Y", CAM_Y + BASKET_Y),
        ("EGG_BASKET_W", BASKET_W),
        ("EGG_BIRD_W", BIRD_W),
        ("EGG_BIRD_H", BIRD_H),
        ("EGG_EGG_W", EGG_W),
        ("EGG_EGG_H", EGG_H),
        ("EGG_SHOT_H", SHOT_H),
        ("EGG_SPLAT_W", SPLAT_W),
        ("EGG_SPLAT_H", SPLAT_H),
        ("EGG_EGGS", EGGS),
        ("EGG_MSG_X", (SCREEN_W - MSG_W) // 2 + CAM_X),
        ("egg_prop_dx", [props.offset(n)[0] for n in PROPS]),
        ("egg_prop_dy", [props.offset(n)[1] for n in PROPS]),
    ] + [(f"EGG_SPR_{n.upper()}", i) for i, n in enumerate(PROPS)])
    save_image("04-eggs.png", loading_image())
    return tiles
