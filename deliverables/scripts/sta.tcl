# =============================================================================
# tcl/sta.tcl — Stage 09 (OpenSTA) at min/typ/max corners
#   pre-layout : syn/morph_top_native.v
#   post-route : pnr/morph_top_routed_sim.v + pnr/morph_top.spef (if present)
#
# Override the netlist with STA_NETLIST=/path/to/netlist.v.
# Corner is selected via STA_CORNER (min/typ/max) and STA_LIB.
# =============================================================================

set project_root $::env(PROJECT_ROOT)
set report_dir   "reports"

set sdc_file     $::env(SDC_FILE)
if {![info exists ::env(SDC_FILE)] || $::env(SDC_FILE) eq ""} {
    set sdc_file "sdc/morph_top.sdc"
}

# Liberty file from environment (set by 09_sta.sh per corner)
if {![info exists ::env(STA_LIB)] || $::env(STA_LIB) eq ""} {
    error "STA_LIB environment variable not set"
}
set liberty_file $::env(STA_LIB)

set corner "typ"
if {[info exists ::env(STA_CORNER)] && $::env(STA_CORNER) ne ""} {
    set corner $::env(STA_CORNER)
}

# Netlist selection: explicit override > post-route > synthesis
if {[info exists ::env(STA_NETLIST)] && $::env(STA_NETLIST) ne ""} {
    set netlist $::env(STA_NETLIST)
} elseif {[file exists "pnr/morph_top_routed_sim.v"]} {
    set netlist "pnr/morph_top_routed_sim.v"
} else {
    set netlist "syn/morph_top_native.v"
}

puts "STAGE_INFO netlist: $netlist"
puts "STAGE_INFO sdc    : $sdc_file"
puts "STAGE_INFO lib    : $liberty_file ($corner corner)"

read_verilog $netlist
read_liberty $liberty_file
link_design morph_top
read_sdc $sdc_file

set spef "pnr/morph_top.spef"
if {[file exists $spef]} {
    if {[catch {read_spef $spef} err]} {
        puts "STAGE_WARN read_spef failed: $err"
    } else {
        puts "STAGE_INFO spef: $spef"
    }
}

set_propagated_clock [all_clocks]

# Reports with corner suffix
report_checks -path_delay max -format full_clock_expanded > "$report_dir/sta_setup_${corner}.rpt"
report_checks -path_delay min -format full_clock_expanded > "$report_dir/sta_hold_${corner}.rpt"
report_checks -path_delay max -format summary > "$report_dir/sta_setup_summary_${corner}.rpt"
report_checks -path_delay min -format summary > "$report_dir/sta_hold_summary_${corner}.rpt"
report_worst_slack -max > "$report_dir/sta_wns_setup_${corner}.rpt"
report_worst_slack -min > "$report_dir/sta_wns_hold_${corner}.rpt"
report_tns -max > "$report_dir/sta_tns_setup_${corner}.rpt"
report_tns -min > "$report_dir/sta_tns_hold_${corner}.rpt"

# Recovery/removal checks for async reset paths (RESET_N, spi_reset_n).
# If the OpenSTA build does not support -recovery/-removal, record an explicit
# error in the report (non-silent) and continue.
if {[catch {report_checks -recovery -format full_clock_expanded > "$report_dir/sta_recovery_${corner}.rpt"} err]} {
    set fp [open "$report_dir/sta_recovery_${corner}.rpt" w]
    puts $fp "ERROR: report_checks -recovery not supported or failed: $err"
    close $fp
    puts "STAGE_WARN recovery check unavailable: $err"
}
if {[catch {report_checks -removal -format full_clock_expanded > "$report_dir/sta_removal_${corner}.rpt"} err]} {
    set fp [open "$report_dir/sta_removal_${corner}.rpt" w]
    puts $fp "ERROR: report_checks -removal not supported or failed: $err"
    close $fp
    puts "STAGE_WARN removal check unavailable: $err"
}
if {[catch {report_checks -recovery -format summary > "$report_dir/sta_recovery_summary_${corner}.rpt"} err]} {
    set fp [open "$report_dir/sta_recovery_summary_${corner}.rpt" w]
    puts $fp "ERROR: report_checks -recovery summary not supported or failed: $err"
    close $fp
}
if {[catch {report_checks -removal -format summary > "$report_dir/sta_removal_summary_${corner}.rpt"} err]} {
    set fp [open "$report_dir/sta_removal_summary_${corner}.rpt" w]
    puts $fp "ERROR: report_checks -removal summary not supported or failed: $err"
    close $fp
}

# Write SDF for post-layout simulation at this corner
file mkdir pnr
write_sdf -divider . -include_typ "pnr/morph_top_${corner}.sdf"
puts "STAGE_INFO sdf: pnr/morph_top_${corner}.sdf"

# Also print the headline numbers to the step log.
report_worst_slack -max
report_worst_slack -min
report_tns -max
report_tns -min
puts "--- recovery/removal ---"
if {[catch {report_checks -recovery -format summary} err]} { puts "STAGE_WARN recovery summary unavailable: $err" }
if {[catch {report_checks -removal -format summary} err]} { puts "STAGE_WARN removal summary unavailable: $err" }

puts "STAGE_OK sta"
exit
