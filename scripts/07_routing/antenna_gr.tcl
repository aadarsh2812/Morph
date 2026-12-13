# =============================================================================
# antenna_gr.tcl — antenna check after an in-memory global route
#
# The OpenROAD antenna checker attaches to global-routing guides.  Reloading
# the routed ODB loses those guides and crashes in loadGuidesFromDB(), so this
# script reproduces stage 07's global route from the CTS database and checks
# antennas immediately afterwards, without writing any design outputs.
# =============================================================================
source [file join $::env(COMMON_DIR) config.tcl]

set_thread_count 10
morph_require_file $cts_odb
morph_read_libs
read_db $cts_odb
morph_read_sdc
morph_apply_clock_propagation

set_global_routing_layer_adjustment metal1 0.25
set_global_routing_layer_adjustment metal2 0.40
set_routing_layers -signal metal1-metal2 -clock metal1-metal2

global_route -verbose \
    -congestion_iterations 50 \
    -allow_congestion

# With zero violations this OpenROAD build prints the ANT summary but does
# not create -report_file.  scripts/07_antenna.sh writes the stored report.
if {[catch {check_antennas -verbose} msg]} {
    puts "STAGE_FAIL antenna: $msg"
    error $msg
}
puts "STAGE_OK antenna"
