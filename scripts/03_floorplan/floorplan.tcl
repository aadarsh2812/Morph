# =============================================================================
# floorplan.tcl — Stage 03
#   netlist + SDC -> die/core, CORE rows (25.35 um), tracks, I/O pins
# =============================================================================
source [file join $::env(COMMON_DIR) config.tcl]

morph_read_libs
read_verilog {*}$verilog_files
link_design $top_module
morph_read_sdc

initialize_floorplan -site $row_site -die_area $die_area -core_area $core_area

# --- Delete every odd row ---------------------------------------------------
# Opens a full 25.35 um horizontal routing channel between active cell rows.
# NOTE: getRows()/dbRow_destroy are ODB API, not the stable Tcl command
# surface -- method names can shift between OpenROAD builds. If this errors,
# run `$block getRows` / check your odb Tcl bindings and paste the error back.
set block [ord::get_db_block]
set all_rows [$block getRows]
set row_idx 0
foreach row $all_rows {
    if {$row_idx % 2 == 1} {
        odb::dbRow_destroy $row
    }
    incr row_idx
}
puts "STAGE_INFO rows after odd-row deletion: [llength [$block getRows]]"

# Routing tracks measured from tech_cp8d.lef
make_tracks metal1 -x_offset 0    -x_pitch 3.7 -y_offset 0    -y_pitch 3.7
make_tracks metal2 -x_offset 1.95 -x_pitch 3.9 -y_offset 0    -y_pitch 3.9

# I/O pins on the core boundary.  Manual placement is required here: the
# automatic placer puts them on the die edge, where the pad-frame outer GROUND
# ring (0..48.7 um) and the pad bodies live.  Keep all five core signals just
# inside the 500..2500 um core rectangle so they can be wired to the pad core
# pins in the assembled top-level GDS.
#
# Bottom edge -> metal1, right edge -> metal2.  The x positions of the three
# bottom pins are unchanged from the 4 mm frame (PAD1/PAD3/PAD5 have the same
# origins); the right-edge pins move from x=3500 to x=2500.
place_pin -pin_name CS_N     -layer metal1 -location {575.1 500}
place_pin -pin_name RESET_N  -layer metal1 -location {1275.1 500}
place_pin -pin_name SCLK     -layer metal1 -location {1920.6 500}
place_pin -pin_name MOSI     -layer metal2 -location {2500 575.1}
place_pin -pin_name MISO     -layer metal2 -location {2500 1572.25}

set rows [[ord::get_db_block] getRows]
puts "STAGE_INFO rows: [llength $rows]"
puts "STAGE_INFO die: $die_area  core: $core_area  site: $row_site"

write_db  $fp_odb
write_def $fp_def
puts "STAGE_OK floorplan"
