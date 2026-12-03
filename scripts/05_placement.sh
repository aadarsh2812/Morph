#!/usr/bin/env bash
# 05: Placement — global + detailed, one-site gaps disallowed
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR" "$PNR_DIR"
morph_require_cmd docker
morph_require_cmd python3
morph_require_file "$PDN_DEF"
morph_require_file "$TOOLS_DIR/block_pdn_def.py"
morph_require_file "$TCL_DIR/placement.tcl"

echo "== Step 05: Placement =="
python3 "$TOOLS_DIR/block_pdn_def.py" \
    --in-def "$PDN_DEF" \
    --out-def "$PNR_DIR/morph_top_pdn_blocked.def"
morph_openroad_stage 05_placement "$TCL_DIR/placement.tcl"

[ -s "$PLACED_ODB" ] || die "placement ODB not written: $PLACED_ODB"
[ -s "$PLACED_DEF" ] || die "placement DEF not written: $PLACED_DEF"
ok "odb: $PLACED_ODB"
ok "def: $PLACED_DEF"
