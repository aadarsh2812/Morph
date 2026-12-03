#!/usr/bin/env python3
"""Patch routed DEF to remove the five KLayout signoff DRC violations.

The OpenROAD DRT reports 0 violations, but def2gds.py/KLayout sees a few
off-grid path endpoints whose zero extensions create sub-2um necks and
1.25um gaps.  These targeted edits keep every connection intact:

  * lower a local M2 jog by 0.2 um (gap 1.25 -> 1.45 um);
  * replace three zero wire extensions with 1.0 um so the path ends are
    rectangular instead of tapered.

The script is exact-match: a stale pattern from a previous floorplan is skipped
with a warning, while an ambiguous pattern (more than one match) fails loudly
so it can never silently patch the wrong geometry.
"""

from __future__ import annotations

import argparse
from pathlib import Path

REPLACEMENTS = [
    # Width DRC: tapered start of the M2 segment at x=2408.25, y=1783.40.
    (
        "      NEW metal2 ( 2408250 1783400 0 ) ( * 1920300 )",
        "      NEW metal2 ( 2408250 1783400 1000 ) ( * 1920300 )",
    ),
    # Spacing DRC near x=3227, y=1535: shift the _0429 stub 0.3 um right
    # (and give it a rectangular begin extension), opening the gap to _0556.
    (
        "      NEW metal2 ( 3227900 1535500 0 ) ( * 1554000 )",
        "      NEW metal2 ( 3228200 1535500 1000 ) ( * 1554000 )",
    ),
    (
        "      NEW metal2 ( 3227250 1554000 ) ( 3227900 * )",
        "      NEW metal2 ( 3227550 1554000 ) ( 3228200 * )",
    ),
    (
        "      NEW metal1 ( 3207750 1554000 ) ( 3227250 * )",
        "      NEW metal1 ( 3207750 1554000 ) ( 3227550 * )",
    ),
    (
        "      NEW metal1 ( 3227250 1554000 ) M2_M1",
        "      NEW metal1 ( 3227550 1554000 ) M2_M1",
    ),
    # Spacing DRC near x=1701, y=2396: shift the _0628 elbow 0.3 um right
    # and make both ends rectangular.
    (
        "      + ROUTED metal2 ( 1703000 2396200 0 ) ( * 2412400 )",
        "      + ROUTED metal2 ( 1703300 2396200 1000 ) ( * 2412400 )",
    ),
    (
        "      NEW metal2 ( 1703000 2412400 ) ( 1706250 * )",
        "      NEW metal2 ( 1703300 2412400 ) ( 1706250 * )",
    ),
    (
        "      NEW metal2 ( 1703000 2395950 ) ( 1733550 * )",
        "      NEW metal2 ( 1703300 2395950 ) ( 1733550 * )",
    ),
    (
        "      NEW metal2 ( 1703000 2395950 ) ( * 2396200 0 ) ;",
        "      NEW metal2 ( 1703300 2395950 ) ( * 2396200 1000 ) ;",
    ),
    # Spacing DRC at x=3227, y=1534: the routed U at x=3224.0 sits in a
    # 4.9 um corridor between ADNR00 M2 rectangles at x=3221.35 and 3226.25.
    # Center it at x=3223.8 (0.2 um left) for 1.45 um gaps on both sides.
    (
        "      NEW metal2 ( 3223350 1530150 ) ( 3224000 * )",
        "      NEW metal2 ( 3223350 1530150 ) ( 3223800 * )",
    ),
    (
        "      NEW metal2 ( 3224000 1530150 ) ( * 1539200 )",
        "      NEW metal2 ( 3223800 1530150 ) ( * 1539200 )",
    ),
    (
        "      NEW metal2 ( 3223350 1539200 ) ( 3224000 * )",
        "      NEW metal2 ( 3223350 1539200 ) ( 3223800 * )",
    ),
    # Spacing DRC at x=1701, y=2396: route _0627_ at x=1699.1 sits in the
    # same 4.9 um corridor between M2 rectangles at x=1696.45 and 1701.35.
    # Center it at x=1698.9 (0.2 um left) for 1.45 um gaps on both sides.
    (
        "      NEW metal2 ( 1698450 2401300 ) ( 1699100 * )",
        "      NEW metal2 ( 1698450 2401300 ) ( 1698900 * )",
    ),
    (
        "      NEW metal2 ( 1699100 2392250 ) ( * 2401300 )",
        "      NEW metal2 ( 1698900 2392250 ) ( * 2401300 )",
    ),
    (
        "      NEW metal2 ( 1698450 2392250 ) ( 1699100 * )",
        "      NEW metal2 ( 1698450 2392250 ) ( 1698900 * )",
    ),
    # Spacing DRC near x=1707, y=2045: lower the three M2 pieces of the
    # lower net by 0.2 um so the gap to the upper net becomes 1.45 um.
    (
        "      NEW metal2 ( 1702350 2044250 ) ( 1710150 * )\n"
        "      NEW metal2 ( 1710150 2033950 ) ( * 2044250 )",
        "      NEW metal2 ( 1702350 2044050 ) ( 1710150 * )\n"
        "      NEW metal2 ( 1710150 2033950 ) ( * 2044050 )",
    ),
    (
        "      NEW metal2 ( 1702350 2044250 ) ( * 2171900 )",
        "      NEW metal2 ( 1702350 2044050 ) ( * 2171900 )",
    ),
    # ---- 3 mm-frame routing fixes (new exact coordinates) ------------------
    # Tapered start of the M2 segment at x=625.95, y=1783.40.
    (
        "      NEW metal2 ( 625950 1783400 0 ) ( * 1794500 )",
        "      NEW metal2 ( 625950 1783400 1000 ) ( * 1794500 )",
    ),
    # Spacing near x=1787, y=973: shift one net's vertical pair 0.3 um right
    # so the gap to the neighbouring net becomes 1.55 um (min 1.4 um).
    (
        "      NEW metal2 ( 1788150 1023350 0 ) ( * 1061900 )",
        "      NEW metal2 ( 1788450 1023350 0 ) ( * 1061900 )",
    ),
    (
        "      NEW metal2 ( 1788150 1061900 ) ( 1789400 * )",
        "      NEW metal2 ( 1788450 1061900 ) ( 1789400 * )",
    ),
    (
        "      NEW metal2 ( 1776450 980500 ) ( 1788150 * )",
        "      NEW metal2 ( 1776450 980500 ) ( 1788450 * )",
    ),
    (
        "      NEW metal2 ( 1788150 980500 ) ( * 1023350 0 )",
        "      NEW metal2 ( 1788450 980500 ) ( * 1023350 0 )",
    ),
    # Also pull the neighbouring elbow 0.2 um left. Both gaps become 1.45 um:
    # 0.3 um was too much and opened a new 1.35 um gap on the left side.
    (
        "      NEW metal2 ( 1784250 973100 ) ( 1784900 * )",
        "      NEW metal2 ( 1784250 973100 ) ( 1784700 * )",
    ),
    (
        "      NEW metal2 ( 1784900 973100 ) ( * 980500 )",
        "      NEW metal2 ( 1784700 973100 ) ( * 980500 )",
    ),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", type=Path, required=True)
    ap.add_argument("--out", dest="out", type=Path, required=True)
    args = ap.parse_args()

    text = args.inp.read_text(errors="replace")
    applied = 0
    skipped = 0
    for old, new in REPLACEMENTS:
        count = text.count(old)
        if count == 1:
            text = text.replace(old, new)
            applied += 1
        elif count == 0:
            # Stale 4 mm coordinates after a frame/core change: harmless.
            skipped += 1
        else:
            raise SystemExit(
                f"expected at most one match, found {count}:\n{old}"
            )
    args.out.write_text(text)
    print(f"patched {applied} defect sites, skipped {skipped} stale sites -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
