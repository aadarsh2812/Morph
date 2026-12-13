# MORPH · OS0001

MORPH is a two-lane signed multiply–accumulate coprocessor controlled over SPI. One START command adds two signed 8-bit activation × 4-bit weight products to a 32-bit accumulator.
| Process and I/O | Die | Arithmetic | Clock target |
| --- | --- | --- | --- |
| SCL CP8D · 0.8 µm · 5 V I/O | 3 × 3 mm | 2 × signed INT8 × INT4 → 32-bit accumulator | 10 MHz |

![Annotated KLayout export of the OS0001 die](docs/figures/os0001-klayout-annotated.png)

[Original layout](docs/images/morph_top_chip.png) · [Core detail](docs/images/morph_top_core.png) · [Pad map](docs/figures/die-pad-map.png)

## Results at a glance

| Timing target | Setup slack | Hold slack | Local DRC | Full-chip LVS |
| --- | --- | --- | --- | --- |
| 10 MHz (100 ns) | +35.05 ns at MAX | +0.27 ns at MAX | 0 violations | Netlists match |

Results are from the documented local implementation run. See [implementation results](#implementation-results) for reset release and antenna limitations.

## Key design decisions

| Design decision | Effect |
| --- | --- |
| Register the lane sum before accumulation | Splits the datapath into a product-and-sum stage and a 32-bit accumulation stage. |
| Use the host SCLK for the SPI slave and MAC | The host supplies two rising edges after START. Pausing SCLK pauses the MAC. |
| Launch MISO on the falling SCLK edge | The timing constraints define an inverted generated clock for the MISO register. MISO stays driven when CS_N is high. |
| Reset the SPI parser on chip deselect | CS_N clears the SPI parser for the next transaction. The operand registers and accumulator persist until global reset or the applicable control command. |
| Use Schmitt input pads for SCLK and RESET_N | Reduces sensitivity to slow or noisy transitions at the clock and reset inputs. |

[Full design rationale](docs/DESIGN_DECISIONS.md)

## Start here

| I want to… | Open |
| --- | --- |
| Understand the chip | [Datapath](#how-the-chip-works) · [Key design decisions](#key-design-decisions) · [Architecture and register map](docs/01_architecture.md) |
| Connect a microcontroller | [Host integration](#using-morph-from-a-microcontroller) · [SPI bring-up](docs/BRINGUP.md) |
| Review timing and physical verification | [Implementation results](#implementation-results) · [Run reports](reports/README.md) |
| Inspect the tapeout package | [V0 tapeout package](#v0-tapeout-package) · [Handoff and open items](docs/V0-HANDOFF.md) |
| Run the flow or find files | [Quick start](#reproduce-the-flow) · [Repository map](#repository-map) · [Documentation index](docs/README.md) |

## How the chip works

The host loads four operand registers and writes START over SPI Mode 0. The first rising SCLK edge after START captures the 13-bit sum of the two products. The second edge adds that sum to the accumulator and sets the done flag. The host then reads the result across four byte registers.

![Two-lane MORPH MAC datapath](docs/figures/mac-datapath.svg)

<details>
<summary>Clock and reset distribution</summary>

![MORPH clock and reset distribution](docs/figures/clock-reset.svg)

</details>

<details>
<summary>SPI START transaction and MAC completion waveform</summary>

![SPI START transaction followed by the two MAC completion edges](docs/figures/spi-timing.svg)

</details>

## Using MORPH from a microcontroller

![Host interface between an ESP32 or STM32 and MORPH over SPI](docs/figures/host-morph-integration.svg)

MORPH can compute short fixed-point weighted sums for workloads such as sensor filtering and quantized dot products. An eight-tap FIR needs four START operations per output. The host loads samples and coefficients, provides the completion clocks, and reads the accumulated result. The worked example includes the SPI transfer count so you can assess the host overhead.

Use compatible levels for the 5 V interface. With a 3.3 V MCU, pay particular attention to the MISO return. Use a dedicated MISO line or external isolation when sharing the bus.

[Worked FIR example](docs/APPLICATIONS.md) · [Expected SPI bring-up transactions](docs/BRINGUP.md)

## Implementation results

The latest documented local run, `20261212_155514_2e25de5`, passed all 16 planned flow stages. It mapped 1,325 cells, including 110 asynchronous-clear flip-flops, and reported 49.12% placement utilization.

| Check | Recorded result |
| --- | --- |
| Extracted timing at the 100 ns target | Worst setup slack **+35.05 ns** and worst hold slack **+0.27 ns**, both at MAX. [Timing report](reports/06_timing.txt) |
| Local physical verification | **0 DRC violations** and matching full-chip LVS for the documented run. [Physical verification report](reports/08_physical_verification.txt) |
| Reset release | Recovery and removal queries returned no paths at all three corners. Closure remains unverified. |
| Antenna | The generic global-routing check ran. Foundry antenna signoff remains pending. |

## V0 tapeout package

The published V0 GDS is a separate submission snapshot. Its archived grid audit identifies an earlier GDS, so the final V0 grid audit remains open. The V0 handoff records the file identity, checksums, and scope of the archived results.

[V0 GDS](deliverables/gds/OS0001_MORPH_05122026_V0.gds) · [V0 evidence and open items](docs/V0-HANDOFF.md) · [Latest run reports](reports/README.md)

## Reproduce the flow

### Get the SCL CP8D PDK

Download the **SCL 0.8 µm CP8D Digital PDK** through the [eChipHub portal](https://echiphub.in/). Sign in and follow the portal's PDK access steps. The kit is installed separately from this repository. Use `technology/pdk/scl_cp8d/` as the local install path or set `CP8D_PDK_ROOT` to the directory where you extracted it.

### Tools used

| Stage | Tool |
| --- | --- |
| RTL, gate-level, and post-layout simulation | Icarus Verilog and `vvp` |
| Logic synthesis and technology mapping | Yosys and ABC |
| Floorplanning, placement, CTS, routing, and parasitic extraction | OpenROAD |
| Static timing analysis | OpenSTA |
| Layout inspection, DRC, and LVS | KLayout |

The flow uses Bash, Python, and Make on Linux or WSL. Docker runs the configured OpenROAD environment.

### Quick start

```bash
make help
make check
make run TAG=baseline
```

The Makefile runs simulation, synthesis, physical design, extracted timing, post-layout simulation, and physical verification. Working outputs go under `runs/`. To inspect or compare existing runs:

```bash
make status RUN=<run_id>
make qor RUN=<run_id>
make compare BASE=<baseline_id> TARGET=<run_id>
```

## Repository map

| Path | Contents |
| --- | --- |
| [rtl/](rtl/), [tb/](tb/) | Verilog design and simulation testbenches |
| [config/](config/), [constraints/](constraints/) | Flow configuration and timing scenarios |
| [scripts/](scripts/) | Stage scripts, reporting, and release utilities |
| [docs/](docs/), [reports/](reports/) | Engineering guides, diagrams, and run summaries |
| [deliverables/](deliverables/) | Published V0 layout, reports, and evidence |
