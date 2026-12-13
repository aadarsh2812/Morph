#!/usr/bin/env bash
# 00: RTL simulation (Icarus Verilog) — internal-probe stress testbench
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"

mkdir -p "$LOG_DIR" "$RTL_SIM_DIR"
cd "$RTL_SIM_DIR"
LOG="$LOG_DIR/00_rtl_sim.log"

morph_require_cmd iverilog
morph_require_cmd vvp
morph_require_file "$RTL_DIR/morph_top.v"
morph_require_file "$TB_DIR/tb_morph_stress.v"

echo "== Step 00: RTL simulation =="
{
    echo "RTL : $RTL_DIR/morph_top.v"
    echo "TB  : $TB_DIR/tb_morph_stress.v"
    iverilog -g2001 -Wall -o "$RTL_SIM_DIR/00_rtl_sim.vvp" \
        "$TB_DIR/tb_morph_stress.v" "$RTL_DIR/morph_top.v" &&
    vvp "$RTL_SIM_DIR/00_rtl_sim.vvp"
} >"$LOG" 2>&1 || { morph_log_tail "$LOG"; die "RTL simulation failed"; }

grep -q "^PASS:" "$LOG" || die "testbench did not print PASS (see $LOG)"
ok "$(grep '^PASS:' "$LOG" | tail -1)"
ok "log: $LOG"
