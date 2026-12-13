# MORPH — OS0001

Two-lane signed multiply–accumulate coprocessor with a Mode 0 SPI slave. The V0 layout uses SCL CP8D 0.8 µm CMOS, 5 V I/O and a 3 × 3 mm padframe. The functional timing target is 10 MHz.

**[Documentation index](docs/README.md)** · **[Design decisions](docs/DESIGN_DECISIONS.md)** · [Design specification](docs/SPEC.md) · [Register map](docs/SPEC.md#3-register-map) · [Verification](docs/SPEC.md#7-verification-status) · [V0 review](docs/V0-HANDOFF.md) · [Bring-up](docs/BRINGUP.md)

## Key design decisions

The full rationale is in [doc/DESIGN_DECISIONS.md](docs/DESIGN_DECISIONS.md). The main decisions are surfaced here for quick review:

| Decision | What it means |
|---|---|
| Two signed MAC lanes with a registered partial sum | One START accumulates two signed 8×4 products. The operation completes over two additional rising SCLK edges. |
| Shared external SCLK and falling-edge MISO | The host clock pauses the MAC too. The SDC derives an inverted SCLK_N clock so STA sees the MISO launch edge. |
| Separate SPI parser reset and compute reset | CS_N resets the SPI parser while operands and accumulator persist; asynchronous reset recovery/removal closure remains unverified. |
| 3×3 mm frame and grounded unused signal pads | Five signals use functional pads and the 19 unused signal pad inputs are tied to ground. |
| 50% target placement density | The 3×3 mm die contains a 2×2 mm core. The latest run placed at 49.12% utilization and completed routing. |
| Exclude multi-output cells from ABC mapping | This avoids the CP8D mapping issue that caused an incorrect result in earlier gate simulation. |

![Original OS0001 KLayout export annotated with die slots, signals, supplies and silicon ID](docs/figures/os0001-klayout-annotated.png)

[Original KLayout export](docs/images/morph_top_chip.png) · [Inspect the core](docs/images/morph_top_chip_core_zoom.png) · [View the annotated pad map](docs/figures/die-pad-map.png)

**V0 handoff** · [OS0001_MORPH_05122026_V0.gds](deliverables/gds/OS0001_MORPH_05122026_V0.gds) · [Archived manifest](deliverables/MANIFEST.txt) · [Evidence and open items](docs/V0-HANDOFF.md) · [Review checksums](docs/V0-SHA256SUMS)

| Check | Archived result | Scope |
|---|---|---|
| DRC | [0 violations](deliverables/logs/12_drc.log) | Local CP8D deck |
| LVS | [Netlists match](deliverables/logs/13_lvs.log) | Assembled chip and compensated IPSH00 reference CDL |
| Setup / hold | [35.05 ns setup slack at max](deliverables/reports/sta_wns_setup_max.rpt), [0.27 ns hold slack at max](deliverables/reports/sta_wns_hold_max.rpt) | 100 ns target. The STA script gates hold at min ([+0.57 ns](deliverables/reports/sta_wns_hold_min.rpt)); +0.27 ns is the lowest archived hold slack across the three corners. |
| Reset release | [Coverage unverified at all three corners](docs/V0-HANDOFF.md#reset-release) | Recovery and removal queries returned zero paths |
| Final-file grid audit | [GDS identity mismatch](docs/V0-HANDOFF.md#physical-verification) | Archived stage-18 log identifies an earlier layout |
| Antenna | [Generic global-route check](deliverables/reports/morph_top_antenna.rpt) | Foundry disposition open in the archived evidence |

## Applications and use cases

MORPH is a small SPI-controlled fixed-point MAC coprocessor. It can support host-managed weighted sums and dot products in embedded systems; it is not a complete signal-processing or neural-network accelerator.

| Domain | Potential application |
| --- | --- |
| **Healthcare** | Small fixed-point ECG/EMG filtering and signal preprocessing |
| **Automotive** | Sensor signal conditioning and weighted-sum calculations |
| **Edge AI / TinyML** | INT8 × INT4 quantized dot-product arithmetic |
| **Industrial automation** | Low-rate vibration, pressure and temperature sensor filtering |
| **Robotics** | Weighted-sum arithmetic for embedded sensing and control |

**FIR filtering example:** An eight-tap FIR filter needs eight coefficient–sample products. MORPH evaluates two products per START, so four sequential MAC operations calculate one output, with host-controlled SPI transactions and accumulator handling.

![ESP32/STM32-to-MORPH SPI integration architecture](docs/figures/host-morph-integration.svg)

The microcontroller manages input samples, coefficient loading and control; MORPH performs two signed products and accumulates their sum. The V0 design requires extra SCLK edges after START and 5 V-compatible interfaces. These are proposed uses, not application-level performance demonstrations.

[Worked eight-tap FIR example, SPI transaction breakdown and integration notes](docs/APPLICATIONS.md)

## MAC and SPI interface

Each START adds two signed products to a 32-bit accumulator. Stage 1 captures a 13-bit partial sum. Stage 2 sign-extends it and updates the accumulator. The host supplies two more rising SCLK edges after START. Pausing SCLK pauses the MAC.

![Two-lane MAC datapath](docs/figures/mac-datapath.svg)

Transactions are three bytes, MSB first. MOSI is sampled on rising edges. MISO launches on falling edges and remains driven while CS_N is high. Account for the 5 V output when connecting a 3.3 V host. The SDC assumes a 10 ns MOSI hold at the default target.

![Clock and reset distribution](docs/figures/clock-reset.svg)

CS_N resets the SPI parser and transmit logic. Operand, accumulator and MAC state use RESET_N. The waveform shows the final edge of a START write, a pause, and both completion edges with CS_N high.

![START transaction and MAC timing from RTL simulation](docs/figures/spi-timing.svg)

[First-silicon SPI test](docs/BRINGUP.md) · [Design decisions](docs/DESIGN_DECISIONS.md) · [Pad plan and input routing](docs/history/PADPLAN_3MM.md) · [Implementation and flow commands](docs/IMPLEMENTATION.md) · [Historical worklog](docs/history/WORKLOG.md)


## Latest local full-flow run

Run `20261212_155514_2e25de5` (`final_regression`, 2026-12-12) passed all 16 planned stages, including synthesis, routing, extracted SPEF-based STA, post-layout simulation, GDS assembly, local DRC and full-chip LVS. The nine plain-text QoR summaries are in [reports](reports/README.md). This run reports setup slack +35.05 ns at MAX and hold slack +0.27 ns at MAX, with zero local DRC and LVS violations. Recovery/removal closure remains unverified, the generic global-route antenna check is not foundry signoff, and no release audit was run. These results are separate from the archived V0 deliverable and do not establish foundry acceptance.

## Run the flow

From a Linux or WSL shell with access to the SCL CP8D PDK and the required EDA tools:

```bash
make help
make check
make run TAG=baseline
```

Set `CP8D_PDK_ROOT` if your PDK is outside the default local path `technology/pdk/scl_cp8d/`. Each run writes its outputs under `runs/`. See the [engineering documentation](docs/README.md) and [report index](reports/README.md) for the flow, evidence, and open checks.

| Path | Contents |
| --- | --- |
| [rtl/](rtl/) and [tb/](tb/) | Verilog design and testbenches |
| [config/](config/) and [constraints/](constraints/) | Flow configuration and timing constraints |
| [scripts/](scripts/) | Stage scripts from simulation through release packaging |
| [docs/](docs/) and [reports/](reports/) | Engineering guides, diagrams, and run summaries |
| [deliverables/](deliverables/) | Published OS0001 V0 artifacts and evidence |
