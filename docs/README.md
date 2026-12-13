# MORPH engineering documentation

| Topic | Guide |
| --- | --- |
| Architecture and register map | [Design specification](SPEC.md) |
| Design decisions | [Arithmetic, clocking, reset, and pads](DESIGN_DECISIONS.md) |
| Verification | [Verification status](SPEC.md#7-verification-status) and [latest verification report](../reports/01_verification.txt) |
| Synthesis | [Synthesis report](../reports/02_synthesis.txt) |
| Physical design | [Implementation guide](IMPLEMENTATION.md), [floorplan and power grid](../reports/03_floorplan_pdn.txt), [placement and CTS](../reports/04_placement_cts.txt), and [routing and extraction](../reports/05_routing_extraction.txt) |
| Timing | [Timing report](../reports/06_timing.txt) |
| Physical verification | [DRC, LVS, and antenna report](../reports/08_physical_verification.txt) |
| Tapeout and open items | [V0 handoff](V0-HANDOFF.md), [archived audit](TAPEOUT_AUDIT.md), and [V0 checksums](V0-SHA256SUMS) |
| Host integration | [SPI bring-up](BRINGUP.md) and [worked FIR example](APPLICATIONS.md) |

The [annotated KLayout export](figures/os0001-klayout-annotated.png) and [pad map](figures/die-pad-map.png) show the assembled die. The [implementation plan](PLAN.md) and [worklog](../WORKLOG.md) record earlier revisions. Use the V0 handoff for submitted release evidence and the [report index](../reports/README.md) for the later local run.
