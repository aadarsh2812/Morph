#!/usr/bin/env bash
# 08: RC extraction — routed ODB -> SPEF (and SDF for reference)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/08_extraction"

mkdir -p "$LOG_DIR" "$(dirname -- "$SPEF_FILE")"
morph_require_cmd docker
morph_require_file "$ROUTED_ODB"
morph_require_file "$stage_dir/rcx.tcl"

rm -f -- "$SPEF_FILE" "$SDF_FILE"
echo "== Step 08: RC extraction =="
morph_openroad_stage 08_rcx "$stage_dir/rcx.tcl"

[ -s "$SPEF_FILE" ] || die "SPEF not written: $SPEF_FILE"
ok "spef: $SPEF_FILE"
if [ -f "$SDF_FILE" ]; then
    ok "sdf: $SDF_FILE"
fi