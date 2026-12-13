# Run inside OpenROAD with the bind mounts configured by config/env.sh.
read_db $::env(ROUTED_ODB)
write_cdl -masters $::env(CORE_CDL) $::env(CORE_CDL_OUT)
if {![file isfile $::env(CORE_CDL_OUT)] || [file size $::env(CORE_CDL_OUT)] == 0} {
    error "write_cdl did not produce $::env(CORE_CDL_OUT)"
}
puts "STAGE_OK gds_cdl"
