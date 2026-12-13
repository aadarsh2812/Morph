#!/usr/bin/env bash
# 12: DRC signoff (KLayout, SCL rule deck)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"

mkdir -p "$LOG_DIR" "$SIGNOFF_REPORT_DIR" "$DRC_DIR" "$LVS_DIR"
morph_require_cmd python3
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$DRC_DECK"

echo "== Step 12: DRC =="
LOG="$LOG_DIR/12_drc.log"
DRC_RPT="$DRC_DB"

rm -f -- "$DRC_DB" "$SIGNOFF_REPORT_DIR/morph_top_drc.lyrdb"
{
    cd "$(dirname "$CHIP_GDS")"
    klayout -b -r "$DRC_DECK" \
        -rd "input=$(basename "$CHIP_GDS")" \
        -rd "top_cell=$TOP_CELL" \
        -rd "report1=$DRC_RPT"
} >"$LOG" 2>&1

morph_require_file "$DRC_DB"
cp "$DRC_DB" "$SIGNOFF_REPORT_DIR/morph_top_drc.lyrdb"
N=$(python3 - "$DRC_DB" <<'PY'
import sys
from xml.etree import ElementTree
root = ElementTree.parse(sys.argv[1]).getroot()
if root.tag != "report-database" or root.find("items") is None:
    raise SystemExit("Invalid KLayout DRC database")
print(len(root.findall(".//item")))
PY
)
echo "  DRC violations: $N" | tee -a "$LOG"

if [ "$N" != "0" ]; then
    morph_log_tail "$LOG"
    die "DRC has $N violations"
fi
ok "report: $DRC_RPT"
ok "log: $LOG"