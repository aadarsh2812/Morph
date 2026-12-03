# morph_top — SCL CP8D (0.8 µm, 5 V) Tapeout Workspace

`morph_top` is a two-lane, two-stage pipelined 8-bit MAC with a shared-clock SPI register interface.

## Design description

`morph_top` (final top cell `OS0001`) is a compact signed multiply-accumulate
accelerator implemented in the SCL CP8D 0.8 µm, 5 V CMOS process. It combines a
two-lane MAC datapath with a register-based SPI slave; both are clocked from the
same `SCLK` input, so there is a single functional clock domain.

### Datapath

- Two signed lanes: `a0[7:0] × w0[3:0]` and `a1[7:0] × w1[3:0]`.
- Each 12-bit product is sign-extended to 13 bits and summed by a 13-bit
  ripple-carry adder.
- A two-stage pipeline (`IDLE → STAGE1 → STAGE2`) captures the lane sum, then
  adds it to a 32-bit signed accumulator.
- `START` and `CLEAR` are explicit CONTROL-register commands; `busy` and `done`
  are exposed through STATUS.
- The accumulator is read back one byte at a time through `RESULT0..RESULT3`.

### Host interface

- 3-byte SPI transactions, Mode 0, MSB first: opcode, address, data/dummy byte.
- Opcodes: `0x02` = write, `0x03` = read. No burst mode or auto-increment.
- `CS_N` selects the SPI slave and asynchronously resets only the SPI parser; it
  does **not** gate `SCLK`.
- `MOSI` is sampled on the rising `SCLK` edge; `MISO` is launched on the falling
  edge.
- Registers: CONTROL, STATUS, A0/W0, A1/W1 and RESULT0..RESULT3. Operand
  registers persist across transactions until `RESET_N`.

### Implementation

- Single clock domain (`SCLK`), one asynchronous global reset (`RESET_N`) and one
  compound asynchronous SPI reset (`RESET_N & ~CS_N`).
- Synthesises to **110 `DFCL11` async-reset flip-flops**. The only negative-edge
  register is the MISO output register, clocked through a structurally
  discovered `SCLK_N`.
- Default target clock is **10 MHz (100 ns)**, overridable through the SDC.
- Pad-limited 3×3 mm die with five used pads: `SCLK` and `RESET_N` use `IPSH00`
  Schmitt inputs, `CS_N` and `MOSI` use `SPAD00`, and `MISO` uses `OTPD01`.
  The other 19 signal pads are tied to GROUND.
- Final GDS: top cell `OS0001`, 3000×3000 µm, 0 DRC violations, STA
  setup@max WNS 35.05 ns and hold@min WNS 0.57 ns.

### Typical operation

1. Write `A0`, `W0`, `A1` and `W1`.
2. Write `0x01` to CONTROL to start one MAC operation.
3. Poll STATUS until `done = 1`.
4. Read `RESULT0..RESULT3` for the 32-bit accumulator.

A MAC operation requires **two extra SCLK edges after START**.

## Directory layout

```
project morph/
  README.md          This file
  WORKLOG.md         Chronological run/change record
  env.sh             Shared PDK + tool environment (source this first)
  Morph.zip          Original workspace snapshot archive (kept, see below)
  rtl/               RTL source (morph_top.v)
  tb/                Testbenches: tb_morph_stress.v (RTL), tb_morph_gate.v (gate-level)
  sdc/               Hand-written timing constraints (morph_top.sdc)
  syn/               Synthesis netlist + patched/ABC-safe Liberty (libpatch/)
  tcl/               OpenROAD stage scripts (floorplan..sta, gds_cdl)
  tools/             Python/shell helpers (lib patching, chip assembly, verification, audit)
  scripts/           Ordered flow entry points (00..17; 14 appears twice)
  pnr/               OpenROAD DB/DEF/Verilog/SPEF/SDF outputs
  reports/           STA/DRC/LVS/antenna reports
  log/               Per-step logs (NN_*.log)
  padframe/          3 mm frame database + assembled chip GDS/CDL
  pictures/          KLayout layout previews
  deliverables/      Submission archive (GDS/CDL/reports/manifest)
  doc/               Design/plan/tapeout documentation + PDK reference files
  src/               Vendored CP8D PDK (scl_cp8d)
```

## Archives, backups and scratch files

These items are **not** used by the flow; they are retained for safety and
history. Do not delete them unless you are sure they are no longer needed.

| Item | Location | Size | Purpose |
|---|---|---|---|
| `Morph.zip` | workspace root | ~15 MB | Snapshot archive of the workspace taken 2026-11-28, before the 3×3 mm conversion. Historical reference only. |
| 4×4 backup | `/home/gold/project morph_4x4_backup` | ~79 MB | Complete working 4×4 mm flow from before the 3×3 mm migration. Clean fallback if the 3×3 flow must be re-derived. |
| Scratch/probe scripts | `C:\Users\Gold\AppData\Local\Temp\opencode` (Windows temp) | small | One-off diagnostic scripts from earlier debugging sessions. Outside the workspace and not part of the flow; safe to delete at any time. |

`pnr/*.odb` and `pnr/*.def` are intermediate place-and-route databases. They are
kept so later stages (RCX, STA, GDS) can be re-run without re-synthesis; they are
not deliverables.

## Pad frame (3×3 mm)

The final flow uses the PDK frame `frame3mmx3mm.gds` / `frame3mmx3mm.cdl`:
3000×3000 µm die, 28 slots (24 signal + 2 `PVDD01` + 2 `PVSS01`), core area
500..2500 µm. The five used slots are:

| Pad | Signal | Cell | Frame label | Notes |
|---|---|---|---|---|
| B1 | `CS_N` | `SPAD00` | PAD1 | Input, ESD+resistor |
| B3 | `RESET_N` | `IPSH00` | PAD3 | **Schmitt trigger** input buffer (tapeout fix) |
| B5 | `SCLK` | `IPSH00` | PAD5 | **Schmitt trigger** input buffer (tapeout fix) |
| R1 | `MOSI` | `SPAD00` | PAD8 | Input, ESD+resistor |
| R4 | `MISO` | `OTPD01` | PAD10 | Output driver |

The 19 unused signal slots keep their frame pads and are **tied to GROUND**
`PADn` / `PADn_OUT` ports in both the chip CDL and GDS (frame labels retained,
no floating ports).
See `padframe/PADPLAN_3MM.md` and `padframe/unused_pad_ties.txt`.
The previous working 4×4 mm flow is preserved at
`/home/gold/project morph_4x4_backup`.

## Viewing the final layout and ID marks

The deliverable GDS is `deliverables/OS0001_morph_top_30112026_v0.gds`
(top cell `OS0001`, 3000×3000 µm). Open it with:

```bash
klayout deliverables/OS0001_morph_top_30112026_v0.gds
```

The SCL logo and Silicon number sit in the clear top-left area of the die. They
were moved there from the bottom-left corner at the user's request (translation
only, no scaling). Their locations:

- SCL logo: x = 743..793 µm, y = 2621..2686 µm
- Silicon block: x = 518..788 µm, y = 2561..2621 µm

Combined footprint is 275×125 µm at `(518,2561)`, with about 9 µm clearance to
the top-pad metal and to the core metal above-edge.

In KLayout, select `OS_SCL_logo$1` or `SILICON_BLOCK_OS0001` in the cell tree
and use **Show As New Top** for an isolated view, or zoom to the coordinates
above. Pre-rendered high-resolution zooms are in `pictures/`:
`morph_top_logo_zoom.png`, `morph_top_silicon_zoom.png`, `morph_top_id_zoom.png`.
`morph_top_marks_placement.png` shows the marks in context relative to the top
pads and core.

The pad library repeats each mark on layers 1..11 and also draws full-cell
boundary boxes on layers 28 and 999, so a default all-layers render looks like
a rainbow blob. `15_pictures.sh` therefore isolates the graphic layers and
merges them to one colour for the zoom images.

## SDC policy

The CP8D PDK **does not ship a design `.sdc`**. PDK OpenLane config uses `CLOCK_PERIOD`/`CLOCK_PORT` and sample scripts optionally read `<design>/4A_synthesis_netlist/<design>.sdc`.  
This workspace uses a **hand-written, robust** design SDC at `sdc/morph_top.sdc`:

- honors `CLOCK_PERIOD` (default 100 ns / 10 MHz) from the environment;
- defines `SCLK` and a structurally-discovered inverted `SCLK_N` generated clock (no hard-coded synthesis net names);
- applies conservative SPI I/O delays with **documented MOSI hold requirement**;
- performs recovery/removal checks on async reset paths (no `set_false_path` on RESET_N/CS_N);
- clock uncertainty 0.3 ns (justified in SDC; tightened from 2.0 ns to expose/fix real hold paths).

### MOSI hold requirement (board-level)

MOSI min input delay is set to **7 ns** (`0.07 * period`) in the SDC. Post-route STA showed ~4.4 ns MOSI hold deficit at 1 ns min delay; 7 ns closes hold with margin (1.19 ns at typ) without affecting setup. **The SPI master must hold MOSI stable for >= 7 ns after the SCLK rising edge.** At 10 MHz this is achievable by standard SPI masters.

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
| `10_postlayout_sim.sh` | Post-layout sim | Zero-delay + SDF-annotated min/max (if SDFs present) |
| `11_gds.sh` | GDS/CDL | def2gds.py + OpenROAD `write_cdl` + chip assembly |
| `12_drc.sh` | DRC | KLayout SCL DRC deck |
| `13_lvs.sh` | LVS | KLayout SCL LVS deck |
| `14_reports.sh` | Reports | Summary of timing/DRC/LVS/deliverables |
| `14_submit.sh` | Submit | Copies deliverables and manifest |
| `15_pictures.sh` | Pictures | KLayout PNG previews |
| `16_padframe.sh` | Padframe | Frame-only build/verify/DRC (pre-P&R sanity) |
| `17_tapeout_audit.sh` | Tapeout audit | Section 3b/3III naming, origin, grid, DRC/LVS check |

## Running

All commands run from the project root in WSL/Linux:

```bash
cd "/home/gold/project morph"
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
bash scripts/14_submit.sh
```

Docker-based OpenROAD stages mount the project and PDK at the same absolute paths and run as the invoking user (`--user $(id -u):$(id -g)`, `HOME=/tmp`).

## Key implementation notes

- **XOR300 excluded** from ABC mapping (`tools/make_abc_lib.py`) to avoid the known CP8D 2-metal DRT pin-access issue. Verify with `grep -c '^ *XOR300 ' syn/morph_top_native.v` (expected 0).
- **OpenROAD GDS**: this OpenROAD build lacks `write_gds`; use PDK `def2gds.py` via KLayout.
- **OpenROAD CDL**: `write_cdl -masters ...` requires relative paths from the project root (absolute paths with spaces break argument parsing). Masters: `pnr/core_iolib_cp8d.cdl` (copied from PDK).
- **STA**: OpenSTA 3.1.0 runs natively; pass `STA_NETLIST=...` to override the default netlist selection. `report_*` commands print to stdout, so `tcl/sta.tcl` uses `> reports/...` redirection; `09_sta.sh` fails on negative slack/TNS.
- **CDL patch for LVS**: `11_gds.sh` runs `patch_core_cdl.py` only, to connect CTS `BUFF00` power pins to `GROUND`/`VDD`. The chip CDL uses the **raw PDK pad CDL** `padframe/io_pad_cp8d.cdl`; no design-side workaround is applied for IPSH00.
- **Input pad fix (tapeout review)**: SCLK and RESET_N now use `IPSH00` (Schmitt trigger) instead of `SPAD00` to prevent double-clocking on slow/noisy edges. **IPSH00 LVS mismatch must be reported to SCL as a PDK issue; do not revert to SPAD00.** See `reports/scl_pdk_issues.md`.
- **Antenna check**: `07_antenna.sh` runs OpenROAD `check_antennas` on an in-memory **global route** with **generic limits**. The CP8D tech LEF has **no foundry ANTENNA rules**. This is **NOT a foundry signoff check**. Reported as "not checked" pending SCL confirmation/rule deck. See `reports/scl_pdk_issues.md`.
- **3 mm chip wiring**: Bottom pads wired by `tools/build_chip.py` with pad-specific OUT1 x positions (SPAD00 ~169.65 µm, IPSH00 ~211.8 µm from origin). `RESET_N` lands at x=1277.7 µm to avoid internal net `_1099_`. `MOSI` riser to core pin y=575.1 µm. MISO bridge crosses M1 PDN rail at y=1583.65 µm.
- **Stray labels fix**: `PAD8_OUT` renamed to `MOSI_CORE`; `PAD10_OUT` deleted to avoid duplicate MISO core pin in LVS. `MISO_CORE` label not added.
- **Unused pads**: Tied to GROUND in chip CDL and GDS; frame labels retained, no floating ports. Manifest/padmap/unused_pad_ties.txt made consistent.
- **Padframe script order**: `16_padframe.sh` produces a frame-only GDS/CDL and overwrites `padframe/morph_top_chip.{gds,cdl}`. Use it only for pre-P&R sanity; run `11_gds.sh` afterwards for the final chip.

## Signoff status (final run, 2026-12-03)

| Check | Status | Notes |
|---|---|---|
| OpenROAD DRT | **PASS** | 0 routing violations |
| Antenna | **NOT CHECKED (signoff)** | Tech LEF has no ANTENNA rules; global-route generic check only. Ask SCL for rule deck |
| KLayout DRC | **PASS** | `OS0001`, 0 violations (`reports/morph_top_drc.lyrdb`) |
| KLayout LVS | **WAIVED (documented PDK issue)** | Only PDK cell `IPSH00` fails to compare (SCLK/RESET_N intentional). See `reports/scl_pdk_issues.md`; status in `reports/morph_top_lvs_status.txt` |
| STA (min/typ/max) | **PASS (signoff pairs)** | setup@max WNS 35.05 ns, hold@min WNS 0.57 ns, TNS 0.00; max-corner hold WNS -2.73 ns is informational only |
| Post-layout gate sim | **PASS** | Zero-delay + SDF-annotated min/max simulations |
| Tapeout audit | **PASS with LVS waiver** | Top cell `OS0001`, 3×3 mm, origin/grid/DRC/naming checks; final files in `deliverables/` |

## Board-level notes

- **I/O voltage**: 5 V I/O. MISO needs level shifting for a 3.3 V MCU.
- **MISO drive**: MISO cannot release the line (no tri-state/Hi-Z). Plan bus accordingly.
- **MAC timing**: MAC operation requires **2 extra SCLK edges after START**.
- **RESET_N**: No on-chip pull-up; drive RESET_N on the board (or add external pull-up).
- **MOSI hold**: SPI master must hold MOSI stable for **>= 7 ns** after SCLK rising edge (see SDC policy).

## SCL clarification requests

See `reports/scl_pdk_issues.md` for: IPSH00 LVS mismatch, antenna rule deck, off-grid PDK cell confirmation, logo cell/layer 999 confirmation.

## PDK reference

- PDK root: `$CP8D_PDK_ROOT` (auto-detected at `/home/gold/project morph/src/scl_cp8d` — the PDK placed in this workspace; fallback candidates: `/home/gold/cp8d_bridge/.../open_pdks/scl_cp8d`, `$HOME/my_dtech_c8d/...`)
- Flow reference: `Readme_0.8u_digital.txt`
- DRC: `$DRC_DECK` (`libs.tech/klayout/tech/drc/drc.lydrc`)
- LVS: `$LVS_DECK` (`libs.tech/klayout/tech/lvs/lvs.lylvs`)
# Morph
