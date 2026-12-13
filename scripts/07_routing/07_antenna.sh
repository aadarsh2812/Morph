#!/usr/bin/env bash
# 07_antenna: antenna check — NOT A SIGNOFF CHECK
# The CP8D tech LEF has no foundry ANTENNA rules. This check runs OpenROAD's
# built-in antenna checker on a global route (not final routing), using generic
# limits. It does NOT constitute a foundry signoff antenna check.
# Ask SCL whether antenna rules apply for this design and request the official
# antenna ratio deck if required.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/07_routing"

mkdir -p "$LOG_DIR" "$SIGNOFF_REPORT_DIR" "$ANTENNA_DIR"
morph_require_cmd docker
morph_require_file "$CTS_ODB"
morph_require_file "$stage_dir/antenna_gr.tcl"

echo "== Step 07_antenna: Antenna check (informational only) =="
morph_openroad_stage 07_antenna "$stage_dir/antenna_gr.tcl"

log="$LOG_DIR/07_antenna.log"
report="$SIGNOFF_REPORT_DIR/morph_top_antenna.txt"

# The checker prints these summary lines, but does not write -report_file when
# the count is zero.  Capture them into a persistent report.
net_viol=$(sed -n 's/.*Found \([0-9][0-9]*\) net violations.*/\1/p' "$log" | tail -1)
pin_viol=$(sed -n 's/.*Found \([0-9][0-9]*\) pin violations.*/\1/p' "$log" | tail -1)
if [ -z "$net_viol" ] || [ -z "$pin_viol" ]; then
    morph_log_tail "$log"
    die "antenna check did not produce a summary"
fi

{
    echo "morph_top antenna check (OpenROAD check_antennas on global route)"
    echo "Generated: $(date -u +"%Y-%m-%d %H:%M:%S UTC")"
    echo
    echo "Method: global route in-memory from $CTS_ODB, then check_antennas"
    echo "Net violations (generic limits): $net_viol"
    echo "Pin violations (generic limits): $pin_viol"
    echo
    echo "========================================================================"
    echo "IMPORTANT: This is NOT a foundry signoff antenna check."
    echo "The CP8D tech LEF contains no ANTENNA rules from SCL."
    echo "OpenROAD's built-in generic limits were used, which are not calibrated"
    echo "to the foundry process. The check ran on a global route, not the final"
    echo "detailed routing."
    echo
    echo "ACTION REQUIRED: Confirm with SCL whether antenna rules apply for this"
    echo "design. If yes, request the official antenna ratio deck (LEF ANTENNA"
    echo "statements or separate rule deck) and re-run on the final routed design."
    echo "========================================================================"
} >"$report"
cp -- "$report" "$ANTENNA_DIR/"

# Do not fail the flow on generic antenna violations; report only.
ok "net violations (generic): $net_viol; pin violations (generic): $pin_viol"
ok "report: $report"
cat "$report" | sed 's/^/  /'
