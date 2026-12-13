#!/usr/bin/env bash
export RTL_DIR="$PROJECT_ROOT/rtl"
export TB_DIR="$PROJECT_ROOT/tb"
export SDC_DIR="$PROJECT_ROOT/constraints"
export SCRIPTS_DIR="$PROJECT_ROOT/scripts"
export COMMON_DIR="$SCRIPTS_DIR/common"
export TECHNOLOGY_DIR="$PROJECT_ROOT/technology"
export RELEASES_DIR="$PROJECT_ROOT/releases"
export RELEASES_ROOT="$RELEASES_DIR"
export SDC_FILE="${SDC_FILE:-$SDC_DIR/morph_top.sdc}"
case "$SDC_FILE" in
    /*) ;;
    *) SDC_FILE="$PROJECT_ROOT/$SDC_FILE" ;;
esac

export RUN_ID="${RUN_ID:-${RUN:-}}"
if [[ ! "$RUN_ID" =~ ^([0-9]{8}_[0-9]{6}_([a-f0-9]{7,40}|unknown)(_[a-f0-9]+)?|preflight_[A-Za-z0-9_-]+)$ ]]; then
    printf 'ERROR: select an allocated run with RUN_ID or make run\n' >&2
    return 1
fi

if [ "${MORPH_CONTAINER:-}" = 1 ]; then
    if [ "$PROJECT_ROOT" != /morph/project ] || [ "${RUN_DIR:-}" != /morph/run ]; then
        printf 'ERROR: container run mounts are missing\n' >&2
        return 1
    fi
else
    expected_run="$PROJECT_ROOT/runs/$RUN_ID"
    if [ "${RUN_DIR:-$expected_run}" != "$expected_run" ] \
        || [ ! -d "$expected_run" ] || [ -L "$expected_run" ] \
        || [ -L "$PROJECT_ROOT/runs" ]; then
        printf 'ERROR: invalid run directory for %s\n' "$RUN_ID" >&2
        return 1
    fi
    export RUN_DIR="$expected_run"
    unset expected_run
fi
export WORK_DIR="$RUN_DIR/work"
export LOG_DIR="$RUN_DIR/logs/raw"
export REPORT_DIR="$RUN_DIR/reports/raw"
export SIGNOFF_REPORT_DIR="$REPORT_DIR/signoff"
export PHYSICAL_REPORT_DIR="$REPORT_DIR/physical_design"
export TIMING_REPORT_DIR="$REPORT_DIR/timing"
export PIC_DIR="$RUN_DIR/reports/pictures"

export SIM_DIR="$RUN_DIR/sim"
export RTL_SIM_DIR="$SIM_DIR/rtl"
export GATE_SIM_DIR="$SIM_DIR/gate"
export POSTLAYOUT_SIM_DIR="$SIM_DIR/postlayout"
export SYN_DIR="$RUN_DIR/syn"
export SYN_WORK_DIR="$SYN_DIR/intermediate"
export NETLIST="$SYN_DIR/netlist/morph_top_native.v"
export PATCHED_LIB="$SYN_WORK_DIR/cp8d_core_typ_patched.lib"
export ABC_LIB="$SYN_WORK_DIR/cp8d_core_abc.lib"

export PNR_DIR="$RUN_DIR/pnr"
export FP_ODB="$PNR_DIR/03_floorplan/morph_top_floorplan.odb"
export FP_DEF="$PNR_DIR/03_floorplan/morph_top_floorplan.def"
export PDN_ODB="$PNR_DIR/04_pdn/morph_top_pdn.odb"
export PDN_DEF="$PNR_DIR/04_pdn/morph_top_pdn.def"
export PDN_BLOCKED_DEF="$PNR_DIR/04_pdn/morph_top_pdn_blocked.def"
export PLACED_ODB="$PNR_DIR/05_placement/morph_top_placed.odb"
export PLACED_DEF="$PNR_DIR/05_placement/morph_top_placed.def"
export CTS_ODB="$PNR_DIR/06_cts/morph_top_cts.odb"
export CTS_DEF="$PNR_DIR/06_cts/morph_top_cts.def"
export ROUTED_ODB="$PNR_DIR/07_routing/morph_top_routed.odb"
export ROUTED_DEF="$PNR_DIR/07_routing/morph_top_routed.def"
export ROUTED_V="$PNR_DIR/07_routing/morph_top_routed.v"
export ROUTED_PWR_V="$PNR_DIR/07_routing/morph_top_routed_pwr.v"
export ROUTED_SIM_V="$PNR_DIR/07_routing/morph_top_routed_sim.v"
export ROUTING_DRC="$PHYSICAL_REPORT_DIR/morph_top_drt_drc.txt"
export SPEF_FILE="$PNR_DIR/08_extraction/morph_top.spef"
export SDF_FILE="$PNR_DIR/08_extraction/morph_top.sdf"

export SIGNOFF_DIR="$RUN_DIR/signoff"
export STA_DIR="$SIGNOFF_DIR/09_sta"
export POSTLAYOUT_DIR="$SIGNOFF_DIR/10_postlayout"
export CHIP_ASSEMBLY_DIR="$SIGNOFF_DIR/11_chip_assembly"
export CHIP_GDS_DIR="$CHIP_ASSEMBLY_DIR/gds"
export CHIP_CDL_DIR="$CHIP_ASSEMBLY_DIR/cdl"
export PADFRAME_DIR="$CHIP_ASSEMBLY_DIR/padframe"
export FRAME_ONLY_DIR="$CHIP_ASSEMBLY_DIR/frame_only"
export CORE_GDS_OUT="$CHIP_GDS_DIR/morph_top_core.gds"
export CHIP_GDS="$CHIP_GDS_DIR/morph_top_chip.gds"
export CORE_CDL_OUT="$CHIP_CDL_DIR/morph_top_core.cdl"
export CHIP_CDL="$CHIP_CDL_DIR/morph_top_chip.cdl"
export VERIFY_DIR="$SIGNOFF_DIR/12_physical_verification"
export DRC_DIR="$VERIFY_DIR/drc"
export LVS_DIR="$VERIFY_DIR/lvs"
export ANTENNA_DIR="$VERIFY_DIR/antenna"
export DRC_DB="$DRC_DIR/morph_top_drc.lyrdb"
export LVS_DB="$LVS_DIR/morph_top_lvs.lvsdb"
