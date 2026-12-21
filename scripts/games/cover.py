"""The MICRO GAMES logo from the 1983 tape's cover (orig/Games.jpg).

The title screen shows the cover itself, reduced to sixteen colours with
dithering.  At the sizes the selection screen wants (forty-odd rows) the same
treatment turns the lettering to mush, so the logo is redrawn instead: every
pixel of the full-size cover is classed as one of the logo's parts -- the
white MICRO, the gold GAMES, the grey metal at its tops, the blue beams, the
purple stripes -- and each part is scaled down on its own as a hard-edged
shape, then painted from a short ramp of palette colours by how light the
cover is there.  The letterforms stay the cover's; the colours are the
level's.
"""

import colorsys
import os

import numpy as np
from PIL import Image, ImageFilter

from mcglib import ROOT

COVER = os.path.join(ROOT, "orig", "Games.jpg")

# The cover as far down as the bottom of GAMES, less a scanner edge at the
# left; and just the lettering, for the small logos.
FULL_BOX = (3, 0, 395, 245)
LOGO_BOX = (20, 30, 370, 240)

# Each part's palette colours, dark to light.  Each is shared out evenly by
# brightness among that part's pixels, so all of a ramp is always used.
RAMPS = {
    "white": ["white"],
    "metal": ["dkgrey", "grey"],
    "gold": ["brown", "orange", "yellow"],
    "blue": ["blue", "cyan"],
    "purple": ["indigo", "magenta"],
}

# MICRO's strokes are thin, and against the beams behind them they would lose
# most pixels at a small size: a pixel that is partly white goes white.
PRIORITY = {"white": 2.5}

# A pixel is drawn when at least this much of it is one part.
COVERAGE = 0.4

# The CoCo's pixels are about 1.2 times as tall as they are wide.
PIXEL_ASPECT = 1.2


def cover():
    return Image.open(COVER).convert("RGB")


def _part(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h *= 360
    if v < 0.27:
        return None
    if s < 0.25:
        return "white" if v > 0.75 else "metal"
    if h < 70 or h > 345:
        return "gold"
    if 150 <= h <= 240:
        return "blue"
    if 260 <= h <= 345:
        return "purple"
    return None


def width_for(h, box=LOGO_BOX):
    return round((box[2] - box[0]) / (box[3] - box[1]) * PIXEL_ASPECT * h)


def logo(pal, h, box=LOGO_BOX):
    """The logo h rows high on black, as a "P" image in pal's colours."""
    art = cover().crop(box)
    w = width_for(h, box)
    parts = list(RAMPS)
    masks = {k: Image.new("L", art.size, 0) for k in parts}
    px = art.load()
    mp = {k: m.load() for k, m in masks.items()}
    for y in range(art.height):
        for x in range(art.width):
            k = _part(*px[x, y])
            if k:
                mp[k][x, y] = 255
    small = {k: m.resize((w, h), Image.BOX).load() for k, m in masks.items()}
    # Brightness, blurred first: the cover's grain would otherwise mottle
    # the gold.
    lum = art.convert("L").filter(ImageFilter.GaussianBlur(4)).resize((w, h), Image.BOX).load()

    cells = {k: [] for k in parts}
    for y in range(h):
        for x in range(w):
            best = max(parts, key=lambda k: small[k][x, y] * PRIORITY.get(k, 1))
            cov = small[best][x, y] / 255
            if cov >= COVERAGE / PRIORITY.get(best, 1):
                cells[best].append((lum[x, y] / cov, x, y))
    out = pal.new_image(w, h, "black")
    o = out.load()
    for k, lst in cells.items():
        lst.sort()
        ramp = RAMPS[k]
        for i, (_l, x, y) in enumerate(lst):
            o[x, y] = pal[ramp[min(len(ramp) - 1, i * len(ramp) // len(lst))]]
    return out


def _blend(img, base, num, den):
    """base + (img - base) * num / den, rounded, in integers.  This is what
    ImageEnhance does, but Pillow blends in floating point, and x86-64 and
    arm64 round some pixels differently -- the committed title screen then
    matched the generator on one machine and not the other."""
    x = np.asarray(img, dtype=np.int32)
    b = np.asarray(base, dtype=np.int32)
    out = b + (2 * (x - b) * num + den) // (2 * den)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _color(img, num, den):
    """ImageEnhance.Color, in integers."""
    return _blend(img, img.convert("L").convert("RGB"), num, den)


def _contrast(img, num, den):
    """ImageEnhance.Contrast, in integers: about the mean grey."""
    hist = img.convert("L").histogram()
    total = sum(hist)
    mean = (2 * sum(i * n for i, n in enumerate(hist)) + total) // (2 * total)
    return _blend(img, Image.new("RGB", img.size, (mean,) * 3), num, den)


def photo(h, box=FULL_BOX):
    """The cover itself h rows high, as RGB ready to be reduced: colour and
    contrast lifted, and its dark grainy blue crushed to black, which the
    dither would otherwise turn to noise."""
    art = cover().crop(box)
    art = _color(art, 16, 10)
    art = _contrast(art, 13, 10)
    art = art.resize((width_for(h, box), h), Image.LANCZOS)
    lum = art.convert("L").point(lambda v: 255 if v > 60 else 0)
    return Image.composite(art, Image.new("RGB", art.size), lum)
