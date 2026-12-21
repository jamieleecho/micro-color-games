"""Level 1: the game selection screen, plus the title backdrop the engine's own
menu is drawn over."""

import os

from PIL import Image, ImageDraw

from mcglib import (CAM_X, CAM_Y, OBJ_DIR, SCREEN_H, SCREEN_W, Palette, Sheet,
                    c, coco_reduce, draw_text, draw_text_centered,
                    save_image, screen_to_world, text_width, write_header,
                    write_level, write_tileset)
from games import cover
from games.shared import GROUP_DIGIT, GROUP_DIGITSM, GROUP_FONT, MC10, digit_sheets, font_sheet

LEVEL = 1
TILESET = 1
GROUP_LOBBY = 1

PAL = Palette([
    ("black", c(0, 0, 0)),
    ("white", c(3, 3, 3)),
    ("green", MC10["green"]),
    ("yellow", MC10["yellow"]),
    ("blue", MC10["blue"]),
    ("red", MC10["red"]),
    ("buff", MC10["buff"]),
    ("cyan", MC10["cyan"]),
    ("magenta", MC10["magenta"]),
    ("orange", MC10["orange"]),
    ("navy", c(0, 0, 1)),
    ("indigo", c(1, 1, 2)),
    ("grey", c(2, 2, 2)),
    ("dkgrey", c(1, 1, 1)),
    ("brown", c(2, 1, 0)),
    ("dkgreen", c(0, 1, 0)),
])

# The rainbow the logo is lettered in: the MC-10's own colours, in the order
# its CHR$ table lists them.
RAINBOW = ["green", "yellow", "blue", "red", "buff", "cyan", "magenta", "orange"]

GAMES = [
    # name, key colour, level, what its best score is called
    ("PONG", "green", 2, "RALLY"),
    ("BREAKOUT", "red", 3, "HI"),
    ("EGG CATCH", "yellow", 4, "HI"),
    ("LUNAR LANDER", "cyan", 5, "HI"),
    ("HORSE RACE", "orange", 6, "BANK"),
]

# The banner across the top, and the logo in it.
BANNER_X0, BANNER_X1 = 6, 313
BANNER_Y0, BANNER_Y1 = 2, 53
LOGO_H = 48
# The cover on the title screen, above the engine's menu.
TITLE_ART_H = 100
TITLE_ART_BOTTOM = 118

ROW_Y0 = 58  # screen y of the first row's panel
ROW_DY = 25
ROW_H = 21
PANEL_X0, PANEL_X1 = 40, 280
ICON_X = PANEL_X0 + 6
NAME_X = PANEL_X0 + 46
HI_X = 226  # the "HI" label; the digits follow it
HI_DIGIT_X = HI_X + 14  # even, as the digits are byte-aligned
CURSOR_X = PANEL_X0 - 22


def draw_icon(d, game, x, y):
    """A 20x15 picture of each game, in the original's spirit."""
    P = PAL
    if game == "PONG":
        d.rectangle((x, y, x + 19, y + 14), fill=P["black"])
        d.rectangle((x + 1, y + 2, x + 2, y + 8), fill=P["white"])
        d.rectangle((x + 17, y + 6, x + 18, y + 12), fill=P["white"])
        d.rectangle((x + 10, y + 4, x + 11, y + 5), fill=P["green"])
        for yy in range(y, y + 15, 3):
            d.point((x + 9, yy), fill=P["grey"])
    elif game == "BREAKOUT":
        cols = ["red", "orange", "yellow", "green", "cyan", "blue"]
        for i, col in enumerate(cols):
            d.rectangle((x + 8 + (i % 2) * 6, y + i * 2 + 1, x + 12 + (i % 2) * 6,
                         y + i * 2 + 2), fill=P[col])
        for i, col in enumerate(cols):
            d.rectangle((x + 14 - (i % 2) * 6, y + i * 2 + 1, x + 18 - (i % 2) * 6,
                         y + i * 2 + 2), fill=P[cols[(i + 3) % 6]])
        d.rectangle((x + 1, y + 4, x + 2, y + 11), fill=P["white"])
        d.rectangle((x + 5, y + 9, x + 6, y + 10), fill=P["white"])
    elif game == "EGG CATCH":
        # a bird, an egg falling, a basket
        d.polygon([(x + 3, y + 2), (x + 9, y + 0), (x + 13, y + 3), (x + 8, y + 4)],
                  fill=P["magenta"])
        d.point((x + 10, y + 1), fill=P["black"])
        d.polygon([(x + 13, y + 2), (x + 15, y + 3), (x + 13, y + 3)], fill=P["orange"])
        d.ellipse((x + 8, y + 6, x + 11, y + 10), fill=P["white"])
        d.rectangle((x + 4, y + 12, x + 15, y + 14), fill=P["brown"])
        d.line((x + 4, y + 11, x + 15, y + 11), fill=P["orange"])
    elif game == "LUNAR LANDER":
        d.ellipse((x + 6, y + 0, x + 13, y + 6), fill=P["grey"])
        d.rectangle((x + 7, y + 2, x + 12, y + 3), fill=P["cyan"])
        d.rectangle((x + 5, y + 6, x + 14, y + 8), fill=P["orange"])
        d.line((x + 5, y + 8, x + 2, y + 13), fill=P["white"])
        d.line((x + 14, y + 8, x + 17, y + 13), fill=P["white"])
        d.polygon([(x + 8, y + 9), (x + 11, y + 9), (x + 9, y + 14)], fill=P["yellow"])
    elif game == "HORSE RACE":
        b = P["orange"]
        d.rectangle((x + 4, y + 5, x + 14, y + 9), fill=b)
        d.polygon([(x + 14, y + 5), (x + 17, y + 1), (x + 19, y + 2), (x + 16, y + 7)], fill=b)
        d.line((x + 5, y + 10, x + 2, y + 14), fill=b)
        d.line((x + 7, y + 10, x + 9, y + 14), fill=b)
        d.line((x + 12, y + 10, x + 10, y + 14), fill=b)
        d.line((x + 14, y + 10, x + 17, y + 14), fill=b)
        d.line((x + 4, y + 5, x + 1, y + 8), fill=P["brown"])
        d.rectangle((x + 8, y + 2, x + 10, y + 4), fill=P["red"])


def screen():
    img = PAL.new_image(SCREEN_W, SCREEN_H, "black")
    d = ImageDraw.Draw(img)
    # A starfield, on a fixed seed so the picture is the same every build.
    seed = 7
    for _ in range(70):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = (seed >> 8) % SCREEN_W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        yy = (seed >> 8) % SCREEN_H
        if 52 <= yy <= 182 and PANEL_X0 - 26 <= x <= PANEL_X1 + 4:
            continue
        d.point((x, yy), fill=PAL["grey" if seed & 0x100 else "indigo"])

    # Marquee: a lit sign frame round the tape's logo, on the cover's black.
    d.rectangle((BANNER_X0, BANNER_Y0, BANNER_X1, BANNER_Y1), fill=PAL["black"],
                outline=PAL["indigo"])
    for i, x in enumerate(range(BANNER_X0 + 4, BANNER_X1, 8)):
        d.point((x, BANNER_Y0), fill=PAL[RAINBOW[i % 8]])
        d.point((x, BANNER_Y1), fill=PAL[RAINBOW[(i + 4) % 8]])
    art = cover.logo(PAL, LOGO_H)
    lx, ly = BANNER_X0 + 6, BANNER_Y0 + 2
    # The cover's purple stripe runs on through the logo and off to the
    # right, rising a little as it goes, behind the tagline.
    sy = ly + LOGO_H - 9
    for x in range(lx + art.width - 8, BANNER_X1 - 1):
        y = sy - (x - lx) // 60
        d.line((x, y, x, y + 1), fill=PAL["magenta"])
        d.point((x, y + 2), fill=PAL["indigo"])
    # (the mask from the raw palette indices, as in mcglib.paste_sprite)
    idx = Image.frombytes("L", art.size, art.tobytes())
    img.paste(art, (lx, ly), idx.point(lambda v: 0 if v == PAL["black"] else 255))
    tx = (lx + art.width + BANNER_X1) // 2
    draw_text_centered(d, tx, BANNER_Y0 + 12, "FIVE CLASSICS FROM THE MC-10", PAL["white"])
    draw_text_centered(d, tx, BANNER_Y0 + 24, "FOR THE TANDY COLOR COMPUTER 3",
                       PAL["buff"])

    for i, (name, col, _lvl, label) in enumerate(GAMES):
        y = ROW_Y0 + i * ROW_DY
        d.rectangle((PANEL_X0, y, PANEL_X1, y + ROW_H - 1), fill=PAL["navy"],
                    outline=PAL["indigo"])
        d.rectangle((PANEL_X0 + 1, y + 1, PANEL_X0 + 2, y + ROW_H - 2), fill=PAL[col])
        draw_icon(d, name, ICON_X, y + 3)
        draw_text(d, NAME_X - 12, y + 7, str(i + 1), PAL["grey"])
        draw_text(d, NAME_X, y + 7, name, PAL["white"], shadow=PAL["black"])
        draw_text(d, HI_DIGIT_X - 4 - text_width(label), y + 7, label, PAL[col])
        # a dark read-out window for the best score's digits
        d.rectangle((HI_DIGIT_X - 2, y + 4, HI_DIGIT_X + 33, y + 16), fill=PAL["black"],
                    outline=PAL["indigo"])

    draw_text_centered(d, SCREEN_W // 2, 186, "ARROWS AND ENTER, OR 1-5", PAL["grey"])
    return img


def sprites():
    sh = Sheet(PAL)

    def arrow(d, img):
        # a chunky pointing hand, more or less: an arrow with a rim
        pts = [(0, 3), (8, 3), (8, 0), (14, 6), (8, 12), (8, 9), (0, 9)]
        d.polygon(pts, fill=PAL["yellow"], outline=PAL["orange"])
        d.line((1, 4, 7, 4), fill=PAL["white"])

    sh.add("Arrow", 15, 13, arrow)
    return sh


def title_image():
    """The engine's menu backdrop: 320x200.  The tape's cover fills the top,
    cropped below its GAMES; below it, black where the menu draws its Monitor
    and Sound rows (y 123 and 139) and its start line (y 184), see
    engine/menu.asm."""
    art = cover.photo(TITLE_ART_H)
    rgb = Image.new("RGB", (SCREEN_W, SCREEN_H))
    rgb.paste(art, ((SCREEN_W - art.width) // 2, (TITLE_ART_BOTTOM - art.height) // 2))
    # The menu needs black, white and yellow (images.json); grey is the
    # game list's.
    grey = (170, 170, 170)
    img = coco_reduce(rgb, [(0, 0, 0), (255, 255, 255), (255, 255, 0), grey])
    d = ImageDraw.Draw(img)
    d.rectangle((0, TITLE_ART_BOTTOM, SCREEN_W - 1, SCREEN_H - 1), fill=0)
    draw_text_centered(d, SCREEN_W // 2, 166, "PONG  BREAKOUT  EGGS  LANDER  HORSES", 3)
    return img


def loading_image():
    """Shown while the selection screen loads: 160x116."""
    img = PAL.new_image(160, 116, "black")
    d = ImageDraw.Draw(img)
    art = cover.logo(PAL, 62)
    img.paste(art, ((160 - art.width) // 2, 3))
    for i, (name, col, _l, _lab) in enumerate(GAMES):
        draw_icon(d, name, 12 + i * 28, 72)
    draw_text_centered(d, 80, 98, "SELECT A GAME", PAL["white"])
    return img


def generate(available_mask):
    world = screen_to_world(screen(), PAL, "black")
    tiles = write_tileset(TILESET, "lobby", PAL, world)
    sprites().write(GROUP_LOBBY, "lobby", TILESET)
    big, small = digit_sheets(PAL)
    big.write(GROUP_DIGIT, "digit", TILESET)
    small.write(GROUP_DIGITSM, "digitsm", TILESET)
    # The message font, used by the games (black and white, like the digits).
    font_sheet(PAL).write(GROUP_FONT, "text", TILESET)

    objects = []
    # Hi scores: four small digits per game, from McgGlobals.hiScore.
    for i in range(len(GAMES)):
        for k in range(4):
            objects.append((f"hi {GAMES[i][0]} digit {k}", GROUP_DIGITSM, 3,
                            CAM_X + HI_DIGIT_X + k * 8, CAM_Y + ROW_Y0 + i * ROW_DY + 6,
                            [5 + 2 * i, k, 1 if k < 3 else 0]))
    objects.append(("cursor", GROUP_LOBBY, 3, CAM_X + CURSOR_X, CAM_Y + ROW_Y0 + 4, [0]))
    write_level(LEVEL, "select", "Micro Color Games", "Select a game",
                [GROUP_LOBBY, GROUP_DIGITSM], TILESET, "lobby", objects)

    write_header(os.path.join(OBJ_DIR, "lobby_data.h"), "_lobby_data_h", [
        ("LOBBY_ROW_Y0", ROW_Y0 + CAM_Y + 4),
        ("LOBBY_ROW_DY", ROW_DY),
        ("LOBBY_CURSOR_X", CURSOR_X + CAM_X),
        ("LOBBY_AVAILABLE", available_mask),
        ("LOBBY_GAMES", len(GAMES)),
    ])
    save_image("00-mainmenu.png", title_image())
    save_image("01-select.png", loading_image())
    return tiles
