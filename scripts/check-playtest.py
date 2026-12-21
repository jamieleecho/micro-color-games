#!/usr/bin/env python3
"""Judge a headless playtest run: did the game actually play?

scripts/playtest.sh boots the disk in MAME, drives a scenario from
scenarios/, and leaves the driver's log in build/playtest/<scenario>/log.txt.
This reads that log and insists the run got all the way through: the driver
finished without a timeout or a Lua error, came back to the selection screen,
and -- for the games -- saw the game reach its own end, reported by the
scenario as RESULT lines.  So CI fails on "the ball never moved" and "the
level never loaded", not only on "the build broke".

The assertions stop at the shape of a game.  Pinning exact scores would turn
any MAME or timing change into a red build for no good reason.

    scripts/check-playtest.py pong [breakout ...]
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def results(log):
    return re.findall(r"^RESULT (.*)$", log, re.M)


def check_lander(res):
    # The first flight is left to fall: it must burn up, as the original's
    # does over 500.  The second is flown, and must land at 50 or less.
    flights = [tuple(map(int, m)) for m in
               (re.match(r"flight over alt=(-?\d+) vel=(-?\d+)", r).groups()
                for r in res if r.startswith("flight over"))]
    if len(flights) < 2:
        return f"expected two flights, saw {len(flights)}"
    if flights[0][1] <= 500:
        return f"the unflown lander should burn up (speed over 500), got {flights[0]}"
    if flights[1][0] != 0 or flights[1][1] > 50:
        return f"the flown lander should land at 50 or less, got {flights[1]}"
    return None


def check_horse(res):
    wins = [r for r in res if r.startswith("winner")]
    if len(wins) < 4:
        return f"expected four races, saw {len(wins)}"
    return None


def game_over(res):
    return None if any(r.startswith("game over") for r in res) else "the game never reached game over"


# What each scenario must show beyond finishing cleanly; and whether it ends
# back in the selection screen (level 1).
CHECKS = {
    "lobby": (None, False),
    "pong": (game_over, True),
    "pong2p": (None, True),
    "pong-choose": (None, False),
    "breakout": (game_over, True),
    "eggs": (game_over, True),
    "lander": (check_lander, True),
    "horse": (check_horse, True),
}


def check(name):
    path = os.path.join(ROOT, "build", "playtest", name, "log.txt")
    if not os.path.exists(path):
        return [f"no log at {path}"]
    log = open(path, errors="replace").read()
    problems = []
    if "scenario complete" not in log:
        problems.append("the scenario did not run to its end")
    for bad in ("TIMEOUT", "LUA ERROR"):
        if bad in log:
            line = next(ln for ln in log.splitlines() if bad in ln)
            problems.append(f"{bad.lower()}: {line.strip()}")
    extra, back_to_lobby = CHECKS.get(name, (None, False))
    if back_to_lobby and len(re.findall(r"^level 1 running", log, re.M)) < 2:
        problems.append("BREAK never brought it back to the selection screen")
    if extra:
        msg = extra(results(log))
        if msg:
            problems.append(msg)
    return problems


def main():
    names = sys.argv[1:] or sorted(CHECKS)
    failed = False
    for name in names:
        problems = check(name)
        if problems:
            failed = True
            print(f"FAIL {name}:")
            for p in problems:
                print(f"  {p}")
        else:
            res = results(open(os.path.join(ROOT, "build", "playtest", name, "log.txt"),
                               errors="replace").read())
            print(f"PASS {name}" + (f": {'; '.join(res)}" if res else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
