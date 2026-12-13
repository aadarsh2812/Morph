# Verification record

## Latest full flow run

Run `20261212_155514_2e25de5` (`final_regression`, 2026-12-12) completed all 16 planned stages with exit code 0. The run used current RTL and generated a fresh synthesis netlist, routed implementation, extracted parasitics, GDS, and KLayout DRC/LVS results. This is a full local flow run, not evidence of foundry acceptance.

RTL, gate-level and post-layout simulations passed. The MIN and MAX SDF simulations completed, but Icarus 12.0 does not support SDF `INTERCONNECT` entries, so wire-delay annotation in those dynamic simulations is partial. See [timing analysis](06_timing_analysis.md). OpenSTA separately analyzed extracted SPEF parasitics.

The latest run and nine text summaries are under ignored local run/output directories. Use `make status RUN=20261212_155514_2e25de5`, `make qor`, and `make verify-reports` to inspect or verify saved evidence. Raw run logs are kept locally and are not tracked in Git.

## Design-level checks

The RTL self-checking stress bench exercises signed arithmetic vectors, repeated accumulation, invalid opcode/address handling, incomplete transactions, paused-clock behavior and reset-abort behavior. Gate-level simulation uses the synthesized netlist and CP8D cell models. These results cover the scenarios exercised. No functional coverage database, FSM transition coverage report, line coverage or toggle coverage is included in the current run. No claim of exhaustive verification is made.

## Synthesis and gate-level considerations

The synthesis flow creates an ABC-specific library view that excludes unsupported multi-output cells while retaining the patched full library for sequential mapping and physical implementation. The historical mapping issue and mitigation are documented in [synthesis](04_synthesis.md) and [design decisions](02_design_decisions.md).

Gate simulation must use the netlist and cell models from the matching run. A missing or cross-run netlist is not valid evidence.

## Post-layout simulation

The latest run has MIN and MAX SDF simulation logs and reports MISO clock-to-output observations. Icarus emits warnings for each unsupported SDF `INTERCONNECT` entry. It ignores those wire delays. These warnings are not timing violations. Dynamic SDF coverage is partial. Use the SPEF-based OpenSTA setup/hold results for extracted static timing, and retain this simulator limitation in verification summaries.
