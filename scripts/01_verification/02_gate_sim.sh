#!/usr/bin/env bash
# 02: Gate-level simulation (zero-delay functional check of the netlist)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"

mkdir -p "$LOG_DIR" "$GATE_SIM_DIR"
cd "$GATE_SIM_DIR"
LOG="$LOG_DIR/02_gate_sim.log"

morph_require_cmd iverilog
morph_require_cmd vvp
morph_require_file "$NETLIST"
morph_require_file "$CORE_VERILOG"
morph_require_file "$TB_DIR/tb_morph_gate.v"

echo "== Step 02: Gate-level simulation =="
{
    echo "Netlist: $NETLIST"
    echo "Models : $CORE_VERILOG"
    echo "TB     : $TB_DIR/tb_morph_gate.v"
    iverilog -g2001 -Wall -o "$GATE_SIM_DIR/02_gate_sim.vvp" \
        "$TB_DIR/tb_morph_gate.v" "$NETLIST" "$CORE_VERILOG" &&
    vvp "$GATE_SIM_DIR/02_gate_sim.vvp"
} >"$LOG" 2>&1 || { morph_log_tail "$LOG"; die "gate-level simulation failed"; }

grep -q "^PASS:" "$LOG" || die "gate testbench did not print PASS (see $LOG)"
ok "$(grep '^PASS:' "$LOG" | tail -1)"
ok "log: $LOG"
