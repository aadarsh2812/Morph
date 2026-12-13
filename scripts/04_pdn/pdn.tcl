# =============================================================================
# pdn.tcl — Stage 04
#   power/ground grid: 7 um metal1 followpins + sparse metal2 straps + ring
# =============================================================================
source [file join $::env(COMMON_DIR) config.tcl]

morph_require_file $fp_odb
read_db $fp_odb
morph_read_sdc

add_global_connection -net VDD    -pin_pattern {^VDD$}    -power
add_global_connection -net GROUND -pin_pattern {^GROUND$} -ground
global_connect

set_voltage_domain -name CORE -power VDD -ground GROUND
define_pdn_grid -name "Core_1" -voltage_domain CORE -pins "metal2"

# 7 um metal1 followpins on every row.
add_pdn_stripe -grid "Core_1" -layer metal1 -width 7.0 -followpins -extend_to_core_ring

# Sparse vertical metal2 straps aligned to the metal2 track grid (offset 1.95, pitch 3.9):
#   core_llx = 503.1 um; 503.1 + 196.95 = 700.05 = 1.95 + 179 * 3.9 (on-track)
#   pitch 780.0 = 200 * 3.9 (VDD/GROUND alternate every 390.0 = 100 * 3.9 um)
# This keeps adjacent metal2 tracks clear of shorts and leaves >99% of
# vertical tracks open for signal routing.
add_pdn_stripe -grid "Core_1" -layer metal2 -width 2.5 -pitch 780.0 -offset 196.95 -extend_to_core_ring

add_pdn_connect -grid "Core_1" -layers {"metal1" "metal2"}
add_pdn_ring -grid "Core_1" -layer {"metal1" "metal2"} \
    -widths "30 30" -spacings "3 3" -core_offsets "30 30"

pdngen

write_db  $pdn_odb
write_def $pdn_def
puts "STAGE_OK pdn"
