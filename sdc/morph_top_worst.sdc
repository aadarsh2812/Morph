# =============================================================================
# morph_top_worst.sdc — worst-case timing scenario for SCL CP8D morph_top
# -----------------------------------------------------------------------------
# Worst-case operating scenario for signoff-style checks:
#   - pessimistic SPI I/O delays (io_max = 10 ns, io_min = 2 ns)
#   - pessimistic MOSI hold requirement (mosi_min = 10 ns = 0.10 * period)
#   - pessimistic clock uncertainty (2.0 ns)
#   - async reset false paths retained
#
# Used by scripts/09_sta.sh when SDC_FILE=sdc/morph_top_worst.sdc is selected.
# Corner (library) selection remains min/typ/max via LIB_MIN/LIB_TYP/LIB_MAX;
# this file holds the worst-case *scenarios* for I/O delays / clock quality.
# =============================================================================

set clk_period 100.0
if {[info exists ::env(CLOCK_PERIOD)] && $::env(CLOCK_PERIOD) ne ""} {
    set clk_period $::env(CLOCK_PERIOD)
}
set clk_name SCLK
set clk_port SCLK

create_clock -name $clk_name -period $clk_period [get_ports $clk_port]

proc morph_net_traces_to {net_obj target_net_name {max_depth 32}} {
    set cur_net $net_obj
    array set visited {}
    for {set depth 0} {$depth < $max_depth} {incr depth} {
        if {[catch {set net_name [get_property $cur_net name]}]} {
            return 0
        }
        if {$net_name eq $target_net_name} {
            return 1
        }
        if {[info exists visited($net_name)]} {
            return 0
        }
        set visited($net_name) 1

        if {[catch {set drv_pins [get_pins -of_objects $cur_net -filter {direction == output}]}]} {
            return 0
        }
        if {[llength $drv_pins] != 1} {
            return 0
        }
        if {[catch {set drv_cells [get_cells -of_objects [lindex $drv_pins 0]]}]} {
            return 0
        }
        if {[llength $drv_cells] != 1} {
            return 0
        }
        if {[catch {set ref_name [get_property [lindex $drv_cells 0] ref_name]}]} {
            return 0
        }
        if {![string match "BUFF*" $ref_name]} {
            return 0
        }
        if {[catch {set buf_in_pins [get_pins -of_objects [lindex $drv_cells 0] -filter {direction == input}]}]} {
            return 0
        }
        if {[llength $buf_in_pins] != 1} {
            return 0
        }
        if {[catch {set next_nets [get_nets -of_objects [lindex $buf_in_pins 0]]}]} {
            return 0
        }
        if {[llength $next_nets] != 1} {
            return 0
        }
        set cur_net [lindex $next_nets 0]
    }
    return 0
}

proc morph_find_inverted_clock_nets {clk_net_name} {
    set found {}
    if {[catch {
        set cells [get_cells -hierarchical -filter {ref_name == INVR00}]
    }]} {
        return {}
    }
    foreach inst $cells {
        if {[catch {
            set in_pins  [get_pins -of_objects $inst -filter {direction == input}]
            set out_pins [get_pins -of_objects $inst -filter {direction == output}]
        }]} {
            continue
        }
        if {[llength $in_pins] != 1 || [llength $out_pins] != 1} {
            continue
        }
        if {[catch {
            set in_nets  [get_nets -of_objects [lindex $in_pins 0]]
            set out_nets [get_nets -of_objects [lindex $out_pins 0]]
        }]} {
            continue
        }
        if {[llength $in_nets] != 1 || [llength $out_nets] != 1} {
            continue
        }
        if {![morph_net_traces_to [lindex $in_nets 0] $clk_net_name]} {
            continue
        }
        if {[catch {set out_name [get_property [lindex $out_nets 0] name]}]} {
            continue
        }
        lappend found $out_name
    }
    return $found
}

set sclk_n_nets [morph_find_inverted_clock_nets $clk_port]

set sclk_n_clock ""
if {[llength $sclk_n_nets] == 0} {
    puts "SDC_WARN: no INVR00 driven by $clk_port found; MISO launch clock is SCLK"
    set sclk_n_clock $clk_name
} else {
    set idx 0
    foreach net $sclk_n_nets {
        if {$idx == 0} {
            set gname SCLK_N
        } else {
            set gname "SCLK_N_$idx"
        }
        create_generated_clock -name $gname \
            -source [get_ports $clk_port] \
            -divide_by 1 \
            -invert \
            [get_nets $net]
        puts "SDC_INFO: $gname <- inverted $clk_port on net $net"
        if {$idx == 0} {
            set sclk_n_clock $gname
        }
        incr idx
    }
}

# Worst-case SPI timing (fractions of period).
set io_max [expr {0.10 * $clk_period}]
set io_min [expr {0.02 * $clk_period}]
set mosi_min [expr {0.10 * $clk_period}]

set_input_delay -clock $clk_name -max $io_max [get_ports {MOSI CS_N RESET_N}]
set_input_delay -clock $clk_name -min $mosi_min [get_ports MOSI]
set_input_delay -clock $clk_name -min $io_min [get_ports {CS_N RESET_N}]

set_output_delay -clock $sclk_n_clock -max $io_max [get_ports MISO]
set_output_delay -clock $sclk_n_clock -min $io_min [get_ports MISO]

set_false_path -from [get_ports RESET_N]
set_false_path -from [get_ports CS_N]

set_clock_uncertainty 2.0 [get_clocks *]
set_clock_transition  2.0 [get_clocks *]
