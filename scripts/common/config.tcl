# OpenROAD variables exported by config/env.sh.
set design $::env(DESIGN)
set top_module $::env(TOP_MODULE)
set verilog_files [list $::env(NETLIST)]
set sdc_file $::env(SDC_FILE)
set liberty_file $::env(PATCHED_LIB)
set tech_lef $::env(PATCHED_TECH_LEF)
set cells_lef $::env(PATCHED_CELLS_LEF)
set pads_lef $::env(PADS_LEF)
set corner_lef $::env(CORNER_LEF)
set die_area $::env(DIE_AREA)
set core_area $::env(CORE_AREA)
set row_site $::env(ROW_SITE)
set pl_target_density $::env(PL_TARGET_DENSITY)

foreach variable {
    FP_ODB FP_DEF PDN_ODB PDN_DEF PDN_BLOCKED_DEF PLACED_ODB PLACED_DEF
    CTS_ODB CTS_DEF ROUTED_ODB ROUTED_DEF
} {
    set [string tolower $variable] $::env($variable)
}

proc morph_require_file {path} {
    if {![file exists $path]} {
        error "required file not found: $path"
    }
}

proc morph_read_libs {} {
    morph_require_file $::tech_lef
    morph_require_file $::cells_lef
    read_lef $::tech_lef
    read_lef $::cells_lef
    read_lef $::pads_lef
    read_lef $::corner_lef
    read_liberty $::liberty_file
}

proc morph_read_sdc {} {
    morph_require_file $::sdc_file
    read_sdc $::sdc_file
    puts "STAGE_INFO read_sdc: $::sdc_file"
}

proc morph_apply_clock_propagation {} {
    if {[llength [all_clocks]] == 0} {
        error "no clocks defined after read_sdc"
    }
    set_propagated_clock [all_clocks]
}
