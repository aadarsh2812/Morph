# =============================================================================
# tcl/gds_cdl.tcl — Stage 11 (inside OpenROAD)
#   routed ODB -> core CDL using the PDK masters file
#
# IMPORTANT: write_cdl splits its arguments on spaces, so the paths MUST be
# relative to the project root (ol_run sets -w $PROJECT_ROOT). Absolute paths
# such as "/home/gold/project morph/..." are parsed as multiple arguments and
# fail with ODB-0283.
# =============================================================================

read_db "pnr/morph_top_routed.odb"

if {![file exists "pnr/core_iolib_cp8d.cdl"]} {
    error "masters CDL not found: pnr/core_iolib_cp8d.cdl"
}

write_cdl -masters "pnr/core_iolib_cp8d.cdl" "pnr/morph_top_core.cdl"

if {![file exists "pnr/morph_top_core.cdl"]} {
    error "write_cdl did not produce pnr/morph_top_core.cdl"
}
puts "STAGE_OK gds_cdl"
