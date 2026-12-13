#!/usr/bin/env bash
# Frame-only artifacts and verification are isolated from assembled-chip outputs.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/11_chip_assembly"
mkdir -p "$LOG_DIR" "$FRAME_ONLY_DIR"
morph_require_cmd python3
morph_require_cmd klayout
for file in "$PAD_CDL" "$CORE_CDL" "$DRC_DECK"; do morph_require_file "$file"; done

frame_gds="$FRAME_ONLY_DIR/morph_top_chip.gds"
frame_cdl="$FRAME_ONLY_DIR/morph_top_chip.cdl"
frame_report="$FRAME_ONLY_DIR/frame_drc.lyrdb"
rm -f -- "$frame_report" "$frame_cdl"

{
    cp -- "$PAD_CDL" "$FRAME_ONLY_DIR/io_pad_cp8d.cdl"
    python3 "$stage_dir/gen_cdl.py" --frame-only \
        --masters-cdl "$CORE_CDL" --out "$frame_cdl" --metadata-dir "$FRAME_ONLY_DIR"
} >"$LOG_DIR/17_padframe_gen_cdl.log" 2>&1

bash "$stage_dir/build_chip.sh" --frame-only >"$LOG_DIR/17_padframe_build_chip.log" 2>&1
MORPH_VERIFY_GDS="$frame_gds" klayout -b -r "$SCRIPTS_DIR/12_physical_verification/verify_chip.py" \
    >"$LOG_DIR/17_padframe_verify.log" 2>&1

klayout -b -r "$DRC_DECK" \
    -rd "input=$frame_gds" -rd "top_cell=$TOP_CELL" -rd "report1=$frame_report" \
    >"$LOG_DIR/17_padframe_drc.log" 2>&1
morph_require_file "$frame_report"
count=$(python3 - "$frame_report" <<'PY'
import sys
import xml.etree.ElementTree as ET

report = ET.parse(sys.argv[1]).getroot()
items = report.find("items")
if report.tag != "report-database" or items is None:
    raise SystemExit("Invalid KLayout DRC report database")
print(len(items.findall("item")))
PY
)
[ "$count" = 0 ] || die "Frame-only DRC has $count violations: $frame_report"
ok "frame-only DRC: $frame_report"
