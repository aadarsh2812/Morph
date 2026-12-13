#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$here/../../config/env.sh"
: "${RELEASE_ID:?Provide a release ID}"
mkdir -p "$LOG_DIR"
python3 "$here/package.py" 2>&1 | tee "$LOG_DIR/15_submit.log"
