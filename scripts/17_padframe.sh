#!/usr/bin/env bash
# 16: Padframe chip build (standalone, no core GDS)
#   Use this to run frame-only DRC/LVS before P&R is complete.
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR"
morph_require_cmd python3
morph_require_cmd klayout
morph_require_file "$TOOLS_DIR/gen_cdl.py"
morph_require_file "$TOOLS_DIR/build_chip.sh"
morph_require_file "$TOOLS_DIR/verify_chip.py"

echo "== Step 16: Padframe build (frame only) =="

# 1. Generate chip CDL with placeholder core
LOG16a="$LOG_DIR/17_padframe_gen_cdl.log"
python3 "$TOOLS_DIR/gen_cdl.py" >"$LOG16a" 2>&1 \
    || { morph_log_tail "$LOG16a"; die "gen_cdl failed"; }
[ -s "$CHIP_CDL" ] || die "chip CDL not written: $CHIP_CDL"
ok "chip CDL: $CHIP_CDL"

# 2. Assemble frame-only chip GDS
LOG16b="$LOG_DIR/17_padframe_build_chip.log"
bash "$TOOLS_DIR/build_chip.sh" >"$LOG16b" 2>&1 \
    || { morph_log_tail "$LOG16b"; die "build_chip failed"; }
[ -s "$CHIP_GDS" ] || die "chip GDS not written: $CHIP_GDS"
ok "chip GDS: $CHIP_GDS"

# 3. Verify structure
LOG16c="$LOG_DIR/17_padframe_verify.log"
klayout -b -r "$TOOLS_DIR/verify_chip.py" >"$LOG16c" 2>&1 \
    || { morph_log_tail "$LOG16c"; die "verify_chip failed"; }
ok "verify: PASS"

# 4. Run frame-only DRC
LOG16d="$LOG_DIR/17_padframe_drc.log"
{
    cd "$(dirname "$CHIP_GDS")"
    klayout -b -r "$DRC_DECK" \
        -rd "input=$(basename "$CHIP_GDS")" \
        -rd "top_cell=$TOP_CELL" \
        -rd "report1=$REPORT_DIR/frame_drc.lyrdb"
} >"$LOG16d" 2>&1

N=$(grep -c "<item>" "$REPORT_DIR/frame_drc.lyrdb" 2>/dev/null || echo "?")
echo "  Frame DRC violations: $N"
ok "frame DRC report: $REPORT_DIR/frame_drc.lyrdb"