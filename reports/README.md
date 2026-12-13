# Latest full-flow QoR reports

These nine plain-text reports are a snapshot of local run `20261212_155514_2e25de5` (`final_regression`, 2026-12-12). All 16 planned stages completed successfully. The raw logs and native report databases remain in the local ignored `runs/20261212_155514_2e25de5/` directory and are not part of this snapshot.

| Report | Contents |
|---|---|
| [01_verification.txt](01_verification.txt) | RTL, gate-level and post-layout simulation |
| [02_synthesis.txt](02_synthesis.txt) | Cell counts and mapped area |
| [03_floorplan_pdn.txt](03_floorplan_pdn.txt) | Die/core dimensions and power grid |
| [04_placement_cts.txt](04_placement_cts.txt) | Placement utilization, density and clock tree |
| [05_routing_extraction.txt](05_routing_extraction.txt) | Detailed routing and extracted parasitics |
| [06_timing.txt](06_timing.txt) | Selected SDC constraints and multi-corner setup/hold results |
| [07_power.txt](07_power.txt) | Power and power-delivery evidence available for this run |
| [08_physical_verification.txt](08_physical_verification.txt) | DRC, LVS, padframe and antenna scope |
| [09_tapeout_readiness.txt](09_tapeout_readiness.txt) | Overall local run status and remaining signoff items |

The timing report identifies `sdc/morph_top.sdc`, a 100 ns SCLK target, the inverted SCLK_N output reference, clock uncertainty and I/O min/max delays. MOSI's 10 ns minimum and 5 ns maximum are independent hold and setup constraints. OpenSTA uses extracted SPEF. Icarus 12.0 ignores SDF interconnect delay entries, so dynamic SDF wire-delay coverage is partial.

These are local-run summaries, not foundry acceptance. Recovery/removal closure is unverified, the generic global-route antenna check is not foundry signoff, and no release audit was run for this implementation. The archived V0 submission remains a separate deliverable.
