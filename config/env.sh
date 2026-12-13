#!/usr/bin/env bash
# Source once in each stage wrapper. The runner allocates the run directory.
export PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
source "$PROJECT_ROOT/config/design.sh" || return 1
source "$PROJECT_ROOT/config/paths.sh" || return 1
source "$PROJECT_ROOT/config/technology.sh" || return 1
mkdir -p "$WORK_DIR" "$LOG_DIR" "$REPORT_DIR" || return 1

export PYTHONDONTWRITEBYTECODE=1
if [ -n "${HOME:-}" ] && [ -d "$HOME/.local/bin" ]; then
    export PATH="$HOME/.local/bin:$PATH"
fi

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

ok() {
    printf '  ok: %s\n' "$*"
}

morph_require_file() {
    [ -f "$1" ] && [ -s "$1" ] || die "required file missing or empty: $1"
}

morph_require_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "required command not found: $1"
}

morph_log_tail() {
    local log="$1"
    if [ -f "$log" ]; then
        printf 'Last 40 lines of %s\n' "$log" >&2
        tail -n 40 "$log" >&2
    fi
}

# Keep OpenROAD's command-line paths free of spaces inside Docker. Only the
# selected run is writable. Bind a custom SDC as a file, including external SDCs.
ol_run() {
    morph_require_cmd docker
    morph_require_file "$LIB_TYP"
    morph_require_file "$SDC_FILE"
    docker run --rm \
        --user "$(id -u):$(id -g)" \
        --mount "type=bind,src=$PROJECT_ROOT,dst=/morph/project,readonly" \
        --mount "type=bind,src=$RUN_DIR,dst=/morph/run" \
        --mount "type=bind,src=$CP8D_PDK_ROOT,dst=/morph/pdk,readonly" \
        --mount "type=bind,src=$SDC_FILE,dst=/morph/input.sdc,readonly" \
        --workdir /morph/run \
        --env HOME=/morph/run/work \
        --env MORPH_CONTAINER=1 --env RUN_ID --env RUN_DIR=/morph/run \
        --env CP8D_PDK_ROOT=/morph/pdk --env SDC_FILE=/morph/input.sdc \
        --env CLOCK_PERIOD --env SILICON_NO --env TOP_CELL \
        "$OPENROAD_IMG" \
        bash -euo pipefail -c 'source /morph/project/config/env.sh; exec "$@"' -- "$@"
}

morph_openroad_stage() {
    local stage="$1" script="$2" log="$LOG_DIR/$1.log"
    local relative_script="${script#"$PROJECT_ROOT/"}"
    morph_require_file "$script"
    mkdir -p "$LOG_DIR"
    if ! ol_run openroad -exit "/morph/project/$relative_script" >"$log" 2>&1 \
        || ! grep -q '^STAGE_OK ' "$log" \
        || grep -iqE '^(error:|\[error|STAGE_FAIL)' "$log"; then
        morph_log_tail "$log"
        die "OpenROAD stage failed: $stage"
    fi
    ok "log: $log"
}
