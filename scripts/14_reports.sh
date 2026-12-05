#!/usr/bin/env bash
# 14_reports: Collect and display flow reports
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$REPORT_DIR"

echo "== Step 14_reports: Generate summary reports =="

echo
echo "=== Area / Utilization ==="
for f in "$LOG_DIR"/03_floorplan.log "$LOG_DIR"/05_placement.log "$LOG_DIR"/07_routing.log; do
    [ -f "$f" ] && grep -E "FP_INFO|STAGE_INFO|Design area|Util|rows" "$f" | sed 's/^/  /' || true
done

echo
echo "=== Timing (STA) ==="
for corner in min typ max; do
    for f in "$REPORT_DIR"/sta_wns_setup_${corner}.rpt "$REPORT_DIR"/sta_wns_hold_${corner}.rpt \
             "$REPORT_DIR"/sta_tns_setup_${corner}.rpt "$REPORT_DIR"/sta_tns_hold_${corner}.rpt; do
        [ -f "$f" ] && echo "  $f: $(cat "$f")"
    done
    for f in "$REPORT_DIR"/sta_recovery_${corner}.rpt "$REPORT_DIR"/sta_removal_${corner}.rpt; do
        [ -f "$f" ] && echo "  $f: $(head -n 1 "$f")"
    done
done
# Legacy fallback
for f in "$REPORT_DIR"/sta_wns_setup.rpt "$REPORT_DIR"/sta_wns_hold.rpt \
         "$REPORT_DIR"/sta_tns_setup.rpt "$REPORT_DIR"/sta_tns_hold.rpt; do
    [ -f "$f" ] && echo "  $f: $(cat "$f")"
done

echo
echo "=== DRC ==="
if [ -f "$REPORT_DIR/morph_top_drc.lyrdb" ]; then
    N=$(grep -c "<item>" "$REPORT_DIR/morph_top_drc.lyrdb" 2>/dev/null || true)
    [ -n "$N" ] || N="?"
    echo "  violations: $N"
else
    echo "  no DRC report"
fi

echo
echo "=== Post-layout simulation ==="
for f in "$LOG_DIR"/10_postlayout_sim.log "$LOG_DIR"/10_postlayout_sdf_min.log "$LOG_DIR"/10_postlayout_sdf_max.log; do
    [ -f "$f" ] || continue
    echo "  $(basename "$f"):"
    grep -E '^PASS: SDF timing observed:|^PASS: MORPH gate-level test|^FAIL:' "$f" | tail -2 | sed 's/^/    /'
done

echo
echo "=== Antenna ==="
if [ -f "$REPORT_DIR/morph_top_antenna.rpt" ]; then
    grep -E "Net violations|Pin violations|Status" "$REPORT_DIR/morph_top_antenna.rpt" | sed 's/^/  /'
else
    echo "  no antenna report"
fi

echo
echo "=== LVS ==="
LVS_STATUS="$REPORT_DIR/morph_top_lvs_status.txt"
if [ -f "$LVS_STATUS" ]; then
    case "$(cat "$LVS_STATUS")" in
        PASS)          echo "  status: PASS" ;;
        *)             echo "  status: FAIL ($(cat "$LVS_STATUS"))" ;;
    esac
elif [ -f "$LOG_DIR/13_lvs.log" ]; then
    if grep -q "Netlists don't match" "$LOG_DIR/13_lvs.log" 2>/dev/null; then
        echo "  status: FAIL (netlists don't match)"
    elif grep -q "Congratulations! Netlists match" "$LOG_DIR/13_lvs.log" 2>/dev/null; then
        echo "  status: PASS"
    else
        echo "  status: see report"
    fi
else
    echo "  no LVS report"
fi

echo
echo "=== Deliverables ==="
ls -la "$DELIV_DIR" 2>/dev/null || echo "  (empty)"

ok "done"