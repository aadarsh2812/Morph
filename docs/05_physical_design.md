# morph_top — Implementation Plan and Record

## Latest full flow run

Run `20261212_155514_2e25de5` completed floorplan through routing and extraction. The die is 3000 × 3000 µm (3 × 3 mm); the standard-cell core is 2000 × 2000 µm (2 × 2 mm). Target placement density was 50%, placement utilization was 49.12%, and detailed placement completed successfully. Global placement ended at 9.84% overflow, within OpenROAD's configured/default 10% termination threshold. Detailed routing finished at zero violations. The run's stage reports and raw tool evidence are kept under `runs/<run_id>/` locally.

This document records historical implementation evidence recovered with the submitted OS0001 release. It is not a fresh implementation-run report. The earlier 4 mm planning assumptions were superseded by the 3 mm frame and measurements summarized below.

## 1. Target and measured decisions

| Item | Value |
|---|---|
| Process | SCL CP8D, 0.8 µm, 5 V, 2 metal layers |
| Die / frame | 3000 × 3000 µm, `frame3mmx3mm.gds`/`.cdl`, 28 slots (24 signal + 2 `PVDD01` + 2 `PVSS01`) |
| Core | 2000 × 2000 µm at (500,500)–(2500,2500) |
| Signal pads used | 5 (`SCLK`, `RESET_N`, `CS_N`, `MOSI`, `MISO`); 19 spare signal pads tied to `GROUND` in the chip CDL (`PADn` / `PADn_OUT` labels retained) |
| Clock | `SCLK`, 10 MHz / 100 ns (plan default), SPI Mode 0 |
| Synthesis | Yosys 0.33, **1,325 cells**, **3,140.35 Liberty area units** |
| Sequentials | **110 × `DFCL11`**, 0 × `DFFL11` — async resets preserved |
| Row footprint area | 3,140.35 × 296.6 µm² = **0.93 mm²** = 23.3 % of the 4 mm² core |
| Full-cell area | 3,140.35 × 378.5 µm² = **1.19 mm²** = 29.7 % of core |
| `PL_TARGET_DENSITY` | **0.50** (39 usable rows after deleting odd rows; placed utilization 49.12 %) |
| PDK root | configured CP8D root (`CP8D_PDK_ROOT` or the ignored local installation) |

Earlier plan assumptions (100–300 cells, 0.10 density and a 4 mm frame) were superseded by the reported implementation results. See `02_design_decisions.md`.

## 2. Current repository organization

Active stage wrappers are under `scripts/01_verification/` through `scripts/14_release/`; shared configuration is in `config/`, SDC files in `constraints/`, and run outputs are isolated under `runs/`. The original worklog and pad plan are preserved under `docs/history/`. The release evidence is held under `releases/OS0001_MORPH_05122026_V0/` and must remain unchanged.

## 3. Historical stage evidence

The recovered release includes stage logs, reports, routed netlists, parasitic data, layout and CDL. Those materials support historical review. No stage status below should be taken as a fresh regression result; consult the individual release log and report for details. Antenna analysis and foundry-dependent checks require the qualifications in [physical verification](07_physical_verification.md).

## 4. Synthesis flow detail

```
read_liberty(patched core lib)
read_verilog(rtl/morph_top.v)
hierarchy -top morph_top; proc; opt; flatten; share -aggressive; techmap; opt
dfflibmap -liberty patched_core.lib
abc -liberty cp8d_core_abc.lib        # multi-output cells removed
opt; clean; setundef -zero; hilomap; opt_clean
stat -liberty patched_core.lib
write_verilog to the selected run's synthesis output
```

No `memory` pass: `morph_top` has no Verilog arrays. `morph_rca` is pure
combinational and flattens to gates.

The unmodified `cp8d_core_typ_patched.lib` made ABC emit `DC2400` (2-to-4
decoder), which produced a wrong bit 30 on negative MAC results in gate-level
simulation. Removing the four multi-output combinational cells from the ABC
view fixed it, while the full patched Liberty remains available for P&R/CTS.

## 5. Physical flow

- the active placement configuration: 3 mm die/core, `site CORE`, 25.35 µm row pitch, 39 rows
  after deleting odd rows, `pl_target_density 0.50`.
- historical floorplan evidence in the protected release: manual pin locations — CS_N (575.1, 500), RESET_N
  (1275.1, 500), SCLK (1920.6, 500), MOSI (2500, 575.1), MISO (2500, 1572.25).
- PDN: 7 µm M1 followpins, sparse M2 straps, M1/M2 ring.
- CTS uses `BUFF00` only; using inverters in the clock tree would shift the
  negedge MISO launch edge.
- The routed core is patched by `scripts/11_chip_assembly/patch_def_drc.py`, streamed with
  KLayout `def2gds.py`, then inserted into `frame3mmx3mm.gds` by
  `scripts/11_chip_assembly/build_chip.py`. `scripts/11_chip_assembly/gen_cdl.py` generates the matching chip CDL.
- Top-level wiring details: right-edge MOSI/MISO use M2 → via → M1 bridge →
  via → M2 to cross the vertical power straps; MISO's M1 crossing is lifted to
  y=1583.65 µm to clear the horizontal M1 PDN rail. SCLK/RESET_N use the IPSH00
  Schmitt pad, whose OUT1 is at a different x than SPAD00; CS_N uses the SPAD00
  pin. RESET_N lands at x=1277.7 µm to avoid internal net `_1099_`. MOSI rises
  from its `SPAD00` pin at y=520.625 µm to the core pin at y=575.1 µm.
- Final GDS/CDL feed KLayout DRC/LVS; STA uses extracted SPEF/SDF.

## 6. Verification results

- RTL: `PASS: MORPH extended stress test (14 arithmetic vectors + SPI/pipeline edge cases)` plus robustness checks.
- Gate: `PASS: MORPH gate-level test (14 arithmetic vectors, 6 edge cases)`.
- Synthesis: 1 module `morph_top`, 1,325 cells, 110 `DFCL11`, 0 `DFFL11`,
  0 `VDDCON`/`VSSCON` tie cells.
- Padframe: B1 `CS_N` → `SPAD00`, B3 `RESET_N` → `IPSH00`, B5 `SCLK` → `IPSH00`,
  R1 `MOSI` → `SPAD00`, R4 `MISO` → `OTPD01`; 4 power pads; 19 unused signal pads
  tied to `GROUND` in the chip CDL (frame labels retained). The chip CDL uses the
  PDK pad CDL plus the documented IPSH00 isolated-well/substrate-diode
  compensation; the original PDK file is not modified.
- OpenROAD DRT: 0 violations. Antenna: 0 net / 0 pin (generic limits only — use
  the SCL-provided rule deck for foundry signoff).
- KLayout DRC: 0 violations. KLayout LVS: PASS / `Netlists match`, no waiver.
- STA: setup@max WNS 35.05 ns, hold@min WNS 0.57 ns, TNS 0.00/0.00 ns.
- Post-layout gate sim: PASS — zero-delay plus SDF-annotated min/max at 10 MHz; measured MISO clock-to-out 6.0 ns (min) / 15.0 ns (max).
- Routed core area: 1,974,136 µm² at 51 % utilization.

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| ABC multi-output cell mis-mapping | `cp8d_core_abc.lib` excludes `ADR100`/`DC2400`/`CDRI00`/`CDRI01`; gate sim re-run |
| Negedge MISO clock invisible to STA | SDC derives the real inverted net from the synthesized netlist |
| Async reset arcs produce fake setup violations | `set_false_path` from `RESET_N`/`CS_N` |
| Density too high → corner clustering | 0.50 from the measured 39-row usable area; final placement 49.12 % |
| Unused pads float | Tied to `GROUND` in the chip CDL; the frame `PADn`/`PADn_OUT` labels are retained for LVS |
| Extra top-level pin on core | RESET_N wire jogs around core net `_1099_`; extracted core has exactly 7 pins |
| Docker unavailable on WSL | `env.sh` adds the Windows Docker CLI path; Docker Desktop must be running |
