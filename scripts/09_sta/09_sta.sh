#!/usr/bin/env bash
# Analyze the routed design at all three corners using extracted SPEF.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/09_sta"

mkdir -p "$LOG_DIR"
morph_require_cmd sta
for file in "$SDC_FILE" "$ROUTED_SIM_V" "$SPEF_FILE" "$LIB_MIN" "$LIB_TYP" "$LIB_MAX"; do
    morph_require_file "$file"
done

LOG_ALL="$LOG_DIR/09_sta.log"
printf 'Post-route STA\nSDC: %s\nSPEF: %s\n' "$SDC_FILE" "$SPEF_FILE" >"$LOG_ALL"

for corner in min typ max; do
    case "$corner" in
        min) export STA_LIB="$LIB_MIN" ;;
        typ) export STA_LIB="$LIB_TYP" ;;
        max) export STA_LIB="$LIB_MAX" ;;
    esac
    export STA_CORNER="$corner"
    export STA_REPORT_DIR="$TIMING_REPORT_DIR/$corner"
    export STA_SDF="$STA_DIR/$corner/morph_top_$corner.sdf"
    log="$LOG_DIR/09_sta_$corner.log"
    mkdir -p "$STA_REPORT_DIR" "$(dirname -- "$STA_SDF")"
    rm -f -- "$STA_REPORT_DIR"/sta_*_"$corner".txt "$STA_SDF"
    if ! (cd "$stage_dir" && sta -no_init -no_splash -exit sta.tcl) >"$log" 2>&1 \
        || ! grep -q '^STAGE_OK sta$' "$log" \
        || grep -iqE '^(error:|\[error|STAGE_FAIL)' "$log"; then
        morph_log_tail "$log"
        die "STA failed at $corner corner"
    fi
    morph_require_file "$STA_SDF"
    for report in setup hold setup_summary hold_summary wns_setup wns_hold tns_setup tns_hold \
        recovery removal recovery_summary removal_summary; do
        path="$STA_REPORT_DIR/sta_${report}_$corner.txt"
        morph_require_file "$path"
        if grep -q '^ERROR:' "$path"; then
            die "STA report failed at $corner corner: $path"
        fi
    done
    printf '%s corner: %s\n' "$corner" "$log" >>"$LOG_ALL"
done

check_signoff() {
    local corner="$1" check="$2" report_dir="$TIMING_REPORT_DIR/$1"
    local full="$report_dir/sta_${check}_$corner.txt"
    local worst_file="$report_dir/sta_wns_${check}_$corner.txt"
    local tns_file="$report_dir/sta_tns_${check}_$corner.txt"
    local worst tns
    grep -qi 'no paths found' "$full" && die "$check@$corner: no paths"
    worst=$(awk 'NF {value=$NF} END {print value}' "$worst_file")
    tns=$(awk 'NF {value=$NF} END {print value}' "$tns_file")
    printf '%s@%s worst slack=%s TNS=%s\n' "$check" "$corner" "$worst" "$tns" | tee -a "$LOG_ALL"
    awk -v s="$worst" -v t="$tns" 'BEGIN {
        number = "^[-+]?[0-9]+([.][0-9]+)?([eE][-+]?[0-9]+)?$"
        exit !(s ~ number && t ~ number && s + 0 >= 0 && t + 0 >= 0)
    }' || die "STA signoff failed at $check@$corner"
}

check_signoff max setup
check_signoff min hold
ok "STA signoff passed at setup=max and hold=min"
