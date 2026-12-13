#!/usr/bin/env python3
"""verify_chip.py — check the selected chip GDS against the assembly pad map.

Run through KLayout's embedded Python:

    MORPH_VERIFY_GDS=... klayout -b -r scripts/12_physical_verification/verify_chip.py

Exit status is non-zero if any slot has the wrong cell, a used slot is
missing, or the instance count is unexpected. This is a structural check,
not DRC/LVS.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pya

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "11_chip_assembly"))

import padmap  # noqa: E402

CHIP_GDS = Path(os.environ["MORPH_VERIFY_GDS"])
LOGO_CELLS = {"OS_SCL_logo", "OS_SCL_logo$1"}


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    if not CHIP_GDS.exists():
        fail(f"chip GDS not found: {CHIP_GDS}")

    ly = pya.Layout()
    ly.read(str(CHIP_GDS))
    top = ly.top_cell()
    if top.name != os.environ["TOP_CELL"]:
        fail(f"unexpected GDS top cell: {top.name}")
    dbu = ly.dbu

    print(f"chip GDS : {CHIP_GDS}")
    print(f"top cell : {top.name}  bbox={top.bbox()}  dbu={dbu}")

    insts = list(top.each_inst())
    pad_cells = set(padmap.CDL_PINS)
    pads = [i for i in insts if i.cell.name in pad_cells]
    logos = [i for i in insts if i.cell.name in LOGO_CELLS]
    others = [i for i in insts if i.cell.name not in pad_cells and i.cell.name not in LOGO_CELLS]

    print(f"instances: {len(insts)} total, {len(pads)} pads, {len(logos)} logo, "
          f"{len(others)} other")
    for i in others:
        print(f"  other instance: {i.cell.name}")

    errors = 0
    m2_li = top.layout().find_layer(10, 0)
    strap_box = pya.Box(140000, 246000, 160000, 259000)
    top_m2_bboxes = (
        [sh.bbox() for sh in top.each_shape(m2_li) if sh.is_box() or sh.is_polygon() or sh.is_path()]
        if m2_li >= 0
        else []
    )

    # Every slot must exist at its origin with the expected cell.
    for s in padmap.all_slots():
        ex = round(s["x_um"] / dbu)
        ey = round(s["y_um"] / dbu)
        match = None
        for inst in pads:
            t = inst.trans
            if abs(t.disp.x - ex) <= 2 and abs(t.disp.y - ey) <= 2:
                match = inst
                break
        if match is None:
            print(f"FAIL {s['slot']:>3}: no instance at ({s['x_um']}, {s['y_um']}) um")
            errors += 1
            continue
        expected = s["cell"]
        if match.cell.name != expected:
            print(
                f"FAIL {s['slot']:>3}: expected {expected}, "
                f"found {match.cell.name}"
            )
            errors += 1
        if s["kind"] == "signal" and not s["used"] and s["cell"] in ("SPAD00", "ASPAD00"):
            tb = strap_box.transformed(match.trans)
            has_tie = any(
                bb.left <= tb.left and bb.right >= tb.right
                and bb.bottom <= tb.bottom and bb.top >= tb.top
                for bb in top_m2_bboxes
            )
            if not has_tie:
                print(f"FAIL {s['slot']:>3}: missing top-level M2 tie strap")
                errors += 1

    # Used pads should be unique cell/orientation-correct instances.
    used_cells = {s["cell"] for s in padmap.used_slots()}
    for name in sorted(used_cells):
        n = sum(1 for i in pads if i.cell.name == name)
        print(f"cell {name:8}: {n} instance(s)")

    # Cell inventory of the output layout.
    print("cells in output layout:")
    for c in sorted(ly.each_cell(), key=lambda c: c.name):
        if c.child_instances() == 0 and c.name not in LOGO_CELLS:
            continue
        print(f"  {c.name:12} insts={c.child_instances()}")

    expected_pads = len(padmap.all_slots())
    if len(pads) != expected_pads:
        print(f"FAIL: expected {expected_pads} pad instances, found {len(pads)}")
        errors += 1

    if errors:
        print(f"FAIL: {errors} structural error(s)")
        return 1

    print("PASS: pad frame structure matches padmap.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
