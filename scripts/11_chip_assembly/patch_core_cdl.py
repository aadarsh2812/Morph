#!/usr/bin/env python3
"""patch_core_cdl.py — repair OpenROAD CDL power pins on clock buffers.

OpenROAD's write_cdl emits CTS BUFF00 instances like:

    Xclkbuf_0_SCLK SCLK clknet_0_SCLK _unconnected_0 _unconnected_1 BUFF00

because the synthesis/CTS view does not expose BUFF00 power pins.  The placed
layout does connect them to the rails.  KLayout LVS therefore sees extra
VDD/GROUND topology in the extracted netlist.

BUFF00's LVS CDL order is `IN1 OUT1 GROUND VDD`, so the last two pins of every
BUFF00 instance that are `_unconnected_*` are rewritten to `GROUND VDD`.

Usage:
  python3 scripts/11_chip_assembly/patch_core_cdl.py --in "$CORE_CDL_OUT" --out "$CORE_CDL_OUT"
"""

from __future__ import annotations

import argparse
from pathlib import Path


def logical_groups(lines: list[str]) -> list[list[str]]:
    """Group CDL continuation lines (`+ ...`) with their instance line."""
    groups: list[list[str]] = []
    for line in lines:
        if line.lstrip().startswith("+") and groups:
            groups[-1].append(line)
        else:
            groups.append([line])
    return groups


def patch_text(text: str) -> tuple[str, int]:
    groups = logical_groups(text.splitlines())
    out: list[str] = []
    patched = 0

    for group in groups:
        joined = " ".join(part.strip().lstrip("+").strip() for part in group)
        tokens = joined.split()
        if len(tokens) >= 2 and tokens[-1].upper() == "BUFF00":
            pins = tokens[1:-1]
            if len(pins) == 4 and any(p.lower().startswith("_unconnected") for p in pins[2:]):
                out.append(f"{tokens[0]} {pins[0]} {pins[1]} GROUND VDD BUFF00")
                patched += 1
                continue
        out.extend(group)

    return "\n".join(out) + "\n", patched


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", type=Path, required=True)
    ap.add_argument("--out", dest="out", type=Path, required=True)
    args = ap.parse_args()

    text = args.inp.read_text(errors="replace")
    patched_text, count = patch_text(text)
    args.out.write_text(patched_text)
    print(f"patched {count} BUFF00 power-pin groups -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
