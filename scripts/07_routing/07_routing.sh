#!/usr/bin/env bash
# 07: Routing — global + detailed on metal1/metal2, filler placement
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/07_routing"

mkdir -p "$LOG_DIR" "$(dirname -- "$ROUTED_ODB")"
morph_require_cmd docker
morph_require_file "$CTS_ODB"
morph_require_file "$stage_dir/routing.tcl"

mkdir -p "$PHYSICAL_REPORT_DIR"
rm -f -- "$ROUTED_ODB" "$ROUTED_DEF" "$ROUTED_V" "$ROUTED_PWR_V" "$ROUTED_SIM_V" "$ROUTING_DRC"
echo "== Step 07: Routing =="
morph_openroad_stage 07_routing "$stage_dir/routing.tcl"

[ -s "$ROUTED_ODB" ]  || die "routed ODB not written: $ROUTED_ODB"
[ -s "$ROUTED_DEF" ]  || die "routed DEF not written: $ROUTED_DEF"
[ -s "$ROUTED_V" ]    || die "post-route Verilog not written: $ROUTED_V"
[ -s "$ROUTED_SIM_V" ]|| die "sim post-route Verilog not written: $ROUTED_SIM_V"
ok "odb: $ROUTED_ODB"
ok "def: $ROUTED_DEF"
ok "v  : $ROUTED_V (with fillers)"
ok "v  : $ROUTED_SIM_V (fillers removed)"
