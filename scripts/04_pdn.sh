#!/usr/bin/env bash
# 04: Power grid — 7 um metal1 followpins + sparse metal2 straps + ring
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$PNR_DIR"
morph_require_cmd docker
morph_require_file "$FP_ODB"
morph_require_file "$TCL_DIR/pdn.tcl"

echo "== Step 04: PDN =="
morph_openroad_stage 04_pdn "$TCL_DIR/pdn.tcl"

[ -s "$PDN_ODB" ] || die "PDN ODB not written: $PDN_ODB"
[ -s "$PDN_DEF" ] || die "PDN DEF not written: $PDN_DEF"
ok "odb: $PDN_ODB"
ok "def: $PDN_DEF"
