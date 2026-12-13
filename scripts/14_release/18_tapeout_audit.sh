#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$here/../../config/env.sh"
: "${RELEASE_ID:?Provide a release ID}"
mkdir -p "$LOG_DIR"
[[ "$RELEASE_ID" =~ ^OS[0-9]{4}_[A-Za-z0-9]+_[0-9]{8}_V[0-9]+$ ]] || die "Invalid release ID"
IFS=_ read -r silicon DESIGN_NAME DATE VERSION <<< "$RELEASE_ID"
[[ "$silicon" == "$SILICON_NO" ]] || die "Silicon ID mismatch"
export DESIGN_NAME DATE VERSION
export DELIV_DIR="$RELEASES_DIR/$RELEASE_ID"
export MORPH_GDS="$DELIV_DIR/gds/$RELEASE_ID.gds"
export MORPH_DRC_RPT="$DELIV_DIR/reports/${RELEASE_ID}_drc.txt"
export MORPH_LVS_LOG="$DELIV_DIR/logs/raw/13_lvs.log"
export MORPH_LVS_STATUS="$DELIV_DIR/reports/morph_top_lvs_status.txt"
grep -Fxq "Run: $RUN_ID" "$DELIV_DIR/MANIFEST.txt" || die "Wrong source run"
(cd "$DELIV_DIR" && sha256sum --check --quiet SHA256SUMS && md5sum --check "reports/$RELEASE_ID.md5")
klayout -b -zz -r "$here/tapeout_audit.py" 2>&1 | tee "$LOG_DIR/18_tapeout_audit.log"
