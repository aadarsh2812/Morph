#!/usr/bin/env python3
"""patch_pad_cdl.py — patch PDK pad CDL for LVS.

1. Add missing isolated n-well diode to IPSH00 (extracted in GDS, absent in PDK CDL).
2. Append SPAD00_TIEGND / ASPAD00_TIEGND variants for unused pads: PADIN is
   physically strapped to GROUND in the assembled GDS, so PADIN is removed from
   the subckt pin list and internal PADIN nodes become GROUND.

The original PDK file is never modified.
"""

from __future__ import annotations

import argparse
from pathlib import Path

MARKER = "IPSH00_NWELL_ISO"
DIODE = "D13 GROUND IPSH00_NWELL_ISO DNWELLPSUB  AREA=6.034e-11"

SPAD00_TIEGND = """\
*
* Variant: PADIN physically strapped to GROUND in assembled chip GDS.
.subckt SPAD00_TIEGND GROUND OUT1 VDD
XR1 GROUND OUT1 RNW W=45u L=14.5u
D1 GROUND GROUND DNWELLPSUB  AREA=0.165684
D2 GROUND VDD DPDIFFNWELL  AREA=0.011189
D3 OUT1 VDD DPDIFFNWELL  AREA=0.00322491
D4 GROUND OUT1 DNDIFFPSUB  AREA=0.0164366
.ends
"""

ASPAD00_TIEGND = """\
*
* Variant: PADIN physically strapped to GROUND in assembled chip GDS.
.subckt ASPAD00_TIEGND GROUND VDD
XR1 GROUND 3 RNW W=45u L=14.5u
D1 GROUND GROUND DNWELLPSUB  AREA=0.165684
D2 GROUND VDD DPDIFFNWELL  AREA=0.011189
D3 3 VDD DPDIFFNWELL  AREA=0.00322491
D4 GROUND 3 DNDIFFPSUB  AREA=0.0164366
.ends
"""


def patch_text(text: str) -> tuple[str, int]:
    lines = text.splitlines()
    out: list[str] = []
    in_ipsh00 = False
    patched = 0
    for line in lines:
        stripped = line.strip()
        upper = stripped.upper()
        if upper.startswith(".SUBCKT") and "IPSH00" in upper.split():
            in_ipsh00 = True
        if in_ipsh00 and upper == ".ENDS":
            block = "\n".join(out[-40:])
            if MARKER not in block:
                out.append(DIODE)
                patched += 1
            in_ipsh00 = False
        out.append(line)
    result = "\n".join(out) + ("\n" if text.endswith("\n") else "")

    if ".subckt SPAD00_TIEGND" not in result:
        result += SPAD00_TIEGND
        patched += 1
    if ".subckt ASPAD00_TIEGND" not in result:
        result += ASPAD00_TIEGND
        patched += 1
    return result, patched


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", required=True)
    args = ap.parse_args()

    src = Path(args.inp)
    dst = Path(args.out)
    text = src.read_text(errors="replace")
    patched, n = patch_text(text)
    dst.write_text(patched)
    if n:
        print(f"patched {n} item(s): {dst}")
    else:
        print(f"no patch needed: {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
