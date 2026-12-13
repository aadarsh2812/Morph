#!/usr/bin/env bash
# 16: Layout pictures (KLayout screenshots of the assembled chip)
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
stage_dir="$SCRIPTS_DIR/13_reporting"

mkdir -p "$PIC_DIR" "$LOG_DIR"
morph_require_cmd klayout
morph_require_file "$CHIP_GDS"
morph_require_file "$stage_dir/layout_png.py"

echo "== Step 16: Layout pictures =="

# Full chip
MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_chip.png" \
    klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_chip_png.log" 2>&1 \
    || die "full chip PNG failed (see $LOG_DIR/16_pictures_chip_png.log)"

# Core only (if exists)
if [ -f "$CORE_GDS_OUT" ]; then
    MORPH_GDS="$CORE_GDS_OUT" MORPH_PNG="$PIC_DIR/morph_top_core.png" \
        klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_core_png.log" 2>&1 \
        || echo "WARNING: core PNG failed (see $LOG_DIR/16_pictures_core_png.log)"
fi

# Zoomed view of core area
MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_chip_core_zoom.png" \
    MORPH_ZOOM="500,500,2500,2500" \
    klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_zoom_png.log" 2>&1 \
    || echo "WARNING: zoom PNG failed (see $LOG_DIR/16_pictures_zoom_png.log)"

# Bottom-left identification marks (SCL tapeout rule).  In the 3 mm full-die
# view these are only a few pixels wide, so provide dedicated high-resolution
# zooms.  They are placed in the first clear pocket above the ~48 um frame
# metal band, not on the die edge.
#   Silicon block     : x=60..330 um, y=150..210 um
#   SCL logo instance : x=285..335 um, y=210..275 um
#
# The pad library repeats each mark on all process layers (1..11) and also
# draws full-cell boundary boxes on layers 28 and 999.  Rendering everything
# produces a rainbow blob.  Isolate the graphic layers and merge them to one
# colour so the logo and number are unambiguous.
MARK_LAYERS="1,2,3,4,5,6,7,8,9,10,11"

MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_logo_zoom.png" \
    MORPH_ZOOM="275,200,345,285" MORPH_PNG_W=1600 MORPH_PNG_H=1900 \
    MORPH_ONLY_LAYERS="$MARK_LAYERS" MORPH_MONO=white \
    klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_logo_png.log" 2>&1 \
    || echo "WARNING: logo PNG failed (see $LOG_DIR/16_pictures_logo_png.log)"

MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_silicon_zoom.png" \
    MORPH_ZOOM="50,140,340,220" MORPH_PNG_W=2400 MORPH_PNG_H=680 \
    MORPH_ONLY_LAYERS="$MARK_LAYERS" MORPH_MONO=white \
    klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_silicon_png.log" 2>&1 \
    || echo "WARNING: silicon-number PNG failed (see $LOG_DIR/16_pictures_silicon_png.log)"

MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_id_zoom.png" \
    MORPH_ZOOM="50,140,345,285" MORPH_PNG_W=2400 MORPH_PNG_H=1160 \
    MORPH_ONLY_LAYERS="$MARK_LAYERS" MORPH_MONO=white \
    klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_id_png.log" 2>&1 \
    || echo "WARNING: ID PNG failed (see $LOG_DIR/16_pictures_id_png.log)"

# Context view: the relocated marks in the bottom-left of the die, rendered
# with all layers so their position relative to the bottom pads/core is visible.
MORPH_GDS="$CHIP_GDS" MORPH_PNG="$PIC_DIR/morph_top_marks_placement.png" \
    MORPH_ZOOM="0,0,700,420" MORPH_PNG_W=2400 MORPH_PNG_H=1440 \
    klayout -b -zz -r "$stage_dir/layout_png.py" >"$LOG_DIR/16_pictures_marks_placement_png.log" 2>&1 \
    || echo "WARNING: marks-placement PNG failed (see $LOG_DIR/16_pictures_marks_placement_png.log)"

ok "pictures: $PIC_DIR"
ls -la "$PIC_DIR"