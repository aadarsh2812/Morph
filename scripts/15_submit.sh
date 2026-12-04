#!/usr/bin/env bash
# 15_submit: Archive deliverables for tapeout submission
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$DELIV_DIR"

echo "== Step 15: Archive deliverables =="

DESIGN="${DESIGN_NAME:-morph_top}"
DATE_STR="${DATE:-04122026}"
VER="${VERSION:-v0}"

# Core GDS (post-P&R)
if [ -f "$CORE_GDS_OUT" ]; then
    cp "$CORE_GDS_OUT" "$DELIV_DIR/morph_top_core.gds"
    ok "core GDS: $DELIV_DIR/morph_top_core.gds"
fi

# Full chip GDS
if [ -f "$CHIP_GDS" ]; then
    cp "$CHIP_GDS" "$DELIV_DIR/morph_top_chip.gds"
    ok "chip GDS: $DELIV_DIR/morph_top_chip.gds"
fi

# Chip CDL (LVS netlist) and its self-contained includes
if [ -f "$CHIP_CDL" ]; then
    cp "$CHIP_CDL" "$DELIV_DIR/morph_top_chip.cdl"
    ok "chip CDL: $DELIV_DIR/morph_top_chip.cdl"
fi
for f in io_pad_cp8d.cdl core_iolib_cp8d.cdl morph_top_core.cdl \
         morph_top_padmap.csv unused_pad_ties.txt morph_top_chip_manifest.txt; do
    if [ -f "$PROJECT_ROOT/padframe/$f" ]; then
        cp "$PROJECT_ROOT/padframe/$f" "$DELIV_DIR/$f"
    elif [ -f "$PROJECT_ROOT/pnr/$f" ]; then
        cp "$PROJECT_ROOT/pnr/$f" "$DELIV_DIR/$f"
    fi
done

# Post-route netlists and parasitic/timing data
for f in morph_top_routed.v morph_top_routed_sim.v morph_top.spef morph_top.sdf; do
    if [ -f "$PNR_DIR/$f" ]; then
        cp "$PNR_DIR/$f" "$DELIV_DIR/$f"
    fi
done

# Timing reports (all corners)
for f in "$REPORT_DIR"/sta_*.rpt; do
    [ -f "$f" ] && cp "$f" "$DELIV_DIR/"
done

# DRC / LVS reports
for f in morph_top_drc.lyrdb morph_top_lvs.lvsdb morph_top_antenna.rpt; do
    if [ -f "$REPORT_DIR/$f" ]; then
        cp "$REPORT_DIR/$f" "$DELIV_DIR/$f"
    fi
done

# Final naming with the issued Silicon number block (per SCL tapeout audit):
#   final GDS      : <SILICON>_<DESIGN>_<DDMMYYYY>_<VERSION>.gds
#   final DRC rep  : <SILICON>_<DESIGN>_<DDMMYYYY>_<VERSION>_drc.txt
if [ -n "${SILICON_NO:-}" ]; then
    FINAL_GDS="${SILICON_NO}_${DESIGN}_${DATE_STR}_${VER}.gds"
    FINAL_DRC="${SILICON_NO}_${DESIGN}_${DATE_STR}_${VER}_drc.txt"
    if [ -f "$CHIP_GDS" ]; then
        cp "$CHIP_GDS" "$DELIV_DIR/$FINAL_GDS"
        ok "final GDS (Silicon naming): $DELIV_DIR/$FINAL_GDS"
    fi
    if [ -f "$REPORT_DIR/morph_top_drc.lyrdb" ]; then
        cp "$REPORT_DIR/morph_top_drc.lyrdb" "$DELIV_DIR/$FINAL_DRC"
        ok "final DRC report (Silicon naming): $DELIV_DIR/$FINAL_DRC"
    fi
fi

# LVS status (must be PASS; no waiver)
if [ -f "$REPORT_DIR/morph_top_lvs_status.txt" ]; then
    cp "$REPORT_DIR/morph_top_lvs_status.txt" "$DELIV_DIR/morph_top_lvs_status.txt"
    ok "LVS status: $DELIV_DIR/morph_top_lvs_status.txt"
fi

# Manifest
{
    echo "morph_top SCL CP8D deliverables"
    echo "Generated: $(date -u +"%Y-%m-%d %H:%M:%S UTC")"
    echo
    echo "Files:"
    ls -la "$DELIV_DIR"
} > "$DELIV_DIR/MANIFEST.txt"

# Checksums for the deliverables (relative to the deliverables directory).
(
    cd "$DELIV_DIR"
    md5sum $(find . -maxdepth 1 -type f ! -name 'MD5SUMS.txt' -printf '%f\n' | sort)
) > "$DELIV_DIR/MD5SUMS.txt"

ok "manifest: $DELIV_DIR/MANIFEST.txt"
ok "checksums: $DELIV_DIR/MD5SUMS.txt"
ls -la "$DELIV_DIR"
