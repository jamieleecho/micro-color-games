#!/usr/bin/env python3
"""Generate every asset under game/: tilesets, level descriptors, sprite
sheets, splash and loading screens, sound effects and the C headers that tie
the code to the artwork.

    scripts/gen-assets.py

Previews land in build/preview/.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcglib import write_images_json  # noqa: E402
from games import breakout, eggs, horse, lander, lobby, pong, sounds  # noqa: E402

# Bit per game in the selection screen's order, set once a game is playable.
AVAILABLE = 0b11111


def clean():
    """Everything generated is removed first, so a renamed or renumbered
    asset cannot leave its old self behind for the build to pick up."""
    import glob
    from mcglib import GAME
    for pat in ("sprites/*", "tiles/*", "images/*", "levels/*.json"):
        for f in glob.glob(os.path.join(GAME, pat)):
            os.remove(f)


def main():
    clean()
    sounds.generate()
    t = lobby.generate(AVAILABLE)
    print(f"lobby: {t} tiles")
    print(f"pong: {pong.generate()} tiles")
    print(f"breakout: {breakout.generate()} tiles")
    print(f"eggs: {eggs.generate()} tiles")
    print(f"lander: {lander.generate()} tiles")
    print(f"horse: {horse.generate()} tiles")
    loader = {"BackgroundColor": "000000", "ForegroundColor": "ffffff",
              "ProgressColor": "ffff00"}
    write_images_json([dict(loader) for _ in range(7)])


if __name__ == "__main__":
    main()
