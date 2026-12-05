#!/usr/bin/env bash
# 09: Static timing analysis (OpenSTA 3.1.0) — runs at min/typ/max corners
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$REPORT_DIR"
morph_require_cmd sta
morph_require_file "$SDC_FILE"
morph_require_file "$TCL_DIR/sta.tcl"
morph_require_file "$LIB_MIN"
morph_require_file "$LIB_TYP"
morph_require_file "$LIB_MAX"

LOG_ALL="$LOG_DIR/09_sta.log"
: > "$LOG_ALL"

echo "== Step 09: STA at min/typ/max corners ==" | tee -a "$LOG_ALL"

# SDC scenario selection: default = sdc/morph_top.sdc (base), or override with
# SDC_FILE=sdc/morph_top_worst.sdc / SDC_FILE=sdc/morph_top_best.sdc.
SDC_IN_USE="$SDC_FILE"
export SDC_FILE

run_sta() {
    local corner="$1"
    local lib="$2"
    LOG="$LOG_DIR/09_sta_${corner}.log"
    export PROJECT_ROOT
    export REPORT_DIR
    export STA_LIB="$lib"
    export STA_CORNER="$corner"
    echo "  Running STA at $corner corner..." | tee -a "$LOG_ALL"
    {
        echo ""
        echo "###############################################################################"
        echo "# STA corner: $corner"
        echo "# Liberty: $lib"
        echo "# SDC: $SDC_IN_USE"
        echo "###############################################################################"
    } >> "$LOG_ALL"
    (cd "$PROJECT_ROOT" && sta -no_init -no_splash -exit "tcl/sta.tcl") >"$LOG" 2>&1 \
        || { cat "$LOG" >> "$LOG_ALL"; morph_log_tail "$LOG"; die "STA $corner failed"; }
    cat "$LOG" >> "$LOG_ALL"
}

for corner in min typ max; do
    case $corner in
        min) lib="$LIB_MIN" ;;
        typ) lib="$LIB_TYP" ;;
        max) lib="$LIB_MAX" ;;
    esac
    run_sta "$corner" "$lib"
done

# Signoff blocking checks (per SCL tapeout procedure / reviewer request):
#   - Hold is run at the min corner   -> reports/sta_wns_hold_min.rpt  (WNS)
#   - Setup is run at the max corner -> reports/sta_wns_setup_max.rpt (WNS)
# All corners are still simulated above and their reports are kept per corner;
# only the signoff pairs gate this step.
wns_setup_max=$(awk '{print $NF}' "$REPORT_DIR/sta_wns_setup_max.rpt")
wns_hold_min=$(awk '{print $NF}' "$REPORT_DIR/sta_wns_hold_min.rpt")
tns_setup_max=$(awk '{print $NF}' "$REPORT_DIR/sta_tns_setup_max.rpt")
tns_hold_min=$(awk '{print $NF}' "$REPORT_DIR/sta_tns_hold_min.rpt")

summary_lines=()
summary_lines+=("  Signoff: setup@max WNS=$wns_setup_max  hold@min WNS=$wns_hold_min")

awk -v s="$wns_setup_max" -v h="$wns_hold_min" -v ts="$tns_setup_max" -v th="$tns_hold_min" \
    'BEGIN { if ((s+0) < 0 || (h+0) < 0 || (ts+0) < 0 || (th+0) < 0) exit 1 }' \
    || { printf '%s\n' "${summary_lines[@]}" >> "$LOG_ALL"; die "STA signoff failed: setup@max WNS=$wns_setup_max hold@min WNS=$wns_hold_min"; }

summary_lines+=("")
summary_lines+=("STA passed at signoff corners (hold=min, setup=max)")

async_rpt_status() {
    local rpt="$1"
    local corner="$2"
    morph_require_file "$rpt"
    if grep -q "^ERROR:" "$rpt"; then
        die "STA async recovery/removal check failed at $corner corner (see $rpt)"
    fi
    if grep -q "^No paths found\." "$rpt"; then
        printf "No paths found"
    else
        printf "checked"
    fi
}

for corner in min typ max; do
    wns_setup=$(awk '{print $NF}' "$REPORT_DIR/sta_wns_setup_${corner}.rpt")
    wns_hold=$(awk '{print $NF}' "$REPORT_DIR/sta_wns_hold_${corner}.rpt")
    tns_setup=$(awk '{print $NF}' "$REPORT_DIR/sta_tns_setup_${corner}.rpt")
    tns_hold=$(awk '{print $NF}' "$REPORT_DIR/sta_tns_hold_${corner}.rpt")
    rec_status=$(async_rpt_status "$REPORT_DIR/sta_recovery_${corner}.rpt" "$corner")
    rem_status=$(async_rpt_status "$REPORT_DIR/sta_removal_${corner}.rpt" "$corner")
    summary_lines+=("  $corner: setup WNS=$wns_setup  hold WNS=$wns_hold  async(rec=$rec_status, rem=$rem_status)")
done

{
    echo ""
    echo "###############################################################################"
    echo "# STA summary"
    echo "###############################################################################"
    printf '%s\n' "${summary_lines[@]}"
} | tee -a "$LOG_ALL"

# Legacy compatibility copies (use max for setup, min for hold)
cp "$REPORT_DIR/sta_wns_setup_max.rpt" "$REPORT_DIR/sta_wns_setup.rpt" 2>/dev/null || true
cp "$REPORT_DIR/sta_wns_hold_min.rpt"  "$REPORT_DIR/sta_wns_hold.rpt"  2>/dev/null || true
cp "$REPORT_DIR/sta_tns_setup_max.rpt" "$REPORT_DIR/sta_tns_setup.rpt" 2>/dev/null || true
cp "$REPORT_DIR/sta_tns_hold_min.rpt" "$REPORT_DIR/sta_tns_hold.rpt"  2>/dev/null || true
cp "$REPORT_DIR/sta_setup_max.rpt"     "$REPORT_DIR/sta_setup.rpt"     2>/dev/null || true
cp "$REPORT_DIR/sta_hold_min.rpt"      "$REPORT_DIR/sta_hold.rpt"      2>/dev/null || true
cp "$REPORT_DIR/sta_recovery_max.rpt"  "$REPORT_DIR/sta_recovery.rpt"  2>/dev/null || true
cp "$REPORT_DIR/sta_removal_min.rpt"   "$REPORT_DIR/sta_removal.rpt"   2>/dev/null || true

# Worst / best-case SDC scenarios can be run by overriding SDC_FILE before
# invoking this script (env.sh honours a pre-set SDC_FILE):
#   SDC_FILE=sdc/morph_top_worst.sdc bash scripts/09_sta.sh
#   SDC_FILE=sdc/morph_top_best.sdc  bash scripts/09_sta.sh
echo "current SDC scenario: $SDC_IN_USE" >> "$LOG_ALL"
ok "current SDC scenario: $SDC_IN_USE"
