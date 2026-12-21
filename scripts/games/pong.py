"""Level 2: Pong.

The MC-10 original is a 64x32 block court with walls top and bottom, a
five-block paddle at each end and a one-block ball.  First to 15 wins.  This
keeps that court and those rules on a 320x200 neon arena, and adds a
computer opponent for one player.
"""

import os

from PIL import ImageDraw

from mcglib import (CAM_X, CAM_Y, OBJ_DIR, SCREEN_H, SCREEN_W, Palette, Sheet,
                    c, draw_text, draw_text_centered, outline_text, save_image,
                    screen_to_world, text_width, write_header, write_level,
                    write_tileset)
from games.shared import DIGIT_BIG, GROUP_DIGIT

LEVEL = 2
TILESET = 2
GROUP_CONTROL = 4
GROUP_PROP = 5

PAL = Palette([
    ("black", c(0, 0, 0)),
    ("white", c(3, 3, 3)),
    ("grey", c(2, 2, 2)),
    ("dkgrey", c(1, 1, 1)),
    ("navy", c(0, 0, 1)),
    ("court", c(0, 1, 1)),
    ("dkcyan", c(0, 2, 2)),
    ("cyan", c(0, 3, 3)),
    ("dkgreen", c(0, 2, 0)),
    ("green", c(1, 3, 1)),
    ("dkmagenta", c(2, 0, 2)),
    ("magenta", c(3, 1, 3)),
    ("yellow", c(3, 3, 0)),
    ("orange", c(3, 2, 0)),
    ("red", c(2, 0, 0)),
    ("blue", c(1, 1, 3)),
])

# Court, in screen pixels.  The ball is free between FIELD_TOP and FIELD_BOT
# (its top row may be FIELD_TOP; its bottom row may be FIELD_BOT - 1).
WALL_H = 4
FIELD_TOP = 34
FIELD_BOT = 194
FIELD_X0, FIELD_X1 = 4, 316
BALL = 6
PADDLE_W, PADDLE_H = 4, 28
PADDLE_LX = 18
PADDLE_RX = SCREEN_W - 18 - PADDLE_W
SCORE_Y = 6
SCORE_LX = 48
SCORE_RX = SCREEN_W - 48 - 2 * DIGIT_BIG[0]

# Props, in sheet order
PROPS = ["PaddleL", "PaddleLFlash", "PaddleR", "PaddleRFlash", "Trail1",
         "Trail2", "MsgPlayers", "MsgLeftWins", "MsgRightWins", "MsgYouWin",
         "MsgCpuWins", "MsgAgain", "MsgGetReady"]
MSG_W = 200
MSG_H = 12
MSG_Y1 = 92
MSG_Y2 = 112


def screen():
    img = PAL.new_image(SCREEN_W, SCREEN_H, "black")
    d = ImageDraw.Draw(img)
    # The floor, with a faint checker so the court reads as a surface.
    d.rectangle((0, FIELD_TOP, SCREEN_W - 1, FIELD_BOT - 1), fill=PAL["navy"])
    for ty in range(FIELD_TOP + 8, FIELD_BOT, 16):
        d.line((0, ty, SCREEN_W - 1, ty), fill=PAL["court"])
    for tx in range(0, SCREEN_W, 16):
        d.line((tx, FIELD_TOP, tx, FIELD_BOT - 1), fill=PAL["court"])
    # Walls, lit: a bright tube with a darker halo either side.
    for y0 in (FIELD_TOP - WALL_H, FIELD_BOT):
        d.rectangle((0, y0, SCREEN_W - 1, y0 + WALL_H - 1), fill=PAL["cyan"])
        d.line((0, y0 + 1, SCREEN_W - 1, y0 + 1), fill=PAL["white"])
    d.line((0, FIELD_TOP - WALL_H - 1, SCREEN_W - 1, FIELD_TOP - WALL_H - 1), fill=PAL["dkcyan"])
    d.line((0, FIELD_BOT + WALL_H, SCREEN_W - 1, FIELD_BOT + WALL_H), fill=PAL["dkcyan"])
    # The net: a dashed line, as on every Pong ever.
    for y in range(FIELD_TOP + 2, FIELD_BOT - 4, 10):
        d.rectangle((SCREEN_W // 2 - 1, y, SCREEN_W // 2, y + 5), fill=PAL["grey"])
    # Goal lines at either end.
    for x in (FIELD_X0 - 1, FIELD_X1):
        for y in range(FIELD_TOP, FIELD_BOT, 4):
            d.rectangle((x, y, x, y + 1), fill=PAL["red"])
    # Scoreboard.
    draw_text(d, SCORE_LX - 2, 24 - 0, "", PAL["green"])
    title = "PONG"
    w = text_width(title, (4, 3))
    x0 = SCREEN_W // 2 - w // 2
    for i, ch in enumerate(title):
        draw_text(d, x0 + i * 24 + 2, 5 + 2, ch, PAL["dkmagenta"], (4, 3))
        draw_text(d, x0 + i * 24, 5, ch, PAL["yellow"] if i % 2 == 0 else PAL["orange"], (4, 3))
    # Frames for the two scores, in each player's colour.
    for x, col in ((SCORE_LX, "green"), (SCORE_RX, "magenta")):
        d.rectangle((x - 4, SCORE_Y - 3, x + 2 * DIGIT_BIG[0] + 3, SCORE_Y + DIGIT_BIG[1] + 2),
                    outline=PAL[col], fill=PAL["black"])
    draw_text(d, 12, 6, "W UP", PAL["green"])
    draw_text(d, 12, 16, "Z DN", PAL["green"])
    draw_text(d, SCREEN_W - 35, 6, "P UP", PAL["magenta"])
    draw_text(d, SCREEN_W - 35, 16, "/ DN", PAL["magenta"])
    return img


def message(text, colour, edge):
    """Outlined lettering on a rule.  A filled plate would be easier to read
    but compiles to a huge sprite -- sprite code grows with opaque pixels, and
    big solid blocks send the 6809 sprite compiler's search exponential.  The
    rule under the letters is what holds them together as one shape."""
    def draw(d, img):
        w = text_width(text)
        x0 = (MSG_W - w) // 2
        d.rectangle((x0 - 3, MSG_H - 3, x0 + w + 2, MSG_H - 1), fill=PAL["black"])
        d.line((x0 - 2, MSG_H - 2, x0 + w + 1, MSG_H - 2), fill=PAL[edge])
        outline_text(d, x0, 1, text, PAL[colour], PAL["black"])
    return draw


def sprites():
    sh = Sheet(PAL)

    def paddle(col, edge, hi):
        def draw(d, img):
            d.rectangle((0, 0, PADDLE_W - 1, PADDLE_H - 1), fill=PAL[col])
            d.line((0, 0, 0, PADDLE_H - 1), fill=PAL[hi])
            d.line((PADDLE_W - 1, 0, PADDLE_W - 1, PADDLE_H - 1), fill=PAL[edge])
            d.point((1, 0), fill=PAL[edge])
            d.point((1, PADDLE_H - 1), fill=PAL[edge])
        return draw

    sh.add("PaddleL", PADDLE_W, PADDLE_H, paddle("green", "dkgreen", "white"))
    sh.add("PaddleLFlash", PADDLE_W, PADDLE_H, paddle("white", "green", "white"))
    sh.add("PaddleR", PADDLE_W, PADDLE_H, paddle("magenta", "dkmagenta", "white"))
    sh.add("PaddleRFlash", PADDLE_W, PADDLE_H, paddle("white", "magenta", "white"))

    def trail(col, n):
        def draw(d, img):
            o = (BALL - n) // 2
            d.rectangle((0, 0, BALL - 1, BALL - 1), fill=None)
            d.ellipse((o, o, o + n - 1, o + n - 1), fill=PAL[col])
        return draw

    # The trail dots are drawn in a cell the size of the ball so they sit
    # centred on where the ball was; their anchors are their own corners.
    def dot(col, n):
        def draw(d, img):
            d.rectangle((0, 0, n - 1, n - 1), fill=PAL[col])
        return draw

    sh.add("Trail1", 4, 4, dot("dkcyan", 4))
    sh.add("Trail2", 2, 2, dot("court", 2))
    sh.add("MsgPlayers", MSG_W, MSG_H, message("PRESS 1 OR 2 FOR PLAYERS", "yellow", "orange"), single_pixel=False)
    sh.add("MsgLeftWins", MSG_W, MSG_H, message("LEFT PLAYER WINS!", "green", "green"), single_pixel=False)
    sh.add("MsgRightWins", MSG_W, MSG_H, message("RIGHT PLAYER WINS!", "magenta", "magenta"), single_pixel=False)
    sh.add("MsgYouWin", MSG_W, MSG_H, message("YOU WIN!", "green", "green"), single_pixel=False)
    sh.add("MsgCpuWins", MSG_W, MSG_H, message("THE COMPUTER WINS", "magenta", "magenta"), single_pixel=False)
    sh.add("MsgAgain", MSG_W, MSG_H, message("SPACE: AGAIN   BREAK: MENU", "white", "grey"), single_pixel=False)
    sh.add("MsgGetReady", MSG_W, MSG_H, message("FIRST TO 15 WINS", "cyan", "dkcyan"), single_pixel=False)
    assert [i[0] for i in sh.items] == PROPS
    return sh


def control_sheet():
    sh = Sheet(PAL)

    def ball(d, img):
        d.ellipse((0, 0, BALL - 1, BALL - 1), fill=PAL["white"])
        d.point((1, 1), fill=PAL["white"])
        d.point((4, 4), fill=PAL["grey"])
        d.point((3, 4), fill=PAL["grey"])
        d.point((4, 3), fill=PAL["grey"])

    sh.add("Ball", BALL, BALL, ball)
    return sh


def loading_image():
    img = PAL.new_image(160, 116, "black")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 20, 159, 99), fill=PAL["navy"])
    for y in (18, 100):
        d.rectangle((0, y, 159, y + 1), fill=PAL["cyan"])
    for y in range(22, 98, 8):
        d.rectangle((79, y, 80, y + 3), fill=PAL["grey"])
    d.rectangle((10, 40, 12, 58), fill=PAL["green"])
    d.rectangle((147, 62, 149, 80), fill=PAL["magenta"])
    # the ball and its trail, on its way across
    for i, (x, y, r, col) in enumerate(((54, 58, 1, "court"), (72, 54, 2, "dkcyan"),
                                       (92, 50, 3, "white"))):
        d.ellipse((x - r, y - r, x + r, y + r), fill=PAL[col])
    title = "PONG"
    x0 = 80 - text_width(title, (4, 3)) // 2
    for i, ch in enumerate(title):
        draw_text(d, x0 + i * 24 + 2, 64, ch, PAL["dkmagenta"], (4, 3))
        draw_text(d, x0 + i * 24, 62, ch, PAL["yellow"] if i % 2 == 0 else PAL["orange"], (4, 3))
    draw_text_centered(d, 80, 4, "ONE OR TWO PLAYERS", PAL["white"])
    draw_text_centered(d, 80, 106, "FIRST TO 15", PAL["grey"])
    return img


def generate():
    world = screen_to_world(screen(), PAL, "black")
    tiles = write_tileset(TILESET, "pong", PAL, world)
    control_sheet().write(GROUP_CONTROL, "pong", TILESET)
    props = sprites()
    props.write(GROUP_PROP, "pongprop", TILESET)

    objects = []
    # Scores: the last two digits of a BCD pair in the game area.
    for k in range(2):
        objects.append((f"left score {k}", GROUP_DIGIT, 3, CAM_X + SCORE_LX + k * DIGIT_BIG[0],
                        CAM_Y + SCORE_Y, [16, 2 + k, 1 if k == 0 else 0]))
        objects.append((f"right score {k}", GROUP_DIGIT, 3, CAM_X + SCORE_RX + k * DIGIT_BIG[0],
                        CAM_Y + SCORE_Y, [18, 2 + k, 1 if k == 0 else 0]))
    # Props: two trail dots, two paddles, two message lines.
    p = {n: i for i, n in enumerate(PROPS)}
    objects += [
        ("trail 2", GROUP_PROP, 1, 0, 0, [p["Trail2"], 1]),
        ("trail 1", GROUP_PROP, 1, 0, 0, [p["Trail1"], 1]),
        ("left paddle", GROUP_PROP, 3, CAM_X + PADDLE_LX, CAM_Y + 100, [p["PaddleL"], 3]),
        ("right paddle", GROUP_PROP, 3, CAM_X + PADDLE_RX, CAM_Y + 100, [p["PaddleR"], 3]),
        ("message 1", GROUP_PROP, 1, CAM_X + (SCREEN_W - MSG_W) // 2, CAM_Y + MSG_Y1, [p["MsgPlayers"], 3]),
        ("message 2", GROUP_PROP, 1, CAM_X + (SCREEN_W - MSG_W) // 2, CAM_Y + MSG_Y2, [p["MsgGetReady"], 3]),
        ("ball, which runs the game", GROUP_CONTROL, 3, CAM_X + 157, CAM_Y + 110, [0]),
    ]
    write_level(LEVEL, "pong", "Pong", "First to 15 wins",
                [GROUP_DIGIT, GROUP_CONTROL, GROUP_PROP], TILESET, "pong", objects)

    write_header(os.path.join(OBJ_DIR, "pong_data.h"), "_pong_data_h", [
        ("PONG_FIELD_TOP", FIELD_TOP + CAM_Y),
        ("PONG_FIELD_BOT", FIELD_BOT + CAM_Y),
        ("PONG_FIELD_X0", FIELD_X0 + CAM_X),
        ("PONG_FIELD_X1", FIELD_X1 + CAM_X),
        ("PONG_BALL", BALL),
        ("PONG_PADDLE_H", PADDLE_H),
        ("PONG_PADDLE_W", PADDLE_W),
        ("PONG_PADDLE_LX", PADDLE_LX + CAM_X),
        ("PONG_PADDLE_RX", PADDLE_RX + CAM_X),
        ("PONG_MID_X", SCREEN_W // 2 + CAM_X),
        ("PONG_MSG_X", (SCREEN_W - MSG_W) // 2 + CAM_X),
        ("//", "how far each prop's pixels sit from the corner of its cell"),
        ("pong_prop_dx", [props.offset(n)[0] for n in PROPS]),
    ] + [(f"PONG_SPR_{n.upper()}", i) for i, n in enumerate(PROPS)])
    save_image("02-pong.png", loading_image())
    return tiles
