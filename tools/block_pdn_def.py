#!/usr/bin/env python3
"""Insert FIXED FILLER4 instances in a PDN DEF over vertical metal2 PDN stripes.

OpenROAD's detailed_placement (OpenDP) ignores dbBlockage regions for standard
cells, allowing cells to slide back under vertical VDD/GROUND metal2 straps and
cause stuck metal2 shorts/spacing violations. Placing aligned FIXED FILLER4
cells across those stripe columns physically blocks global_placement,
detailed_placement, and CTS from placing standard cells over the straps while
preserving continuous NWELL and VDD/GROUND metal1 followpins.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROW_RE = re.compile(
    r"^\s*ROW\s+(\S+)\s+\S+\s+(-?\d+)\s+(-?\d+)\s+(\S+)\s+"
    r"DO\s+(\d+)\s+BY\s+\d+\s+STEP\s+(\d+)\s+\d+\s*;"
)
COMP_HDR_RE = re.compile(r"^(\s*COMPONENTS\s+)(\d+)(\s*;.*)$")
STRIPE_SEG_RE = re.compile(
    r"\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)"
)


def parse_vertical_metal2_stripes(def_text: str) -> list[int]:
    """Return sorted unique X coordinates (DBU) of vertical metal2 PDN stripes."""
    xs: set[int] = set()
    in_special = False
    for line in def_text.splitlines():
        s = line.strip()
        if s.startswith("SPECIALNETS "):
            in_special = True
            continue
        if in_special and s == "END SPECIALNETS":
            break
        if in_special and "metal2" in s and "SHAPE STRIPE" in s:
            for m in STRIPE_SEG_RE.finditer(s):
                x1, y1, x2, y2 = (int(v) for v in m.groups())
                if x1 == x2 and y1 != y2:
                    xs.add(x1)
    return sorted(xs)


def insert_fixed_fillers(def_text: str, filler_master: str = "FILLER4",
                         filler_width_dbu: int = 15600) -> tuple[str, int, int]:
    """Insert FIXED filler instances covering each vertical metal2 PDN stripe."""
    stripes = parse_vertical_metal2_stripes(def_text)
    if not stripes:
        raise ValueError("No vertical metal2 SHAPE STRIPE segments found in SPECIALNETS")

    rows: list[tuple[str, int, int, str, int, int]] = []
    for line in def_text.splitlines():
        m = ROW_RE.match(line)
        if m:
            rname, x0, y0, orient, nx, step_x = m.groups()
            rows.append((rname, int(x0), int(y0), orient, int(nx), int(step_x)))
    if not rows:
        raise ValueError("No active ROW statements found in DEF")

    filler_lines: list[str] = []
    for r_idx, (_rname, x0, y0, orient, nx, step_x) in enumerate(rows):
        row_end = x0 + nx * step_x
        for s_idx, sx in enumerate(stripes):
            # Place FILLER4 (4 sites = 15.6 um) covering [sx - 5.85 um, sx + 9.75 um]
            # on exact site boundaries (4.6 um left / 8.5 um right margin from 2.5 um stripe).
            site_idx = round((sx - 5850 - x0) / step_x)
            bx = x0 + site_idx * step_x
            if bx < x0 or bx + filler_width_dbu > row_end:
                continue
            inst = f"FILLER_PDN_{s_idx}_{r_idx}"
            filler_lines.append(
                f"    - {inst} {filler_master} + SOURCE DIST + FIXED ( {bx} {y0} ) {orient} ;\n"
            )

    added = len(filler_lines)
    if added == 0:
        raise ValueError("Computed 0 filler blocker instances")

    out_lines: list[str] = []
    updated_hdr = False
    inserted = False
    for line in def_text.splitlines(keepends=True):
        if not updated_hdr:
            hm = COMP_HDR_RE.match(line.rstrip("\r\n"))
            if hm:
                prefix, count_str, suffix = hm.groups()
                new_count = int(count_str) + added
                nl = "\n" if line.endswith("\n") else ""
                line = f"{prefix}{new_count}{suffix}{nl}"
                updated_hdr = True
        if not inserted and line.strip() == "END COMPONENTS":
            out_lines.extend(filler_lines)
            inserted = True
        out_lines.append(line)

    if not (updated_hdr and inserted):
        raise ValueError("Could not locate COMPONENTS section in DEF")

    return "".join(out_lines), len(stripes), added


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-def", type=Path, required=True)
    ap.add_argument("--out-def", type=Path, required=True)
    args = ap.parse_args()

    text = args.in_def.read_text()
    out_text, n_stripes, n_added = insert_fixed_fillers(text)
    args.out_def.parent.mkdir(parents=True, exist_ok=True)
    args.out_def.write_text(out_text)
    print(
        f"STAGE_INFO blocked {n_stripes} vertical metal2 PDN stripes with "
        f"{n_added} FIXED FILLER4 instances -> {args.out_def}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
