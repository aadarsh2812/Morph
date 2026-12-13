# =============================================================================
# cts.tcl — Stage 06
#   clock tree with BUFF00 only (an inverter would shift the MISO negedge)
# =============================================================================
source [file join $::env(COMMON_DIR) config.tcl]

morph_require_file $placed_odb
morph_read_libs
read_db $placed_odb
morph_read_sdc
morph_apply_clock_propagation

set_wire_rc -clock -resistance 1.0e-1 -capacitance 2.0e-16
clock_tree_synthesis -root_buf BUFF00 -buf_list "BUFF00" -sink_clustering_enable
repair_clock_nets

# Re-apply padding before legalizing: CTS legalization can otherwise collapse
# placement padding back to 0, undoing what placement.tcl set.
set_placement_padding -global -left 2 -right 2
detailed_placement -disallow_one_site_gaps

write_db  $cts_odb
write_def $cts_def
puts "STAGE_OK cts"
