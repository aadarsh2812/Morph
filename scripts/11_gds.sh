#!/usr/bin/env bash
# 11: GDS stream-out + chip assembly + LVS netlist
#   - routed DEF -> core GDS (def2gds.py via KLayout)
#   - routed ODB -> core CDL (OpenROAD write_cdl with relative paths)
#   - assemble frame + core GDS -> padframe/morph_top_chip.gds
#   - generate chip-level CDL for LVS
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$PNR_DIR" "$REPORT_DIR"
morph_require_cmd docker
morph_require_cmd klayout
morph_require_cmd python3
morph_require_file "$ROUTED_ODB"
morph_require_file "$ROUTED_DEF"
morph_require_file "$DEF2GDS"
morph_require_file "$TOOLS_DIR/patch_def_drc.py"
morph_require_file "$TCL_DIR/gds_cdl.tcl"
morph_require_file "$TOOLS_DIR/patch_core_cdl.py"
morph_require_file "$PAD_CDL"

echo "== Step 11: GDS + CDL =="

# 1. Core GDS from routed DEF
# Symlink $PROJECT_ROOT to /tmp/morph_proj (no spaces) because:
#   - def2gds.py's split_list() splits -rd values on whitespace
#   - KLayout resolves a relative layer_map path against dirname(in_def) (pnr/)
echo "  11a0: Patch routed DEF for KLayout signoff DRC"
python3 "$TOOLS_DIR/patch_def_drc.py" \
    --in "$ROUTED_DEF" \
    --out "$PNR_DIR/morph_top_routed_drcfix.def"

LOG11="$LOG_DIR/11_gds.log"
: >"$LOG11"

log11() { printf '\n== %s ==\n' "$1" >>"$LOG11"; }

echo "  11a: DEF -> core GDS (KLayout def2gds.py)"
log11 "11a def2gds"
export PDK_ROOT
export PDK
ln -sfn "$PROJECT_ROOT" /tmp/morph_proj
klayout -b -zz \
    -rd "in_def=/tmp/morph_proj/pnr/morph_top_routed_drcfix.def" \
    -rd "out_gds=/tmp/morph_proj/pnr/morph_top_core.gds" \
    -rd "tech_lef=/tmp/morph_proj/src/tech_cp8d.lef" \
    -rd "cell_lefs=/tmp/morph_proj/src/scl_cp8d/libs.ref/digital_cp8d/lef/core_cp8d.lef,/tmp/morph_proj/src/scl_cp8d/libs.ref/digital_cp8d/lef/corner_cp8d.lef,/tmp/morph_proj/src/scl_cp8d/libs.ref/digital_cp8d/lef/pads_cp8d.lef" \
    -rd "in_gds=/tmp/morph_proj/src/scl_cp8d/libs.ref/digital_cp8d/gds/std_cells_cp8d.gds,/tmp/morph_proj/src/scl_cp8d/libs.ref/digital_cp8d/gds/pads_cp8d.gds,/tmp/morph_proj/src/scl_cp8d/libs.ref/digital_cp8d/gds/CORNER.gds" \
    -rd "layer_map=/tmp/morph_proj/src/scl_cp8d/libs.tech/klayout/tech/scl_cp8d.map" \
    -r "$DEF2GDS" >>"$LOG11" 2>&1 \
    || { morph_log_tail "$LOG11"; die "def2gds failed"; }
[ -s "$CORE_GDS_OUT" ] || die "core GDS not written: $CORE_GDS_OUT"
ok "core GDS: $CORE_GDS_OUT"

# 2. Core CDL from routed ODB (inside container, relative paths)
echo "  11b: ODB -> core CDL (OpenROAD write_cdl)"
log11 "11b gds_cdl"
# Copy PDK masters CDL next to the routed ODB for write_cdl -masters
cp "$CORE_CDL" "$PNR_DIR/core_iolib_cp8d.cdl"
rel_gds_cdl="$(realpath --relative-to="$PROJECT_ROOT" "$TCL_DIR/gds_cdl.tcl")"
if ! ol_run "ln -sfn \"$PROJECT_ROOT\" /tmp/morph_proj && openroad -exit /tmp/morph_proj/$rel_gds_cdl" >>"$LOG11" 2>&1; then
    morph_log_tail "$LOG11"
    die "OpenROAD stage failed: 11_gds_cdl"
fi
if grep -q "STAGE_FAIL" "$LOG11"; then
    morph_log_tail "$LOG11"
    die "OpenROAD stage reported STAGE_FAIL: 11_gds_cdl"
fi
[ -s "$CORE_CDL_OUT" ] || die "core CDL not written: $CORE_CDL_OUT"

# Clock buffers from CTS have their power pins on floating nets in the
# OpenROAD CDL.  Reconnect them to GROUND/VDD before chip netlist generation.
python3 "$TOOLS_DIR/patch_core_cdl.py" \
    --in "$CORE_CDL_OUT" \
    --out "$CORE_CDL_OUT" >>"$LOG11" 2>&1 \
    || { morph_log_tail "$LOG11"; die "patch_core_cdl failed"; }
ok "core CDL: $CORE_CDL_OUT"

# 3. Assemble full chip GDS (frame + core)
echo "  11c: Assemble chip GDS"
log11 "11c assemble"
MORPH_CORE_GDS="$CORE_GDS_OUT" bash "$TOOLS_DIR/build_chip.sh" >>"$LOG11" 2>&1 \
    || { morph_log_tail "$LOG11"; die "build_chip failed"; }
[ -s "$CHIP_GDS" ] || die "chip GDS not written: $CHIP_GDS"
ok "chip GDS: $CHIP_GDS"

# 4. Generate chip-level CDL (includes core CDL and pad CDL)
echo "  11d: Generate chip-level CDL"
log11 "11d gen_cdl"
# Copy PDK pad CDL, then apply a documented physical-model compensation for
# IPSH00: the extracted pad GDS contains an isolated-nwell substrate diode not
# represented in the PDK CDL.  The original PDK file is never modified; the
# patched copy is written to padframe/io_pad_cp8d.cdl for LVS comparison.
cp "$PAD_CDL" "$PROJECT_ROOT/padframe/io_pad_cp8d.cdl"
python3 "$TOOLS_DIR/patch_pad_cdl.py" \
    --in "$PROJECT_ROOT/padframe/io_pad_cp8d.cdl" \
    --out "$PROJECT_ROOT/padframe/io_pad_cp8d.cdl" >>"$LOG11" 2>&1 \
    || { morph_log_tail "$LOG11"; die "patch_pad_cdl failed"; }
python3 "$TOOLS_DIR/gen_cdl.py" --core-cdl "$CORE_CDL_OUT" >>"$LOG11" 2>&1 \
    || { morph_log_tail "$LOG11"; die "gen_cdl failed"; }
[ -s "$CHIP_CDL" ] || die "chip CDL not written: $CHIP_CDL"
ok "chip CDL: $CHIP_CDL"

# 5. Verify chip structure
echo "  11e: Verify chip structure"
log11 "11e verify"
klayout -b -r "$TOOLS_DIR/verify_chip.py" >>"$LOG11" 2>&1 \
    || { morph_log_tail "$LOG11"; die "verify_chip failed"; }
ok "verify: PASS"
ok "log: $LOG11"