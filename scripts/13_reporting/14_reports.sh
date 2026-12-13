#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
run_id="${1:-${RUN_ID:-}}"
if [[ -z "$run_id" ]]; then
    printf 'Usage: %s RUN_ID [--base BASE_ID]\n' "$0" >&2
    exit 2
fi
if (( $# )); then
    shift
fi
exec python3 -B "$root/scripts/13_reporting/qor.py" "$run_id" "$@"
