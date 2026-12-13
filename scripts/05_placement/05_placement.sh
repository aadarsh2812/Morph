#!/usr/bin/env bash
# 05: Placement — global + detailed, one-site gaps disallowed
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/05_placement"

mkdir -p "$LOG_DIR" "$(dirname -- "$PLACED_ODB")"
morph_require_cmd docker
morph_require_cmd python3
morph_require_file "$PDN_DEF"
morph_require_file "$SCRIPTS_DIR/04_pdn/block_pdn_def.py"
morph_require_file "$stage_dir/placement.tcl"

mkdir -p "$(dirname -- "$PDN_BLOCKED_DEF")"
rm -f -- "$PLACED_ODB" "$PLACED_DEF" "$PDN_BLOCKED_DEF"
echo "== Step 05: Placement =="
python3 "$SCRIPTS_DIR/04_pdn/block_pdn_def.py" \
    --in-def "$PDN_DEF" \
    --out-def "$PDN_BLOCKED_DEF"
morph_openroad_stage 05_placement "$stage_dir/placement.tcl"

[ -s "$PLACED_ODB" ] || die "placement ODB not written: $PLACED_ODB"
[ -s "$PLACED_DEF" ] || die "placement DEF not written: $PLACED_DEF"
ok "odb: $PLACED_ODB"
ok "def: $PLACED_DEF"
