"""Level 3: Breakout.

The MC-10 original plays sideways: the paddle is on the left and moves up and
down, and the wall is seven columns of twelve bricks on the right, each column
in one of the MC-10's colours and worth more the further it is from the
paddle (16 points for the nearest, 64 for the farthest).  Five balls; clear
all 84 bricks and the wall is rebuilt.  This keeps all of that.
"""

import os

from PIL import ImageDraw

from mcglib import (CAM_X, CAM_Y, OBJ_DIR, SCREEN_H, SCREEN_W, Palette, Sheet,
                    c, draw_text, draw_text_centered, outline_text,
                    save_image, screen_to_world, text_width, write_header,
                    write_level, write_tileset)
from games.shared import DIGIT_BIG, DIGIT_SMALL, GROUP_DIGIT, GROUP_DIGITSM, MC10

LEVEL = 3
TILESET = 3
GROUP_CONTROL = 6
GROUP_PROP = 7
GROUP_BRICK = 8

PAL = Palette([
    ("black", c(0, 0, 0)),
    ("white", c(3, 3, 3)),
    ("yellow", MC10["yellow"]),
    ("blue", c(1, 1, 3)),
    ("red", MC10["red"]),
    ("buff", MC10["buff"]),
    ("cyan", MC10["cyan"]),
    ("magenta", MC10["magenta"]),
    ("orange", MC10["orange"]),
    ("navy", c(0, 0, 1)),
    ("shadow", c(1, 0, 1)),
    ("grey", c(2, 2, 2)),
    ("dkgrey", c(1, 1, 1)),
    ("green", c(1, 3, 1)),
    ("dkgreen", c(0, 1, 0)),
    ("indigo", c(1, 1, 2)),
])

# The original's column colours, nearest the paddle first (CHR codes 2..8).
COLUMN_COLOURS = ["yellow", "blue", "red", "buff", "cyan", "magenta", "orange"]
COLUMN_POINTS = [16, 24, 32, 40, 48, 56, 64]

FIELD_TOP = 26
FIELD_BOT = 194
FIELD_RIGHT = 302  # the inside face of the right wall
WALL = 4
BALL = 5
PADDLE_X = 12
PADDLE_W, PADDLE_H = 5, 30
MISS_X = 2  # a ball whose left edge passes this is lost

COLS, ROWS = 7, 12
BRICK_W, BRICK_H = 12, 12
BRICK_PX, BRICK_PY = 16, 14
BRICK_X0 = FIELD_RIGHT - 18 - (COLS - 1) * BRICK_PX - BRICK_W
BRICK_Y0 = FIELD_TOP

HDR_Y = 4
SCORE_X = 100
BALL_DIGIT_X = 196
HI_X = 270

MSG_W = 220
MSG_Y1 = 92
MSG_Y2 = 110
PROPS = ["Paddle", "PaddleFlash", "Burst1", "Burst2", "Burst3",
         "MsgStart", "MsgGetReady", "MsgGameOver", "MsgHigh", "MsgAgain",
         "MsgWall"]
MESSAGES = {
    "MsgStart": ("PRESS SPACE TO START", "yellow", "orange"),
    "MsgGetReady": ("GET READY", "cyan", "blue"),
    "MsgGameOver": ("GAME OVER", "red", "red"),
    "MsgHigh": ("A NEW HIGH SCORE!", "yellow", "orange"),
    "MsgAgain": ("SPACE: AGAIN   BREAK: MENU", "white", "grey"),
    "MsgWall": ("A NEW WALL!", "green", "dkgreen"),
}


def stars(d, box, n, seed):
    x0, y0, x1, y1 = box
    for _ in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = x0 + (seed >> 8) % (x1 - x0)
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = y0 + (seed >> 8) % (y1 - y0)
        d.point((x, y), fill=PAL["grey" if seed & 0x100 else "indigo"])


def screen():
    img = PAL.new_image(SCREEN_W, SCREEN_H, "black")
    d = ImageDraw.Draw(img)
    d.rectangle((0, FIELD_TOP, FIELD_RIGHT - 1, FIELD_BOT - 1), fill=PAL["navy"])
    # Stars in the open court; the brick area itself has to stay flat, because
    # a broken brick is painted over with a plain navy block.
    stars(d, (24, FIELD_TOP + 2, BRICK_X0 - 6, FIELD_BOT - 2), 60, 5)
    # A faint planet low in the court, for depth.
    d.ellipse((70, 120, 150, 200), fill=PAL["indigo"])
    d.ellipse((76, 120, 156, 200), fill=PAL["navy"])
    d.rectangle((0, FIELD_BOT, SCREEN_W - 1, SCREEN_H - 1), fill=PAL["black"])
    # Walls: steel with rivets, top, bottom and right.
    for y0 in (FIELD_TOP - WALL, FIELD_BOT):
        d.rectangle((0, y0, FIELD_RIGHT + WALL - 1, y0 + WALL - 1), fill=PAL["grey"])
        d.line((0, y0, FIELD_RIGHT + WALL - 1, y0), fill=PAL["white"])
        d.line((0, y0 + WALL - 1, FIELD_RIGHT + WALL - 1, y0 + WALL - 1), fill=PAL["dkgrey"])
        for x in range(6, FIELD_RIGHT, 16):
            d.point((x, y0 + 2), fill=PAL["dkgrey"])
    d.rectangle((FIELD_RIGHT, FIELD_TOP - WALL, FIELD_RIGHT + WALL - 1, FIELD_BOT + WALL - 1),
                fill=PAL["grey"])
    d.line((FIELD_RIGHT, FIELD_TOP, FIELD_RIGHT, FIELD_BOT - 1), fill=PAL["dkgrey"])
    d.line((FIELD_RIGHT + WALL - 1, FIELD_TOP - WALL, FIELD_RIGHT + WALL - 1, FIELD_BOT + WALL - 1),
           fill=PAL["white"])
    # The danger strip the paddle guards.
    for y in range(FIELD_TOP, FIELD_BOT, 6):
        d.rectangle((0, y, 3, y + 2), fill=PAL["red"])
    # Column values above each column of bricks.
    # Header: logo, score, ball, best.
    logo = "BREAKOUT"
    x = 6
    for i, ch in enumerate(logo):
        draw_text(d, x, 2, ch, PAL[COLUMN_COLOURS[i % 7]], (1, 2))
        x += 6
    draw_text(d, SCORE_X - 2 - text_width("SCORE"), 8, "SCORE", PAL["grey"])
    draw_text(d, BALL_DIGIT_X - 2 - text_width("BALL"), 8, "BALL", PAL["grey"])
    draw_text(d, HI_X - 2 - text_width("HI"), 8, "HI", PAL["grey"])
    # Under-header legend: what each column scores.
    return img


def brick_draw(col):
    def draw(d, img):
        d.rectangle((0, 0, BRICK_W - 1, BRICK_H - 1), fill=PAL[col])
        d.line((0, 0, BRICK_W - 1, 0), fill=PAL["white"])
        d.line((0, 0, 0, BRICK_H - 1), fill=PAL["white"])
        d.line((1, BRICK_H - 1, BRICK_W - 1, BRICK_H - 1), fill=PAL["shadow"])
        d.line((BRICK_W - 1, 1, BRICK_W - 1, BRICK_H - 1), fill=PAL["shadow"])
    return draw


def brick_sheet():
    sh = Sheet(PAL)
    # Opaque over their whole footprint and drawn only when they change, so
    # they need no erase code: see the brick object.
    for i, col in enumerate(COLUMN_COLOURS):
        sh.add(f"Brick{i}", BRICK_W, BRICK_H, brick_draw(col), single_pixel=False,
               save_bg=False)

    def blank(d, img):
        d.rectangle((0, 0, BRICK_W - 1, BRICK_H - 1), fill=PAL["navy"])

    sh.add("BrickGone", BRICK_W, BRICK_H, blank, single_pixel=False, save_bg=False)
    return sh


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

    def paddle(body, edge):
        def draw(d, img):
            d.rectangle((0, 0, PADDLE_W - 1, PADDLE_H - 1), fill=PAL[body])
            d.line((0, 1, 0, PADDLE_H - 2), fill=PAL["white"])
            d.line((PADDLE_W - 1, 1, PADDLE_W - 1, PADDLE_H - 2), fill=PAL[edge])
            d.point((0, 0), fill=PAL[edge])
            d.point((0, PADDLE_H - 1), fill=PAL[edge])
        return draw

    sh.add("Paddle", PADDLE_W, PADDLE_H, paddle("green", "dkgreen"))
    sh.add("PaddleFlash", PADDLE_W, PADDLE_H, paddle("white", "green"))

    # A brick bursting: a square shockwave growing out of where it was, with
    # sparks at its corners.  Square rings are joined edge to edge, which the
    # sprite builder needs; a ring of separate shards would not be one sprite.
    def burst(r, col, spark):
        def draw(d, img):
            c0 = 6
            d.rectangle((c0 - r, c0 - r, c0 + r, c0 + r), outline=PAL[col])
            for x, y in ((c0 - r, c0 - r), (c0 + r, c0 - r), (c0 - r, c0 + r), (c0 + r, c0 + r)):
                d.point((x, y), fill=PAL[spark])
        return draw

    sh.add("Burst1", 13, 13, burst(2, "white", "white"))
    sh.add("Burst2", 13, 13, burst(4, "yellow", "white"))
    sh.add("Burst3", 13, 13, burst(6, "orange", "yellow"))
    for name in PROPS[5:]:
        text, col, edge = MESSAGES[name]
        sh.add(name, MSG_W, 12, message(text, col, edge), single_pixel=False)
    assert [i[0] for i in sh.items] == PROPS
    return sh


def control_sheet():
    sh = Sheet(PAL)

    def ball(d, img):
        d.rectangle((1, 0, 3, 4), fill=PAL["white"])
        d.rectangle((0, 1, 4, 3), fill=PAL["white"])
        d.point((3, 3), fill=PAL["grey"])
        d.point((2, 4), fill=PAL["grey"])
        d.point((4, 2), fill=PAL["grey"])

    sh.add("Ball", BALL, BALL, ball)
    return sh


def loading_image():
    img = PAL.new_image(160, 116, "black")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 14, 159, 101), fill=PAL["navy"])
    for i, col in enumerate(COLUMN_COLOURS):
        for r in range(7):
            if (i, r) in ((0, 3), (1, 3), (0, 4)):
                continue  # a tunnel already started through the wall
            x, y = 70 + i * 12, 18 + r * 12
            d.rectangle((x, y, x + 9, y + 9), fill=PAL[col])
            d.line((x, y, x + 9, y), fill=PAL["white"])
            d.line((x, y, x, y + 9), fill=PAL["white"])
    d.rectangle((8, 40, 11, 62), fill=PAL["green"])
    d.rectangle((40, 54, 43, 57), fill=PAL["white"])
    for k, (x, y) in enumerate(((30, 50), (22, 46))):
        d.point((x, y), fill=PAL["grey"])
    logo = "BREAKOUT"
    x = 80 - text_width(logo, (2, 2)) // 2
    for i, ch in enumerate(logo):
        draw_text(d, x, 0, ch, PAL[COLUMN_COLOURS[i % 7]], (2, 2))
        x += 12
    draw_text_centered(d, 80, 106, "W/Z OR ARROWS", PAL["grey"])
    return img


def generate():
    world = screen_to_world(screen(), PAL, "black")
    tiles = write_tileset(TILESET, "breakout", PAL, world)
    control_sheet().write(GROUP_CONTROL, "breakout", TILESET)
    props = prop_sheet()
    props.write(GROUP_PROP, "brkprop", TILESET)
    brick_sheet().write(GROUP_BRICK, "brick", TILESET)

    objects = []
    # Every brick, column by column from the paddle side; the controller finds
    # brick n as the nth object of its group.
    for col in range(COLS):
        for row in range(ROWS):
            objects.append((f"brick {col},{row}", GROUP_BRICK, 3,
                            CAM_X + BRICK_X0 + col * BRICK_PX,
                            CAM_Y + BRICK_Y0 + row * BRICK_PY, [col]))
    for k in range(4):
        objects.append((f"score {k}", GROUP_DIGIT, 3, CAM_X + SCORE_X + k * DIGIT_BIG[0],
                        CAM_Y + HDR_Y, [16, k, 1 if k < 3 else 0]))
        objects.append((f"best {k}", GROUP_DIGITSM, 3, CAM_X + HI_X + k * DIGIT_SMALL[0],
                        CAM_Y + HDR_Y + 4, [5 + 2 * 1, k, 1 if k < 3 else 0]))
    objects.append(("ball number", GROUP_DIGIT, 3, CAM_X + BALL_DIGIT_X, CAM_Y + HDR_Y, [18, 3, 0]))
    p = {n: i for i, n in enumerate(PROPS)}
    mx = CAM_X + (SCREEN_W - MSG_W) // 2
    objects += [
        ("burst", GROUP_PROP, 1, 0, 0, [p["Burst1"], 1]),
        ("paddle", GROUP_PROP, 3, CAM_X + PADDLE_X, CAM_Y + 96, [p["Paddle"], 3]),
        ("message 1", GROUP_PROP, 1, mx, CAM_Y + MSG_Y1, [p["MsgStart"], 1]),
        ("message 2", GROUP_PROP, 1, mx, CAM_Y + MSG_Y2, [p["MsgAgain"], 1]),
        ("ball, which runs the game", GROUP_CONTROL, 1, CAM_X + 150, CAM_Y + 100, [0]),
    ]
    write_level(LEVEL, "breakout", "Breakout", "Five balls, 84 bricks",
                [GROUP_DIGIT, GROUP_DIGITSM, GROUP_CONTROL, GROUP_PROP, GROUP_BRICK],
                TILESET, "breakout", objects)

    write_header(os.path.join(OBJ_DIR, "breakout_data.h"), "_breakout_data_h", [
        ("BRK_FIELD_TOP", FIELD_TOP + CAM_Y),
        ("BRK_FIELD_BOT", FIELD_BOT + CAM_Y),
        ("BRK_FIELD_RIGHT", FIELD_RIGHT + CAM_X),
        ("BRK_MISS_X", MISS_X + CAM_X),
        ("BRK_BALL", BALL),
        ("BRK_PADDLE_X", PADDLE_X + CAM_X),
        ("BRK_PADDLE_W", PADDLE_W),
        ("BRK_PADDLE_H", PADDLE_H),
        ("BRK_COLS", COLS),
        ("BRK_ROWS", ROWS),
        ("BRK_BRICKS", COLS * ROWS),
        ("BRK_X0", BRICK_X0 + CAM_X),
        ("BRK_Y0", BRICK_Y0 + CAM_Y),
        ("BRK_W", BRICK_W),
        ("BRK_H", BRICK_H),
        ("BRK_PX", BRICK_PX),
        ("BRK_PY", BRICK_PY),
        ("BRK_GONE", len(COLUMN_COLOURS)),
        ("BRK_MSG_X", (SCREEN_W - MSG_W) // 2 + CAM_X),
        ("BRK_SERVE_X", BRICK_X0 - 40 + CAM_X),
        ("brk_points", [int(str(v), 16) for v in COLUMN_POINTS]),
        ("brk_prop_dx", [props.offset(n)[0] for n in PROPS]),
        ("brk_prop_dy", [props.offset(n)[1] for n in PROPS]),
    ] + [(f"BRK_SPR_{n.upper()}", i) for i, n in enumerate(PROPS)])
    save_image("03-breakout.png", loading_image())
    return tiles
