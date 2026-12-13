#!/usr/bin/env bash
# CP8D_PDK_ROOT can point at an external PDK with libs.ref/ and libs.tech/.
export CP8D_PDK_ROOT="${CP8D_PDK_ROOT:-$TECHNOLOGY_DIR/pdk/scl_cp8d}"
case "$CP8D_PDK_ROOT" in
    /*) ;;
    *) CP8D_PDK_ROOT="$PROJECT_ROOT/$CP8D_PDK_ROOT" ;;
esac
export PDK_ROOT="$(dirname -- "$CP8D_PDK_ROOT")"
export PDK="$(basename -- "$CP8D_PDK_ROOT")"
export CP8D_REF="$CP8D_PDK_ROOT/libs.ref/digital_cp8d"
export CP8D_TECH="$CP8D_PDK_ROOT/libs.tech"

export LIB_TYP="$CP8D_REF/lib/cp8d_core_typ.lib"
export LIB_MIN="$CP8D_REF/lib/cp8d_core_min.lib"
export LIB_MAX="$CP8D_REF/lib/cp8d_core_max.lib"
export PAD_LIB_TYP="$CP8D_REF/lib/cp8d_pads_typ.lib"
export TECH_LEF="$CP8D_TECH/openlane/digital_cp8d/lef/tech_cp8d.lef"
export STREAM_TECH_LEF="$TECHNOLOGY_DIR/lef/tech_cp8d.lef"
export CELLS_LEF="$CP8D_REF/lef/core_cp8d.lef"
export PADS_LEF="$CP8D_REF/lef/pads_cp8d.lef"
export CORNER_LEF="$CP8D_REF/lef/corner_cp8d.lef"
export PATCHED_TECH_LEF="$TECHNOLOGY_DIR/lef/tech_cp8d_patched.lef"
export PATCHED_CELLS_LEF="$TECHNOLOGY_DIR/lef/core_cp8d_patched.lef"
export CORE_VERILOG="$CP8D_REF/verilog/cp8d.v"
export CORE_CDL="$CP8D_REF/cdl/core_iolib_cp8d.cdl"
export STD_CELLS_GDS="$CP8D_REF/gds/std_cells_cp8d.gds"
export PADS_GDS="$CP8D_REF/gds/pads_cp8d.gds"
export CORNER_GDS="$CP8D_REF/gds/CORNER.gds"
export LAYER_MAP="$CP8D_TECH/klayout/tech/scl_cp8d.map"
export RCX_RULES="$CP8D_TECH/openrcx/scl800.rcx.lib"
export DRC_DECK="$CP8D_TECH/klayout/tech/drc/drc.lydrc"
export LVS_DECK="$CP8D_TECH/klayout/tech/lvs/lvs.lylvs"
export DEF2GDS="$CP8D_REF/project_scl_cp8d/sample_project_files_cp8d/5_klayout/script/def2gds.py"

export PADFRAME_DB="$TECHNOLOGY_DIR/padframe/db/Padframe_database"
export PAD_GDS="$PADFRAME_DB/klayout/gds/io_pad_cp8d.gds"
export PAD_CDL="$PADFRAME_DB/klayout/lvs_cdl/io_pad_cp8d.cdl"
export FRAME_GDS="$PADFRAME_DB/pad_frame_gds/frame3mmx3mm.gds"
export FRAME_CDL="$PADFRAME_DB/pad_frame_cdl/frame3mmx3mm.cdl"
export SILICON_GDS="$TECHNOLOGY_DIR/silicon_id/$SILICON_NO.gds"
export OPENROAD_IMG=ghcr.io/the-openroad-project/openlane:ff5509f65b17bfa4068d5336495ab1718987ff69-amd64
export IMG="$OPENROAD_IMG"
