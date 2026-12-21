#!/usr/bin/env python3
"""Tile a playtest's snapshots into one picture: contact.py <dir> <out> [cols]"""
import glob
import sys

from PIL import Image

files = sorted(glob.glob(sys.argv[1] + "/*/*.png"))
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
if len(sys.argv) > 4:
    files = [f for i, f in enumerate(files) if str(i) in sys.argv[4].split(",")]
ims = [Image.open(f).convert("RGB") for f in files]
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
out = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (40, 40, 40))
for i, im in enumerate(ims):
    out.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
out.save(sys.argv[2])
