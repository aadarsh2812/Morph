#!/usr/bin/env bash
# 03: Floorplan — die/core, CORE rows, tracks, I/O pins
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/03_floorplan"

mkdir -p "$LOG_DIR" "$(dirname -- "$FP_ODB")"
morph_require_cmd docker
morph_require_file "$NETLIST"
morph_require_file "$stage_dir/floorplan.tcl"

rm -f -- "$FP_ODB" "$FP_DEF"
echo "== Step 03: Floorplan =="
morph_openroad_stage 03_floorplan "$stage_dir/floorplan.tcl"

[ -s "$FP_ODB" ] || die "floorplan ODB not written: $FP_ODB"
[ -s "$FP_DEF" ] || die "floorplan DEF not written: $FP_DEF"
grep -E "STAGE_INFO" "$LOG_DIR/03_floorplan.log" | sed 's/^/  /' || true
ok "odb: $FP_ODB"
ok "def: $FP_DEF"
