# MORPH documentation

[Project overview](../README.md) · [V0 handoff and open items](V0-HANDOFF.md) · [SPI bring-up](BRINGUP.md)

## Design and integration

| Task | Start here | Diagram |
| --- | --- | --- |
| Trace a multiply–accumulate operation | [MAC datapath](SPEC.md#4-mac-datapath) | [Two compute lanes](figures/mac-datapath.svg) |
| Write an SPI driver | [Host protocol](SPEC.md#2-host-protocol) and [register map](SPEC.md#3-register-map) | [START timing](figures/spi-timing.svg) |
| Review clock edges and reset behavior | [Reset domains](SPEC.md#5-reset-domains) and [clocking](SPEC.md#6-clocking-and-timing) | [Clock and reset distribution](figures/clock-reset.svg) |
| Connect a microcontroller | [Eight-tap FIR example and SPI transfers](APPLICATIONS.md) | [MCU connections](figures/host-morph-integration.svg) |

[Design decisions](DESIGN_DECISIONS.md) explains the arithmetic, clocking, pad and implementation choices.

## Implementation and verification

- [Implementation guide](IMPLEMENTATION.md) covers scripts, timing constraints and layout inspection.
- [Verification status](SPEC.md#7-verification-status) summarizes the checks recorded in the specification.
- [Pad plan](../padframe/PADPLAN_3MM.md) maps signals to the 3 mm frame. See the [pad map](figures/die-pad-map.png) and [annotated layout](figures/os0001-klayout-annotated.png).

## V0 tapeout review

Start with the [V0 handoff](V0-HANDOFF.md) for release-specific evidence. Check [reset release](V0-HANDOFF.md#reset-release) and [the grid audit’s layout identity](V0-HANDOFF.md#physical-verification) before relying on earlier signoff summaries.

[Archived manifest](../deliverables/MANIFEST.txt) · [Review checksums](V0-SHA256SUMS) · [V0 GDS](../deliverables/gds/OS0001_MORPH_05122026_V0.gds)

## Project history

[Implementation plan and measurements](PLAN.md) · [Tapeout guideline audit](TAPEOUT_AUDIT.md) · [Chronological worklog](../WORKLOG.md)
