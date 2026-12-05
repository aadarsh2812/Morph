#!/usr/bin/env python3
"""build_chip.py — assemble morph_top_chip.gds from the 3 mm frame.

Run through KLayout's embedded Python:

    bash scripts/build_chip.sh

Environment variables:
    MORPH_FRAME_GDS   input frame GDS (default: the extracted PDK frame)
    MORPH_PAD_GDS     pad cell GDS   (default: the extracted PDK pad library)
    MORPH_OUT_GDS     output GDS     (default: padframe/morph_top_chip.gds)
    MORPH_CORE_GDS    optional post-P&R core GDS inserted at (0,0)

The pad map is imported from tools/padmap.py, the same map used by gen_cdl.py.
Only the five used signal slots are re-populated; the 19 unused signal pads
keep the frame's default input pad and are tied to GROUND in the chip CDL
(see padframe/unused_pad_ties.txt).
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pya

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import padmap  # noqa: E402

PADFRAME_DIR = ROOT / "padframe"
FRAME_GDS = Path(os.environ.get(
    "MORPH_FRAME_GDS",
    str(PADFRAME_DIR / "db" / "Padframe_database" / "pad_frame_gds" / "frame3mmx3mm.gds"),
))
PAD_GDS = Path(os.environ.get(
    "MORPH_PAD_GDS",
    str(PADFRAME_DIR / "db" / "Padframe_database" / "klayout" / "gds" / "io_pad_cp8d.gds"),
))
OUT_GDS = Path(os.environ.get("MORPH_OUT_GDS", str(PADFRAME_DIR / "morph_top_chip.gds")))
CORE_GDS = os.environ.get("MORPH_CORE_GDS", "").strip()


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    for path in (FRAME_GDS, PAD_GDS):
        if not path.exists():
            fail(f"required GDS not found: {path}")

    ly = pya.Layout()
    ly.read(str(FRAME_GDS))
    frame_top = ly.top_cell()
    # Align the GDS top cell with the chip-level CDL subcircuit so DRC/LVS
    # and the assembled netlist all use the same name.
    ly.rename_cell(frame_top.cell_index(), "morph_top_chip")
    frame_top = ly.top_cell()
    dbu = ly.dbu
    print(f"frame      : {FRAME_GDS}")
    print(f"top cell   : {frame_top.name}  bbox={frame_top.bbox()}  dbu={dbu}")

    pads_ly = pya.Layout()
    pads_ly.read(str(PAD_GDS))

    # Copy the replacement pad cells that the frame does not already contain.
    for s in padmap.used_slots():
        name = s["cell"]
        if name == s["default_cell"]:
            continue
        if not ly.has_cell(name):
            dst = ly.create_cell(name)
            dst.copy_tree(pads_ly.cell(name))
            print(f"copied cell: {name}")

    # Snapshot instances before deleting any of them.
    instances = list(frame_top.each_inst())
    replacements = []

    for s in padmap.used_slots():
        if s["cell"] == s["default_cell"]:
            print(f"keep   {s['slot']:>3}: default {s['default_cell']} already correct")
            continue

        ex = round(s["x_um"] / dbu)
        ey = round(s["y_um"] / dbu)
        match = None
        for inst in instances:
            t = inst.trans
            if abs(t.disp.x - ex) <= 2 and abs(t.disp.y - ey) <= 2:
                match = inst
                break

        if match is None:
            fail(f"{s['slot']}: no frame instance at ({s['x_um']}, {s['y_um']}) um")

        old_name = match.cell.name
        if old_name != s["default_cell"]:
            fail(
                f"{s['slot']}: expected default {s['default_cell']} at "
                f"({s['x_um']}, {s['y_um']}), found {old_name}"
            )

        trans = match.trans
        match.delete()
        frame_top.insert(
            pya.CellInstArray(ly.cell(s["cell"]).cell_index(), trans)
        )
        replacements.append((s["slot"], old_name, s["cell"]))
        print(f"replace {s['slot']:>3}: {old_name} -> {s['cell']}  ({s['signal']})")

    # Replace unused signal pads with GROUND-tied variants.  PADIN is strapped
    # to GROUND inside the variant cell and its PADIN label removed so the pin
    # is not exposed.  OUT1 (if present) remains an unconnected output pin.
    def make_tie_gnd_variant(src_name: str, dst_name: str) -> None:
        if ly.has_cell(dst_name):
            return
        src = ly.cell(src_name)
        if src is None:
            fail(f"missing pad cell for tie variant: {src_name}")
        dst = ly.create_cell(dst_name)
        dst.copy_tree(src)
        m2 = ly.layer(10, 0)
        lab = ly.layer(10, 7)
        strap = pya.Box(140000, 249000, 160000, 256350)
        dst.shapes(m2).insert(strap)
        for sh in list(dst.each_shape(lab)):
            if sh.is_text() and sh.text.string == "PADIN":
                dst.shapes(lab).erase(sh)
        print(f"created tie variant: {dst_name}")

    unused_slots = padmap.unused_signal_slots()
    unused_by_xy = {(round(s["x_um"] / dbu), round(s["y_um"] / dbu)): s for s in unused_slots}
    for inst in list(frame_top.each_inst()):
        key = (inst.trans.disp.x, inst.trans.disp.y)
        s = unused_by_xy.get(key)
        if s is None:
            continue
        src_name = s["default_cell"]
        if src_name not in ("SPAD00", "ASPAD00"):
            continue
        dst_name = f"{src_name}_TIEGND"
        make_tie_gnd_variant(src_name, dst_name)
        trans = inst.trans
        inst.delete()
        frame_top.insert(pya.CellInstArray(ly.cell(dst_name).cell_index(), trans))
        replacements.append((s["slot"], src_name, dst_name))
        print(f"replace {s['slot']:>3}: {src_name} -> {dst_name}  (unused, PADIN->GROUND)")

    # Optional core GDS, placed at (0,0); the core uses absolute die coords.
    core_name = None
    if CORE_GDS:
        core_path = Path(CORE_GDS)
        if not core_path.exists():
            fail(f"MORPH_CORE_GDS not found: {core_path}")
        core_ly = pya.Layout()
        core_ly.read(str(core_path))
        core_top = core_ly.top_cell()
        core_name = core_top.name
        if not ly.has_cell(core_name):
            dst = ly.create_cell(core_name)
            dst.copy_tree(core_top)
        frame_top.insert(pya.CellInstArray(ly.cell(core_name).cell_index(), pya.Trans()))
        print(f"inserted core: {core_name} from {core_path} at (0,0)")

    # ------------------------------------------------------------------
    # Connect the inserted core to the pad frame.  The routed core was
    # assembled with pins at the core boundary, while the pads' core-side
    # pins sit near the die edge, so explicit top-level wiring is required.
    # ------------------------------------------------------------------
    if CORE_GDS:
        def add_box(layer, datatype, x1, y1, x2, y2):
            li = ly.find_layer(layer, datatype)
            frame_top.shapes(li).insert(pya.Box(x1, y1, x2, y2))

        def add_text(layer, datatype, text, x, y):
            li = ly.find_layer(layer, datatype)
            t = pya.Text(text, pya.Trans(x, y))
            t.size = 1000
            frame_top.shapes(li).insert(t)

        def add_via(x, y):
            add_box(8, 0, x - 1250, y - 1250, x + 1250, y + 1250)
            add_box(10, 0, x - 1250, y - 1250, x + 1250, y + 1250)
            add_box(9, 0, x - 750, y - 750, x + 750, y + 750)

        # Bottom-edge pads: pad OUT1 is M2, core pin is M1 -> M2 wire + via.
        # SPAD00 OUT1 centre ~169.65 um from origin; IPSH00 OUT1 centre ~224.15 um.
        # CS_N uses SPAD00 (B1, origin 350.95 um) -> pad OUT1 at ~520.6 um.
        # RESET_N uses IPSH00 (B3, origin 1050.95 um) -> pad OUT1 at ~1275.1 um.
        # SCLK uses IPSH00 (B5, origin 1750.95 um) -> pad OUT1 at ~1975.1 um.
        for sig, px, cx in (
            ("CS_N", 520600, 575100),          # SPAD00, pad OUT1 at ~520.6 um
            ("RESET_N", 1275100, 1275100),     # IPSH00, pad OUT1 at ~1275.1 um
            ("SCLK", 1975100, 1920600),        # IPSH00, pad OUT1 at ~1975.1 um
        ):
            if sig == "RESET_N":
                # The core RESET_N pin sits immediately beside internal net
                # _1099_ (M2 x=1272.35..1274.35, y=494.8..523.55 um).  The
                # straight 2 um wire + via at x=1275.1 overlapped that net and
                # produced an extra LVS pin on morph_top.  Jog right below
                # y=494.8 and land the via at x=1277.7 so the M2 stays >=2 um
                # away from _1099_ while still hitting the RESET_N M1 pin.
                vx = 1277100
                # Jog below the core pin stubs (core GDS starts at y=335.45)
                # so the horizontal segment cannot touch other core pins.
                add_box(10, 0, px - 1000, 304900, px + 1000, 321000)
                add_box(10, 0, px - 1000, 319000, vx + 1000, 321000)
                add_box(10, 0, vx - 1000, 319000, vx + 1000, 501250)
                add_via(vx, 500000)
            elif px != cx:
                if px < cx:
                    # pad pin left of core pin: jog right
                    add_box(10, 0, px - 1000, 304900, px + 1000, 321000)
                    add_box(10, 0, px - 1000, 319000, cx + 1000, 321000)
                    add_box(10, 0, cx - 1000, 319000, cx + 1000, 501250)
                else:
                    # pad pin right of core pin: jog left
                    add_box(10, 0, px - 1000, 304900, px + 1000, 321000)
                    add_box(10, 0, cx - 1000, 319000, px + 1000, 321000)
                    add_box(10, 0, cx - 1000, 319000, cx + 1000, 501250)
                add_via(cx, 500000)
            else:
                add_box(10, 0, cx - 1000, 304900, cx + 1000, 501250)
                add_via(cx, 500000)

        # Right-edge pads: a straight M2 wire would cross both vertical M2
        # power buses at x=2528.3..2558.3 and x=2561.3..2591.3 um and short
        # MOSI/MISO to GROUND/VDD.  Bridge over them on M1 instead:
        # M2 stub -> via -> M1 -> via -> M2 stub.  All x values are the 4 mm
        # coordinates shifted by -1000 um for the 3 mm frame.
        #
        # MISO is special: its pin y=1573.65 um lands directly on a horizontal
        # M1 PDN followpin (1568.2..1575.2 um), so a bridge at that y would
        # short MISO to GROUND.  Lift only the M1 span into the clear gap
        # 1575.2..1593.55 um and use short M2 risers at x=2515/2605 um.
        def bridge_right_signal(
            core_y: int,
            pad_y: int | None = None,
            m1_y: int | None = None,
        ) -> None:
            pad_y = core_y if pad_y is None else pad_y
            m1_y = core_y if m1_y is None else m1_y
            # 2.5 um-wide stubs match the vias/risers; a 2 um stub meeting a
            # 2.5 um riser leaves tapered sub-2 um corners in the merged M2.
            add_box(10, 0, 2499000, core_y - 1250, 2515000, core_y + 1250)
            add_box(10, 0, 2605000, pad_y - 1250, 2695100, pad_y + 1250)
            # Match the via width (2.5 um) and start each riser *below* its
            # pin stub.  A riser that begins inside the stub leaves a
            # diagonal 1.25 um notch at the corner, which signoff DRC
            # reports as a sub-2 um M2 neck.
            if core_y != m1_y:
                riser_lo = min(core_y, m1_y) - 2000
                riser_hi = max(core_y, m1_y)
                add_box(10, 0, 2513750, riser_lo, 2516250, riser_hi)
            if pad_y != m1_y:
                riser_lo = min(pad_y, m1_y) - 2000
                riser_hi = max(pad_y, m1_y)
                add_box(10, 0, 2603750, riser_lo, 2606250, riser_hi)
            add_via(2515000, m1_y)
            add_box(8, 0, 2515000, m1_y - 1000, 2605000, m1_y + 1000)
            add_via(2605000, m1_y)

        # MOSI: core pin stays at y=575.1 um, SPAD00 pad pin is at y=520.625.
        bridge_right_signal(575100, pad_y=520625, m1_y=575100)  # MOSI (PAD8)
        # The MISO pad (PAD10) IN1 neck is y=1572.65..1575.15 um, so centre
        # the pin stubs at y=1573.65 um; the M1 span crosses at y=1583.65 um.
        bridge_right_signal(1573650, m1_y=1583650)  # MISO

        # Re-label the frame's PAD1..PAD32 / PADn_OUT texts to match the
        # chip CDL.  Used pads take the signal name (core side gets _CORE).
        # Unused signal pad labels are removed so they do not create floating
        # top-level LVS ports; unused pads remain physically present in the frame.
        used_pad_nos = {padmap.frame_signal_number(s["side"], s["n"]) for s in padmap.used_slots()}
        pad_label_map = {
            "PAD1": "CS_N",
            "PAD3": "RESET_N",
            "PAD5": "SCLK",
            "PAD8": "MOSI",
            "PAD10": "MISO",
            "PAD3_OUT": "RESET_N_CORE",
            "PAD5_OUT": "SCLK_CORE",
        }
        label_li = ly.find_layer(10, 7)
        renamed = 0
        deleted = 0
        for sh in list(frame_top.each_shape(label_li)):
            if not sh.is_text():
                continue
            old = sh.text.string
            if old in pad_label_map:
                new = pad_label_map[old]
                if new != old:
                    t = sh.text
                    t.string = new
                    sh.text = t
                    renamed += 1
            elif old == "PAD10_OUT" or old == "PAD8_OUT":
                # Remove stray/duplicate core-side labels. OTPD01 IN1 label
                # serves MISO; MOSI core connection is verified by physical wiring.
                frame_top.shapes(label_li).erase(sh)
                deleted += 1
            else:
                m = re.match(r"^PAD(\d+)(_OUT)?$", old)
                if m and int(m.group(1)) not in used_pad_nos:
                    frame_top.shapes(label_li).erase(sh)
                    deleted += 1
        print(f"renamed {renamed} pad labels, deleted {deleted} stray/unused labels")

        # Tie the core VDD rail to the frame's M1 VDD ring.  The core GND
        # rail is already connected to the frame's M2 GROUND ring through
        # the vias in the routed core; do NOT add an M1 GND tie here, since
        # the M1 frame ring is VDD and would short the two supplies.
        # Overlap the core-side VDD rail by ~20 um on each side; a butt joint
        # at the old x=410.1 / 2591.3 edges produced a zero-width M1 neck.
        add_box(8, 0, 304800, 1499150, 430100, 1506150)    # VDD left
        add_box(8, 0, 2571300, 1499150, 2695255, 1506150)  # VDD right
        print("wired pad pins and core VDD rail to frame")

    # ------------------------------------------------------------------
    # Silicon number block insertion + final naming.
    # The foundry-issued Silicon number block lives at src/OS0001.gds (top
    # cell holds the number graphic, e.g. OS0001).  Insert it into the chip
    # and rename the final top cell to the exact Silicon number string.
    # Final naming per SCL tapeout audit:
    #   top cell = SILICON_NO (e.g. OS0001)
    #   GDS filename = <SILICON>_<DESIGN>_<DDMMYYYY>_<VERSION>.gds
    # Final GDS filename target: OS0001_morph_top_30112026_v0.gds
    # Final DRC report name:    OS0001_morph_top_30112026_v0_drc.txt
    # ------------------------------------------------------------------
    silicon_gds = Path(os.environ.get("MORPH_SILICON_GDS", str(ROOT / "src" / "OS0001.gds")))
    silicon_no = os.environ.get("SILICON_NO", "OS0001").strip() or "OS0001"
    if silicon_gds.exists():
        sil_ly = pya.Layout()
        sil_ly.read(str(silicon_gds))
        sil_top = sil_ly.top_cell()
        sil_cell_name = os.environ.get("SILICON_CELL", sil_top.name).strip() or sil_top.name
        # Insert under a unique sub-cell name, then rename the top cell to the
        # Silicon number.  Using a temp/u-named subcell avoids a name clash with
        # the final top-cell rename (two cells named OS0001 cannot be written).
        sil_sub_name = f"SILICON_BLOCK_{silicon_no}"

        # ------------------------------------------------------------------
        # Place the SCL logo + Silicon-number block at the bottom-left corner
        # of the die (SCL tapeout rule: silicon number block at bottom-left).
        # TRANSLATION ONLY: both marks keep their exact 1:1 designed geometry
        # and relative arrangement.
        #   silicon 270x60 um at rel (0,0), SCL logo 50x65 um at rel (225,60)
        #   => combined footprint 275x125 um
        # The die edge has a ~48 um frame metal band.  (10,10) put the digits
        # on that band, so the block is moved to the first clear bottom-left
        # pocket at (60,150): 60 um from the left frame edge, 150 um above the
        # bottom edge, clear of the bottom pad row and core.  Override with
        # MORPH_MARK_X_UM / MORPH_MARK_Y_UM if the die floorplan changes.
        # ------------------------------------------------------------------
        mark_tx = float(os.environ.get("MORPH_MARK_X_UM", "60"))
        mark_ty = float(os.environ.get("MORPH_MARK_Y_UM", "150"))
        mark_vec = pya.Vector(round(mark_tx / dbu), round(mark_ty / dbu))

        # The SCL logo is shipped inside the frame GDS; translate its instance
        # by the same offset so the relative arrangement is preserved.
        logo_cells = {"OS_SCL_logo", "OS_SCL_logo$1"}
        moved_logo = 0
        for inst in list(frame_top.each_inst()):
            if inst.cell.name in logo_cells:
                t = inst.trans
                inst.trans = pya.Trans(t.rot, t.is_mirror(), t.disp + mark_vec)
                moved_logo += 1
                print(f"moved logo {inst.cell.name} -> {inst.trans}")
        if moved_logo == 0:
            fail("SCL logo instance not found in frame GDS")

        if not ly.has_cell(sil_sub_name):
            dst = ly.create_cell(sil_sub_name)
            dst.copy_tree(sil_top)
        frame_top.insert(
            pya.CellInstArray(
                ly.cell(sil_sub_name).cell_index(),
                pya.Trans(0, False, mark_vec),
            )
        )
        print(f"placed marks at ({mark_tx}, {mark_ty}) um (translation only)")
        frame_top.name = silicon_no
        print(f"inserted silicon number block: {silicon_gds} (cell {sil_cell_name})")
        print(f"renamed final top cell to: {silicon_no}")
    else:
        print(f"WARN: silicon number GDS not found: {silicon_gds}")

    OUT_GDS.parent.mkdir(parents=True, exist_ok=True)
    ly.write(str(OUT_GDS))
    print(f"wrote      : {OUT_GDS}")

    unused = padmap.unused_signal_slots()
    print(f"used signal pads  : {len(padmap.used_slots())}")
    print(f"unused signal pads: {len(unused)} (tied to GROUND)")
    print(f"power pads        : {len(padmap.power_slots())}")
    if unused:
        print("Unused pad ports  : see padframe/unused_pad_ties.txt")
    if core_name is None:
        print("core GDS          : not inserted (set MORPH_CORE_GDS after P&R)")

    manifest = PADFRAME_DIR / "morph_top_chip_manifest.txt"
    with manifest.open("w") as fh:
        fh.write("morph_top_chip.gds assembly manifest\n")
        fh.write(f"frame: {FRAME_GDS}\n")
        fh.write(f"pad library: {PAD_GDS}\n")
        fh.write(f"output: {OUT_GDS}\n")
        fh.write(f"core: {CORE_GDS or '(none)'}\n\n")
        fh.write("Signal pad replacements:\n")
        for slot, old, new in replacements:
            fh.write(f"  {slot:>3}: {old} -> {new}\n")
        fh.write("\nUsed signal pads:\n")
        for s in padmap.used_slots():
            fh.write(
                f"  {s['slot']:>3} {s['cell']:8} {s['signal']:8} "
                f"{s['direction']:3} {s['core_pin']} -> {s['core_port']}\n"
            )
        fh.write("\nUnused signal pads (tied to GROUND):\n")
        for s in unused:
            pin = "OUT1" if s["cell"] == "SPAD00" else "PADIN"
            fh.write(f"  {s['slot']:>3} {s['cell']:8} {pin} -> GROUND\n")
    print(f"manifest  : {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
