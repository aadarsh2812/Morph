#!/usr/bin/env bash
# 01: Synthesis (Yosys + patched Liberty + ABC-safe Liberty)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/02_synthesis"

mkdir -p "$LOG_DIR" "$SYN_WORK_DIR" "$(dirname -- "$NETLIST")"
LOG="$LOG_DIR/01_synthesis.log"

morph_require_cmd yosys
morph_require_cmd python3
morph_require_file "$RTL_DIR/morph_top.v"
morph_require_file "$stage_dir/native_synth.ys"
morph_require_file "$stage_dir/make_patched_lib.sh"
morph_require_file "$stage_dir/make_abc_lib.py"

echo "== Step 01: Synthesis =="
cd "$SYN_WORK_DIR"
rm -f -- "$NETLIST" morph_top_native.v morph_top.v "$PATCHED_LIB" "$ABC_LIB"
cp -- "$RTL_DIR/morph_top.v" morph_top.v
(
    echo "RTL      : $RTL_DIR/morph_top.v"
    echo "Yosys    : $(yosys -V 2>/dev/null | head -1)"
    echo
    echo "---- patch Liberty ----"
    bash "$stage_dir/make_patched_lib.sh" "$LIB_TYP" "$PATCHED_LIB" || exit 1
    echo
    echo "---- ABC-safe Liberty (excludes XOR300 et al.) ----"
    python3 "$stage_dir/make_abc_lib.py" "$PATCHED_LIB" "$ABC_LIB" || exit 1
    echo
    echo "---- yosys ----"
    yosys -s "$stage_dir/native_synth.ys"
) >"$LOG" 2>&1 || { morph_log_tail "$LOG"; die "synthesis failed"; }

morph_require_file morph_top_native.v
mv -- morph_top_native.v "$NETLIST"

morph_require_file "$NETLIST"
[ -s "$NETLIST" ] || die "netlist is empty: $NETLIST"

xor300=$(grep -c '^ *XOR300 ' "$NETLIST" || true)
[ "$xor300" = "0" ] || die "netlist still contains $xor300 XOR300 instances (ABC exclusion failed)"

echo "  cells: $(grep -cE '^  [A-Z][A-Z0-9_]+ ' "$NETLIST" || true)"
echo "  DFF  : $(grep -c '^ *DFCL11 ' "$NETLIST" || true)"
ok "netlist: $NETLIST (XOR300 absent)"
ok "log    : $LOG"
