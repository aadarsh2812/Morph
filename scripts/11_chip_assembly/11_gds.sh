#!/usr/bin/env bash
# Stream out and assemble the routed core, then generate the chip LVS CDL.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/11_chip_assembly"
mkdir -p "$LOG_DIR" "$WORK_DIR" "$CHIP_GDS_DIR" "$CHIP_CDL_DIR" "$PADFRAME_DIR"
for tool in docker klayout python3; do morph_require_cmd "$tool"; done
for path in "$ROUTED_ODB" "$ROUTED_DEF" "$DEF2GDS" "$STREAM_TECH_LEF" \
    "$CELLS_LEF" "$CORNER_LEF" "$PADS_LEF" "$STD_CELLS_GDS" "$PADS_GDS" \
    "$CORNER_GDS" "$LAYER_MAP" "$CORE_CDL" "$PAD_CDL"; do
    morph_require_file "$path"
done

rm -f -- "$CORE_GDS_OUT" "$CHIP_GDS" "$CORE_CDL_OUT" "$CHIP_CDL"
log="$LOG_DIR/11_gds.log"
printf 'Raw assembly log: %s\n' "$log"
exec 3>&2
exec >"$log" 2>&1
trap 'morph_log_tail "$log" >&3' ERR

# The vendor script splits list arguments on spaces. Give it local aliases
# in a unique run workspace so it can use the original vendor code and inputs.
stream_dir=$(mktemp -d "$WORK_DIR/streamout.XXXXXXXX")
cleanup_streamout() {
    rm -f -- "$stream_dir"/{tech.lef,cells.lef,corner.lef,pads.lef,cells.gds,pads.gds,corner.gds,layer.map,core.gds,routed.def}
    rmdir -- "$stream_dir"
}
trap cleanup_streamout EXIT
cd "$stream_dir"
ln -s -- "$STREAM_TECH_LEF" tech.lef
ln -s -- "$CELLS_LEF" cells.lef
ln -s -- "$CORNER_LEF" corner.lef
ln -s -- "$PADS_LEF" pads.lef
ln -s -- "$STD_CELLS_GDS" cells.gds
ln -s -- "$PADS_GDS" pads.gds
ln -s -- "$CORNER_GDS" corner.gds
ln -s -- "$LAYER_MAP" layer.map
python3 "$stage_dir/patch_def_drc.py" --in "$ROUTED_DEF" --out routed.def
klayout -b -zz -r "$DEF2GDS" \
    -rd "in_def=routed.def" -rd "out_gds=core.gds" \
    -rd "tech_lef=tech.lef" -rd "cell_lefs=cells.lef,corner.lef,pads.lef" \
    -rd "in_gds=cells.gds,pads.gds,corner.gds" -rd "layer_map=layer.map"
morph_require_file core.gds
mv -- core.gds "$CORE_GDS_OUT"
cd "$WORK_DIR"

ol_run openroad -exit /morph/project/scripts/11_chip_assembly/gds_cdl.tcl
grep -q '^STAGE_OK gds_cdl$' "$log"
if grep -iqE '^(error:|\[error|STAGE_FAIL)' "$log"; then
    die "GDS/CDL tool reported an error: $log"
fi
morph_require_file "$CORE_CDL_OUT"
python3 "$stage_dir/patch_core_cdl.py" --in "$CORE_CDL_OUT" --out "$CORE_CDL_OUT"

bash "$stage_dir/build_chip.sh"
morph_require_file "$CHIP_GDS"

# Keep all relative .include targets beside the chip CDL. Pad compensation
# for the extracted IPSH00 diode is applied to a copy of the vendor CDL.
python3 "$stage_dir/patch_pad_cdl.py" \
    --in "$PAD_CDL" --out "$CHIP_CDL_DIR/io_pad_cp8d.cdl"
python3 "$stage_dir/gen_cdl.py" --core-cdl "$CORE_CDL_OUT" \
    --masters-cdl "$CORE_CDL" --out "$CHIP_CDL" --metadata-dir "$PADFRAME_DIR"
morph_require_file "$CHIP_CDL"

MORPH_VERIFY_GDS="$CHIP_GDS" klayout -b -r "$SCRIPTS_DIR/12_physical_verification/verify_chip.py"
ok "chip assembly complete: $CHIP_ASSEMBLY_DIR"
