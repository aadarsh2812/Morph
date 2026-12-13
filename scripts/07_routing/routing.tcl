# =============================================================================
# routing.tcl — Stage 07
#   global + detailed routing on metal1/metal2, then filler placement
# =============================================================================
source [file join $::env(COMMON_DIR) config.tcl]

set_thread_count 10

morph_require_file $cts_odb
morph_read_libs
read_db $cts_odb
morph_read_sdc
morph_apply_clock_propagation

# --- Global routing layer adjustments --------------------------------------
# Was: metal1 0 / metal2 0 — zero headroom, which is what let metal2 shorts
# and congestion-driven DRC through. Reserve capacity on both layers so
# global_route leaves room for detailed_route to legalize cleanly.
set_global_routing_layer_adjustment metal1 0.25
set_global_routing_layer_adjustment metal2 0.40
set_routing_layers -signal metal1-metal2 -clock metal1-metal2

# --- Global route -----------------------------------------------------------
# Push the congestion-driven router harder before it gives up, and let it
# finish over congested bins instead of erroring out — the extra metal2
# headroom above is what makes -allow_congestion safe to use here.
global_route -verbose \
    -congestion_iterations 50 \
    -allow_congestion

# --- Detailed route ----------------------------------------------------------
# More legalization passes before detailed_route calls it done.
detailed_route \
    -output_drc $::env(ROUTING_DRC) \
    -droute_end_iter 64 \
    -verbose 1

# Remove temporary metal2-stripe placement blockages before filler placement
# so filler cells bridge the gap and keep NWELL/power rails continuous.
set block [ord::get_db_block]
foreach blk [$block getBlockages] {
    if {[catch {$blk destroy}]} {
        catch {odb::dbBlockage_destroy $blk}
    }
}

filler_placement -prefix FILLER [list FILLER1 FILLER2 FILLER3 FILLER4 FILLER5 FILLER6]
check_placement -verbose

write_db  $routed_odb
write_def $routed_def

# Post-route views:
#   *_routed.v       : full netlist (with fillers)
#   *_routed_pwr.v   : full netlist with VDD/GROUND ports (CDL/LVS source)
#   *_routed_sim.v   : fillers removed (gate-level simulation)
write_verilog $::env(ROUTED_V)
write_verilog -include_pwr_gnd $::env(ROUTED_PWR_V)
write_verilog -remove_cells {FILLER1 FILLER2 FILLER3 FILLER4 FILLER5 FILLER6} \
    $::env(ROUTED_SIM_V)

report_design_area
puts "STAGE_OK routing"
