# =============================================================================
# tcl/placement.tcl — Stage 05
#   global + detailed placement, one-site gaps disallowed
# =============================================================================
source $::env(TCL_DIR)/config.tcl

morph_require_file "$pnr_dir/morph_top_pdn_blocked.def"
morph_read_libs
read_def "pnr/morph_top_pdn_blocked.def"

add_global_connection -net VDD    -pin_pattern {^VDD$}    -power
add_global_connection -net GROUND -pin_pattern {^GROUND$} -ground
global_connect
morph_read_sdc

# Padding opens vertical metal2 pin-access tracks on every placed instance.
set_placement_padding -global -left 2 -right 2

global_placement -density $pl_target_density
detailed_placement -disallow_one_site_gaps
check_placement -verbose

write_db  "pnr/morph_top_placed.odb"
write_def "pnr/morph_top_placed.def"
puts "STAGE_OK placement"
