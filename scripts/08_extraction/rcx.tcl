# =============================================================================
# rcx.tcl — Stage 08
#   parasitics from the routed database -> SPEF (and SDF for reference)
# =============================================================================
source [file join $::env(COMMON_DIR) config.tcl]

morph_require_file $routed_odb
morph_read_libs
read_db $routed_odb
morph_read_sdc
morph_apply_clock_propagation

# Use the PDK's OpenRCX extraction rules (same flow as PDK sample rcx_cp8d.tcl).
set rcx_rules $::env(RCX_RULES)
morph_require_file $rcx_rules

define_process_corner -ext_model_index 0 $rcx_rules
extract_parasitics -ext_model_file $rcx_rules

write_spef $::env(SPEF_FILE)
puts "STAGE_INFO spef: $::env(SPEF_FILE)"

if {[catch {
    read_spef $::env(SPEF_FILE)
    write_sdf $::env(SDF_FILE)
} err]} {
    puts "STAGE_WARN write_sdf failed: $err"
} else {
    puts "STAGE_INFO sdf: $::env(SDF_FILE)"
}

puts "STAGE_OK rcx"
