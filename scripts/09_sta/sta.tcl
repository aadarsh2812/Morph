# Post-route static timing analysis using the run's routed netlist and SPEF.
set report_dir $::env(STA_REPORT_DIR)
set sdc_file $::env(SDC_FILE)
set liberty_file $::env(STA_LIB)
set corner $::env(STA_CORNER)
set netlist $::env(ROUTED_SIM_V)

puts "STAGE_INFO netlist: $netlist"
puts "STAGE_INFO sdc    : $sdc_file"
puts "STAGE_INFO lib    : $liberty_file ($corner corner)"

read_verilog $netlist
read_liberty $liberty_file
link_design $::env(TOP_MODULE)
set sta_recovery_removal_checks_enabled 1
puts "STAGE_INFO sta_recovery_removal_checks_enabled: $sta_recovery_removal_checks_enabled"
read_sdc $sdc_file

read_spef $::env(SPEF_FILE)
puts "STAGE_INFO spef: $::env(SPEF_FILE)"

set_propagated_clock [all_clocks]

# Reports with corner suffix
report_checks -path_delay max -format full_clock_expanded > "$report_dir/sta_setup_${corner}.txt"
report_checks -path_delay min -format full_clock_expanded > "$report_dir/sta_hold_${corner}.txt"
report_checks -path_delay max -format summary > "$report_dir/sta_setup_summary_${corner}.txt"
report_checks -path_delay min -format summary > "$report_dir/sta_hold_summary_${corner}.txt"
report_worst_slack -max > "$report_dir/sta_wns_setup_${corner}.txt"
report_worst_slack -min > "$report_dir/sta_wns_hold_${corner}.txt"
report_tns -max > "$report_dir/sta_tns_setup_${corner}.txt"
report_tns -min > "$report_dir/sta_tns_hold_${corner}.txt"

proc report_async_checks {path_delay format out_file label} {
    # Query OpenSTA's built-in "asynchronous" path group (recovery=max, removal=min).
    set cmd [list report_checks -path_group asynchronous -path_delay $path_delay -format $format]
    if {$out_file ne ""} {
        lappend cmd > $out_file
    }
    if {[catch $cmd err]} {
        if {$out_file ne ""} {
            set fp [open $out_file w]
            puts $fp "ERROR: report_checks -path_group asynchronous -path_delay $path_delay failed: $err"
            close $fp
        }
        puts "STAGE_WARN $label failed: $err"
    }
}

# Recovery/removal checks for async reset paths (RESET_N, spi_reset_n).
report_async_checks max full_clock_expanded "$report_dir/sta_recovery_${corner}.txt" "recovery check"
report_async_checks min full_clock_expanded "$report_dir/sta_removal_${corner}.txt" "removal check"
report_async_checks max summary "$report_dir/sta_recovery_summary_${corner}.txt" "recovery summary"
report_async_checks min summary "$report_dir/sta_removal_summary_${corner}.txt" "removal summary"

# Write SDF for post-layout simulation at this corner
write_sdf -divider . -include_typ $::env(STA_SDF)
puts "STAGE_INFO sdf: $::env(STA_SDF)"

# Also print the headline numbers to the step log.
report_worst_slack -max
report_worst_slack -min
report_tns -max
report_tns -min
puts "--- recovery/removal (asynchronous path group) ---"
report_async_checks max summary "" "recovery summary"
report_async_checks min summary "" "removal summary"
puts "--- check_types (recovery/removal/min_pulse_width) ---"
if {[catch {report_check_types -recovery -removal -min_pulse_width} err]} {
    puts "STAGE_WARN report_check_types unavailable: $err"
}

puts "STAGE_OK sta"
exit
