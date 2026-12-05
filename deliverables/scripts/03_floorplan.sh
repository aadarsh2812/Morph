#!/usr/bin/env bash
# 03: Floorplan — die/core, CORE rows, tracks, I/O pins
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$PNR_DIR"
morph_require_cmd docker
morph_require_file "$NETLIST"
morph_require_file "$TCL_DIR/floorplan.tcl"

echo "== Step 03: Floorplan =="
morph_openroad_stage 03_floorplan "$TCL_DIR/floorplan.tcl"

[ -s "$FP_ODB" ] || die "floorplan ODB not written: $FP_ODB"
[ -s "$FP_DEF" ] || die "floorplan DEF not written: $FP_DEF"
grep -E "STAGE_INFO" "$LOG_DIR/03_floorplan.log" | sed 's/^/  /' || true
ok "odb: $FP_ODB"
ok "def: $FP_DEF"
