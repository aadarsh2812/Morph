#!/usr/bin/env bash
# 13: LVS signoff (KLayout, SCL rule deck)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$REPORT_DIR"
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$CHIP_CDL"
morph_require_file "$LVS_DECK"

echo "== Step 13: LVS =="
LOG="$LOG_DIR/13_lvs.log"
LVS_RPT="$REPORT_DIR/morph_top_lvs.lvsdb"
LVS_STATUS="$REPORT_DIR/morph_top_lvs_status.txt"

{
    cd "$(dirname "$CHIP_GDS")"
    klayout -b -r "$LVS_DECK" \
        -rd "input=$(basename "$CHIP_GDS")" \
        -rd "top_cell=$TOP_CELL" \
        -rd "schematic1=$(basename "$CHIP_CDL")" \
        -rd "report=$LVS_RPT"
} >"$LOG" 2>&1

# Classify the result.  The lvsdb report does not contain the logger's
# pass/fail message, so use the log for the overall result and the lvsdb only
# to identify which subcircuits failed.
STATUS=$(python3 "$TOOLS_DIR/lvs_status.py" --log "$LOG" --lvsdb "$LVS_RPT") || true
echo "$STATUS" > "$LVS_STATUS"

case "$STATUS" in
    PASS)
        ok "LVS: PASS"
        ;;
    WAIVED:IPSH00)
        echo "  WARN: LVS mismatch is limited to PDK cell IPSH00."
        echo "        SCLK/RESET_N intentionally use IPSH00 (Schmitt input)."
        echo "        Reported to SCL as a PDK cell-view issue (reports/scl_pdk_issues.md)."
        echo "        Do not revert to SPAD00."
        ok "LVS: WAIVED (documented IPSH00 PDK issue)"
        ;;
    *)
        echo "  LVS log: $LOG"
        die "LVS failed: $STATUS"
        ;;
esac

ok "report: $LVS_RPT"
ok "status: $LVS_STATUS"
ok "log: $LOG"