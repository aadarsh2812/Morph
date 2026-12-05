#!/usr/bin/env bash
# =============================================================================
# env.sh — shared environment for the morph_top SCL CP8D tapeout flow
# -----------------------------------------------------------------------------
# Source this from every script:
#     source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
#
# Directory layout (only scripts/ is ordered; everything else is a tool or data):
#     rtl/       RTL source
#     tb/        testbenches (RTL stress + gate-level)
#     sdc/       hand-written timing constraints (morph_top.sdc)
#     syn/       Yosys netlist + patched Liberty
#     tcl/       OpenROAD stage scripts
#     tools/     Python/shell helpers
#     scripts/   00..16 ordered flow entry points
#     pnr/       OpenROAD databases, DEF, SPEF, SDF
#     reports/   timing / DRC / LVS reports
#     log/       one log per numbered step
#     padframe/  frame database + assembled chip
#     pictures/  layout previews
#
# The project path contains a space ("project morph"); always quote it.
# =============================================================================

_morph_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PROJECT_ROOT="$_morph_root"

# -----------------------------------------------------------------------------
# PDK location
#   CP8D_PDK_ROOT : .../open_pdks/scl_cp8d          (contains libs.ref, libs.tech)
#   PDK_ROOT      : .../open_pdks                    (PDK convention used by the
#   PDK           : scl_cp8d                          PDK's own Tcl scripts)
# -----------------------------------------------------------------------------
if [ -f "/home/gold/project morph/src/scl_cp8d/libs.ref/digital_cp8d/lib/cp8d_core_typ.lib" ]; then
    CP8D_PDK_ROOT="/home/gold/project morph/src/scl_cp8d"
fi

if [ -z "${CP8D_PDK_ROOT:-}" ]; then
    for _cand in \
        "/home/gold/cp8d_bridge/pdk/extracted/my_dtech_cp8d/Open_Source_SCL_0.8micron_PDK_digital/open_source_scl_cp8d/open_pdks/scl_cp8d" \
        "$HOME/my_dtech_cp8d/Open_Source_SCL_0.8micron_PDK_digital/open_source_scl_cp8d/open_pdks/scl_cp8d"
    do
        if [ -f "$_cand/libs.ref/digital_cp8d/lib/cp8d_core_typ.lib" ]; then
            CP8D_PDK_ROOT="$_cand"
            break
        fi
    done
fi

if [ -z "${CP8D_PDK_ROOT:-}" ] || [ ! -f "$CP8D_PDK_ROOT/libs.ref/digital_cp8d/lib/cp8d_core_typ.lib" ]; then
    echo "ERROR: CP8D PDK not found." >&2
    echo "       Set CP8D_PDK_ROOT to the directory containing libs.ref/ and libs.tech/." >&2
    echo "       Expected: \$CP8D_PDK_ROOT/libs.ref/digital_cp8d/lib/cp8d_core_typ.lib" >&2
    return 1 2>/dev/null || exit 1
fi

export CP8D_PDK_ROOT
export PDK_ROOT="$(dirname "$CP8D_PDK_ROOT")"
export PDK="$(basename "$CP8D_PDK_ROOT")"
export CP8D_REF="$CP8D_PDK_ROOT/libs.ref/digital_cp8d"
export CP8D_TECH="$CP8D_PDK_ROOT/libs.tech"

# -----------------------------------------------------------------------------
# PDK files
# -----------------------------------------------------------------------------
export LIB_TYP="$CP8D_REF/lib/cp8d_core_typ.lib"
export LIB_MIN="$CP8D_REF/lib/cp8d_core_min.lib"
export LIB_MAX="$CP8D_REF/lib/cp8d_core_max.lib"
export PAD_LIB_TYP="$CP8D_REF/lib/cp8d_pads_typ.lib"

export TECH_LEF="$CP8D_TECH/openlane/digital_cp8d/lef/tech_cp8d.lef"
export CELLS_LEF="$CP8D_REF/lef/core_cp8d.lef"
export PADS_LEF="$CP8D_REF/lef/pads_cp8d.lef"
export CORNER_LEF="$CP8D_REF/lef/corner_cp8d.lef"

export CORE_VERILOG="$CP8D_REF/verilog/cp8d.v"
export CORE_CDL="$CP8D_REF/cdl/core_iolib_cp8d.cdl"
export STD_CELLS_GDS="$CP8D_REF/gds/std_cells_cp8d.gds"
export PADS_GDS="$CP8D_REF/gds/pads_cp8d.gds"
export CORNER_GDS="$CP8D_REF/gds/CORNER.gds"
export LAYER_MAP="$CP8D_TECH/klayout/tech/scl_cp8d.map"

export DRC_DECK="$CP8D_TECH/klayout/tech/drc/drc.lydrc"
export LVS_DECK="$CP8D_TECH/klayout/tech/lvs/lvs.lylvs"
export DEF2GDS="$CP8D_REF/project_scl_cp8d/sample_project_files_cp8d/5_klayout/script/def2gds.py"

# -----------------------------------------------------------------------------
# Pad-frame database (extracted from Padframe_database.zip)
# -----------------------------------------------------------------------------
export PADFRAME_DB="$PROJECT_ROOT/padframe/db/Padframe_database"
export PAD_GDS="$PADFRAME_DB/klayout/gds/io_pad_cp8d.gds"
export PAD_CDL="$PADFRAME_DB/klayout/lvs_cdl/io_pad_cp8d.cdl"
export FRAME_GDS="$PADFRAME_DB/pad_frame_gds/frame3mmx3mm.gds"
export FRAME_CDL="$PADFRAME_DB/pad_frame_cdl/frame3mmx3mm.cdl"

# -----------------------------------------------------------------------------
# Project directories and flow outputs
# -----------------------------------------------------------------------------
export RTL_DIR="$PROJECT_ROOT/rtl"
export TB_DIR="$PROJECT_ROOT/tb"
export SDC_DIR="$PROJECT_ROOT/sdc"
export SYN_DIR="$PROJECT_ROOT/syn"
export TCL_DIR="$PROJECT_ROOT/tcl"
export TOOLS_DIR="$PROJECT_ROOT/tools"
export PNR_DIR="$PROJECT_ROOT/pnr"
export REPORT_DIR="$PROJECT_ROOT/reports"
export LOG_DIR="$PROJECT_ROOT/log"
export PIC_DIR="$PROJECT_ROOT/pictures"
export DELIV_DIR="$PROJECT_ROOT/deliverables"

export SDC_FILE="${SDC_FILE:-$SDC_DIR/morph_top.sdc}"
export NETLIST="$SYN_DIR/morph_top_native.v"
export PATCHED_LIB="$SYN_DIR/libpatch/cp8d_core_typ_patched.lib"
export ABC_LIB="$SYN_DIR/libpatch/cp8d_core_abc.lib"

export CHIP_GDS="$PROJECT_ROOT/padframe/morph_top_chip.gds"
export CHIP_CDL="$PROJECT_ROOT/padframe/morph_top_chip.cdl"

# Silicon number (foundry-issued) + final top-cell naming.
#   final top cell = $SILICON_NO (default OS0001 from src/OS0001.gds)
#   final GDS      = <SILICON>_<DESIGN>_<DDMMYYYY>_<VERSION>.gds
export SILICON_NO="${SILICON_NO:-OS0001}"
export TOP_CELL="${TOP_CELL:-$SILICON_NO}"

# Stage databases / DEF (written by tcl/*.tcl)
export FP_ODB="$PNR_DIR/morph_top_floorplan.odb"
export FP_DEF="$PNR_DIR/morph_top_floorplan.def"
export PDN_ODB="$PNR_DIR/morph_top_pdn.odb"
export PDN_DEF="$PNR_DIR/morph_top_pdn.def"
export PLACED_ODB="$PNR_DIR/morph_top_placed.odb"
export PLACED_DEF="$PNR_DIR/morph_top_placed.def"
export CTS_ODB="$PNR_DIR/morph_top_cts.odb"
export CTS_DEF="$PNR_DIR/morph_top_cts.def"
export ROUTED_ODB="$PNR_DIR/morph_top_routed.odb"
export ROUTED_DEF="$PNR_DIR/morph_top_routed.def"
export ROUTED_V="$PNR_DIR/morph_top_routed.v"
export ROUTED_SIM_V="$PNR_DIR/morph_top_routed_sim.v"
export CORE_CDL_OUT="$PNR_DIR/morph_top_core.cdl"
export CORE_GDS_OUT="$PNR_DIR/morph_top_core.gds"
export SPEF_FILE="$PNR_DIR/morph_top.spef"
export SDF_FILE="$PNR_DIR/morph_top.sdf"

# -----------------------------------------------------------------------------
# Tools
# -----------------------------------------------------------------------------
export OPENROAD_IMG="ghcr.io/the-openroad-project/openlane:ff5509f65b17bfa4068d5336495ab1718987ff69-amd64"
export IMG="$OPENROAD_IMG"

# Make user-local tools (sta, yosys wrappers, ...) visible.
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac

# Docker Desktop may expose its CLI under WSL only via the Windows interop
# path. Add it when the WSL integration binary is not already on PATH.
if ! command -v docker >/dev/null 2>&1 && \
   [ -d "/mnt/c/Program Files/Docker/Docker/resources/bin" ]; then
    export PATH="/mnt/c/Program Files/Docker/Docker/resources/bin:$PATH"
fi

# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
die() {
    echo "ERROR: $*" >&2
    exit 1
}

ok() {
    echo "  ok: $*"
}

morph_require_file() {
    [ -f "$1" ] || die "required file not found: $1"
}

morph_require_dir() {
    [ -d "$1" ] || die "required directory not found: $1"
}

morph_require_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "required command not found: $1"
}

# Run a command inside the OpenROAD/OpenLane container.
#   - same absolute paths inside and outside (the PDK Tcl scripts expect it)
#   - --user keeps generated files owned by the invoking user
#   - HOME=/tmp keeps tools from writing into the project
ol_run() {
    docker run --rm \
        --user "$(id -u):$(id -g)" \
        -e HOME=/tmp \
        -e PROJECT_ROOT="$PROJECT_ROOT" \
        -e CP8D_PDK_ROOT="$CP8D_PDK_ROOT" \
        -e PDK_ROOT="$PDK_ROOT" \
        -e PDK="$PDK" \
        -e TCL_DIR="$TCL_DIR" \
        -e TECH_LEF="$TECH_LEF" \
        -e CELLS_LEF="$CELLS_LEF" \
        -e PADS_LEF="$PADS_LEF" \
        -e CORNER_LEF="$CORNER_LEF" \
        -e ROUTED_V="$ROUTED_V" \
        -e ROUTED_SIM_V="$ROUTED_SIM_V" \
        -e SPEF_FILE="$SPEF_FILE" \
        -e SDF_FILE="$SDF_FILE" \
        -e CLOCK_PERIOD="${CLOCK_PERIOD:-}" \
        -v "$PROJECT_ROOT:$PROJECT_ROOT" \
        -v "$PDK_ROOT:$PDK_ROOT" \
        -w "$PROJECT_ROOT" \
        "$OPENROAD_IMG" \
        bash -c "$*"
}

# Show the tail of a log after a failure.
morph_log_tail() {
    local log="$1"
    [ -f "$log" ] || return 0
    echo "---- tail of $log ----" >&2
    tail -n 40 "$log" >&2
    echo "----------------------" >&2
}
# Run a numbered step's Tcl stage in OpenROAD and capture its log.
#   morph_openroad_stage <logname> <tcl-script>

morph_openroad_stage() {
    local logname="$1"
    local script="$2"
    local log="$LOG_DIR/${logname}.log"
    mkdir -p "$LOG_DIR"
    # OpenSTA source chokes on spaces in paths ("project morph").
    # Symlink project root to /tmp/morph_proj inside Docker (no spaces),
    # so [info script] and all subsequent Tcl source calls are space-free.
    local rel_script
    rel_script="$(realpath --relative-to="$PROJECT_ROOT" "$script")"
    echo "  running OpenROAD stage: $script"
    if ! ol_run "ln -sfn \"$PROJECT_ROOT\" /tmp/morph_proj && openroad -exit /tmp/morph_proj/$rel_script" >"$log" 2>&1; then
        morph_log_tail "$log"
        die "OpenROAD stage failed: $logname"
    fi
    if grep -q "STAGE_FAIL" "$log"; then
        morph_log_tail "$log"
        die "OpenROAD stage reported STAGE_FAIL: $logname"
    fi
    ok "log: $log"
}
