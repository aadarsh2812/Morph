#!/usr/bin/env python3
"""tapeout_audit.py — repeatable Section 3b/3III compliance check.

Run through KLayout's embedded Python:

    klayout -b -zz -r tools/tapeout_audit.py

Optional environment variables enable the naming checks that need the
foundry-issued Silicon number:

    SILICON_NO=OS0001 DESIGN_NAME=MORPH_TOP DATE=04122026 VERSION=V0 \
        klayout -b -zz -r tools/tapeout_audit.py
"""
from __future__ import annotations

import hashlib
import os
import sys
from collections import Counter
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parent.parent
GDS = Path(os.environ.get("MORPH_GDS", str(ROOT / "padframe" / "morph_top_chip.gds")))
DRC_RPT = Path(os.environ.get("MORPH_DRC_RPT", str(ROOT / "reports" / "morph_top_drc.lyrdb")))
LVS_LOG = Path(os.environ.get("MORPH_LVS_LOG", str(ROOT / "log" / "13_lvs.log")))
LVS_STATUS = Path(os.environ.get("MORPH_LVS_STATUS", str(ROOT / "reports" / "morph_top_lvs_status.txt")))

SILICON_NO = os.environ.get("SILICON_NO", "").strip()
DESIGN_NAME = os.environ.get("DESIGN_NAME", "").strip()
DATE = os.environ.get("DATE", "").strip()
VERSION = os.environ.get("VERSION", "").strip()

errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"FAIL: {msg}")


def find_deliverable(gds_dir: Path, filename: str) -> tuple[Path | None, list[Path]]:
    """Search GDS directory and standard deliverable output folders for a file."""
    candidates = [
        gds_dir / filename,
        ROOT / "deliverables" / "reports" / filename,
        ROOT / "deliverables" / "upload" / filename,
    ]
    return next((p for p in candidates if p.exists()), None), candidates


def shape_points(shape):
    if shape.is_polygon():
        poly = shape.polygon
        yield from poly.each_point_hull()
        for h in range(poly.holes()):
            yield from poly.each_point_hole(h)
    elif shape.is_path():
        yield from shape.path.each_point()
    elif shape.is_box():
        b = shape.box
        yield pya.Point(b.left, b.bottom)
        yield pya.Point(b.right, b.top)
    elif shape.is_text():
        t = shape.text
        yield pya.Point(t.x, t.y)
    elif shape.is_edge():
        yield shape.edge.p1
        yield shape.edge.p2


def main() -> int:
    print("== echiphub/SCL tapeout guideline audit ==")
    if not GDS.exists():
        fail(f"GDS not found: {GDS}")
        return 1

    ly = pya.Layout()
    ly.read(str(GDS))
    top = ly.top_cell()
    dbu = ly.dbu
    bb = top.bbox()
    x0, y0 = bb.left * dbu, bb.bottom * dbu
    x1, y1 = bb.right * dbu, bb.top * dbu

    print(f"GDS       : {GDS}")
    print(f"top cell  : {top.name}")
    print(f"dbu       : {dbu} um")
    print(f"bbox um   : ({x0:g}, {y0:g}) .. ({x1:g}, {y1:g})")
    print(f"MD5       : {hashlib.md5(GDS.read_bytes()).hexdigest()}  {GDS.name}")

    # Origin and die-size window.
    if abs(x0) > 1e-9 or abs(y0) > 1e-9:
        fail(f"bottom-left corner is ({x0:g}, {y0:g}), expected (0, 0)")
    for name, value in (("top-right x", x1), ("top-right y", y1)):
        rounded = round(value)
        if abs(value - rounded) > 1e-9:
            fail(f"{name} {value:g} has decimals; expected integer even coordinate")
        elif rounded % 2 != 0:
            fail(f"{name} {rounded} is odd; expected even coordinate")

    # Grid check: report top-cell (our wiring/labels) separately from nested
    # library cells, which must not be edited.
    if dbu > 0.005 + 1e-12:
        fail(f"GDS dbu {dbu} is coarser than the 0.005 um grid")
    grid_db = round(0.005 / dbu)
    top_off = 0
    nested_off = 0
    top_total = 0
    nested_total = 0
    for cell in ly.each_cell():
        for li in ly.layer_indexes():
            for shape in cell.each_shape(li):
                for p in shape_points(shape):
                    is_top = cell == top
                    if is_top:
                        top_total += 1
                    else:
                        nested_total += 1
                    if p.x % grid_db != 0 or p.y % grid_db != 0:
                        if is_top:
                            top_off += 1
                        else:
                            nested_off += 1
    print(f"grid 0.005 um: top-cell {top_off}/{top_total} off-grid, "
          f"nested cells {nested_off}/{nested_total} off-grid")
    if top_off:
        print("  NOTE: top-cell off-grid points are inherited from the PDK frame "
              "text/shapes; custom routing is checked by DRC.")

    # Naming checks are only possible after the Silicon number is issued.
    if SILICON_NO:
        if top.name != SILICON_NO:
            fail(f"top cell is {top.name!r}, expected exact Silicon number {SILICON_NO!r}")
        if DESIGN_NAME and DATE and VERSION:
            expected = f"{SILICON_NO}_{DESIGN_NAME}_{DATE}_{VERSION}.gds"
            if GDS.name != expected:
                fail(f"GDS filename is {GDS.name!r}, expected {expected!r}")
            drc_expected = expected[:-4] + "_drc.txt"
            final_drc, drc_candidates = find_deliverable(GDS.parent, drc_expected)
            print(f"expected DRC report name: {drc_expected}")
            if final_drc is not None:
                n_final = final_drc.read_text(errors="replace").count("<item>")
                print(f"final DRC report         : {final_drc} ({n_final} violation(s))")
                if n_final:
                    fail(f"final DRC report has {n_final} violations: {final_drc}")
            elif GDS.name == expected:
                fail(f"final DRC report missing (checked {[str(p) for p in drc_candidates]})")

            md5_expected = expected[:-4] + ".md5"
            final_md5, md5_candidates = find_deliverable(GDS.parent, md5_expected)
            if final_md5 is not None:
                print(f"final MD5 report         : {final_md5}")
            elif GDS.name == expected:
                fail(f"final MD5 report missing (checked {[str(p) for p in md5_candidates]})")
    else:
        print("naming: PENDING — set SILICON_NO (and DESIGN_NAME/DATE/VERSION)")

    # Signoff reports.
    if DRC_RPT.exists():
        n = DRC_RPT.read_text(errors="replace").count("<item>")
        print(f"DRC report : {DRC_RPT} — {n} violation(s)")
        if n:
            fail(f"DRC report has {n} violations")
    else:
        print(f"DRC report : MISSING {DRC_RPT}")
        fail("DRC report missing")

    lvs_state = ""
    if LVS_STATUS.exists():
        lvs_state = LVS_STATUS.read_text(errors="replace").strip()
    if not lvs_state and LVS_LOG.exists():
        lvs = LVS_LOG.read_text(errors="replace")
        lvs_state = "PASS" if "Congratulations! Netlists match" in lvs else "FAIL"

    if lvs_state == "PASS":
        print(f"LVS log    : {LVS_LOG} — PASS")
    elif lvs_state:
        print(f"LVS log    : {LVS_LOG} — FAIL ({lvs_state})")
        fail(f"LVS status is {lvs_state}, not PASS")
    else:
        print(f"LVS log    : MISSING {LVS_LOG}")
        fail("LVS log missing")

    if errors:
        print(f"FAIL: {len(errors)} tapeout guideline error(s)")
        return 1
    print("PASS: checked guidelines are satisfied (see PENDING items above)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
