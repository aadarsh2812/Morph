#!/usr/bin/env bash
# 12: DRC signoff (KLayout, SCL rule deck)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$REPORT_DIR"
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$DRC_DECK"

echo "== Step 12: DRC =="
LOG="$LOG_DIR/12_drc.log"
DRC_RPT="$REPORT_DIR/morph_top_drc.lyrdb"

{
    cd "$(dirname "$CHIP_GDS")"
    klayout -b -r "$DRC_DECK" \
        -rd "input=$(basename "$CHIP_GDS")" \
        -rd "top_cell=$TOP_CELL" \
        -rd "report1=$DRC_RPT"
} >"$LOG" 2>&1

# Count DRC violations
if [ -f "$DRC_RPT" ]; then
    N=$(grep -c "<item>" "$DRC_RPT" 2>/dev/null || true)
    [ -n "$N" ] || N=0
else
    N="?"
fi

echo "  DRC violations: $N" | tee -a "$LOG"

if [ "$N" != "0" ]; then
    morph_log_tail "$LOG"
    die "DRC has $N violations"
fi
ok "report: $DRC_RPT"
ok "log: $LOG"