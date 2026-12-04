#!/usr/bin/env python3
"""gen_cdl.py — generate the chip-level CDL for morph_top LVS.

The pad map comes from tools/padmap.py, the same map used by build_chip.py.
This keeps the GDS and the LVS netlist consistent.

Outputs (all under padframe/ by default):
  morph_top_chip.cdl      chip-level subcircuit (self-contained includes)
  morph_top_core.cdl      copy of the post-P&R core CDL (or a placeholder)
  core_iolib_cp8d.cdl     copy of the PDK masters CDL
  morph_top_padmap.csv    human-readable pad map
  unused_pad_ties.txt     list of unused pads tied to GROUND

Usage:
  python3 tools/gen_cdl.py
  python3 tools/gen_cdl.py --core-cdl pnr/morph_top_core.cdl
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import padmap  # noqa: E402

PADFRAME_DIR = ROOT / "padframe"
# Use the authoritative PDK pad CDL unchanged.  Used signal pads include
# IPSH00 (Schmitt) for SCLK/RESET_N, SPAD00 for CS_N/MOSI, OTPD01 for MISO.
PAD_CDL_REL = "io_pad_cp8d.cdl"
MASTERS_NAME = "core_iolib_cp8d.cdl"
CORE_NAME = "morph_top_core.cdl"


def default_masters_cdl() -> Path | None:
    env = os.environ.get("CORE_CDL")
    if env and Path(env).exists():
        return Path(env)
    pdk = os.environ.get("CP8D_PDK_ROOT")
    if pdk:
        p = Path(pdk) / "libs.ref" / "digital_cp8d" / "cdl" / "core_iolib_cp8d.cdl"
        if p.exists():
            return p
    return None


def parse_subckt_ports(path: Path, name: str) -> list[str]:
    """Return the port list of .SUBCKT <name> in a CDL/SPICE file."""
    text = path.read_text(errors="replace")
    text = re.sub(r"\n\+\s*", " ", text)
    m = re.search(
        rf"^\.subckt\s+{re.escape(name)}\s+([^\n]+)$",
        text,
        re.IGNORECASE | re.MULTILINE,
    )
    if not m:
        raise ValueError(f".subckt {name} not found in {path}")
    return m.group(1).split()


def parse_subckt_names(path: Path) -> set[str]:
    """Return the upper-case names of all subcircuits defined in a CDL."""
    text = path.read_text(errors="replace")
    return {m.upper() for m in re.findall(r"^\.subckt\s+(\S+)", text, re.I | re.M)}


def write_filtered_masters(src: Path, skip: set[str], dst: Path) -> None:
    """Copy a masters CDL, dropping subcircuits already defined by the pad CDL.

    The PDK masters file contains both standard cells and pad cells.  The pad
    CDL is included separately, so including both files verbatim causes
    KLayout LVS to abort with "Redefinition of circuit ...".
    """
    out: list[str] = []
    skipping = False
    for line in src.read_text(errors="replace").splitlines():
        m = re.match(r"^\s*\.subckt\s+(\S+)", line, re.I)
        if m:
            skipping = m.group(1).upper() in skip
            if skipping:
                continue
        if skipping:
            if re.match(r"^\s*\.ends", line, re.I):
                skipping = False
            continue
        out.append(line)
    dst.write_text("\n".join(out) + "\n")


def core_net_map(port: str) -> str:
    """Map a core CDL port name to the chip-level net that drives it."""
    key = port.upper()
    if key in ("VDD", "VPWR", "VCC", "VDDA", "VDDD"):
        return "VDD"
    if key in ("GROUND", "GND", "VSS", "VGND", "VSSA", "VSSD"):
        return "GROUND"
    return f"{port}_CORE"


def write_core_stub(path: Path) -> None:
    path.write_text(
        ".SUBCKT morph_top SCLK CS_N MOSI MISO RESET_N VDD GROUND\n"
        "* ------------------------------------------------------------------\n"
        "* PLACEHOLDER core netlist. Run the P&R flow (07_routing.sh) and\n"
        "* 11_gds.sh to replace this with pnr/morph_top_core.cdl.\n"
        "* ------------------------------------------------------------------\n"
        ".ENDS\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--core-cdl", type=Path, default=None,
                    help="post-P&R core CDL (default: pnr/morph_top_core.cdl if present)")
    ap.add_argument("--masters-cdl", type=Path, default=None,
                    help="PDK std-cell masters CDL (default: $CORE_CDL)")
    ap.add_argument("--out", type=Path, default=PADFRAME_DIR / "morph_top_chip.cdl")
    args = ap.parse_args()

    out: Path = args.out
    out.parent.mkdir(parents=True, exist_ok=True)

    # --- core netlist -------------------------------------------------------
    core_cdl = args.core_cdl
    if core_cdl is None:
        candidate = ROOT / "pnr" / CORE_NAME
        core_cdl = candidate if candidate.exists() else None

    if core_cdl is None:
        stub = out.parent / CORE_NAME
        write_core_stub(stub)
        core_cdl = stub
        print(f"NOTE: no post-P&R core CDL found; wrote placeholder {stub}")

    # Copy the core netlist next to the chip CDL so the .include is a bare
    # filename (no spaces in the project path, no absolute paths).
    core_inc = out.parent / CORE_NAME
    if core_cdl.resolve() != core_inc.resolve():
        shutil.copy2(core_cdl, core_inc)

    # --- masters ------------------------------------------------------------
    masters = args.masters_cdl or default_masters_cdl()
    if masters is None or not masters.exists():
        raise SystemExit(
            "ERROR: masters CDL not found; set CORE_CDL or pass --masters-cdl"
        )
    masters_inc = out.parent / MASTERS_NAME
    pad_cdl_path = ROOT / "padframe" / PAD_CDL_REL
    write_filtered_masters(masters, parse_subckt_names(pad_cdl_path), masters_inc)

    core_ports = parse_subckt_ports(core_inc, "morph_top")

    # Unused signal pads: PADIN tied to GROUND for electrical safety; OUT1
    # (if present) left unconnected to avoid shorting the pad output driver.
    # They are NOT exposed as top-level subckt ports and their frame labels are
    # removed in GDS to avoid floating-port LVS mismatches.
    unused_slots = padmap.unused_signal_slots()
    unused_ports: list[str] = []
    unused_pad_nets: dict[str, tuple[str, str | None]] = {}
    for s in unused_slots:
        pad_n = padmap.frame_signal_number(s["side"], s["n"])
        pad_net = f"PAD{pad_n}"
        out_net = f"PAD{pad_n}_OUT" if "OUT1" in padmap.CDL_PINS[s["cell"]] else None
        unused_pad_nets[s["slot"]] = (pad_net, out_net)

    lines: list[str] = []
    lines.append("* morph_top_chip.cdl — generated by tools/gen_cdl.py")
    lines.append(f"* Generated: {datetime.now(timezone.utc).isoformat()}")
    lines.append("* Pad frame: SCL CP8D frame3mmx3mm.gds, 28 slots")
    lines.append("* Signal pads: SCLK(B5,IPSH00), RESET_N(B3,IPSH00), CS_N(B1,SPAD00), MOSI(R1,SPAD00), MISO(R4,OTPD01)")
    lines.append("* Unused signal pads: PADIN->GROUND, OUT1 left NC (no driver short)")
    lines.append("")
    subckt_ports = [
        "SCLK", "RESET_N", "CS_N", "MOSI", "MISO", *unused_ports, "VDD", "GROUND"
    ]
    # Chip-level subcircuit name must match the final GDS top cell name
    # (the Silicon number, e.g. OS0001) for LVS.
    chip_subckt = os.environ.get("SILICON_NO", "").strip() or "OS0001"
    lines.append(f".SUBCKT {chip_subckt} {' '.join(subckt_ports)}")
    lines.append("")
    lines.append(f".include {PAD_CDL_REL}")
    lines.append(f".include {MASTERS_NAME}")
    lines.append(f".include {CORE_NAME}")
    lines.append("")

    lines.append("* ------------------------------------------------------------------")
    lines.append("* Used signal pads")
    lines.append("* ------------------------------------------------------------------")
    for s in padmap.used_slots():
        pins = padmap.CDL_PINS[s["cell"]]
        external = s["signal"]
        internal = f"{s['core_port']}_CORE"
        nets = {
            "GROUND": "GROUND",
            "VDD": "VDD",
            "PADIN": external,
            "PAD": external,
            s["core_pin"]: internal,
        }
        ordered = [nets[p] for p in pins]
        lines.append(f"X{s['slot']:<4} {' '.join(ordered):<45} {s['cell']}")
    lines.append("")

    lines.append("* ------------------------------------------------------------------")
    lines.append("* Unused signal pads: PADIN tied to GROUND via TIEGND variant cell;")
    lines.append("* OUT1 (if present) left unconnected to avoid shorting driver.")
    lines.append("* ------------------------------------------------------------------")
    tie_pins = {
        "SPAD00_TIEGND": ["GROUND", "OUT1", "VDD"],
        "ASPAD00_TIEGND": ["GROUND", "VDD"],
    }
    for s in unused_slots:
        src = s["cell"]
        dst = f"{src}_TIEGND" if src in ("SPAD00", "ASPAD00") else src
        pins = tie_pins.get(dst, padmap.CDL_PINS[src])
        pad_n = padmap.frame_signal_number(s["side"], s["n"])
        nets = {"GROUND": "GROUND", "VDD": "VDD"}
        for p in pins:
            if p in nets:
                continue
            if p == "OUT1":
                nets[p] = f"NC_PAD{pad_n}_OUT1"
            else:
                nets[p] = "GROUND"
        ordered = [nets[p] for p in pins]
        lines.append(f"X{s['slot']:<4} {' '.join(ordered):<45} {dst}")
    lines.append("")

    lines.append("* ------------------------------------------------------------------")
    lines.append("* Power pads (frame positions unchanged)")
    lines.append("* ------------------------------------------------------------------")
    for s in padmap.power_slots():
        pins = padmap.CDL_PINS[s["cell"]]
        nets = {"VDD": "VDD", "GROUND": "GROUND"}
        ordered = [nets[p] for p in pins]
        lines.append(f"X{s['slot']:<4} {' '.join(ordered):<45} {s['cell']}")
    lines.append("")

    lines.append("* ------------------------------------------------------------------")
    lines.append("* Core")
    lines.append("* ------------------------------------------------------------------")
    core_nets = [core_net_map(p) for p in core_ports]
    lines.append(f"XCore {' '.join(core_nets)} morph_top")
    lines.append("")
    lines.append(".ENDS")
    lines.append("")

    out.write_text("\n".join(lines))
    print(f"wrote {out}")

    # Human-readable pad map.
    csv_path = out.parent / "morph_top_padmap.csv"
    with csv_path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["slot", "side", "n", "x_um", "y_um", "cell", "kind",
                    "used", "signal", "direction", "core_pin", "core_port", "tie"])
        for s in padmap.all_slots():
            w.writerow([s["slot"], s["side"], s["n"], f"{s['x_um']:.2f}",
                        f"{s['y_um']:.2f}", s["cell"], s["kind"],
                        int(s["used"]), s["signal"] or "", s["direction"] or "",
                        s["core_pin"] or "", s["core_port"] or "", s["tie"] or ""])
    print(f"wrote {csv_path}")

    # Unused-pad report: unused signal pads are tied to GROUND in the
    # generated CDL (and grounded in the assembled GDS).
    ties_path = out.parent / "unused_pad_ties.txt"
    with ties_path.open("w") as fh:
        fh.write("Unused signal pads: pad/core pins are tied to GROUND.\n")
        fh.write("Unused pad nets are tied to GROUND; frame labels are kept.\n\n")
        for s in unused_slots:
            pad_net, out_net = unused_pad_nets[s["slot"]]
            pins = pad_net if not out_net else f"{pad_net},{out_net}"
            fh.write(
                f"{s['slot']:>3}  {s['cell']:8}  {pins:20}  "
                f"origin=({s['x_um']:.2f},{s['y_um']:.2f}) um\n"
            )
    print(f"wrote {ties_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
