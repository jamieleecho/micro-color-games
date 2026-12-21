"""Level 6: Horse Race.

The MC-10 original is pure chance: five horses at the gate, a bugle call, and
each tick RND(5) picks one horse to move a step; the first to the post wins
and flashes WINNER.  Nothing for the player to do but watch.

So this adds what a race is for: betting.  Each race posts odds of 2, 3, 4, 6
and 9 to 1, shuffled among the horses, and each horse's chance of being the
one picked to move is weighted so that it wins about as often as its odds
say (the weights were found by simulation; the house keeps about 3%).  Pick
a horse with 1-5, set the stake with the arrows, and the bank -- kept in the
lobby's best-score slot, so it carries from one visit to the next -- pays or
takes.  Go broke and the house lends you $100.
"""

import os

from PIL import ImageDraw

from mcglib import (CAM_X, join_diagonals, paste_sprite, CAM_Y, OBJ_DIR, SCREEN_H, SCREEN_W, Palette, Sheet,
                    c, draw_text, draw_text_centered, outline_text,
                    save_image, screen_to_world, text_width, write_header,
                    write_level, write_tileset)
from games.shared import (DIGIT_BIG, DIGIT_SMALL, GROUP_DIGIT, GROUP_DIGITSM, GROUP_FONT,
                          FONT_CHARS, MC10, text_objects)

LEVEL = 6
TILESET = 6
GROUP_CONTROL = 15
GROUP_PROP = 16

PAL = Palette([
    ("black", c(0, 0, 0)),
    ("white", c(3, 3, 3)),
    ("green", MC10["green"]),
    ("yellow", MC10["yellow"]),
    ("blue", MC10["blue"]),
    ("cyan", MC10["cyan"]),
    ("magenta", MC10["magenta"]),
    ("red", MC10["red"]),
    ("turf", c(0, 1, 0)),
    ("dirt", c(2, 1, 0)),
    ("dkdirt", c(1, 1, 0)),
    ("bay", c(2, 1, 1)),
    ("dkbay", c(1, 0, 0)),
    ("grey", c(2, 2, 2)),
    ("sky", c(1, 2, 3)),
    ("tan", c(3, 2, 1)),
])

# The original's five horse colours (CHR$ blocks 1, 2, 3, 6 and 7).
SILKS = ["green", "yellow", "blue", "cyan", "magenta"]
ODDS = [2, 3, 4, 6, 9]
WEIGHTS = [205, 200, 196, 192, 188]  # chance of moving, by odds (see above)
STEPS = 96  # moves of STEP pixels from the gate to the post
STEP = 2

HDR_H = 20
STAND_Y0, STAND_Y1 = 22, 46
RAIL_Y = 48
LANE_Y0 = 54
LANE_H = 23
LANES = 5
TRACK_BOT = LANE_Y0 + LANES * LANE_H  # 174
HORSE_W, HORSE_H = 28, 20
GATE_X = 56  # the horses' left edge at the off
POST_X = GATE_X + STEPS * STEP + HORSE_W  # the finishing post: noses reach it
LABEL_X = 4
ODDS_X = 26
BANK_X = SCREEN_W - 4 - 4 * DIGIT_BIG[0]
MSG_Y1, MSG_Y2 = 175, 185
TEXT_SLOTS = 26
WIN_SLOTS = 7

PROPS = [f"Horse{h}F{f}" for h in range(LANES) for f in range(3)]


def grandstand(d):
    d.rectangle((0, STAND_Y0, SCREEN_W - 1, STAND_Y1), fill=PAL["sky"])
    # roof and pillars
    d.polygon([(0, STAND_Y0 + 6), (20, STAND_Y0), (SCREEN_W - 21, STAND_Y0),
               (SCREEN_W - 1, STAND_Y0 + 6)], fill=PAL["red"])
    for x in range(0, SCREEN_W, 12):
        d.rectangle((x, STAND_Y0 + 2, x + 5, STAND_Y0 + 5), fill=PAL["white"])
    # the crowd: rows of heads in every colour
    seed = 99
    cols = ["tan", "white", "yellow", "red", "blue", "cyan", "magenta", "green", "bay"]
    for row, y in enumerate(range(STAND_Y0 + 8, STAND_Y1 - 2, 4)):
        for x in range(2 + (row % 2) * 2, SCREEN_W - 2, 4):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            d.rectangle((x, y, x + 1, y + 1), fill=PAL["tan"])
            d.rectangle((x, y + 2, x + 1, y + 3), fill=PAL[cols[(seed >> 9) % len(cols)]])
    for x in range(30, SCREEN_W, 60):
        d.rectangle((x, STAND_Y0 + 6, x + 1, STAND_Y1), fill=PAL["grey"])


def track(d):
    d.rectangle((0, STAND_Y1 + 1, SCREEN_W - 1, TRACK_BOT + 3), fill=PAL["turf"])
    for i in range(LANES):
        y0 = LANE_Y0 + i * LANE_H
        d.rectangle((GATE_X - 8, y0 + 2, SCREEN_W - 1, y0 + LANE_H - 2), fill=PAL["dirt"])
        for x in range(GATE_X - 8, SCREEN_W, 7):
            d.point((x + (i * 3) % 7, y0 + 6 + (x * 5) % 13), fill=PAL["dkdirt"])
        # lane label: a patch of the horse's silks with its number, and its
        # odds (the digit is an object; ':1' is painted here)
        d.rectangle((LABEL_X, y0 + 4, LABEL_X + 15, y0 + LANE_H - 5), fill=PAL[SILKS[i]])
        outline_text(d, LABEL_X + 5, y0 + 8, str(i + 1), PAL["white"], PAL["black"])
        d.rectangle((ODDS_X - 1, y0 + 6, ODDS_X + DIGIT_SMALL[0] + 12, y0 + 16), fill=PAL["black"])
        draw_text(d, ODDS_X + DIGIT_SMALL[0] + 1, y0 + 8, ":1", PAL["white"])
    # rails, top and bottom
    for y in (RAIL_Y, TRACK_BOT + 1):
        d.rectangle((0, y, SCREEN_W - 1, y + 1), fill=PAL["white"])
        for x in range(4, SCREEN_W, 16):
            d.rectangle((x, y, x + 1, y + 4), fill=PAL["white"])
    # the starting gate: a stall frame behind each horse
    for i in range(LANES):
        y0 = LANE_Y0 + i * LANE_H
        d.rectangle((GATE_X - 6, y0 + 1, GATE_X - 4, y0 + LANE_H - 1), fill=PAL["grey"])
    d.rectangle((GATE_X - 6, LANE_Y0 - 2, GATE_X - 4, TRACK_BOT), fill=PAL["grey"])
    # the finishing post: a chequered pole across the lanes
    for y in range(LANE_Y0 - 4, TRACK_BOT + 2, 4):
        d.rectangle((POST_X, y, POST_X + 1, y + 1), fill=PAL["white"])
        d.rectangle((POST_X + 2, y, POST_X + 3, y + 1), fill=PAL["black"])
        d.rectangle((POST_X, y + 2, POST_X + 1, y + 3), fill=PAL["black"])
        d.rectangle((POST_X + 2, y + 2, POST_X + 3, y + 3), fill=PAL["white"])
    d.rectangle((POST_X - 3, LANE_Y0 - 10, POST_X + 6, LANE_Y0 - 5), fill=PAL["red"])


def screen():
    img = PAL.new_image(SCREEN_W, SCREEN_H, "black")
    d = ImageDraw.Draw(img)
    grandstand(d)
    track(d)
    d.rectangle((0, TRACK_BOT + 6, SCREEN_W - 1, SCREEN_H - 1), fill=PAL["black"])
    title = "HORSE RACE"
    x = 6
    for i, ch in enumerate(title):
        draw_text(d, x, 2, ch, PAL[SILKS[i % 5]] if ch != " " else PAL["white"], (1, 2))
        x += 6
    draw_text(d, BANK_X - 4 - text_width("BANK $"), 8, "BANK $", PAL["grey"])
    return img


# --- sprites -----------------------------------------------------------------

def horse(silk, frame):
    """A galloping horse, facing right, with its jockey in silks.
    frame 0: gathered; 1: stretched; 2: between."""
    def draw(d, img):
        body, dark = PAL["bay"], PAL["dkbay"]
        # body and neck, head
        d.ellipse((5, 8, 21, 15), fill=body)
        d.polygon([(18, 9), (22, 3), (25, 4), (22, 11)], fill=body)
        d.polygon([(22, 3), (27, 5), (27, 7), (23, 7)], fill=body)
        d.point((24, 4), fill=PAL["black"])
        d.line((19, 4, 21, 2), fill=dark)  # mane
        d.line((18, 6, 20, 4), fill=dark)
        # tail
        tail = [(5, 9), (1, 8 + frame), (0, 11 + frame)]
        d.line(tail[0] + tail[1], fill=dark)
        d.line(tail[1] + tail[2], fill=dark)
        d.line((5, 10, 1, 9 + frame), fill=dark)
        # legs: doubled so that every leg is joined to the body edge to edge
        legs = {
            0: [((8, 14), (10, 19)), ((10, 14), (12, 19)), ((17, 14), (15, 19)), ((19, 14), (17, 19))],
            1: [((7, 14), (2, 18)), ((9, 14), (5, 19)), ((18, 14), (23, 18)), ((19, 14), (25, 17))],
            2: [((8, 14), (6, 19)), ((10, 14), (11, 19)), ((17, 14), (19, 19)), ((19, 14), (21, 18))],
        }[frame]
        for (a, b) in legs:
            d.line(a + b, fill=dark)
            d.line((a[0] + 1, a[1], b[0] + 1, b[1]), fill=dark)
        # jockey: silks, cap, and the saddle cloth
        d.rectangle((10, 4, 15, 8), fill=PAL[silk])
        d.rectangle((13, 1, 15, 3), fill=PAL[silk])
        d.point((14, 0), fill=PAL[silk])
        d.rectangle((9, 9, 14, 12), fill=PAL["white"])
        d.line((15, 7, 20, 6), fill=PAL["tan"])  # arms to the reins
        join_diagonals(img)
    return draw


def pointer(d, img):
    # A gold arrow pointing at the chosen horse's label.
    d.polygon([(0, 0), (6, 4), (0, 8)], fill=PAL["yellow"])
    d.line((0, 0, 0, 8), fill=PAL["white"])


def prop_sheet():
    sh = Sheet(PAL)
    for h in range(LANES):
        for f in range(3):
            # byte-aligned: half the code, and a horse only ever stands on
            # an even column (the gate is even and a step is two pixels)
            sh.add(f"Horse{h}F{f}", HORSE_W, HORSE_H, horse(SILKS[h], f), single_pixel=False)
    assert [i[0] for i in sh.items] == PROPS
    return sh


def control_sheet():
    # The controller is the chosen-horse pointer; it runs the races.
    sh = Sheet(PAL)
    sh.add("Pointer", 7, 9, pointer)
    return sh


def loading_image():
    img = PAL.new_image(160, 116, "black")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 16, 159, 40), fill=PAL["sky"])
    d.rectangle((0, 40, 159, 103), fill=PAL["turf"])
    d.rectangle((0, 56, 159, 96), fill=PAL["dirt"])
    d.rectangle((0, 54, 159, 55), fill=PAL["white"])
    for i, (silk, x) in enumerate((("blue", 0), ("magenta", 52), ("yellow", 104))):
        paste_sprite(img, PAL, HORSE_W, HORSE_H, horse(silk, i % 3), (x, 56 - (i % 2) * 2), (2, 2))
    title = "HORSE RACE"
    x = 80 - text_width(title, (2, 2)) // 2
    for i, ch in enumerate(title):
        draw_text(d, x, 0, ch, PAL[SILKS[i % 5]], (2, 2))
        x += 12
    draw_text_centered(d, 80, 107, "PICK 1-5, ARROWS TO BET", PAL["grey"])
    return img


def generate():
    world = screen_to_world(screen(), PAL, "black")
    tiles = write_tileset(TILESET, "horse", PAL, world)
    control_sheet().write(GROUP_CONTROL, "horse", TILESET)
    props = prop_sheet()
    props.write(GROUP_PROP, "hrsprop", TILESET)

    objects = []
    # odds: one BCD digit per lane in game[0..4]
    for i in range(LANES):
        objects.append((f"odds {i}", GROUP_DIGITSM, 3, CAM_X + ODDS_X, CAM_Y + LANE_Y0 + i * LANE_H + 7,
                        [16 + i, 1, 0]))
    # the bank: four BCD digits, Horse Race's best-score slot (hiScore[4])
    for k in range(4):
        objects.append((f"bank {k}", GROUP_DIGIT, 3, CAM_X + BANK_X + k * DIGIT_BIG[0], CAM_Y + 2,
                        [5 + 2 * 4, k, 1 if k < 3 else 0]))
    for i in range(LANES):
        objects.append((f"horse {i + 1}", GROUP_PROP, 3, CAM_X + GATE_X,
                        CAM_Y + LANE_Y0 + i * LANE_H + 2, [i * 3, 3]))
    # two message lines, then a short one for WINNER beside the winner
    objects += text_objects(2, TEXT_SLOTS)
    objects += [(f"winner {k}", GROUP_FONT, 1, 0, 0, [len(FONT_CHARS) - 1, 1]) for k in range(WIN_SLOTS)]
    objects.append(("pointer, which runs the races", GROUP_CONTROL, 3,
                    CAM_X + ODDS_X + 24, CAM_Y + LANE_Y0 + 7, [0]))
    write_level(LEVEL, "horse", "Horse Race", "Five horses, one bank",
                [GROUP_DIGIT, GROUP_DIGITSM, GROUP_CONTROL, GROUP_PROP, GROUP_FONT],
                TILESET, "horse", objects)

    write_header(os.path.join(OBJ_DIR, "horse_data.h"), "_horse_data_h", [
        ("HRS_LANES", LANES),
        ("HRS_LANE_Y0", CAM_Y + LANE_Y0),
        ("HRS_LANE_H", LANE_H),
        ("HRS_GATE_X", CAM_X + GATE_X),
        ("HRS_STEPS", STEPS),
        ("HRS_STEP", STEP),
        ("HRS_POINTER_X", CAM_X + ODDS_X + 24),
        ("HRS_MSG_CX", CAM_X + SCREEN_W // 2),
        ("HRS_MSG_Y1", CAM_Y + MSG_Y1),
        ("HRS_MSG_Y2", CAM_Y + MSG_Y2),
        ("HRS_TEXT_SLOTS", TEXT_SLOTS),
        ("HRS_WIN_SLOTS", WIN_SLOTS),
        ("hrs_odds", ODDS),
        ("hrs_weights", WEIGHTS),
        ("HRS_WEIGHT_SUM", sum(WEIGHTS)),
    ])
    save_image("06-horse.png", loading_image())
    return tiles
