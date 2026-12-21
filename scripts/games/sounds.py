"""Every sound effect on the disk.  The engine numbers them by file name and
loads all of them with every level, so they are listed once, here, and
sounds.h gives the games their numbers."""

import os

from mcglib import OBJ_DIR, SOUND_DIR, concat, noise, notes, tone, write_header, write_wav

C4, D4, E4, F4, G4, A4, B4 = 262, 294, 330, 349, 392, 440, 494
C5, D5, E5, G5 = 523, 587, 659, 784

SOUNDS = [
    # name, samples
    ("MOVE", lambda: tone(520, 520, 40, "square", decay=2.0, level=70)),
    ("PICK", lambda: notes([(C5, 60), (E5, 60), (G5, 120)])),
    ("NOPE", lambda: tone(140, 110, 200, "square", decay=1.0, level=80)),
    # Pong
    ("WALL", lambda: tone(600, 600, 50, "square", decay=1.5)),
    ("PADDLE", lambda: tone(400, 400, 70, "square", decay=1.0)),
    ("MISS", lambda: tone(300, 90, 360, "saw", decay=0.8)),
    ("WIN", lambda: notes([(G4, 110), (C5, 110), (E5, 110), (G5, 110), (0, 60),
                           (E5, 110), (G5, 360)])),
    ("SERVE", lambda: notes([(G4, 50), (0, 30), (G5, 70)], level=60)),
    ("GAMEOVER", lambda: notes([(G4, 160), (E4, 160), (C4, 160), (0, 40), (196, 420)])),
    # Egg Catch
    ("LAY", lambda: notes([(392, 35), (0, 15), (330, 50)], level=55)),
    ("CATCH", lambda: tone(523, 1046, 90, "square", decay=2.0, level=80)),
    ("SPLAT", lambda: concat(noise(120, level=95, decay=10.0), tone(140, 60, 80, "square", level=60))),
    ("THROW", lambda: tone(300, 900, 60, "square", decay=1.0, level=55)),
    ("SQUAWK", lambda: concat(tone(900, 500, 70, "square", decay=0.5, level=85),
                              tone(950, 450, 90, "square", decay=1.0, level=85))),
    # Lunar Lander
    ("THRUST", lambda: noise(70, level=50, decay=4.0, seed=0x2468)),
    ("BOOM", lambda: concat(noise(500, level=100, decay=5.0, seed=0x1357), tone(90, 40, 200, "square", level=70))),
    ("ALARM", lambda: notes([(880, 70), (660, 70), (880, 70), (660, 70)], level=70)),
    # Horse Race: the original's bugle call (its SOUND pitches 100, 141, 163
    # and 178 are a bugle's G, C, E and G), in its own rhythm.
    ("BUGLE", lambda: notes([(f, d * 62) for f, d in (
        (392, 3), (392, 3), (523, 3), (659, 3), (784, 2), (784, 2), (784, 2), (659, 2),
        (659, 2), (659, 2), (523, 2), (659, 2), (523, 2), (392, 4))], level=75)),
] + [
    # Breakout: a brick sings a note of a pentatonic scale, higher the farther
    # its column is from the paddle, so a run through the wall plays a tune.
    (f"BRICK{i + 1}", (lambda f: lambda: tone(f, f, 90, "square", decay=3.0, level=80))(f))
    for i, f in enumerate((C4, D4, E4, G4, A4, C5, D5))
]


def generate():
    os.makedirs(SOUND_DIR, exist_ok=True)
    for f in os.listdir(SOUND_DIR):
        if f.endswith(".wav"):
            os.remove(os.path.join(SOUND_DIR, f))
    defs = []
    for i, (name, make) in enumerate(SOUNDS):
        write_wav(f"{i + 1:02d}-{name.lower()}.wav", make())
        defs.append((f"SOUND_{name}", i + 1))
    write_header(os.path.join(OBJ_DIR, "sounds.h"), "_sounds_h", defs)
