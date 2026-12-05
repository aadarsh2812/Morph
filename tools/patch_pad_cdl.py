#!/usr/bin/env python3
"""patch_pad_cdl.py — patch PDK pad CDL for LVS.

Add missing isolated n-well diode to IPSH00 (extracted in GDS, absent in PDK CDL).
Unused SPAD00/ASPAD00 pads keep their original names and are strapped at top level.

The original PDK file is never modified.
"""

from __future__ import annotations

import argparse
from pathlib import Path

MARKER = "IPSH00_NWELL_ISO"
DIODE = "D13 GROUND IPSH00_NWELL_ISO DNWELLPSUB  AREA=6.034e-11"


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
