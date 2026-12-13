#!/usr/bin/env bash
# Build the selected run's assembled chip, or explicitly build frame only.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"
morph_require_cmd klayout

case "${1:-}" in
    "")
        export MORPH_CORE_GDS="$CORE_GDS_OUT"
        export MORPH_OUT_GDS="$CHIP_GDS"
        export MORPH_ASSEMBLY_MANIFEST="$PADFRAME_DIR/morph_top_chip_manifest.txt"
        morph_require_file "$MORPH_CORE_GDS"
        ;;
    --frame-only)
        export MORPH_CORE_GDS=""
        export MORPH_OUT_GDS="$FRAME_ONLY_DIR/morph_top_chip.gds"
        export MORPH_ASSEMBLY_MANIFEST="$FRAME_ONLY_DIR/morph_top_chip_manifest.txt"
        ;;
    *)
        die "usage: build_chip.sh [--frame-only]"
        ;;
esac
for input in "$FRAME_GDS" "$PAD_GDS" "$SILICON_GDS"; do morph_require_file "$input"; done
mkdir -p "$(dirname -- "$MORPH_OUT_GDS")" "$(dirname -- "$MORPH_ASSEMBLY_MANIFEST")"
rm -f -- "$MORPH_OUT_GDS" "$MORPH_ASSEMBLY_MANIFEST"
klayout -b -r "$SCRIPTS_DIR/11_chip_assembly/build_chip.py"
morph_require_file "$MORPH_OUT_GDS"
morph_require_file "$MORPH_ASSEMBLY_MANIFEST"
