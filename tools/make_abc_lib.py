#!/usr/bin/env python3
"""make_abc_lib.py — create an ABC-safe Liberty from the patched CP8D lib.

ABC in Yosys 0.33 cannot correctly map Liberty cells with more than one
combinational output. The CP8D library contains:

    ADR100   SOUT, COUT          (half adder)
    DC2400   OUT0..OUT3          (2-to-4 decoder)
    CDRI00   CLK, CLKB           (clock buffer)
    CDRI01   CLK, CLKB           (clock buffer)

ABC warns "Gates with more than 2 outputs are not supported" and, for DC2400,
"Missing second output". A netlist produced with those cells can be
functionally wrong (observed: bit 30 of negative MAC results cleared in
gate-level simulation).

This script removes those cells from an ABC-only copy of the Liberty. The full
patched Liberty is still used for dfflibmap, statistics and P&R, so CTS can
still use the clock buffers.

Usage:
    python3 scripts/make_abc_lib.py [patched.lib] [abc.lib]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "syn" / "libpatch" / "cp8d_core_typ_patched.lib"
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "syn" / "libpatch" / "cp8d_core_abc.lib"

EXCLUDE = {"ADR100", "DC2400", "CDRI00", "CDRI01", "XOR300"}


def cell_spans(text: str):
    """Yield (name, start, end) for every cell(NAME) { ... } block."""
    for m in re.finditer(r"\bcell\s*\(\s*([^)]+?)\s*\)\s*\{", text):
        name = m.group(1)
        i = m.end() - 1
        depth = 0
        j = i
        while j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        yield name, m.start(), j + 1


def main() -> int:
    text = SRC.read_text()
    spans = list(cell_spans(text))

    removed = []
    out = []
    cursor = 0
    for name, start, end in spans:
        if name in EXCLUDE:
            out.append(text[cursor:start])
            # Preserve line structure with a short comment.
            out.append(f"/* {name} removed for ABC: multi-output cell */\n")
            cursor = end
            removed.append(name)

    out.append(text[cursor:])
    DST.write_text("".join(out))

    missing = EXCLUDE.difference(removed)
    print(f"source : {SRC}")
    print(f"target : {DST}")
    print(f"removed: {', '.join(sorted(removed)) or '(none)'}")
    if missing:
        print(f"WARNING: cells not found: {', '.join(sorted(missing))}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
