#!/usr/bin/env bash
# 10: Post-layout gate simulation — runs zero-delay + attempts SDF-annotated sims
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/10_postlayout_sim.log"

morph_require_cmd iverilog
morph_require_cmd vvp
morph_require_file "$CORE_VERILOG"
morph_require_file "$TB_DIR/tb_morph_gate.v"

# Use the routed sim netlist (fillers removed) if it exists; else pre-layout.
if [ -f "$ROUTED_SIM_V" ]; then
    NETLIST="$ROUTED_SIM_V"
    echo "  using post-route netlist: $NETLIST"
else
    NETLIST="$SYN_DIR/morph_top_native.v"
    echo "  using pre-layout netlist: $NETLIST (routed not found)"
fi
morph_require_file "$NETLIST"

echo "== Step 10: Post-layout gate simulation (zero-delay) =="
{
    echo "Netlist: $NETLIST"
    echo "Models : $CORE_VERILOG"
    echo "TB     : $TB_DIR/tb_morph_gate.v"
    echo "--- Zero-delay ---"
    iverilog -g2001 -gspecify -Wall -o "$LOG_DIR/10_postlayout_sim.vvp" \
        "$TB_DIR/tb_morph_gate.v" "$NETLIST" "$CORE_VERILOG"
    vvp "$LOG_DIR/10_postlayout_sim.vvp"
} >"$LOG" 2>&1 || { morph_log_tail "$LOG"; die "post-layout simulation failed"; }

grep -q "^PASS:" "$LOG" || die "post-layout testbench did not print PASS (see $LOG)"
ok "$(grep '^PASS:' "$LOG" | tail -1)"
ok "log: $LOG"

# SDF-annotated simulations at min/max corners
sdf_ran=0
for corner in min max; do
    sdf_cand="$PNR_DIR/morph_top_${corner}.sdf"
    [ -f "$sdf_cand" ] || sdf_cand="$SDF_FILE"
    if [ -f "$sdf_cand" ]; then
        echo "== Step 10: SDF-annotated simulation ($corner) =="
        SDF_LOG="$LOG_DIR/10_postlayout_sdf_${corner}.log"
        {
            echo "--- SDF-annotated ($corner) ---"
            echo "SDF: $sdf_cand"
            echo "Netlist: $NETLIST"
            iverilog -g2001 -gspecify -Wall -DSDF_ANNOTATE \
                -DSDF_FILE="\"$sdf_cand\"" \
                -o "$LOG_DIR/10_postlayout_sdf_${corner}.vvp" \
                "$TB_DIR/tb_morph_gate.v" "$NETLIST" "$CORE_VERILOG"
            vvp "$LOG_DIR/10_postlayout_sdf_${corner}.vvp" -sdf-verbose
        } >"$SDF_LOG" 2>&1 || { morph_log_tail "$SDF_LOG"; die "SDF $corner simulation failed (see $SDF_LOG)"; }
        grep -q "SDF INFO: Design: morph_top" "$SDF_LOG" \
            || { morph_log_tail "$SDF_LOG"; die "SDF $corner log does not show the SDF being read (see $SDF_LOG)"; }
        grep -q "^SDF: annotation request completed" "$SDF_LOG" \
            || { morph_log_tail "$SDF_LOG"; die "SDF $corner annotation call did not complete (see $SDF_LOG)"; }
        grep -q "Omitting \$sdf_annotate" "$SDF_LOG" \
            && { morph_log_tail "$SDF_LOG"; die "SDF $corner was omitted by iverilog (missing -gspecify)"; }
        grep -q "^PASS: SDF timing observed:" "$SDF_LOG" \
            || { morph_log_tail "$SDF_LOG"; die "SDF $corner produced no measurable timing delay (see $SDF_LOG)"; }
        grep -q "^PASS:" "$SDF_LOG" || { morph_log_tail "$SDF_LOG"; die "SDF $corner simulation did not PASS (see $SDF_LOG)"; }
        ok "SDF $corner: $(grep '^PASS: SDF timing observed:' "$SDF_LOG" | tail -1)"
        ok "SDF $corner: $(grep '^PASS: MORPH' "$SDF_LOG" | tail -1)"
        sdf_ran=1
    else
        die "Required SDF file missing for $corner corner: $sdf_cand"
    fi
done
if [ "$sdf_ran" -eq 0 ]; then
    die "No SDF-annotated simulations ran. Generate corner SDFs and re-run."
fi