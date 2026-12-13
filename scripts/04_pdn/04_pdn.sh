#!/usr/bin/env bash
# 04: Power grid — 7 um metal1 followpins + sparse metal2 straps + ring
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/04_pdn"

mkdir -p "$LOG_DIR" "$(dirname -- "$PDN_ODB")"
morph_require_cmd docker
morph_require_file "$FP_ODB"
morph_require_file "$stage_dir/pdn.tcl"

rm -f -- "$PDN_ODB" "$PDN_DEF"
echo "== Step 04: PDN =="
morph_openroad_stage 04_pdn "$stage_dir/pdn.tcl"

[ -s "$PDN_ODB" ] || die "PDN ODB not written: $PDN_ODB"
[ -s "$PDN_DEF" ] || die "PDN DEF not written: $PDN_DEF"
ok "odb: $PDN_ODB"
ok "def: $PDN_DEF"
