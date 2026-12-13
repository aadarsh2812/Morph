# MORPH ASIC implementation repository

MORPH (`morph_top`) is a two-lane signed multiply-accumulate coprocessor with a register-based SPI host interface. The design targets the SCL CP8D 0.8 µm, 5 V digital process. The repository contains RTL, testbenches, constraints, flow scripts, documentation, selected layout images, and a protected copy of the previously submitted OS0001 release.

## Design at a glance

- Two parallel signed 8-bit activation × 4-bit weight multipliers; a 13-bit ripple-carry adder combines their products.
- Two-stage `IDLE → STAGE1 → STAGE2` MAC controller and a signed 32-bit accumulator.
- Three-byte SPI Mode 0 transactions: `0x02` write and `0x03` read, MSB first. `SCLK` clocks both SPI and MAC logic; MISO launches on its falling edge.
- Active-low asynchronous global reset and a compound asynchronous SPI parser reset derived from `RESET_N` and `CS_N`.
- Default timing target recorded in the design constraints: 10 MHz (100 ns period). This is a target, not a measured maximum operating frequency.

See [architecture and register map](docs/01_architecture.md) for protocol details.

## Implementation and signoff record

The protected submitted release `OS0001_MORPH_05122026_V0` is preserved separately from working runs. The latest full local run is `20261212_155514_2e25de5` (`final_regression`), which passed all 16 planned stages. It reports 1,325 mapped cells, 110 sequential `DFCL11` cells, 3,140.35 Liberty area units, 49.12% placement utilization, setup slack of +35.05 ns at MAX, and hold slack of +0.27 ns at MAX. Recovery/removal closure remains unverified, foundry antenna signoff is pending, and no release audit was run for this working run. These local results do not establish foundry acceptance. See the [verification](docs/03_verification.md), [timing](docs/06_timing_analysis.md), [physical verification](docs/07_physical_verification.md), and [tapeout](docs/08_tapeout.md) records.

The historical tapeout audit records a 3 mm × 3 mm layout, local DRC/LVS results and release checksums. Foundry portal checks and the signed submission form were not verified by that local audit. Review [physical verification](docs/07_physical_verification.md), [timing](docs/06_timing_analysis.md), [tapeout evidence](docs/08_tapeout.md), and [known limitations](docs/09_known_limitations.md) before relying on those results.

## Host integration and V0 evidence

- [SPI bring-up](docs/BRINGUP.md) and [worked FIR example](docs/APPLICATIONS.md)
- [Annotated KLayout layout](docs/figures/os0001-klayout-annotated.png) and [pad map](docs/figures/die-pad-map.png)
- [V0 handoff and open items](docs/V0-HANDOFF.md) and [public V0 deliverables](deliverables/)

## RTL-to-layout flow

The intended sequence is RTL simulation → synthesis → gate simulation → floorplan → PDN → placement → CTS → routing → extraction → multi-corner STA → post-layout simulation → chip assembly → physical verification → release audit. Stage entry points are organized in `scripts/01_verification/` through `scripts/14_release/`; configuration is under `config/`, timing constraints under `constraints/`, and design sources under `rtl/` and `tb/`.

The latest run completed RTL, synthesis, gate simulation, floorplan, PDN, placement, CTS, routing, antenna estimate, extraction, STA, post-layout simulation, GDS assembly, DRC, LVS, and layout previews. Icarus does not support SDF `INTERCONNECT` entries, so dynamic wire-delay coverage is partial. Recovery/removal closure and foundry antenna signoff remain pending. Start with `config/env.sh` and the stage wrapper’s current dependencies. Working outputs are isolated under `runs/`; the previously submitted GDS/CDL snapshot is preserved separately and must not be regenerated in place.

## Quick start

Run from a POSIX shell (the flow uses Bash and EDA tools):

```bash
cd "/path/to/project morph"
make help
make check
```

The controller allocates a run before each wrapper loads `config/env.sh`. Set `CP8D_PDK_ROOT` only if the PDK is installed outside `technology/pdk/scl_cp8d/`. Review the preflight output before starting `make run`. `make run` creates working outputs; it does not create or publish a release. A release operation requires explicit `RUN=<run_id>` and `RELEASE_ID=<id>` arguments. Consult [flow and configuration notes](docs/README.md) and the Makefile help for supported targets. Availability of proprietary CP8D collateral, licenses, Docker and EDA tools is environment-dependent.

## Repository map

| Path | Purpose |
|---|---|
| `rtl/`, `tb/` | RTL and simulation testbenches |
| `constraints/` | SDC scenarios |
| `config/` | Environment and technology configuration |
| `scripts/` | Stage-oriented flow wrappers and utilities |
| `technology/` | Local technology discovery and restricted collateral; do not publish proprietary files |
| `runs/` | Ignored run outputs and legacy unversioned artifacts |
| `reports/` | Selected generated summaries and run comparisons |
| `docs/` | Engineering documentation, reviewed layout images, preserved history |
| `archive/` | Migration inventory and legacy material |
| `releases/OS0001_MORPH_05122026_V0/` | Protected recovered submission evidence |

## Layout images

These images are existing previews, not regenerated signoff evidence.

![Assembled MORPH chip](docs/images/morph_top_chip.png)

![Core layout](docs/images/morph_top_core.png)

## Documentation

Start at the [engineering documentation index](docs/README.md). It links the architecture, design decisions, verification, synthesis, physical design, timing, physical verification, tapeout record and limitations. The chronological [historical worklog](docs/history/WORKLOG.md) and original [3 mm pad plan](docs/history/PADPLAN_3MM.md) are preserved as historical records.

## Reproduction requirements

A reproducible implementation run requires a POSIX environment with Bash, Python, Make, and the specific simulator, synthesis, OpenROAD/OpenSTA, KLayout and other tools used by the requested stages. It also requires a licensed/authorized CP8D PDK installation and its Liberty, LEF, GDS, extraction and verification resources. Configure the PDK through `CP8D_PDK_ROOT` or the ignored local installation; keep technology collateral out of Git. Historical results alone do not establish that a new run is reproducible or that foundry signoff is complete.


## Working with runs

| Command | Effect |
|---|---|
| `make run TAG=baseline` | Build through physical checks and layout images in a new run |
| `make sta` | Build through STA, including prerequisites |
| `make run FROM=placement TO=sta BASE=<id>` | Reuse verified upstream outputs in a new run |
| `make status RUN=<id>` | Inspect stage results |
| `make resume RUN=<id>` | Retry incomplete stages after validating inputs and checkpoints |
| `make qor RUN=<id>` | Rebuild the dashboard and history |
| `make compare BASE=<id> TARGET=<id>` | Compare runs with compatible conditions |
| `make release RUN=<id> RELEASE_ID=<new_id>` | Create a local package using a new OS0001_MORPH_DDMMYYYY_Vn identifier |
| `make audit RUN=<id> RELEASE_ID=<new_id>` | Verify the selected package and run the layout audit |
| `make clean RUN=<id>` | Remove one managed run after preserving its summaries |

Replace angle-bracket placeholders with actual IDs. Historical imports and independent simulation checks cannot seed a managed checkpoint or release. The local dashboards, raw logs and recovered foundry package remain outside Git. The history CSV and baseline are available in [reports](reports/README.md).

The migration inventory, script map and rollback ZIP are local files in `archive/legacy_runs/`. Run `python3 -B scripts/common/validate_migration.py` in the original workspace to verify the imported files and protected GDS checksums. Use `python3 -B scripts/common/test_run.py` to exercise the controller with temporary fixtures.

## Run retention

The [nine consolidated reports](reports/README.md) follow the latest successful full run. Failed and partial attempts leave that run intact until the next successful full run. To inspect a failed attempt use `make status RUN=<id>`. Older runs keep a lightweight history for comparisons. The historical baseline and OS0001 release are protected separately.
