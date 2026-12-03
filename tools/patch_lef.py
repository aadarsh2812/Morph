#!/usr/bin/env python3
"""patch_lef.py — add metal1 OBS over poly keepout to the CP8D cell LEF.

The router only sees metal1/metal2 (poly is MASTERSLICE in tech LEF), so it can
place an M2/M1 via on a metal1 landing pad that sits over poly.  The signoff
deck rule 9.4.1 (via-to-poly >= 1.0 um) then fails.  This script inserts metal1
obstructions covering poly grown by 1.0 um into each MACRO's OBS, which forces
the router to use the safe via locations that the cell designer provided.

Usage:
  python3 tools/patch_lef.py \
      --in  src/scl_cp8d/libs.ref/digital_cp8d/lef/core_cp8d.lef \
      --obs syn/libpatch/poly_obs.txt \
      --out src/core_cp8d_patched.lef
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def parse_obs(path: Path) -> dict[str, list[list[int]]]:
    cells: dict[str, list[list[int]]] = {}
    cur = None
    for line in path.read_text().splitlines():
        if line.startswith("CELL "):
            cur = line.split()[1]
            cells[cur] = []
        elif line.startswith("POLY ") and cur:
            vals = [int(v) for v in line.split()[1:]]
            cells[cur].append(vals)
        elif line == "ENDCELL":
            cur = None
    return cells


def fmt(v: int) -> str:
    return f"{v / 1000.0:.3f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", type=Path, required=True)
    ap.add_argument("--obs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    obs = parse_obs(args.obs)
    lines = args.inp.read_text().splitlines()
    out: list[str] = []

    i = 0
    n = len(lines)
    patched = 0
    while i < n:
        line = lines[i]
        m = re.match(r"\s*MACRO\s+(\S+)\s*$", line)
        if not m:
            out.append(line)
            i += 1
            continue
        name = m.group(1)
        # Collect the whole macro block.
        block = [line]
        i += 1
        while i < n:
            block.append(lines[i])
            if re.match(rf"\s*END\s+{re.escape(name)}\s*$", lines[i]):
                i += 1
                break
            i += 1

        polys = obs.get(name)
        if not polys:
            out.extend(block)
            continue

        poly_lines = []
        for pts in polys:
            poly_lines.append(
                "          POLYGON " + " ".join(fmt(v) for v in pts) + " ;"
            )

        # Find OBS and the first LAYER metal1 inside it.
        obs_idx = next((k for k, l in enumerate(block) if l.strip() == "OBS"), None)
        if obs_idx is None:
            end_idx = len(block) - 1
            insert = ["  OBS", "      LAYER metal1 ;"] + poly_lines + ["  END"]
            block[end_idx:end_idx] = insert
        else:
            m1_idx = None
            for k in range(obs_idx + 1, len(block)):
                if re.match(r"\s*LAYER\s+metal1\s*;", block[k]):
                    m1_idx = k
                    break
                if block[k].strip() == "END":
                    break
            if m1_idx is not None:
                block[m1_idx + 1:m1_idx + 1] = poly_lines
            else:
                block[obs_idx + 1:obs_idx + 1] = ["      LAYER metal1 ;"] + poly_lines
        patched += 1
        out.extend(block)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(out) + "\n")
    print(f"patched {patched} cells -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
