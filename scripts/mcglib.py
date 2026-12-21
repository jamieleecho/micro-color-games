"""Shared helpers for generating Micro Color Games assets.

Every picture, sprite sheet, level descriptor and sound effect under game/ is
written by scripts/gen-assets.py through these helpers; nothing there is drawn
by hand.  Each game module (scripts/games/*.py) describes its own artwork and
calls back into this file to put it where the build expects it.
"""

import json
import math
import os
import wave

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
TILE_DIR = os.path.join(GAME, "tiles")
LEVEL_DIR = os.path.join(GAME, "levels")
SPRITE_DIR = os.path.join(GAME, "sprites")
IMAGE_DIR = os.path.join(GAME, "images")
SOUND_DIR = os.path.join(GAME, "sounds")
OBJ_DIR = os.path.join(GAME, "objects")
ART_DIR = os.path.join(ROOT, "art")
BUILD_DIR = os.path.join(ROOT, "build")

SCREEN_W, SCREEN_H = 320, 200
# The world is a little bigger than the screen, as in the engine's other games,
# and the camera sits in the middle of it (CAMERA_X/Y in game/shared/mcg.h).
WORLD_W, WORLD_H = 336, 224
CAM_X, CAM_Y = 8, 12
PAL_ROWS = 16  # the palette strip on top of every tileset image
MAX_TILES = 255

COCO_LEVELS = (0, 85, 170, 255)
COCO_GAMUT = [
    (r, g, b) for r in COCO_LEVELS for g in COCO_LEVELS for b in COCO_LEVELS
]

TRANSPARENT = 16  # palette index used for the transparent colour on sheets
# Not a CoCo colour, so it can never collide with a real one (the MC-10 magenta
# is exactly 255,0,255, which is what the engine's own games used as a key).
MAGENTA_KEY = (254, 1, 254)


def c(r, g, b):
    """A CoCo colour from 0..3 levels per channel."""
    return (COCO_LEVELS[r], COCO_LEVELS[g], COCO_LEVELS[b])


class Palette:
    """Sixteen named CoCo colours.

    The build sorts each tileset's palette by lightness, so the index a colour
    ends up at is not the order it is given here; artwork is drawn by name and
    mapped to the nearest palette entry by the build, which is exact as long as
    every colour used is one of these sixteen.
    """

    def __init__(self, named):
        assert len(named) == 16, f"palette needs 16 colours, has {len(named)}"
        self.names = [n for n, _ in named]
        self.rgb = [col for _, col in named]
        assert len(set(self.rgb)) == 16, "duplicate colours in palette"
        for col in self.rgb:
            assert col in COCO_GAMUT, f"{col} is not a CoCo colour"
        self.index = {n: i for i, n in enumerate(self.names)}

    def __getitem__(self, name):
        return self.index[name]

    def bytes(self, transparent=False):
        pal = []
        for col in self.rgb:
            pal += list(col)
        if transparent:
            pal += list(MAGENTA_KEY)
        pal += [0] * (768 - len(pal))
        return pal

    def new_image(self, w, h, fill):
        img = Image.new("P", (w, h), self[fill] if isinstance(fill, str) else fill)
        img.putpalette(self.bytes())
        return img

    def new_sheet(self, w, h):
        img = Image.new("P", (w, h), TRANSPARENT)
        img.putpalette(self.bytes(transparent=True))
        return img


# ---------------------------------------------------------------------------
# Fonts.  A 5x7 font for most text and the same glyphs doubled for titles.
# ---------------------------------------------------------------------------

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "/": [".....", "....#", "...#.", "..#..", ".#...", "#....", "....."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
    ">": [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
    "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def text_width(s, scale=1, spacing=1):
    k = scale[0] if isinstance(scale, tuple) else scale
    return len(s) * (5 + spacing) * k - spacing * k


def draw_text(d, x, y, s, colour, scale=1, spacing=1, shadow=None, sx=1, sy=1):
    """Draws s with its top-left at x, y.  Returns the x after the last glyph.

    scale may be a pair (sx, sy) for stretched lettering.  shadow, if given,
    is drawn one scaled pixel down and right first.
    """
    if isinstance(scale, tuple):
        kx, ky = scale
    else:
        kx = ky = scale
    if shadow is not None:
        draw_text(d, x + sx, y + sy, s, shadow, (kx, ky), spacing)
    for ch in s.upper():
        rows = FONT[ch]
        for ry, row in enumerate(rows):
            for rx, cc in enumerate(row):
                if cc == "#":
                    px = x + rx * kx
                    py = y + ry * ky
                    d.rectangle((px, py, px + kx - 1, py + ky - 1), fill=colour)
        x += (5 + spacing) * kx
    return x


def draw_text_centered(d, cx, y, s, colour, scale=1, spacing=1, **kw):
    kx = scale[0] if isinstance(scale, tuple) else scale
    w = len(s) * (5 + spacing) * kx - spacing * kx
    return draw_text(d, cx - w // 2, y, s, colour, scale, spacing, **kw)


def outline_text(d, x, y, s, fill, edge, scale=1, spacing=1):
    """Text with a one-pixel outline all round, which also keeps every glyph
    in one connected piece for the sprite builder's flood fill."""
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        draw_text(d, x + dx, y + dy, s, edge, scale, spacing)
    return draw_text(d, x, y, s, fill, scale, spacing)


# ---------------------------------------------------------------------------
# Tilesets and levels
# ---------------------------------------------------------------------------


def screen_to_world(img_screen, pal, fill):
    """Places a 320x200 screen picture in the middle of a WORLD_W x WORLD_H
    world, padding the margin with fill."""
    world = pal.new_image(WORLD_W, WORLD_H, fill)
    world.paste(img_screen, (CAM_X, CAM_Y))
    return world


def count_tiles(img, y0=0):
    px = img.load()
    seen = set()
    for ty in range(y0, img.height, 16):
        for tx in range(0, img.width, 16):
            seen.add(tuple(px[tx + x, ty + y] for y in range(16) for x in range(16)))
    return len(seen)


def write_tileset(idx, name, pal, world, preview=True):
    """The tileset image: a strip of every palette colour, then the world.

    The strip is there so that every one of the sixteen colours is present in
    the image and so in the palette the build derives from it -- sprites can
    then use any of them, whether or not the background does.
    """
    assert world.size == (WORLD_W, WORLD_H), world.size
    img = pal.new_image(WORLD_W, PAL_ROWS + WORLD_H, 0)
    d = ImageDraw.Draw(img)
    sw = WORLD_W // 16
    for i in range(16):
        d.rectangle((i * sw, 0, (i + 1) * sw - 1, PAL_ROWS - 1), fill=i)
    img.paste(world, (0, PAL_ROWS))
    tiles = count_tiles(img)
    assert tiles <= MAX_TILES, f"{name}: {tiles} unique tiles, limit {MAX_TILES}"
    fn = f"{idx:02d}-{name}"
    os.makedirs(TILE_DIR, exist_ok=True)
    img.save(os.path.join(TILE_DIR, fn + ".png"))
    with open(os.path.join(TILE_DIR, fn + ".json"), "w") as f:
        json.dump(
            {"Image": fn + ".png", "TileSetStart": [0, PAL_ROWS],
             "TileSetSize": [WORLD_W, WORLD_H]}, f, indent=2)
        f.write("\n")
    if preview:
        os.makedirs(os.path.join(BUILD_DIR, "preview"), exist_ok=True)
        world.crop((CAM_X, CAM_Y, CAM_X + SCREEN_W, CAM_Y + SCREEN_H)).convert(
            "RGB").resize((SCREEN_W * 2, SCREEN_H * 2), Image.NEAREST).save(
            os.path.join(BUILD_DIR, "preview", fn + ".png"))
    return tiles


def write_level(idx, name, title, desc, groups, tileset, tile_name, objects):
    """objects: [(comment, group, active, x, y, [initdata]), ...] in world
    coordinates, listed in drawing order."""
    lvl = {
        "Level": {
            "Name": title,
            "Description": desc,
            # The loader walks the disk's group directory once, in order, and
            # stops with an SWI if a level's groups are not ascending.
            "ObjectGroups": sorted(groups),
            "MaxObjectTableSize": len(objects) + 2,
            "Tileset": tileset,
            "TilemapImage": f"../tiles/{tileset:02d}-{tile_name}.png",
            "TilemapStart": [0, PAL_ROWS],
            "TilemapSize": [WORLD_W, WORLD_H],
            "BkgrndStartX": CAM_X // 2,  # in bytes, two pixels each
            "BkgrndStartY": CAM_Y,
        },
        "Objects": [
            {
                "_comment": cm,
                "GroupID": g,
                "ObjectID": 0,
                "Active": act,
                "globalX": x,
                "globalY": y,
                "InitData": list(init),
            }
            for cm, g, act, x, y, init in objects
        ],
    }
    os.makedirs(LEVEL_DIR, exist_ok=True)
    with open(os.path.join(LEVEL_DIR, f"{idx:02d}-{name}.json"), "w") as f:
        json.dump(lvl, f, indent=2)
        f.write("\n")


# ---------------------------------------------------------------------------
# Sprites
# ---------------------------------------------------------------------------


def check_connected(name, img, sprites):
    """Every sprite must be one 4-connected shape: the build finds a sprite by
    flood filling from its anchor and silently drops anything not joined."""
    p = img.load()
    for item in sprites:
        sname, ax, ay = item[0], item[1], item[2]
        start = None
        for r in range(21):
            for y in range(ay - r, ay + r + 1):
                for x in range(ax - r, ax + r + 1):
                    if (0 <= x < img.width and 0 <= y < img.height
                            and p[x, y] != TRANSPARENT):
                        start = (x, y)
                        break
                if start:
                    break
            if start:
                break
        assert start, f"{name}: no pixels within 20 of {sname} at {ax},{ay}"
        seen, stack = {start}, [start]
        while stack:
            x, y = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if (0 <= n[0] < img.width and 0 <= n[1] < img.height
                        and n not in seen and p[n] != TRANSPARENT):
                    seen.add(n)
                    stack.append(n)
        xs = [q[0] for q in seen]
        ys = [q[1] for q in seen]
        assert min(xs) >= ax and min(ys) >= ay, (
            f"{name}: {sname} starts above/left of its anchor {ax},{ay}: "
            f"{min(xs)},{min(ys)}")
        stray = [
            (x, y)
            for y in range(min(ys), max(ys) + 1)
            for x in range(min(xs), max(xs) + 1)
            if p[x, y] != TRANSPARENT and (x, y) not in seen
        ]
        assert not stray, (
            f"{name}: {sname} is in more than one piece -- {len(stray)} pixels "
            f"not joined, first at {stray[0]}")


def join_diagonals(img):
    """Joins pixels that touch only at a corner, by filling in one of the
    two pixels beside both with the colour of the upper one.  The sprite
    builder flood-fills edge to edge, so a one-pixel diagonal line (a mane,
    a tail, a leg) is otherwise several sprites -- or a stray pixel that
    check_connected() refuses.  For drawings on a sheet cell, where
    TRANSPARENT marks the empty pixels."""
    w, h = img.size
    px = img.load()
    for y in range(h - 1):
        for x in range(w):
            a = px[x, y]
            if a == TRANSPARENT:
                continue
            for dx in (-1, 1):
                if 0 <= x + dx < w and px[x + dx, y + 1] != TRANSPARENT \
                        and px[x + dx, y] == TRANSPARENT and px[x, y + 1] == TRANSPARENT:
                    px[x + dx, y] = a


# Space between cells on a sheet.  The build finds a sprite by spiralling out
# from its anchor (the top-left of its bounding box) for up to 20 pixels and
# taking the first opaque pixel; if that corner of the box is empty -- a horse
# has nothing above its tail -- a neighbour closer than 20 pixels is found
# instead.  So no neighbour is that close.
GAP = 22


def paste_sprite(img, pal, w, h, draw, xy, scale=(1, 1)):
    """Draws a sprite (as for a sheet) and pastes it onto img, scaled, with
    its empty pixels left out: for loading screens and title art."""
    from PIL import Image as _Image
    cell = pal.new_sheet(w, h)
    draw(ImageDraw.Draw(cell), cell)
    size = (w * scale[0], h * scale[1])
    cell = cell.resize(size, _Image.NEAREST)
    # (the mask from the raw palette indices: converting a "P" image to "L"
    # goes through its palette)
    idx = _Image.frombytes("L", cell.size, cell.tobytes())
    mask = idx.point(lambda v: 0 if v == TRANSPARENT else 255)
    img.paste(cell.convert(img.mode) if cell.mode != img.mode else cell, xy, mask)


class Sheet:
    """Lays sprites out left to right in rows on one sheet.

    add() hands back a fresh ImageDraw positioned at a free cell, and records
    the sprite with its anchor at the cell's top-left.  Sprites are spaced so
    that no two can touch.
    """

    def __init__(self, pal, width=320):
        self.pal = pal
        self.width = width
        self.items = []  # (name, x, y, w, h, single_pixel, save_bg, img)
        self.x = 2
        self.y = 2
        self.row_h = 0
        self.crops = {}

    def add(self, name, w, h, draw, single_pixel=True, save_bg=True):
        """Draws a w x h cell and adds it, cropped to what was drawn.

        The build finds a sprite by searching outwards from its anchor for at
        most 20 pixels, so the anchor has to sit on the shape; and the anchor
        is also the sprite's hotspot.  Cropping puts both at the top-left of
        the drawn pixels, and offset() says how far that is from the corner
        of the cell, for code that wants to place the cell rather than the
        pixels.
        """
        cell = self.pal.new_sheet(w, h)
        draw(ImageDraw.Draw(cell), cell)
        bbox = cell.point(lambda v: 0 if v == TRANSPARENT else 255).getbbox()
        assert bbox, f"{name} is empty"
        cell = cell.crop(bbox)
        if not single_pixel and bbox[0] & 1:
            # A byte-aligned sprite is drawn from an even column, and its
            # hotspot has to be its first pixel: a hotspot off the left of the
            # shape (as cropping to a whole byte would leave) compiles to a
            # sprite that never appears.  So the picture moves left a pixel to
            # start on an even column of its cell.
            bbox = (bbox[0] - 1,) + tuple(bbox[1:])
        cw, ch = cell.size
        if self.x + cw + 2 > self.width:
            self.x = 2
            self.y += self.row_h + GAP
            self.row_h = 0
        self.items.append((name, self.x, self.y, cw, ch, single_pixel, save_bg, cell))
        self.crops[name] = (bbox[0], bbox[1])
        self.x += (cw + GAP + 1) & ~1
        self.row_h = max(self.row_h, ch)

    def offset(self, name):
        return self.crops[name]

    def write(self, idx, name, palette_idx):
        height = self.y + self.row_h + 2
        img = self.pal.new_sheet(self.width, height)
        sprites = []
        for sname, x, y, w, h, sp, sb, cell in self.items:
            # Trim the anchor to the cell's top-left opaque bounding box corner
            # is not wanted: the anchor is the hotspot, and is the cell origin.
            img.paste(cell, (x, y))
            sprites.append((sname, x, y, sp, sb))
        check_connected(name, img, sprites)
        fn = f"{idx:02d}-{name}"
        os.makedirs(SPRITE_DIR, exist_ok=True)
        img.save(os.path.join(SPRITE_DIR, fn + ".png"))
        desc = {
            "Main": {
                "Group": idx,
                "Image": fn + ".png",
                "Transparent": list(MAGENTA_KEY),
                "Palette": palette_idx,
            },
            "Sprites": [
                {
                    "Name": s[0],
                    "Location": [s[1], s[2]],
                    "SinglePixelPosition": s[3],
                    # Bounds the 6309 compiler's store-ordering search, which
                    # is otherwise exhaustive over a whole row (as pinball did
                    # for every sprite); the 6809 path ignores it.
                    "ChunkHint": 8,
                    **({} if s[4] else {"SaveBackground": False}),
                }
                for s in sprites
            ],
        }
        with open(os.path.join(SPRITE_DIR, fn + ".json"), "w") as f:
            json.dump(desc, f, indent=2)
            f.write("\n")
        return len(sprites)


# ---------------------------------------------------------------------------
# Loading screens and the title backdrop
# ---------------------------------------------------------------------------


def coco_snap(rgb):
    return tuple(COCO_LEVELS[min(3, (v + 42) // 85)] for v in rgb)


def palette_image(colours):
    p = Image.new("P", (1, 1))
    flat = [v for rgb in colours for v in rgb]
    p.putpalette(flat + [0] * (768 - len(flat)))
    return p


def coco_reduce(rgb, reserved, n=16, dither=True):
    """Reduces an RGB picture to n CoCo colours, the reserved ones first."""
    chosen = list(reserved)
    seed = rgb.quantize(colors=n, method=Image.Quantize.MAXCOVERAGE).getpalette()
    for i in range(n):
        col = coco_snap(tuple(seed[i * 3:i * 3 + 3]))
        if col not in chosen and len(chosen) < n:
            chosen.append(col)
    hist = rgb.quantize(palette=palette_image(COCO_GAMUT),
                        dither=Image.Dither.NONE).histogram()
    for i in sorted(range(len(COCO_GAMUT)), key=lambda j: -hist[j]):
        if len(chosen) >= n:
            break
        if COCO_GAMUT[i] not in chosen:
            chosen.append(COCO_GAMUT[i])
    return rgb.quantize(
        palette=palette_image(chosen),
        dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)


def save_image(name, img):
    """img is a 'P' image already on CoCo colours (or RGB, which is reduced
    without dithering)."""
    os.makedirs(IMAGE_DIR, exist_ok=True)
    if img.mode != "P":
        img = coco_reduce(img, [(0, 0, 0), (255, 255, 255)], dither=False)
    img.save(os.path.join(IMAGE_DIR, name))
    os.makedirs(os.path.join(BUILD_DIR, "preview"), exist_ok=True)
    img.convert("RGB").resize((img.width * 2, img.height * 2), Image.NEAREST).save(
        os.path.join(BUILD_DIR, "preview", "img-" + name))


def write_images_json(entries):
    with open(os.path.join(IMAGE_DIR, "images.json"), "w") as f:
        json.dump({"images": entries}, f, indent=2)
        f.write("\n")


# ---------------------------------------------------------------------------
# Sound.  The build resamples to the engine's 2kHz, so nothing should go much
# above 800Hz, and anything under about 220ms resamples to nothing.
# ---------------------------------------------------------------------------

SND_RATE = 8000
SND_MIN_MS = 220


def write_wav(name, samples):
    os.makedirs(SOUND_DIR, exist_ok=True)
    frames = bytes(max(0, min(255, int(128 + v))) for v in samples)
    with wave.open(os.path.join(SOUND_DIR, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(SND_RATE)
        w.writeframes(frames)


def tone(f0, f1, ms, shape="square", decay=3.0, level=100, sweep_ms=None):
    n = SND_RATE * max(ms, SND_MIN_MS) // 1000
    on = SND_RATE * ms // 1000
    sweep = on if sweep_ms is None else SND_RATE * sweep_ms // 1000
    out = []
    ph = 0.0
    for i in range(n):
        if i >= on:
            out.append(0)
            continue
        t = i / on
        f = f0 + (f1 - f0) * min(1.0, i / max(1, sweep))
        ph += f / SND_RATE
        v = ph - math.floor(ph)
        if shape == "square":
            s = 1.0 if v < 0.5 else -1.0
        elif shape == "saw":
            s = 2 * v - 1
        elif shape == "tri":
            s = 4 * abs(v - 0.5) - 1
        else:
            s = math.sin(2 * math.pi * v)
        out.append(s * math.exp(-t * decay) * level)
    return out


def noise(ms, level=90, decay=14.0, seed=0x1234):
    n = SND_RATE * max(ms, SND_MIN_MS) // 1000
    on = SND_RATE * ms // 1000
    out = []
    for i in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        if i >= on:
            out.append(0)
            continue
        out.append((((seed >> 16) & 255) - 128) / 128.0 * level
                   * math.exp(-(i / on) * decay))
    return out


def concat(*parts):
    out = []
    for p in parts:
        out += p
    return out


def notes(seq, shape="square", level=90):
    """seq: [(freq or 0, ms), ...] played back to back."""
    out = []
    for f, ms in seq:
        n = SND_RATE * ms // 1000
        if f == 0:
            out += [0] * n
            continue
        ph = 0.0
        for i in range(n):
            ph += f / SND_RATE
            v = ph - math.floor(ph)
            s = (1.0 if v < 0.5 else -1.0) if shape == "square" else math.sin(2 * math.pi * v)
            env = min(1.0, (n - i) / (SND_RATE * 0.02))
            out.append(s * level * env)
    return out


# ---------------------------------------------------------------------------
# C headers generated from the same constants that draw the artwork
# ---------------------------------------------------------------------------


def write_header(path, guard, defines, comment=""):
    lines = [f"/* Generated by scripts/gen-assets.py -- do not edit. */"]
    if comment:
        lines.append("/* " + comment + " */")
    lines += [f"#ifndef {guard}", f"#define {guard}", ""]
    for k, v in defines:
        if k.startswith("//"):
            lines.append("/* " + k[2:].strip() + " */")
        elif isinstance(v, (list, tuple)):
            assert min(v) >= 0 and max(v) <= 0xFFFF, k
            kind = "unsigned char" if max(v) <= 255 else "unsigned"
            lines.append(f"static const {kind} {k}[] = {{" + ", ".join(str(x) for x in v) + "};")
        else:
            lines.append(f"#define {k} {v}")
    lines += ["", f"#endif /* {guard} */", ""]
    with open(path, "w") as f:
        f.write("\n".join(lines))
