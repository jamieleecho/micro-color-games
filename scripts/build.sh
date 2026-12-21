#!/bin/sh
# Regenerates the assets and builds the disk, printing only real errors.
# Exits non-zero, and says so, if anything failed: a failed make leaves the
# previous disk in place, and a playtest would quietly run that instead.
cd "$(dirname "$0")/.." || exit 1
if ! python3 -I scripts/gen-assets.py > build/gen.log 2>&1; then
    grep -v OMP build/gen.log
    echo "ASSET GENERATION FAILED"
    exit 1
fi
grep -v OMP build/gen.log
./coco-dev make all > build/make.log 2>&1
status=$?
grep -E "error:|Error [0-9]|make: \\*\\*\\*" build/make.log | grep -v "Deprecat\|config.json" | head -20
if [ $status -ne 0 ]; then
    echo "BUILD FAILED (make exit $status); see build/make.log"
    exit $status
fi
ls -la build/obj/sprite*.raw | awk '{s += $5} END {print "sprite code, all levels:", s}'
echo "build ok: $(ls -la build/MCG6809.DSK | awk '{print $6, $7, $8}')"
