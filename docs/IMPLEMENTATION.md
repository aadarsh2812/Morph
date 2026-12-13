# Implementation and flow reference

> Historical record. Commands and paths in this page describe the [earlier repository layout](https://github.com/aadarsh2812/Morph/tree/57e2229427028cf9b6757c8d039012751e16c3ea). For the current flow, see the [repository README](../README.md).

Paths in shell commands are relative to the repository root.

## Viewing the final layout and ID marks

The deliverable GDS is `deliverables/gds/OS0001_MORPH_05122026_V0.gds`
(top cell `OS0001`, 3000×3000 µm). Open it with:

```bash
klayout deliverables/gds/OS0001_MORPH_05122026_V0.gds
```

The SCL logo and Silicon number follow the SCL tapeout rule: the Silicon-number
block is placed in the **bottom-left** corner of the die, with all characters
enclosed by its outer boundary. The die edge has a ~48 µm frame metal band, so
the marks are placed in the first clear bottom-left pocket rather than at
`(10,10)` (translation only, no scaling). Their locations:

- Silicon block: x = 60..330 µm, y = 150..210 µm
- SCL logo: x = 285..335 µm, y = 210..275 µm

Combined footprint is 275×125 µm at `(60,150)`, clear of the frame edge metal,
bottom pad row and core.

In KLayout, select `OS_SCL_logo$1` or `SILICON_BLOCK_OS0001` in the cell tree
and use **Show As New Top** for an isolated view, or zoom to the coordinates
above. Pre-rendered high-resolution zooms are in `pictures/`:
`morph_top_logo_zoom.png`, `morph_top_silicon_zoom.png`, `morph_top_id_zoom.png`.
`morph_top_marks_placement.png` shows the marks in context relative to the
bottom pads and core.

The pad library repeats each mark on layers 1..11 and also draws full-cell
boundary boxes on layers 28 and 999, so a default all-layers render looks like
a rainbow blob. `16_pictures.sh` therefore isolates the graphic layers and
merges them to one colour for the zoom images.

## SDC policy

The CP8D PDK **does not ship a design `.sdc`**. PDK OpenLane config uses `CLOCK_PERIOD`/`CLOCK_PORT` and sample scripts optionally read `<design>/4A_synthesis_netlist/<design>.sdc`.
This workspace uses a **hand-written, robust** design SDC at `sdc/morph_top.sdc`:

- honors `CLOCK_PERIOD` (default 100 ns / 10 MHz) from the environment;
- defines `SCLK` and a structurally-discovered inverted `SCLK_N` generated clock (no hard-coded synthesis net names);
- applies conservative SPI I/O delays with **documented MOSI hold requirement**;
- requests recovery/removal reports on async reset paths (no `set_false_path` on RESET_N/CS_N);
- clock uncertainty 0.3 ns (justified in SDC; tightened from 2.0 ns to expose/fix real hold paths).

### MOSI hold requirement (board-level)

MOSI min input delay is set to **10 ns** (`0.10 * period`) in the SDC. In SPI mode 0 (CPOL=0, CPHA=0), the master launches MOSI on SCLK falling edge and holds it through the next falling edge, so MOSI remains stable for at least half a period after the capturing rising edge. The previous 7 ns value was overly pessimistic and produced an artificial max-corner input-hold violation. **The SPI master must hold MOSI stable for >= 10 ns after the SCLK rising edge.** At 10 MHz this is easily achievable by standard SPI masters.

## Flow scripts (`scripts/`)

| Script | Stage | Notes |
|---|---|---|
| `00_rtl_sim.sh` | RTL sim | Icarus Verilog, stress TB |
| `01_synthesis.sh` | Synthesis | Yosys + patched Liberty + ABC-safe Liberty (XOR300 excluded) |
| `02_gate_sim.sh` | Gate sim | Zero-delay functional check, CP8D cell models |
| `03_floorplan.sh` | Floorplan | 3000×3000 die, 500..2500 core, 39 CORE rows (25.35 µm pitch) |
| `04_pdn.sh` | PDN | 7 µm M1 followpins, sparse M2 straps, M1/M2 ring |
| `05_placement.sh` | Placement | density 0.50, `-disallow_one_site_gaps` |
| `06_cts.sh` | CTS | `BUFF00` only (preserves MISO negedge launch) |
| `07_routing.sh` | Routing | metal1/metal2, fillers, routed DB/DEF/verilog |
| `07_antenna.sh` | Antenna | **Informational only**: OpenROAD `check_antennas` on global route; CP8D tech LEF has no foundry ANTENNA rules — not signoff |
| `08_rcx.sh` | RCX | SPEF (and SDF reference) from routed DB |
| `09_sta.sh` | STA | OpenSTA at **min/typ/max** corners, recovery/removal, writes corner SDFs |
| `10_postlayout_sim.sh` | Post-layout sim | Zero-delay + SDF-annotated min/max at 10 MHz; log verifies cell timing |
| `11_gds.sh` | GDS/CDL | def2gds.py + OpenROAD `write_cdl` + chip assembly |
| `12_drc.sh` | DRC | KLayout SCL DRC deck |
| `13_lvs.sh` | LVS | KLayout SCL LVS deck |
| `14_reports.sh` | Reports | Summary of timing/DRC/LVS/deliverables |
| `15_submit.sh` | Submit | Copies deliverables and manifest |
| `16_pictures.sh` | Pictures | KLayout PNG previews |
| `17_padframe.sh` | Padframe | Frame-only build/verify/DRC (pre-P&R sanity) |
| `18_tapeout_audit.sh` | Tapeout audit | Section 3b/3III naming, origin, grid, DRC/LVS check |

## Running

All commands run from the project root in WSL/Linux:

```bash
# Start in the repository root.
source env.sh

bash scripts/00_rtl_sim.sh
bash scripts/01_synthesis.sh
bash scripts/02_gate_sim.sh
bash scripts/03_floorplan.sh
bash scripts/04_pdn.sh
bash scripts/05_placement.sh
bash scripts/06_cts.sh
bash scripts/07_routing.sh
bash scripts/07_antenna.sh
bash scripts/08_rcx.sh
bash scripts/09_sta.sh
bash scripts/10_postlayout_sim.sh
bash scripts/11_gds.sh
bash scripts/12_drc.sh
bash scripts/13_lvs.sh
bash scripts/14_reports.sh
bash scripts/15_submit.sh
```

Docker-based OpenROAD stages mount the project and PDK at the same absolute paths and run as the invoking user (`--user $(id -u):$(id -g)`, `HOME=/tmp`).

## Key implementation notes

- **XOR300 excluded** from ABC mapping (`tools/make_abc_lib.py`) to avoid the known CP8D 2-metal DRT pin-access issue. Verify with `grep -c '^ *XOR300 ' syn/morph_top_native.v` (expected 0).
- **OpenROAD GDS**: this OpenROAD build lacks `write_gds`; use PDK `def2gds.py` via KLayout.
- **OpenROAD CDL**: `write_cdl -masters ...` requires relative paths from the project root (absolute paths with spaces break argument parsing). Masters: `pnr/core_iolib_cp8d.cdl` (copied from PDK).
- **Post-layout SDF sim**: `scripts/10_postlayout_sim.sh` compiles with `-gspecify` and runs `vvp ... -sdf-verbose`. The testbench drives SCLK at 100 ns (10 MHz) and the step fails unless the log shows the SDF design/timescale and a nonzero measured MISO clock-to-out delay. Current min/max SDF runs measure **6.0 ns / 15.0 ns** over 94 transitions and also pass all functional vectors.
- **STA**: OpenSTA 3.1.0 runs natively; pass `STA_NETLIST=...` to override the default netlist selection. `report_*` commands print to stdout, so `tcl/sta.tcl` uses `> reports/...` redirection; `09_sta.sh` fails on negative slack/TNS.
- **IPSH00 pad handling (2026-12-04 audit)**: Corrected IPSH00 OUT1 tap coordinates in `tools/build_chip.py` (OUT1 M2 bar center x=224.15 µm in pad cell). `tools/patch_pad_cdl.py` adds a documented isolated-nwell diode compensation to a patched copy of PDK pad CDL (`padframe/io_pad_cp8d.cdl`, original PDK untouched); `scripts/11_gds.sh` applies it. Full-chip LVS PASS in workspace rebuild; SCL confirmation of IPSH00 cell views still required.
- **Input pad fix (tapeout review)**: SCLK and RESET_N use `IPSH00` (Schmitt trigger) instead of `SPAD00` to prevent double-clocking on slow/noisy edges. **Do not revert to SPAD00.** See the [V0 evidence record](V0-HANDOFF.md).
- **Antenna check**: `07_antenna.sh` runs OpenROAD `check_antennas` on an in-memory **global route** with **generic limits**. The CP8D tech LEF has **no foundry ANTENNA rules**. This is **NOT a foundry signoff check**. Reported as "not checked" pending SCL confirmation/rule deck. See the [V0 evidence record](V0-HANDOFF.md).
- **3 mm chip wiring**: Bottom pads wired by `tools/build_chip.py` with pad-specific OUT1 x positions (SPAD00 ~169.65 µm, IPSH00 ~224.15 µm from origin). MISO bridge crosses M1 PDN rail at y=1583.65 µm.
- **Unused pads**: The chip-level M2 straps connect PADIN to GROUND. Unused SPAD00 outputs each have an isolated CDL net. See the [pad plan](history/PADPLAN_3MM.md).
- **Padframe script order**: `17_padframe.sh` produces a frame-only GDS/CDL and overwrites `padframe/morph_top_chip.{gds,cdl}`. Use it only for pre-P&R sanity; run `11_gds.sh` afterwards for the final chip.

## Board-level notes

- **I/O voltage**: 5 V I/O. MISO needs level shifting for a 3.3 V MCU.
- **MISO drive**: MISO cannot release the line (no tri-state/Hi-Z). Plan bus accordingly.
- **MAC timing**: MAC operation requires **2 extra SCLK edges after START**.
- **RESET_N**: No on-chip pull-up; drive RESET_N on the board (or add external pull-up).
- **MOSI hold**: SPI master must hold MOSI stable for **>= 10 ns** after SCLK rising edge (see SDC policy).


## Latest full-flow run and SDC summary

The latest local run is `20261212_155514_2e25de5`. Its selected nominal SDC is `sdc/morph_top.sdc` in the flow workspace. The constraints shown in the timing summary are:

| Constraint | Value |
|---|---:|
| Primary clock | SCLK, 100 ns (10 MHz target) |
| Inverted generated clock | SCLK_N for MISO launch |
| Clock uncertainty | 0.3 ns |
| Clock transition | 2 ns |
| MOSI input delay | 10 ns minimum, 5 ns maximum |
| CS_N and RESET_N input delay | 1 ns minimum, 5 ns maximum |
| MISO output delay | 1 ns minimum, 5 ns maximum, referenced to SCLK_N |
| Reset false paths | None in the nominal SDC |

Min and max input delays are separate hold and setup assumptions. OpenSTA used extracted SPEF for static timing. Icarus 12.0 does not support SDF `INTERCONNECT` entries, so dynamic post-layout wire-delay coverage is partial.

The consolidated plain-text report snapshot is in [reports/06_timing.txt](../reports/06_timing.txt). All nine reports and their scope notes are indexed in [reports/README.md](../reports/README.md).
