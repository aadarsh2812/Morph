#!/usr/bin/env bash
# 17: Tapeout guideline audit (Section 3b/3III) for the assembled chip GDS
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$LOG_DIR"
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$TOOLS_DIR/tapeout_audit.py"

echo "== Step 18: Tapeout guideline audit =="

# Audit the Silicon-named deliverable when it has already been archived by
# 15_submit.sh; otherwise audit the working chip GDS (naming checks will fail
# until the final copy exists).
AUDIT_GDS="$CHIP_GDS"
if [ -n "${SILICON_NO:-}" ]; then
    FINAL_GDS="$DELIV_DIR/gds/${SILICON_NO}_${DESIGN_NAME:-MORPH_TOP}_${DATE:-04122026}_${VERSION:-V0}.gds"
    if [ -f "$FINAL_GDS" ]; then
        AUDIT_GDS="$FINAL_GDS"
    else
        FINAL_GDS_FLAT="$DELIV_DIR/${SILICON_NO}_${DESIGN_NAME:-MORPH_TOP}_${DATE:-04122026}_${VERSION:-V0}.gds"
        if [ -f "$FINAL_GDS_FLAT" ]; then
            AUDIT_GDS="$FINAL_GDS_FLAT"
        fi
    fi
fi

MORPH_GDS="$AUDIT_GDS" \
MORPH_DRC_RPT="$REPORT_DIR/morph_top_drc.lyrdb" \
MORPH_LVS_LOG="$LOG_DIR/13_lvs.log" \
MORPH_LVS_STATUS="$REPORT_DIR/morph_top_lvs_status.txt" \
    klayout -b -zz -r "$TOOLS_DIR/tapeout_audit.py" | tee "$LOG_DIR/18_tapeout_audit.log"

# Final naming run with the issued Silicon number block:
#   SILICON_NO=OS0001 DESIGN_NAME=MORPH_TOP DATE=04122026 VERSION=V0 \
#       bash scripts/18_tapeout_audit.sh
