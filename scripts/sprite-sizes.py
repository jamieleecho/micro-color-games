#!/usr/bin/env python3
"""Bytes of compiled code per sprite in a group: scripts/sprite-sizes.py 13-lndprop"""
import re
import sys

txt = open(f"build/list/sprite{sys.argv[1]}.lst").read()
syms = sorted((int(a, 16), n) for n, a in re.findall(r"\[ G\] (\w+)\s+([0-9A-F]{4})", txt))
sizes = {}
for (a, n), (b, _) in zip(syms, syms[1:]):
    base = re.sub(r"^(Draw_Left|Draw_Right|Erase|Draw)_", "", n)
    sizes[base] = sizes.get(base, 0) + b - a
for k, v in sorted(sizes.items(), key=lambda x: -x[1]):
    print(f"{v:6d} {k}")
print(f"{sum(sizes.values()):6d} total")
