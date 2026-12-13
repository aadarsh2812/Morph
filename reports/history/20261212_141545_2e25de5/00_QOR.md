# QoR for 20261212_141545_2e25de5

Design **morph_top** · Technology **SCL CP8D** · Silicon **OS0001**

Started 2026-12-12T14:15:45+00:00 · Ended 2026-12-12T14:17:58+00:00

Git SHA 2e25de500dbd7482e774913168c02cb84afd5388 · Working tree dirty True

Engineering change post_restructure_regression

Flow status **FAIL** · Runtime **133.0 s** · Release readiness **PENDING**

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
| 00_rtl_sim | PASS | 0 | 0.103 |
| 02_gate_sim | PASS | 0 | 0.368 |
| 01_synthesis | PASS | 0 | 2.385 |
| 03_floorplan | PASS | 0 | 1.916 |
| 04_pdn | PASS | 0 | 1.169 |
| 05_placement | PASS | 0 | 1.442 |
| 06_cts | PASS | 0 | 3.697 |
| 07_routing | PASS | 0 | 82.343 |
| 07_antenna | PASS | 0 | 1.407 |
| 08_rcx | PASS | 0 | 1.347 |
| 09_sta | PASS | 0 | 1.065 |
| 10_postlayout | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 11_gds | PASS | 0 | 6.161 |
| 17_padframe | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 16_pictures | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_chip_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_core_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_id_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_logo_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_marks_placement_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_silicon_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 15_zoom_png | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 12_drc | PASS | 0 | 16.349 |
| 13_lvs | FAIL | 1 | 1.814 |
| 15_submit | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 18_tapeout_audit | NOT_RUN | UNAVAILABLE | UNAVAILABLE |
| 10_postlayout_sim | PASS | 0 | 2.166 |

## Implementation and verification

| Metric | Value |
|---|---|
| synthesis.cell count | 1325 cells |
| synthesis.sequential cell count | 110 cells |
| synthesis.cell area | 3140.35 Liberty area units |
| floorplan.core area | 4000000.0 um^2 |
| floorplan.die area | 9000000.0 um^2 |
| placement.utilization | UNAVAILABLE |
| synthesis.buffer count | 1 cells |
| cts.clock skew | UNAVAILABLE |
| timing.setup worst slack.max | 35.05 ns |
| timing.hold worst slack.min | 0.57 ns |
| timing.setup wns.max | 0.0 ns |
| timing.hold wns.min | 0.0 ns |
| timing.setup tns.max | 0.0 ns |
| timing.hold tns.min | 0.0 ns |
| power.total | UNAVAILABLE |
| routing.wirelength | 450167.0 um |
| routing.via count | 4554 vias |
| drc.signoff violations | 0 database items (PASS) |
| lvs.mismatches | INCOMPLETE |
| antenna.generic net violations | 0 violations |
| release.runtime | 133.0 s |
| timing.clock period | 100.0 ns |
| timing.target frequency | 10.0 MHz |
| coverage.functional | UNAVAILABLE |
| sim.00 rtl sim | 0 failed test messages (PASS) |
| sim.02 gate sim | 0 failed test messages (PASS) |
| sdf.min.observed clock to out | 6000 ps |
| sdf.max.observed clock to out | 15000 ps |
| sdf.min.annotation | INTERCONNECT unsupported by simulator (INCOMPLETE) |
| sdf.max.annotation | INTERCONNECT unsupported by simulator (INCOMPLETE) |
| lvs.top level comparison | INCOMPLETE |
| antenna.foundry | PENDING |

[Retained metrics](metrics.json)
