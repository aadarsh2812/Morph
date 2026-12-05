#!/usr/bin/env bash
# 06: CTS — BUFF00-only clock tree (keeps MISO negedge launch intact)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$PNR_DIR"
morph_require_cmd docker
morph_require_file "$PLACED_ODB"
morph_require_file "$TCL_DIR/cts.tcl"

echo "== Step 06: Clock tree synthesis =="
morph_openroad_stage 06_cts "$TCL_DIR/cts.tcl"

[ -s "$CTS_ODB" ] || die "CTS ODB not written: $CTS_ODB"
[ -s "$CTS_DEF" ] || die "CTS DEF not written: $CTS_DEF"
ok "odb: $CTS_ODB"
ok "def: $CTS_DEF"
