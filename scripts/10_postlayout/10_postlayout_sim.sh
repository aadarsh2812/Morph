#!/usr/bin/env bash
# 10: Post-layout gate simulation — runs zero-delay + attempts SDF-annotated sims
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"

mkdir -p "$LOG_DIR" "$POSTLAYOUT_SIM_DIR" "$POSTLAYOUT_DIR"
cd "$POSTLAYOUT_SIM_DIR"
rm -f -- "$POSTLAYOUT_DIR/simulation_status.txt" \
    10_postlayout_sim.vvp 10_postlayout_sdf_min.vvp 10_postlayout_sdf_max.vvp
LOG="$LOG_DIR/10_postlayout_sim.log"

morph_require_cmd iverilog
morph_require_cmd vvp
morph_require_file "$CORE_VERILOG"
morph_require_file "$TB_DIR/tb_morph_gate.v"

morph_require_file "$ROUTED_SIM_V"
for corner in min max; do
    morph_require_file "$STA_DIR/$corner/morph_top_$corner.sdf"
done

echo "== Step 10: Post-layout gate simulation (zero-delay) =="
{
    echo "Netlist: $ROUTED_SIM_V"
    echo "Models : $CORE_VERILOG"
    echo "TB     : $TB_DIR/tb_morph_gate.v"
    echo "--- Zero-delay ---"
    iverilog -g2001 -gspecify -Wall -o "$POSTLAYOUT_SIM_DIR/10_postlayout_sim.vvp" \
        "$TB_DIR/tb_morph_gate.v" "$ROUTED_SIM_V" "$CORE_VERILOG" &&
    vvp "$POSTLAYOUT_SIM_DIR/10_postlayout_sim.vvp"
} >"$LOG" 2>&1 || { morph_log_tail "$LOG"; die "post-layout simulation failed"; }

grep -q "^PASS:" "$LOG" || die "post-layout testbench did not print PASS (see $LOG)"
ok "$(grep '^PASS:' "$LOG" | tail -1)"
ok "log: $LOG"

# SDF-annotated simulations at min/max corners
for corner in min max; do
    sdf_cand=$(realpath --relative-to="$POSTLAYOUT_SIM_DIR" "$STA_DIR/$corner/morph_top_$corner.sdf")
    case "$corner" in
        min) selection=-Tmin ;;
        max) selection=-Tmax ;;
    esac
    echo "== Step 10: SDF-annotated simulation ($corner) =="
    SDF_LOG="$LOG_DIR/10_postlayout_sdf_${corner}.log"
    {
        echo "--- SDF-annotated ($corner) ---"
        echo "SDF: $sdf_cand"
        echo "Netlist: $ROUTED_SIM_V"
        iverilog -g2001 -gspecify -Wall "$selection" -DSDF_ANNOTATE \
            -DSDF_FILE="\"$sdf_cand\"" \
            -o "$POSTLAYOUT_SIM_DIR/10_postlayout_sdf_${corner}.vvp" \
            "$TB_DIR/tb_morph_gate.v" "$ROUTED_SIM_V" "$CORE_VERILOG" &&
        vvp "$POSTLAYOUT_SIM_DIR/10_postlayout_sdf_${corner}.vvp" -sdf-verbose
    } >"$SDF_LOG" 2>&1 || { morph_log_tail "$SDF_LOG"; die "SDF $corner simulation failed (see $SDF_LOG)"; }
    grep -q "SDF INFO: Design: morph_top" "$SDF_LOG" \
        || { morph_log_tail "$SDF_LOG"; die "SDF $corner log does not show the SDF being read (see $SDF_LOG)"; }
    grep -q "^SDF: annotation request completed" "$SDF_LOG" \
        || { morph_log_tail "$SDF_LOG"; die "SDF $corner annotation call did not complete (see $SDF_LOG)"; }
    grep -q "Omitting \$sdf_annotate" "$SDF_LOG" \
        && { morph_log_tail "$SDF_LOG"; die "SDF $corner was omitted by iverilog (missing -gspecify)"; }
    grep -q "^PASS: SDF timing observed:" "$SDF_LOG" \
        || { morph_log_tail "$SDF_LOG"; die "SDF $corner produced no measurable timing delay (see $SDF_LOG)"; }
    grep -q '^PASS: MORPH' "$SDF_LOG" || { morph_log_tail "$SDF_LOG"; die "SDF $corner simulation did not PASS (see $SDF_LOG)"; }
    ok "SDF $corner: $(grep '^PASS: SDF timing observed:' "$SDF_LOG" | tail -1)"
    ok "SDF $corner: $(grep '^PASS: MORPH' "$SDF_LOG" | tail -1)"
done
printf '%s\n' 'PASS: Routed functional simulation and min/max SDF timing simulation' \
    > "$POSTLAYOUT_DIR/simulation_status.txt"
