#!/bin/sh
# Builds, then plays every scenario (two at a time), and prints each one's
# last lines.  The screenshots are in build/playtest/<scenario>/.
cd "$(dirname "$0")/.." || exit 1
scripts/build.sh | grep -v '^\*' | tail -2 || exit 1
run() { scripts/playtest.sh "scenarios/$1.lua" "$2" > "build/run-$1.log" 2>&1; }
run pong 1200 & run breakout 1500; wait
run eggs 1500 & run lander 1200; wait
run horse 1200 & run lobby 300; wait
for s in pong breakout eggs lander horse lobby; do
    echo "== $s"
    grep -v '^00' "build/run-$s.log" | grep -E 'TIMEOUT|ERROR|complete|winner|state=|snap over|landed' | tail -4
done
