# morph_top â€” Implementation Plan and Record

> Historical record. Commands and paths in this page describe the [earlier repository layout](https://github.com/aadarsh2812/Morph/tree/57e2229427028cf9b6757c8d039012751e16c3ea). For the current flow, see the [repository README](../README.md).

> Historical planning snapshot from 30 November 2026. For V0 evidence, use the [handoff record](V0-HANDOFF.md). For the current reset constraints and pad termination, see the [SPI specification](SPEC.md#6-clocking-and-timing) and [pad plan](history/PADPLAN_3MM.md#unused-and-power-pads).

Status: 2026-11-30. The flow has been migrated from the audited `cp8d_bridge`
workspace into `/home/gold/project morph` and converted from the 4 mm frame to
the PDK 3Ã—3 mm frame. The previous working 4Ã—4 mm state is preserved at
`/home/gold/project morph_4x4_backup`.

## 1. Target and measured decisions

| Item | Value |
|---|---|
| Process | SCL CP8D, 0.8 Âµm, 5 V, 2 metal layers |
| Die / frame | 3000 Ã— 3000 Âµm, `frame3mmx3mm.gds`/`.cdl`, 28 slots (24 signal + 2 `PVDD01` + 2 `PVSS01`) |
| Core | 2000 Ã— 2000 Âµm at (500,500)â€“(2500,2500) |
| Signal pads used | 5 (`SCLK`, `RESET_N`, `CS_N`, `MOSI`, `MISO`); 19 spare signal pads tied to `GROUND` in the chip CDL (`PADn` / `PADn_OUT` labels retained) |
| Clock | `SCLK`, 10 MHz / 100 ns (plan default), SPI Mode 0 |
| Synthesis | Yosys 0.33, **1,325 cells**, **3,140.35 Liberty area units** |
| Sequentials | **110 Ã— `DFCL11`**, 0 Ã— `DFFL11` â€” async resets preserved |
| Row footprint area | 3,140.35 Ã— 296.6 ÂµmÂ² = **0.93 mmÂ²** = 23.3 % of the 4 mmÂ² core |
| Full-cell area | 3,140.35 Ã— 378.5 ÂµmÂ² = **1.19 mmÂ²** = 29.7 % of core |
| `PL_TARGET_DENSITY` | **0.50** (39 usable rows after deleting odd rows; placed utilization 49.12 %) |
| PDK root | `/home/gold/project morph/src/scl_cp8d` (via `env.sh`) |

The approved plan's 100â€“300 cell estimate, 0.10 density, 4 mm frame and stale
`$HOME/my_dtech_cp8d` path were corrected with measured data. See
`doc/DESIGN_DECISIONS.md`.

## 2. Directory layout

```
project morph/
â”œâ”€â”€ env.sh                 shared PDK/path environment
â”œâ”€â”€ WORKLOG.md             chronological run record
â”œâ”€â”€ rtl/                   RTL source (morph_top.v)
â”œâ”€â”€ tb/                    RTL stress + gate-level testbenches
â”œâ”€â”€ sdc/                   hand-written design SDC
â”œâ”€â”€ syn/                   Yosys netlist + patched/ABC-safe Liberty
â”œâ”€â”€ tcl/                   ordered OpenROAD stage scripts
â”œâ”€â”€ tools/                 Python/shell helpers (assembly, verification, patches)
â”œâ”€â”€ scripts/               00..16 ordered flow entry points (14 appears twice)
â”œâ”€â”€ pnr/                   OpenROAD DB/DEF/Verilog/SPEF/SDF outputs
â”œâ”€â”€ padframe/              3 mm frame database + assembled chip GDS/CDL
â”œâ”€â”€ reports/               STA/DRC/LVS/antenna reports
â”œâ”€â”€ log/                   one log per numbered step
â”œâ”€â”€ pictures/              KLayout layout previews
â”œâ”€â”€ deliverables/          submission archive
â””â”€â”€ doc/                   this documentation
```

## 3. Flow steps and status

| Step | Command | Status |
|---|---|---|
| RTL sim | `bash scripts/00_rtl_sim.sh` | PASS (14 arithmetic vectors + SPI/pipeline edge cases) |
| Liberty patch | `bash scripts/01_synthesis.sh` (calls `tools/make_patched_lib.sh`) | OK |
| ABC-safe lib | `tools/make_abc_lib.py` | OK â€” removes `ADR100`, `DC2400`, `CDRI00`, `CDRI01` |
| Synthesis | `bash scripts/01_synthesis.sh` | PASS (XOR300 excluded) |
| Gate sim | `bash scripts/02_gate_sim.sh` | PASS (14 arithmetic vectors + 6 edge cases) |
| Floorplan | `bash scripts/03_floorplan.sh` | PASS â€” 3000Ã—3000 die, 500..2500 core, 39 rows |
| PDN | `bash scripts/04_pdn.sh` | PASS |
| Placement | `bash scripts/05_placement.sh` | PASS â€” 49.12 % utilization, density 0.50 |
| CTS | `bash scripts/06_cts.sh` | PASS â€” `BUFF00` only |
| Routing | `bash scripts/07_routing.sh` | PASS â€” OpenROAD DRT 0 violations |
| Antenna | `bash scripts/07_antenna.sh` | PASS â€” 0 net / 0 pin violations |
| RCX | `bash scripts/08_rcx.sh` | PASS |
| STA | `bash scripts/09_sta.sh` | PASS â€” setup@max WNS 35.05 ns, hold@min WNS 0.57 ns, TNS 0.00/0.00 |
| Post-layout sim | `bash scripts/10_postlayout_sim.sh` | PASS — zero-delay + SDF min/max at 10 MHz (MISO clock-to-out 6.0/15.0 ns) |
| GDS/CDL | `bash scripts/11_gds.sh` | PASS |
| DRC | `bash scripts/12_drc.sh` | PASS â€” 0 violations |
| LVS | `bash scripts/13_lvs.sh` | PASS â€” `Netlists match`, no waiver |
| Reports | `bash scripts/14_reports.sh` | PASS |
| Submit | `bash scripts/15_submit.sh` | PASS |
| Pictures | `bash scripts/16_pictures.sh` | available |
| Frame-only sanity | `bash scripts/17_padframe.sh` | available (overwrites final chip; re-run `11_gds.sh` after use) |

OpenROAD runs in the pinned OpenLane Docker image via `env.sh`/`ol_run`.
OpenSTA 3.1.0 and KLayout DRC/LVS run natively. Netgen is not used.

## 4. Synthesis flow detail

```
read_liberty(patched core lib)
read_verilog(rtl/morph_top.v)
hierarchy -top morph_top; proc; opt; flatten; share -aggressive; techmap; opt
dfflibmap -liberty patched_core.lib
abc -liberty cp8d_core_abc.lib        # multi-output cells removed
opt; clean; setundef -zero; hilomap; opt_clean
stat -liberty patched_core.lib
write_verilog syn/morph_top_native.v
```

No `memory` pass: `morph_top` has no Verilog arrays. `morph_rca` is pure
combinational and flattens to gates.

The unmodified `cp8d_core_typ_patched.lib` made ABC emit `DC2400` (2-to-4
decoder), which produced a wrong bit 30 on negative MAC results in gate-level
simulation. Removing the four multi-output combinational cells from the ABC
view fixed it, while the full patched Liberty remains available for P&R/CTS.

## 5. Physical flow

- `tcl/config.tcl`: 3 mm die/core, `site CORE`, 25.35 Âµm row pitch, 39 rows
  after deleting odd rows, `pl_target_density 0.50`.
- `tcl/floorplan.tcl`: manual pin locations â€” CS_N (575.1, 500), RESET_N
  (1275.1, 500), SCLK (1920.6, 500), MOSI (2500, 575.1), MISO (2500, 1572.25).
- PDN: 7 Âµm M1 followpins, sparse M2 straps, M1/M2 ring.
- CTS uses `BUFF00` only; using inverters in the clock tree would shift the
  negedge MISO launch edge.
- The routed core is patched by `tools/patch_def_drc.py`, streamed with
  KLayout `def2gds.py`, then inserted into `frame3mmx3mm.gds` by
  `tools/build_chip.py`. `tools/gen_cdl.py` generates the matching chip CDL.
- Top-level wiring details: right-edge MOSI/MISO use M2 â†’ via â†’ M1 bridge â†’
  via â†’ M2 to cross the vertical power straps; MISO's M1 crossing is lifted to
  y=1583.65 Âµm to clear the horizontal M1 PDN rail. SCLK/RESET_N use the IPSH00
  Schmitt pad, whose OUT1 is at a different x than SPAD00; CS_N uses the SPAD00
  pin. RESET_N lands at x=1277.7 Âµm to avoid internal net `_1099_`. MOSI rises
  from its `SPAD00` pin at y=520.625 Âµm to the core pin at y=575.1 Âµm.
- Final GDS/CDL feed KLayout DRC/LVS; STA uses extracted SPEF/SDF.

## 6. Verification results

- RTL: `PASS: MORPH extended stress test (14 arithmetic vectors + SPI/pipeline edge cases)` plus robustness checks.
- Gate: `PASS: MORPH gate-level test (14 arithmetic vectors, 6 edge cases)`.
- Synthesis: 1 module `morph_top`, 1,325 cells, 110 `DFCL11`, 0 `DFFL11`,
  0 `VDDCON`/`VSSCON` tie cells.
- Padframe: B1 `CS_N` â†’ `SPAD00`, B3 `RESET_N` â†’ `IPSH00`, B5 `SCLK` â†’ `IPSH00`,
  R1 `MOSI` â†’ `SPAD00`, R4 `MISO` â†’ `OTPD01`; 4 power pads; 19 unused signal pads
  tied to `GROUND` in the chip CDL (frame labels retained). The chip CDL uses the
  PDK pad CDL plus the documented IPSH00 isolated-well/substrate-diode
  compensation; the original PDK file is not modified.
- OpenROAD DRT: 0 violations. Antenna: 0 net / 0 pin (generic limits only — use
  the SCL-provided rule deck for foundry signoff).
- KLayout DRC: 0 violations. KLayout LVS: PASS / `Netlists match`, no waiver.
- STA: setup@max WNS 35.05 ns, hold@min WNS 0.57 ns, TNS 0.00/0.00 ns.
- Post-layout gate sim: PASS — zero-delay plus SDF-annotated min/max at 10 MHz; measured MISO clock-to-out 6.0 ns (min) / 15.0 ns (max).
- Routed core area: 1,974,136 ÂµmÂ² at 51 % utilization.

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| ABC multi-output cell mis-mapping | `cp8d_core_abc.lib` excludes `ADR100`/`DC2400`/`CDRI00`/`CDRI01`; gate sim re-run |
| Negedge MISO clock invisible to STA | SDC derives the real inverted net from the synthesized netlist |
| Async reset arcs produce fake setup violations | `set_false_path` from `RESET_N`/`CS_N` |
| Density too high â†’ corner clustering | 0.50 from the measured 39-row usable area; final placement 49.12 % |
| Unused pads float | Tied to `GROUND` in the chip CDL; the frame `PADn`/`PADn_OUT` labels are retained for LVS |
| Extra top-level pin on core | RESET_N wire jogs around core net `_1099_`; extracted core has exactly 7 pins |
| Docker unavailable on WSL | `env.sh` adds the Windows Docker CLI path; Docker Desktop must be running |
