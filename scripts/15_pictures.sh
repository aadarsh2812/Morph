#!/usr/bin/env bash
# 15: Layout pictures (KLayout screenshots of the assembled chip)
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -euo pipefail

mkdir -p "$PIC_DIR"
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$TOOLS_DIR/layout_png.py"

echo "== Step 15: Layout pictures =="

# Full chip
MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_chip.png" \
    klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_chip_png.log" 2>&1 \
    || echo "WARNING: full chip PNG failed (see $LOG_DIR/15_chip_png.log)"

# Core only (if exists)
if [ -f "$CORE_GDS_OUT" ]; then
    MORPH_GDS="$CORE_GDS_OUT" MORPH_PNG="$PIC_DIR/morph_top_core.png" \
        klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_core_png.log" 2>&1 \
        || echo "WARNING: core PNG failed (see $LOG_DIR/15_core_png.log)"
fi

# Zoomed view of core area
MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_chip_core_zoom.png" \
    MORPH_ZOOM="500,500,2500,2500" \
    klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_zoom_png.log" 2>&1 \
    || echo "WARNING: zoom PNG failed (see $LOG_DIR/15_zoom_png.log)"

# Top-left identification marks.  In the 3 mm full-die view these are only
# a few pixels wide, so provide dedicated high-resolution zooms.
# The marks were moved (translation only, no scaling) from the bottom-left
# corner into the clear top-left area requested by the user.
#   SCL logo instance : x=743..793 um, y=2621..2686 um
#   Silicon block     : x=518..788 um, y=2561..2621 um
#
# The pad library repeats each mark on all process layers (1..11) and also
# draws full-cell boundary boxes on layers 28 and 999.  Rendering everything
# produces a rainbow blob.  Isolate the graphic layers and merge them to one
# colour so the logo and number are unambiguous.
MARK_LAYERS="1,2,3,4,5,6,7,8,9,10,11"

MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_logo_zoom.png" \
    MORPH_ZOOM="735,2612,800,2695" MORPH_PNG_W=1600 MORPH_PNG_H=1900 \
    MORPH_ONLY_LAYERS="$MARK_LAYERS" MORPH_MONO=white \
    klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_logo_png.log" 2>&1 \
    || echo "WARNING: logo PNG failed (see $LOG_DIR/15_logo_png.log)"

MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_silicon_zoom.png" \
    MORPH_ZOOM="508,2551,798,2631" MORPH_PNG_W=2400 MORPH_PNG_H=680 \
    MORPH_ONLY_LAYERS="$MARK_LAYERS" MORPH_MONO=white \
    klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_silicon_png.log" 2>&1 \
    || echo "WARNING: silicon-number PNG failed (see $LOG_DIR/15_silicon_png.log)"

MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_id_zoom.png" \
    MORPH_ZOOM="508,2551,803,2696" MORPH_PNG_W=2400 MORPH_PNG_H=1160 \
    MORPH_ONLY_LAYERS="$MARK_LAYERS" MORPH_MONO=white \
    klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_id_png.log" 2>&1 \
    || echo "WARNING: ID PNG failed (see $LOG_DIR/15_id_png.log)"

# Context view: the relocated marks in the top-left of the die, rendered with
# all layers so their position relative to the top pads and core is visible.
MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_marks_placement.png" \
    MORPH_ZOOM="350,2480,1000,2760" MORPH_PNG_W=2400 MORPH_PNG_H=1035 \
    klayout -b -zz -r "$TOOLS_DIR/layout_png.py" >"$LOG_DIR/15_marks_placement_png.log" 2>&1 \
    || echo "WARNING: marks-placement PNG failed (see $LOG_DIR/15_marks_placement_png.log)"

ok "pictures: $PIC_DIR"
ls -la "$PIC_DIR"