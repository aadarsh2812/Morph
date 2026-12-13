# QoR for 20261212_142430_2e25de5

Design **morph_top** · Technology **SCL CP8D** · Silicon **OS0001**

Started 2026-12-12T14:24:30+00:00 · Ended 2026-12-12T14:26:49+00:00

Git SHA 2e25de500dbd7482e774913168c02cb84afd5388 · Working tree dirty True

Engineering change lvs_path_fix

Flow status **PASS** · Runtime **139.0 s** · Release readiness **PENDING**

## Tool versions

- bash · GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
- iverilog · Icarus Verilog version 12.0 (stable) ()
- vvp · Icarus Verilog runtime version 12.0 (stable) ()
- yosys · Yosys 0.33 (git sha1 2584903a060)
- sta · 3.1.0
- klayout · KLayout 0.28.16
- docker · Docker version 29.2.1, build a5c7197
- make · GNU Make 4.3
- OpenROAD image · ghcr.io/the-openroad-project/openlane:ff5509f65b17bfa4068d5336495ab1718987ff69-amd64

## Stage status

| Stage | Status | Exit code | Runtime (s) |
|---|---|---:|---:|
| 00_rtl_sim | PASS | 0 | 0.101 |
| 01_synthesis | PASS | 0 | 1.729 |
| 02_gate_sim | PASS | 0 | 0.269 |
| 03_floorplan | PASS | 0 | 1.222 |
| 04_pdn | PASS | 0 | 0.901 |
| 05_placement | PASS | 0 | 1.494 |
| 06_cts | PASS | 0 | 3.16 |
| 07_routing | PASS | 0 | 72.972 |
| 07_antenna | PASS | 0 | 1.543 |
| 08_rcx | PASS | 0 | 1.4 |
| 09_sta | PASS | 0 | 1.092 |
| 10_postlayout_sim | PASS | 0 | 2.314 |
| 11_gds | PASS | 0 | 5.939 |
| 12_drc | PASS | 0 | 14.145 |
| 13_lvs | PASS | 0 | 4.812 |
| 16_pictures | PASS | 0 | 11.724 |

## Implementation and verification

| Metric | Value |
|---|---|
| synthesis.cell count | 1325 cells |
| synthesis.sequential cell count | 110 cells |
| synthesis.cell area | 3140.35 Liberty area units |
| floorplan.core area | 4000000.0 um^2 |
| floorplan.die area | 9000000.0 um^2 |
| placement.utilization | 49.12 % |
| synthesis.buffer count | 1 cells |
| timing.setup worst slack.max | 35.05 ns |
| timing.hold worst slack.min | 0.57 ns |
| timing.setup wns.max | 0.0 ns |
| timing.hold wns.min | 0.0 ns |
| timing.setup tns.max | 0.0 ns |
| timing.hold tns.min | 0.0 ns |
| routing.wirelength | 450167.0 um |
| routing.via count | 4554 vias |
| drc.signoff violations | 0 database items (PASS) |
| lvs.mismatches | 0 violations (PASS) |
| release.runtime | 139.0 s |
| timing.clock period | 100.0 ns |
| timing.target frequency | 10.0 MHz |
| sim.00 rtl sim | 0 failed test messages (PASS) |
| sim.02 gate sim | 0 failed test messages (PASS) |
| sdf.min.observed clock to out | 6000 ps |
| sdf.max.observed clock to out | 15000 ps |
| sdf.min.annotation | INTERCONNECT unsupported by simulator (INCOMPLETE) |
| sdf.max.annotation | INTERCONNECT unsupported by simulator (INCOMPLETE) |
| lvs.top level comparison | PASS |

[Retained metrics](metrics.json)
