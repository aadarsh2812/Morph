#!/usr/bin/env bash
# Generate a Yosys-friendly copy of the CP8D core Liberty. (morph_top)
#
# The PDK Liberty writes FF expressions with padding inside the quotes:
#   ff("QX" , "QY") { next_state : " D " ; clocked_on : " C  " ; }
# Yosys 0.71+ treats " D " / " C  " as signal names with spaces and therefore
# maps zero DFFs. Normalize the ff state names and trim the expressions.
#
# Usage: bash scripts/02_synthesis/make_patched_lib.sh [input.lib] [output.lib]
set -euo pipefail

source "$(dirname -- "${BASH_SOURCE[0]}")/../../config/env.sh"

IN="${1:-$LIB_TYP}"
OUT="${2:-$PATCHED_LIB}"

morph_require_file "$IN"
mkdir -p "$(dirname "$OUT")"

sed -E \
  -e 's/ff[[:space:]]*\([[:space:]]*"([^"]+)"[[:space:]]*,[[:space:]]*"([^"]+)"[[:space:]]*\)/ff("\1","\2")/' \
  -e 's/(next_state|clocked_on|clear|preset)[[:space:]]*:[[:space:]]*"[[:space:]]*([^"[:space:]]+)[[:space:]]*"/\1 : "\2"/' \
  "$IN" > "$OUT"

echo "patched Liberty: $OUT"
grep -m 2 -A2 'ff(' "$OUT"
