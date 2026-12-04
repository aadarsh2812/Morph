#!/usr/bin/env bash
# 08: RC extraction — routed ODB -> SPEF (and SDF for reference)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$PNR_DIR" "$REPORT_DIR"
morph_require_cmd docker
morph_require_file "$ROUTED_ODB"
morph_require_file "$TCL_DIR/rcx.tcl"

echo "== Step 08: RC extraction =="
morph_openroad_stage 08_rcx "$TCL_DIR/rcx.tcl"

[ -s "$SPEF_FILE" ] || die "SPEF not written: $SPEF_FILE"
ok "spef: $SPEF_FILE"
if [ -f "$SDF_FILE" ]; then
    ok "sdf: $SDF_FILE"
fi