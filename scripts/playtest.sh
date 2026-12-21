#!/usr/bin/env bash
#
# Run the disk in MAME with no window and no sound, driven by
# scripts/playtest.lua through a scenario file, leaving screenshots in
# build/playtest/<scenario>/ and the driver's log beside them.
#
#     scripts/playtest.sh scenarios/lobby.lua [seconds] [cpu]
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCENARIO="$1"
SECONDS_TO_RUN="${2:-120}"
CPU="${3:-6809}"
SYSTEM=$([ "$CPU" = "6309" ] && echo coco3h || echo coco3)
NAME="$(basename "$SCENARIO" .lua)"
MAME="${MAME:-$HOME/Applications/mame/mame}"
[ -x "$MAME" ] || MAME="$(command -v mame)"
ROMPATH="${MAME_ROMPATH:-$HOME/Applications/mame/roms}"
OUT="$ROOT/build/playtest/$NAME"

rm -rf "$OUT"
mkdir -p "$OUT"
cd "$ROOT"
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
MCG_SCENARIO="$ROOT/$SCENARIO" \
"$MAME" "$SYSTEM" \
  -flop1 "$ROOT/build/MCG$CPU.DSK" \
  -rompath "$ROMPATH" \
  -video none -sound none -nothrottle \
  -seconds_to_run "$SECONDS_TO_RUN" \
  -snapshot_directory "$OUT" \
  -autoboot_script "$ROOT/scripts/playtest.lua" > "$OUT/log.txt" 2>&1 || true
grep -v -E "hiservices|Connection invalid|Connection Invalid" "$OUT/log.txt" || true
# Crop each snapshot to the 320x200 picture.
for f in "$OUT"/coco3*/*.png "$OUT"/*.png; do
  [ -f "$f" ] || continue
  python3 -I "$ROOT/scripts/shot.py" "$f" "$f" 2 >/dev/null 2>&1 || true
done
ls "$OUT"/*/ 2>/dev/null || true
