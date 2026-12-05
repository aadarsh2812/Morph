#!/usr/bin/env bash
# 01: Synthesis (Yosys + patched Liberty + ABC-safe Liberty)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$SYN_DIR/libpatch"
LOG="$LOG_DIR/01_synthesis.log"

morph_require_cmd yosys
morph_require_cmd python3
morph_require_file "$RTL_DIR/morph_top.v"
morph_require_file "$SYN_DIR/native_synth.ys"
morph_require_file "$TOOLS_DIR/make_patched_lib.sh"
morph_require_file "$TOOLS_DIR/make_abc_lib.py"

echo "== Step 01: Synthesis =="
{
    echo "RTL      : $RTL_DIR/morph_top.v"
    echo "Yosys    : $(yosys -V 2>/dev/null | head -1)"
    echo
    echo "---- patch Liberty ----"
    bash "$TOOLS_DIR/make_patched_lib.sh" "$LIB_TYP" "$PATCHED_LIB"
    echo
    echo "---- ABC-safe Liberty (excludes XOR300 et al.) ----"
    python3 "$TOOLS_DIR/make_abc_lib.py" "$PATCHED_LIB" "$ABC_LIB"
    echo
    echo "---- yosys ----"
    yosys -s "$SYN_DIR/native_synth.ys"
} >"$LOG" 2>&1 || { morph_log_tail "$LOG"; die "synthesis failed"; }

morph_require_file "$NETLIST"
[ -s "$NETLIST" ] || die "netlist is empty: $NETLIST"

xor300=$(grep -c '^ *XOR300 ' "$NETLIST" || true)
[ "$xor300" = "0" ] || die "netlist still contains $xor300 XOR300 instances (ABC exclusion failed)"

echo "  cells: $(grep -cE '^  [A-Z][A-Z0-9_]+ ' "$NETLIST" || true)"
echo "  DFF  : $(grep -c '^ *DFCL11 ' "$NETLIST" || true)"
ok "netlist: $NETLIST (XOR300 absent)"
ok "log    : $LOG"
