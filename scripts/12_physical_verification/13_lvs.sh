#!/usr/bin/env bash
# 13: LVS signoff (KLayout, SCL rule deck)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/12_physical_verification"

mkdir -p "$LOG_DIR" "$SIGNOFF_REPORT_DIR" "$DRC_DIR" "$LVS_DIR"
morph_require_cmd python3
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$CHIP_CDL"
morph_require_file "$LVS_DECK"

echo "== Step 13: LVS =="
LOG="$LOG_DIR/13_lvs.log"
LVS_RPT="$LVS_DB"
LVS_STATUS="$SIGNOFF_REPORT_DIR/morph_top_lvs_status.txt"

rm -f -- "$LVS_DB" "$LVS_STATUS" "$SIGNOFF_REPORT_DIR/morph_top_lvs.lvsdb"
{
    # KLayout resolves relative schematic paths beside the input GDS.
    # Keep the CDL working directory for the netlist's relative includes.
    cd "$CHIP_CDL_DIR" || die "Cannot enter $CHIP_CDL_DIR"
    klayout -b -r "$LVS_DECK" \
        -rd "input=$CHIP_GDS" \
        -rd "top_cell=$TOP_CELL" \
        -rd "schematic1=$CHIP_CDL" \
        -rd "report=$LVS_RPT"
} >"$LOG" 2>&1 || {
    echo "INCOMPLETE:klayout-error" > "$LVS_STATUS"
    morph_log_tail "$LOG"
    die "KLayout LVS execution failed (see $LOG)"
}

# Classify the result.  The lvsdb report does not contain the logger's
# pass/fail message, so use the log for the overall result and the lvsdb only
# to identify which subcircuits failed.
morph_require_file "$LVS_DB"
cp "$LVS_DB" "$SIGNOFF_REPORT_DIR/morph_top_lvs.lvsdb"
STATUS=$(python3 "$stage_dir/lvs_status.py" --log "$LOG" --lvsdb "$LVS_RPT" --top "$TOP_CELL") || true
echo "$STATUS" > "$LVS_STATUS"

case "$STATUS" in
    PASS)
        ok "LVS: PASS"
        ;;
    *)
        echo "  LVS log: $LOG"
        die "LVS failed: $STATUS"
        ;;
esac

ok "report: $LVS_RPT"
ok "status: $LVS_STATUS"
ok "log: $LOG"
