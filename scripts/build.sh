#!/bin/sh
# Regenerates the assets and builds the disk, printing only real errors.
# Exits non-zero, and says so, if anything failed: a failed make leaves the
# previous disk in place, and a playtest would quietly run that instead.
#
#     scripts/build.sh                 # the 6809 debug build
#     scripts/build.sh RELEASE=1 CPU=6309
#
# The object files are not named per build, and make does not know they were
# made with other flags: a debug build on top of a release one mixes the two,
# and the disk crashes while loading a level.  So a change of flags cleans.
cd "$(dirname "$0")/.." || exit 1
mkdir -p build
if [ "$(cat build/.flags 2>/dev/null)" != "$*" ]; then
    ./coco-dev make clean > /dev/null 2>&1
    mkdir -p build
fi
if ! python3 -I scripts/gen-assets.py > build/gen.log 2>&1; then
    grep -v OMP build/gen.log
    echo "ASSET GENERATION FAILED"
    exit 1
fi
grep -v OMP build/gen.log
./coco-dev make all "$@" > build/make.log 2>&1
status=$?
echo "$*" > build/.flags
grep -E "error:|Error [0-9]|make: \\*\\*\\*" build/make.log | grep -v "Deprecat\|config.json" | head -20
if [ $status -ne 0 ]; then
    echo "BUILD FAILED (make exit $status); see build/make.log"
    exit $status
fi
ls -la build/obj/sprite*.raw | awk '{s += $5} END {print "sprite code, all levels:", s}'
echo "build ok: $(ls -lat build/*.DSK | head -1 | awk '{print $6, $7, $8, $9}')"
