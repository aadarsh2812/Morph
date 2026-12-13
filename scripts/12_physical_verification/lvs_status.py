"""Require a full-chip match, a native comparison database and no skipped hierarchy."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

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


def classify(log: Path, lvsdb: Path, top: str) -> str:
    text = log.read_text(errors="replace") if log.exists() else ""
    if not lvsdb.is_file() or not lvsdb.stat().st_size:
        return "INCOMPLETE:missing-database"
    db = lvsdb.read_text(errors="replace")
    if "could not be compared" in db or "could not be compared" in text:
        return "FAIL:incomplete-hierarchy"
    if "Congratulations! Netlists match" in text and "Netlists don't match" not in text:
        if not re.search(r"(?<!\w)" + re.escape(top) + r"(?!\w)", db):
            return "INCOMPLETE:missing-top"
        return "PASS"
    if "Netlists don't match" not in text:
        return "FAIL:no-result"
    names = failed_subcircuits(lvsdb)
    if names:
        return "FAIL:" + ",".join(sorted(names))
    return "FAIL:unclassified"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", type=Path, required=True)
    ap.add_argument("--lvsdb", type=Path, required=True)
    ap.add_argument("--top", required=True)
    args = ap.parse_args()
    status = classify(args.log, args.lvsdb, args.top)
    print(status)
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
