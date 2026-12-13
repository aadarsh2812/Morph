#!/usr/bin/env bash
# 06: CTS — BUFF00-only clock tree (keeps MISO negedge launch intact)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/06_cts"

mkdir -p "$LOG_DIR" "$(dirname -- "$CTS_ODB")"
morph_require_cmd docker
morph_require_file "$PLACED_ODB"
morph_require_file "$stage_dir/cts.tcl"

rm -f -- "$CTS_ODB" "$CTS_DEF"
echo "== Step 06: Clock tree synthesis =="
morph_openroad_stage 06_cts "$stage_dir/cts.tcl"

[ -s "$CTS_ODB" ] || die "CTS ODB not written: $CTS_ODB"
[ -s "$CTS_DEF" ] || die "CTS DEF not written: $CTS_DEF"
ok "odb: $CTS_ODB"
ok "def: $CTS_DEF"
