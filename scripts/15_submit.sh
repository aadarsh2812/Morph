#!/usr/bin/env bash
# 15_submit: Archive deliverables for tapeout submission (clean tree)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

echo "== Step 15: Archive deliverables =="

DESIGN="${DESIGN_NAME:-morph_top}"
DATE_STR="${DATE:-04122026}"
VER="${VERSION:-v0}"
SILICON="${SILICON_NO:-OS0001}"
FINAL_BASE="${SILICON}_${DESIGN}_${DATE_STR}_${VER}"

# Clean deliverables tree
rm -rf "$DELIV_DIR"
mkdir -p "$DELIV_DIR"/{cdl,gds,reports,scripts,upload}

# Final GDS
cp "$CHIP_GDS" "$DELIV_DIR/gds/${FINAL_BASE}.gds"
ok "final GDS: $DELIV_DIR/gds/${FINAL_BASE}.gds"

# CDL
cp "$CHIP_CDL" "$DELIV_DIR/cdl/morph_top_chip.cdl"
cp "$PNR_DIR/morph_top_core.cdl" "$DELIV_DIR/cdl/morph_top_core.cdl"
cp "$PROJECT_ROOT/padframe/io_pad_cp8d.cdl" "$DELIV_DIR/cdl/io_pad_cp8d.cdl"
cp "$PROJECT_ROOT/padframe/core_iolib_cp8d.cdl" "$DELIV_DIR/cdl/core_iolib_cp8d.cdl"

# Reports
cp "$REPORT_DIR/morph_top_drc.lyrdb" "$DELIV_DIR/reports/${FINAL_BASE}_drc.txt"
cp "$REPORT_DIR/morph_top_lvs_status.txt" "$DELIV_DIR/reports/morph_top_lvs_status.txt"
cp "$REPORT_DIR/morph_top_lvs.lvsdb" "$DELIV_DIR/reports/morph_top_lvs.lvsdb"
cp "$REPORT_DIR/morph_top_antenna.rpt" "$DELIV_DIR/reports/morph_top_antenna.rpt"
cp "$REPORT_DIR"/sta_*.rpt "$DELIV_DIR/reports/" 2>/dev/null || true

# Scripts/helpers (if present)
for f in assemble_chip.py lvs_morph.lvs; do
  [ -f "$PROJECT_ROOT/scripts/$f" ] && cp "$PROJECT_ROOT/scripts/$f" "$DELIV_DIR/scripts/$f"
done

# Upload package
cp "$DELIV_DIR/gds/${FINAL_BASE}.gds" "$DELIV_DIR/upload/"
cp "$DELIV_DIR/reports/${FINAL_BASE}_drc.txt" "$DELIV_DIR/upload/"

# Checksums
(cd "$DELIV_DIR" && md5sum "gds/${FINAL_BASE}.gds" > "reports/${FINAL_BASE}.md5")
cp "$DELIV_DIR/reports/${FINAL_BASE}.md5" "$DELIV_DIR/upload/"
(cd "$DELIV_DIR" && sha256sum "gds/${FINAL_BASE}.gds" > SHA256SUMS)

# Manifest
{
  echo "morph_top SCL CP8D deliverables"
  echo "Generated: $(date -u +"%Y-%m-%d %H:%M:%S UTC")"
  echo
  echo "Files:"
  (cd "$DELIV_DIR" && find . -type f | sort)
} > "$DELIV_DIR/MANIFEST.txt"

ok "manifest: $DELIV_DIR/MANIFEST.txt"
ok "checksums: $DELIV_DIR/SHA256SUMS"
ls -la "$DELIV_DIR"
