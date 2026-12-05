# =============================================================================
# tcl/rcx.tcl — Stage 08
#   parasitics from the routed database -> SPEF (and SDF for reference)
# =============================================================================
source $::env(TCL_DIR)/config.tcl

morph_require_file $routed_odb
morph_read_libs
read_db "pnr/morph_top_routed.odb"
morph_read_sdc
morph_apply_clock_propagation

# Use the PDK's OpenRCX extraction rules (same flow as PDK sample rcx_cp8d.tcl).
# Relative paths avoid spaces in $PROJECT_ROOT ("project morph").
set rcx_rules "src/scl_cp8d/libs.tech/openrcx/scl800.rcx.lib"
morph_require_file $rcx_rules

define_process_corner -ext_model_index 0 $rcx_rules
extract_parasitics -ext_model_file $rcx_rules

write_spef "pnr/morph_top.spef"
puts "STAGE_INFO spef: $::env(SPEF_FILE)"

if {[catch {
    read_spef "pnr/morph_top.spef"
    write_sdf "pnr/morph_top.sdf"
} err]} {
    puts "STAGE_WARN write_sdf failed: $err"
} else {
    puts "STAGE_INFO sdf: $::env(SDF_FILE)"
}

puts "STAGE_OK rcx"
