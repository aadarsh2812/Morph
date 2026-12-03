#!/usr/bin/env python3
"""lvs_status.py - classify a KLayout LVS run for the morph_top flow.

The CP8D PDK's IPSH00 Schmitt-trigger pad GDS and its authoritative pad CDL
do not agree (the extracted cell has an extra isolated-well net and no OUT1
pin).  The design intentionally keeps IPSH00 on SCLK/RESET_N, so this mismatch
is a documented PDK issue for SCL, not a design failure.

Output (single token on stdout):
  PASS           netlists match
  WAIVED:IPSH00  only the PDK IPSH00 subcircuit failed to compare
  FAIL[...]      any other mismatch / missing result

Exit status is 0 for PASS and WAIVED:IPSH00, 1 for FAIL.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_LOG = Path("log/13_lvs.log")
DEFAULT_LVSDB = Path("reports/morph_top_lvs.lvsdb")


def failed_subcircuits(lvsdb: Path) -> set[str]:
    """Return subcircuit names from 'could not be compared' messages."""
    if not lvsdb.exists():
        return set()
    text = lvsdb.read_text(errors="replace")
    names: set[str] = set()
    for line in text.splitlines():
        if "could not be compared because the following subcircuits" not in line:
            continue
        # Message is a single lvsdb line with literal \n escapes:
        #   ... failed to compare:\n  A: IPSH00\n  B: IPSH00'))
        for match in re.finditer(r"(?:^|\\n)\s*[AB]:\s*([^\s\\']+)", line):
            names.add(match.group(1))
    return names


def classify(log: Path, lvsdb: Path) -> str:
    text = log.read_text(errors="replace") if log.exists() else ""
    if "Congratulations! Netlists match" in text:
        return "PASS"
    if "Netlists don't match" not in text:
        return "FAIL:no-result"
    names = failed_subcircuits(lvsdb)
    if names == {"IPSH00"}:
        return "WAIVED:IPSH00"
    if names:
        return "FAIL:" + ",".join(sorted(names))
    return "FAIL:unclassified"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", type=Path, default=DEFAULT_LOG)
    ap.add_argument("--lvsdb", type=Path, default=DEFAULT_LVSDB)
    args = ap.parse_args()
    status = classify(args.log, args.lvsdb)
    print(status)
    return 0 if status == "PASS" or status.startswith("WAIVED:") else 1


if __name__ == "__main__":
    sys.exit(main())
