#!/usr/bin/env bash
# Assemble padframe/morph_top_chip.gds with KLayout's embedded Python.
#
# Frame only (no core yet):
#   bash scripts/build_chip.sh
#
# With a post-P&R core GDS:
#   MORPH_CORE_GDS=scripts/morph_top.gds bash scripts/build_chip.sh
set -euo pipefail

source "$(dirname "$0")/../env.sh"
cd "$PROJECT_ROOT"

command -v klayout >/dev/null 2>&1 || {
    echo "ERROR: klayout not found in PATH" >&2
    exit 1
}

export MORPH_FRAME_GDS="${MORPH_FRAME_GDS:-$FRAME_GDS}"
export MORPH_PAD_GDS="${MORPH_PAD_GDS:-$PAD_GDS}"
export MORPH_OUT_GDS="${MORPH_OUT_GDS:-$CHIP_GDS}"
export MORPH_CORE_GDS="${MORPH_CORE_GDS:-}"

klayout -b -r "$PROJECT_ROOT/tools/build_chip.py"
