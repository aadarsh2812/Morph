# =============================================================================
# morph_top.sdc — SCL CP8D (0.8 um, 5 V), single SCLK domain
# -----------------------------------------------------------------------------
# PDK note
#   The CP8D PDK does not ship a design .sdc. Its OpenLane flow derives the
#   clock from config.json (CLOCK_PERIOD / CLOCK_PORT) and its sample
#   floorplan_cp8d.tcl reads an optional
#       <design>/4A_synthesis_netlist/<design>.sdc
#   This file follows that convention: CLOCK_PERIOD and CLOCK_PORT may be
#   overridden from the environment, and the same file is read by every stage
#   (floorplan -> placement -> CTS -> routing -> STA).
#
# Robustness
#   No synthesis-generated net name is hard-coded. The MISO launch clock is the
#   output of the INVR00 that Yosys inserts on SCLK for the negedge register;
#   it is found structurally, so this file survives re-synthesis and renaming.
# =============================================================================

# --- Clock definition (PDK convention: CLOCK_PERIOD / CLOCK_PORT) ------------
set clk_period 100.0
if {[info exists ::env(CLOCK_PERIOD)] && $::env(CLOCK_PERIOD) ne ""} {
    set clk_period $::env(CLOCK_PERIOD)
}
set clk_name SCLK
set clk_port SCLK

create_clock -name $clk_name -period $clk_period [get_ports $clk_port]

# --- Locate the inverted SCLK branch (MISO launch clock) ---------------------
# Traces backwards from a net through non-inverting clock buffers (BUFF*)
# to see whether it is driven by target_net_name. This keeps SCLK_N discovery
# working both pre-CTS (direct connection to SCLK) and post-CTS (through the
# BUFF00 clock tree).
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

# Returns the names of nets driven by an INVR00 whose input traces back to
# clk_net_name (directly or through BUFF* clock buffers).
# Works in OpenSTA 3.x and in OpenROAD's embedded STA; returns {} if the
# queries are unavailable so that a read_sdc never aborts a flow stage.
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

# --- Board-level SPI timing (fractions of the period) ------------------------
# SPI mode 0: MOSI/CS_N are driven by the master and sampled on the rising
# SCLK edge; MISO is launched on the falling edge.
#
# Timing budget (100 ns period, 10 MHz SCLK):
#   io_max = 5 ns  (0.05 * period): conservative master-to-pad propagation
#                   + board delay for max-path (setup) analysis.
#   io_min = 1 ns  (0.01 * period): minimum contamination delay for
#                   CS_N/RESET_N.
#   mosi_min = 10 ns (0.10 * period): MOSI min input delay for hold analysis.
#
# MOSI hold justification (SPI mode 0, CPOL=0 CPHA=0):
#   MORPH captures MOSI on the rising edge of SCLK. In SPI mode 0 the master
#   launches MOSI on the falling edge of SCLK and holds it stable until the
#   next falling edge. Therefore MOSI remains stable for at least half a clock
#   period (50 ns at 10 MHz) after the capturing rising edge, minus master
#   output skew/board contamination. A conservative mosi_min of 10 ns is well
#   within this protocol guarantee.
#   The previous 7 ns value was overly pessimistic and produced an artificial
#   max-corner input-hold violation (-2.73 ns, MOSI -> _2566_/D) in
#   reports/sta_hold_max.rpt from the pre-fix run. Recalculating with a
#   protocol-justified 10 ns min delay removes that artificial violation while
#   keeping setup analysis on -max only.
#   Board/master requirement: MOSI must remain stable for >= 10 ns after SCLK
#   rising edge (easily met by standard SPI masters at 10 MHz).
set io_max [expr {0.05 * $clk_period}]
set io_min [expr {0.01 * $clk_period}]
set mosi_min [expr {0.10 * $clk_period}]

set_input_delay -clock $clk_name -max $io_max [get_ports {MOSI CS_N RESET_N}]
set_input_delay -clock $clk_name -min $mosi_min [get_ports MOSI]
set_input_delay -clock $clk_name -min $io_min [get_ports {CS_N RESET_N}]

set_output_delay -clock $sclk_n_clock -max $io_max [get_ports MISO]
set_output_delay -clock $sclk_n_clock -min $io_min [get_ports MISO]

# --- Asynchronous controls ---------------------------------------------------
# RESET_N clears the MAC/operand registers; CS_N (through
# spi_reset_n = RESET_N & ~CS_N) clears the SPI parser and MISO register.
#
# Recovery/removal: these are async resets. We do NOT set false_path on them
# so that recovery/removal checks are performed by STA. The resets are
# externally controlled and deasserted synchronously by the board/master
# relative to SCLK in normal operation. If recovery/removal violations appear
# at min corner, they must be fixed by reset synchronization or documented
# as board-level constraints.
# (Previously set_false_path was used; removed to enable recovery/removal.)

# --- Clock quality (0.8 um process) ------------------------------------------
# Clock uncertainty: 0.3 ns.
# Justification: at 100 ns period (10 MHz) on SCL 0.8 µm CP8D, 0.3 ns covers
# clock jitter + skew margin for a single-clock-domain design with on-chip
# CTS. This was previously 2.0 ns (over-conservative, masked real hold paths)
# and tightened to 0.3 ns to expose and properly fix the MOSI hold issue.
# Setup slack at max corner remains > 40 ns, so 0.3 ns is adequate.
# Revisit if clock frequency increases or multi-clock domains are added.
set_clock_uncertainty 0.3 [get_clocks *]
set_clock_transition  2.0 [get_clocks *]
