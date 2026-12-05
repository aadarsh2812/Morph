# WORKLOG

## 2026-12-05 — Final cleanup, capitalized deliverable names, and signoff close-out

### Completed
- Cleanup pass: removed untracked intermediate artifacts (deliverables GDS copies, PDK CDL copies, LVS/DRC databases, padframe/pnr intermediates) so the tree is clean for handoff.
- Deliverable filenames now use capital letters: final GDS `OS0001_MORPH_TOP_04122026_V0.gds`, DRC `OS0001_MORPH_TOP_04122026_V0_drc.txt`, MD5 `OS0001_MORPH_TOP_04122026_V0.md5` (design token `morph_top` -> `MORPH_TOP`, version `v0` -> `V0`). `scripts/15_submit.sh`, `scripts/18_tapeout_audit.sh` and `tools/tapeout_audit.py` updated accordingly.
- Full signoff flow re-run with the original pad names kept (`SPAD00`/`ASPAD00` unused pads tied to GROUND via top-level M2 strap; CDL uses original pad cells). Steps 11-13, 15, 18 all green: GDS assemble+verify PASS, DRC 0 violations, LVS PASS (`Congratulations! Netlists match`), audit PASS, final GDS MD5 `e55665f8560c4fb3ad6dc50519f39cd1`.
- Post-layout SDF sim re-run at 10 MHz (SCLK 100 ns period, 50 ns high/low, mid-high sampling) with `-gspecify` and `vvp -sdf-verbose`; SDF annotation applied; min/max MISO clock-to-out 6.0/15.0 ns over 94 transitions; gate tests PASS.

### Notes
- Deliverables files use capitalized naming for the Silicon/design/version tokens.

## 2026-12-05 — SDF-annotated post-layout simulation fixed and rerun at 10 MHz

### Completed
- `scripts/10_postlayout_sim.sh` now compiles the testbench with `-gspecify` and runs `vvp <vvp-file> -sdf-verbose`. The logs now show `SDF INFO: Design: morph_top`, `SDF INFO: TIMESCALE : 1ns` and `SDF: annotation request completed`; the previous zero-delay-only result is gone.
- `tb/tb_morph_gate.v` now drives SCLK at **100 ns (10 MHz)** with 50 ns high/low phases and scales the CS_N and reset gaps so the SPI parser resets between transactions even with post-layout gate delay.
- Added an SDF-only MISO clock-to-out monitor. The step now fails if the log does not contain a nonzero `PASS: SDF timing observed: ...` line.
- Results: zero-delay **PASS** (14 arithmetic vectors + 6 edge cases); SDF min **PASS**, max MISO clock-to-out **6.0 ns** over 94 transitions; SDF max **PASS**, max MISO clock-to-out **15.0 ns** over 94 transitions.
- Updated `README.md`, `doc/PLAN.md`, `doc/TAPEOUT_AUDIT.md` and this log for the 10 MHz SDF results.

## 2026-12-05 — Silicon number OS0001 confirmed

- The designer confirmed `OS0001` as the issued Silicon number for this tapeout. It is not pending or unverified.
- The final top cell, chip CDL subcircuit, and deliverable filenames use `OS0001` exactly.

## 2026-12-05 — Silicon/logo moved to clear bottom-left SCL pocket

### Completed
- Followed the SCL tapeout rule that the Silicon-number block belongs in the **bottom-left** of the die with all characters enclosed by its outer boundary.
- Moved the Silicon block + SCL logo out of the die-edge frame metal band. The old `(10,10)` placement put the digits on the first ~48 µm of edge/frame metal and merged them with the frame; the new origin is `(60,150)` µm.
- New placement: Silicon block `(60,150)..(330,210)`, SCL logo `(285,210)..(335,275)`. Combined 275×125 µm footprint is clear of the frame edge band, the bottom pad row and the core.
- `tools/build_chip.py` defaults updated to `MORPH_MARK_X_UM=60`, `MORPH_MARK_Y_UM=150`; comments and `README.md`, `doc/TAPEOUT_AUDIT.md`, and `scripts/16_pictures.sh` zoom windows updated from the stale top-left coordinates to the current bottom-left placement.
- Rebuilt the chip GDS/CDL and refreshed DRC/LVS/audit/pictures after the move.

## 2026-12-03 â€” SCL logo + Silicon block moved to the requested top-left box

### Completed
- Relocated `OS_SCL_logo$1` and `SILICON_BLOCK_OS0001` from the bottom-left corner to the clear top-left area marked by the user. **Translation only**: both marks keep their exact 1:1 designed geometry (logo 50Ã—65 Âµm, Silicon block 270Ã—60 Âµm) and their relative arrangement. `is_complex=False`, so there is no magnification.
- New placement: Silicon block `(518,2561)..(788,2621)`, SCL logo `(743,2621)..(793,2686)`. The combined 275Ã—125 Âµm footprint is clear on every drawn layer with ~9 Âµm margin to the top-pad metal (bottom edge y=2695) and to the core metal above-edge (y=2552).
- `tools/build_chip.py` now translates both marks by `MORPH_MARK_X_UM` / `MORPH_MARK_Y_UM` (default 518 / 2561). No scaling is applied.
- Rebuilt `padframe/morph_chip.gds` with the existing routed core, then re-ran `12_drc.sh` (**0 violations**), `13_lvs.sh` (`WAIVED:IPSH00`), `15_submit.sh`, `16_pictures.sh` (zoom windows updated to the new coordinates) and `18_tapeout_audit.sh` (**PASS**).
- Final Silicon-named GDS MD5 for this run: `f89bc07b97403d5d29ed84c61d816274`.
- Housekeeping: removed the stale `morph_mentor_package (2).zip` duplicate and `tools/__pycache__`; refreshed the stale MD5/GDS-note in `doc/TAPEOUT_AUDIT.md`, updated `README.md`/`WORKLOG.md`, and regenerated `morph_mentor_package/` + `morph_mentor_package.zip`. The original `Morph.zip` P&R archive was kept.
- Cleanup pass: removed regenerable `log/*.vvp` sim binaries, the stale `log/09_sta.log` and `log/mentor_full_run_20261130_054422.log`, the empty regenerated `reports/morph_drt_drc.rpt`, and the superseded generic `sta_{hold,setup}_summary.rpt` (from `reports/` and `deliverables/`; the per-corner `*_min/_typ/_max` versions were kept). Re-ran `15_submit.sh` to refresh `MANIFEST.txt`/`MD5SUMS.txt`, then rebuilt `morph_mentor_package/` + `.zip`. Final GDS bytes and MD5 are unchanged.

## 2026-12-03 â€” Final Silicon-named run; IPSH00 kept and LVS waived as a PDK issue

### Completed
- Re-ran the final GDS/CDL step (`11_gds.sh`) after changing the chip CDL subcircuit name to the Silicon number. `padframe/morph_chip.cdl` now starts `.SUBCKT OS0001 ...`, matching the final GDS top cell `OS0001`.
- Confirmed SCLK/RESET_N remain IPSH00 Schmitt inputs; `CS_N`/`MOSI` remain SPAD00 and `MISO` remains OTPD01. Did **not** revert to SPAD00.
- Re-ran STA (`09_sta.sh`). Signoff gating passes: setup@max WNS **35.05 ns**, hold@min WNS **0.57 ns**, TNS **0.00/0.00 ns**. Per-corner WNS: setup min/typ/max **47.16 / 45.61 / 35.05 ns**; hold min/typ/max **0.57 / 0.58 / -2.73 ns**. Max-corner hold remains informational.
- Re-ran DRC (`12_drc.sh`): **0 violations**.
- Re-ran LVS (`13_lvs.sh`). The only failing subcircuit is PDK `IPSH00` (extra isolated-well net `$9`/`GROUND`, missing `OUT1` pin). Added `tools/lvs_status.py` and a status file so this is reported as `WAIVED:IPSH00` rather than a generic failure; any other mismatch still fails the step. See `reports/scl_pdk_issues.md`.
- Re-ran `14_reports.sh`; LVS now prints `WAIVED (documented IPSH00 PDK issue)`.
- Re-ran `15_submit.sh` with `SILICON_NO=OS0001 DESIGN_NAME=morph DATE=30112026 VERSION=v0`. It creates `deliverables/OS0001_morph_30112026_v0.gds`, `..._drc.txt`, copies the LVS status, and writes `MD5SUMS.txt`.
- Ran `18_tapeout_audit.sh`: top cell `OS0001`, bbox `(0,0)..(3000,3000)` Âµm, DRC 0, naming checks PASS, LVS reported as one documented PDK waiver. Final GDS MD5 `f4f6c10ddabccb78dbfd98fb26a383f4` for that run (superseded by the mark-relocation entry above).
- Re-ran `16_pictures.sh`; chip, core and core-zoom PNGs refreshed. Added dedicated high-resolution zooms for the SCL logo (`morph_logo_zoom.png`), Silicon-number block (`morph_silicon_zoom.png`) and both together (`morph_id_zoom.png`) because they are only a few pixels wide in the 3 mm full-die view. The pad library repeats each mark on layers 1..11 and adds full-cell boundary boxes on layers 28/999, so the zooms now isolate layers 1..11 and merge them to white; this makes the logo and the `OS0001` digits readable instead of a multi-colour stack.
- Normalized CRLF line endings in `scripts/15_submit.sh` and `tools/gen_cdl.py` so both run under bash/Python cleanly.
- Updated `README.md`, `doc/PLAN.md`, `doc/DESIGN_DECISIONS.md`, `doc/TAPEOUT_AUDIT.md` and `reports/scl_pdk_issues.md` to the actual final results and Silicon naming.
- Added `tools/build_mentor_package.py`, refreshed `morph_mentor_package/` and regenerated `morph_mentor_package.zip` from the final run.
- Cleaned the remaining temporary `tools/_tmp_*.py` helpers and `tools/__pycache__`.

### Notes
- `17_padframe.sh` was intentionally not run: it overwrites the final assembled chip GDS/CDL with the frame-only view. Run `11_gds.sh` afterwards if it is ever used.
- IPSH00 LVS is **not clean** and must stay flagged for SCL; the audit prints `PASS ... with 1 documented PDK waiver (IPSH00)`, not a clean LVS claim.
- Antenna remains **NOT a foundry signoff check** (no ANTENNA rules in the CP8D tech LEF).
- Changes are uncommitted; no git repository/push was used.

## 2026-11-30 â€” Input pads changed from IPSH00 to SPAD00; isolated-well CDL patch retired

### Completed
- Changed `CS_N`, `RESET_N` and `MOSI` from `IPSH00` to `SPAD00` in `tools/padmap.py`. All used inputs (`CS_N`, `RESET_N`, `SCLK`, `MOSI`) are now `SPAD00`; `MISO` remains `OTPD01`.
- Updated `tools/build_chip.py` for the `SPAD00` pin geometry: bottom `OUT1` is 54.5 Âµm left of the old `IPSH00` pin, so `CS_N`/`RESET_N` jog at yâ‰ˆ320 Âµm below the core pin stubs; `RESET_N` lands at x=1277.7 Âµm; `MOSI` uses the `SPAD00` pin at y=520.625 Âµm and a riser to the core pin at y=575.1 Âµm.
- Retired the isolated-well pad-CDL patch: `tools/gen_cdl.py` and `scripts/11_gds.sh` now use the raw PDK `padframe/io_pad_cp8d.cdl`; `scripts/15_submit.sh` copies the raw pad CDL. Removed the stale `padframe/io_pad_cp8d_patched.cdl` and `deliverables/io_pad_cp8d_patched.cdl`. The retired `tools/patch_pad_cdl.py` was subsequently deleted during cleanup.
- Re-ran `11_gds.sh`, `12_drc.sh`, `13_lvs.sh`, `14_reports.sh`, `15_submit.sh`, `16_pictures.sh` and `18_tapeout_audit.sh`. DRC **0**, LVS **`Congratulations! Netlists match`**, antenna **0/0**, STA WNS **45.61/1.19 ns**, TNS **0.00/0.00 ns**.
- Extracted `morph` is exactly `.SUBCKT morph MOSI VDD RESET_N CS_N SCLK MISO GROUND` (7 pins). Final chip GDS top cell `morph_chip`, bbox `(0,0)..(3000,3000)` Âµm; interim MD5 `2001ee418c18babe7781f30043c8fdab` after the full-flow re-run (GDS embeds timestamps, so MD5 changes per run).
- Updated `README.md`, `padframe/PADPLAN_3MM.md`, `doc/PLAN.md`, `doc/DESIGN_DECISIONS.md`, `doc/TAPEOUT_AUDIT.md` and this log for the `SPAD00`/raw-CDL state.
- Cleanup: removed regenerable/retired clutter â€” `tools/__pycache__/`, compiled `log/*.vvp`, the empty `reports/morph_drt_drc.rpt`, the stale pre-change `log/full_run_20261128_191404.log`, and the retired `tools/patch_pad_cdl.py`. Kept `Morph.zip`, the 4Ã—4 backup and intermediate P&R DB/DEF files for reproducibility.
- Full-flow re-run for mentor handoff: `00..15` + `18_tapeout_audit.sh` all passed (`17_padframe.sh` intentionally skipped). Created `morph_mentor_package/` with GDS, CDL, reports, docs, pictures, padframe metadata, netlists, source and logs, plus a package `README.md`, text DRC/LVS/signoff reports, `MD5SUMS.txt`, and a ZIP for sending.

### Notes
- The chip CDL now includes the raw PDK pad CDL; do not reintroduce `io_pad_cp8d_patched.cdl`.
- Grid audit after the pad change: chip top-cell 41/140 off-grid points (all inherited from PDK frame labels/shapes); nested PDK cells 396/38441; custom core 0/34180.
- Final tapeout naming is still deferred until the Silicon number and Silicon-number GDS block are issued. *(Superseded: `OS0001` confirmed and applied on 2026-12-05.)*

## 2026-11-30 â€” 3Ã—3 mm pad-frame conversion, extra verification, final signoff and tapeout audit

### Backup
- Copied the working 4Ã—4 mm flow to `/home/gold/project morph_4x4_backup` (79 MB, 233 files) before changing anything. It remains the clean fallback.

### Completed
- Switched `env.sh`, `tcl/config.tcl`, `tcl/floorplan.tcl`, `tools/padmap.py`, `tools/build_chip.py`, `tools/gen_cdl.py`, `tools/verify_chip.py`, `tools/patch_def_drc.py` to the PDK 3 mm frame: die `0 0 3000 3000`, core `500 500 2500 2500`, 28 slots (24 signal + 4 power), `pl_target_density 0.50`, 39 CORE rows.
- Pad map: B1 `CS_N` (`SPAD00`/PAD1), B3 `RESET_N` (`SPAD00`/PAD3), B5 `SCLK` (`SPAD00`/PAD5), R1 `MOSI` (`SPAD00`/PAD8), R4 `MISO` (`OTPD01`/PAD10). The 19 spare signal pads are physically tied to GROUND (SPAD00_TIEGND/ASPAD00_TIEGND + matching CDL) and not exposed as floating top-level ports.
- Re-ran the full flow: 03 floorplan, 04 PDN, 05 placement (49.12 % utilization, final overflow 0.098361), 06 CTS, 07 routing (OpenROAD DRT 0 violations), 07 antenna (0 net / 0 pin), 08 RCX, 09 STA (WNS 45.61/1.19 ns, TNS 0.00/0.00), 10 post-layout sim (14 arithmetic vectors + 6 edge cases PASS), 11 GDS/CDL, 12 DRC, 13 LVS.
- Fixed DRC defects from the shifted core: extended VDD tie boxes, corrected three M2 DEF patches, and lifted the MISO M1 bridge to y=1583.65 Âµm with 2.5 Âµm M2 risers so it clears the M1 PDN rail at 1568.2..1575.2 Âµm.
- Fixed the last LVS failure: the top-level RESET_N M2 wire/via at x=1275.1 Âµm overlapped core internal net `_1099_` (M2 x=1272.35..1274.35, y=494.8..523.55 Âµm), adding an unnamed eighth pin to the extracted `morph` subcircuit. The wire now jogs below y=494.8 Âµm and lands at x=1277.1 Âµm, keeping >=1.4 Âµm spacing to both neighbours. Extracted `morph` is back to 7 pins and LVS reports `Congratulations! Netlists match`.
- Final checks: DRC **0**, LVS **PASS**, antenna **0/0**, STA WNS **45.61/1.19 ns**, TNS **0.00/0.00 ns**, post-layout sim **PASS (14 arithmetic vectors + 6 edge cases)**.
- Re-ran `14_reports.sh` and `15_submit.sh`; `deliverables/` now contains the 3 mm chip GDS/CDL, core GDS/CDL, SPEF/SDF, pad map, assembly manifest, STA/DRC/LVS/antenna reports and verilog netlists.
- Updated documentation to describe the 3 mm frame and the current measured results.
- Expanded both testbenches beyond the original six arithmetic vectors: `tb_morph_stress.v` and `tb_morph_gate.v` now run **14 arithmetic vectors** (zeros, one-lane disable, exact cancellation, signed weight limit, `-1` weight, ignored upper weight nibble, alternating-sign patterns, opposing large products). The gate-level TB also runs **6 interface-only edge cases** (invalid read, accumulator retention across START, invalid CONTROL value, invalid opcode, incomplete seven-bit write, async reset aborting an in-flight MAC). Both RTL and post-layout sims pass.
- Re-ran the complete ordered flow `00..14` plus `16_pictures.sh` after the testbench expansion; all stages passed again and `deliverables/` was refreshed. `17_padframe.sh` was intentionally not run because it overwrites the final assembled chip GDS/CDL.
- Added `tools/tapeout_audit.py` and `scripts/18_tapeout_audit.sh` to check the pasted echiphub/SCL Section 3b/3III guidelines. Current GDS passes origin/window, local DRC/LVS and PDK-integrity checks. Top-cell/filename/DRC-report naming and MD5 report remain pending until the Silicon number and its GDS block are issued. Full findings are in `doc/TAPEOUT_AUDIT.md`. *(Superseded: `OS0001` confirmed; naming and MD5 are applied in the current deliverables.)*
- Confirmed (at this point) that the isolated-well change was only in the generated LVS pad-CDL copy; the PDK I/O CDL and all library GDS cells are untouched. **Superseded by the later `SPAD00` pad change**, which retired the patch entirely (see the entry above).

### Notes
- `patch_def_drc.py` now skips stale 4 mm exact-match patterns instead of failing, while still applying all seven 3 mm DEF fixes.
- Docker Desktop must be running for OpenROAD stages; `env.sh` adds the Windows Docker CLI path to WSL `PATH` when needed.

## 2026-11-28 â€” Signoff closure (4 mm frame; archived in `morph_4x4_backup`)

### Completed
- Re-ran floorplanâ†’routing with patched LEFs (`metal1 OBS` over expanded poly, metal2 spacing 1.5), boundary signal pins, and separated MOSI/MISO input-min SDC delays. OpenROAD DRT: **0 violations**.
- Added `tools/patch_def_drc.py` (17 exact routed-DEF centerline fixes) to `scripts/11_gds.sh`; KLayout `def2gds.py` and chip assembly now consume the patched DEF.
- Completed physical padframe wiring:
  - bottom pads M2 + via to core M1 pins;
  - right-side MOSI/MISO use M2 â†’ via â†’ M1 bridge â†’ via â†’ M2 so they cross the vertical M2 power buses without shorting VDD/GROUND;
  - unused pads are physically tied to GROUND in GDS (SPAD00_TIEGND/ASPAD00_TIEGND) with matching CDL; not floating `PADn`/`PADn_OUT`;
  - core VDD ties to the frame M1 VDD ring; core GND uses the existing M2 GROUND ring (no M1 GND tie, which would short supplies).
- Fixed chip-level LVS with two repeatable netlist patches (PDK files are not modified in place):
  - `tools/patch_core_cdl.py`: 9 CTS `BUFF00` instances had `_unconnected_*` power pins in the OpenROAD CDL; rewritten to `GROUND VDD` per the LVS master.
  - `tools/patch_pad_cdl.py`: adds the isolated n-well/substrate diode present in the `IPSH00` GDS but missing from the pad CDL.
- `bash scripts/13_lvs.sh` now fails on `Netlists don't match`; `bash scripts/14_reports.sh` reads LVS status from the run log.
- Fixed STA report capture: OpenSTA `report_*` commands write to stdout, so `tcl/sta.tcl` now uses Tcl redirection. `09_sta.sh` asserts non-negative slack/TNS.
- Added `scripts/07_antenna.sh` and `tcl/antenna_gr.tcl`. Reloading the routed ODB crashes this OpenROAD build in `loadGuidesFromDB()`, so the check reproduces the stage-07 global route in memory from the CTS ODB and calls `check_antennas` immediately: **0 net violations / 0 pin violations** (stored in `reports/morph_antenna.rpt`).
- Final checks: DRC **0**, LVS **Netlists match**, STA WNS setup/hold **45.28 / 1.62 ns**, TNS **0.00 / 0.00 ns**, post-layout gate sim **PASS (6 vectors)**, antenna **0 net / 0 pin violations**.
- `scripts/15_submit.sh` now archives the chip CDL includes, pad map, unused-pad report, assembly manifest, routed netlists, SPEF, and SDF with the GDS/timing/DRC/LVS reports.
- Cleaned the workspace before handoff: removed the stale pre-fix backup, old delivery/DRC debug archives, editor/pycache/Zone.Identifier artifacts, compiled simulation `.vvp` files, stale debug reports/logs, the duplicate root PDK README, and one-off probe/geometry helpers. `tools/` now contains only repeatable flow/reproduction helpers; workspace size dropped from ~126 MB to ~61 MB.

### Notes
- The CP8D tech LEF has no foundry antenna rules (`# Options: [ ] Antenna`). The antenna PASS uses OpenROAD's built-in limits, not a foundry signoff ratio deck.
- `scripts/17_padframe.sh` writes a frame-only GDS/CDL and will overwrite the final assembled chip. Run it only before `11_gds.sh`.

## 2026-11-27 â€” Workspace cleanup and flow re-structure

### Completed
- Confirmed PDK has **no `.sdc` files**; kept a hand-written, robust `sdc/morph.sdc` (env-overridable `CLOCK_PERIOD`, structurally-discovered `SCLK_N` generated clock, SPI I/O constraints, async false paths).
- Verified SDC in OpenSTA 3.1.0: WNS setup 44.97 ns, WNS hold 0.18 ns, TNS 0.00/0.00.
- Restructured workspace:
  - `scripts/` contains only the 18 ordered flow scripts (`00..16`, `14_` twice).
  - Helpers moved to `tools/` (`make_patched_lib.sh`, `make_abc_lib.py`, `build_chip.py`, `build_chip.sh`, `gen_cdl.py`, `padmap.py`, `verify_chip.py`, `layout_png.py`).
  - OpenROAD stage Tcl moved to `tcl/` (`config`, `floorplan`, `pdn`, `placement`, `cts`, `routing`, `rcx`, `sta`, `gds_cdl`).
  - Logs go to `log/`, reports to `reports/`, P&R outputs to `pnr/`.
- Rewrote `env.sh` with PDK convention (`PDK_ROOT` = `.../open_pdks`, `PDK=scl_cp8d`), clean dirs, and `ol_run` using `--user $(id -u):$(id -g) -e HOME=/tmp`.
- Fixed helper paths after relocation (`build_chip.py`, `build_chip.sh`, `gen_cdl.py`, `verify_chip.py`).
- Added `syn/native_synth.ys`; `01_synthesis.sh` now patches Liberty, builds ABC-safe Liberty (XOR300 excluded), runs Yosys, and asserts XOR300 absent.
- Re-synthesized: **1,325 cells, 110 DFCL11, 0 XOR300**.
- Verified: `00_rtl_sim.sh` PASS (6 vectors), `01_synthesis.sh` PASS, `02_gate_sim.sh` PASS (6 vectors), `09_sta.sh` PASS (WNS 44.97/0.18, TNS 0).
- Validated DEFâ†’GDS via PDK `def2gds.py` and core CDL via OpenROAD `write_cdl` (relative paths required).
- Removed root duplicates (`morph.v`, `tb_morph_stress.v`, `doc.zip`, `doc (2).zip`) and stale temp/probe files.

### Known / pending
- P&R stages (03â€“07) not re-run in this session; scripts are ready. `07_routing.sh` should now avoid XOR300 DRT-0085.
- `08_rcx.sh` produces SPEF from `estimate_parasitics -global_routing`; CP8D LEF has no layer RC â€” set `WIRE_R/WIRE_C` env vars if needed.
- `11_gds.sh` depends on routed outputs; run after 07.
- `12_drc.sh` / `13_lvs.sh` require assembled chip GDS/CDL; frame-only DRC can be checked via `17_padframe.sh`.
- OpenSTA `-exit` has trouble with absolute script paths containing spaces; `09_sta.sh` uses a relative path workaround.
- `scripts/results/` root-owned artifacts from old runs were removed via Docker.


## 2026-12-03 â€” Tapeout review fixes applied (re-run required)

### Must-fix addressed in source/scripts
- **Input pads (SCLK/RESET_N)**: Switched B3(RESET_N) and B5(SCLK) from `SPAD00` to `IPSH00` (Schmitt trigger) in `tools/padmap.py`, `tools/gen_cdl.py`, `tools/build_chip.py`, and regenerated padframe artifacts (`morph_chip.cdl`, `morph_padmap.csv`, `morph_chip_manifest.txt`, `unused_pad_ties.txt`, `PADPLAN_3MM.md`). IPSH00 LVS mismatch must be reported to SCL as PDK issue â€” do not revert to SPAD00. See `reports/scl_pdk_issues.md`.
- **STA corners**: `scripts/09_sta.sh` and `tcl/sta.tcl` now run min/typ/max corners using `LIB_MIN/LIB_TYP/LIB_MAX`; reports written as `sta_*_{corner}.rpt` with legacy compatibility copies. Setup checked at max, hold at min.
- **SDC MOSI hold/uncertainty documented**: `sdc/morph.sdc` now documents MOSI min delay = 7 ns (0.07*period) justification, 0.3 ns clock uncertainty justification, and removes `set_false_path` on RESET_N/CS_N to enable recovery/removal checks. MOSI board requirement: master must hold MOSI stable >= 7 ns after SCLK rising edge.
- **Stray labels**: `tools/build_chip.py` now renames `PAD8_OUT` -> `MOSI_CORE` and deletes `PAD10_OUT` (no `MISO_CORE` duplicate). Prevents extra unmatched LVS pin on MOSI/MISO.
- **Antenna reported as not checked**: `scripts/07_antenna.sh` and `reports/morph_antenna.rpt` updated to clearly state this is NOT a foundry signoff check (no ANTENNA rules in tech LEF, global route only, generic limits). SCL clarification requested.

### Should-fix addressed
- **SDF-annotated post-layout sim**: `scripts/10_postlayout_sim.sh` supports SDF-annotated min/max runs (`-DSDF_ANNOTATE`); `tb/tb_morph_gate.v` has `$sdf_annotate` hook; `tcl/sta.tcl` writes per-corner SDFs (`pnr/morph_{corner}.sdf`). Actual min/max SDF sims require generated SDF files.
- **Recovery/removal**: SDC no longer false-paths RESET_N/CS_N; STA reports recovery/removal per corner.
- **Unused pad documentation consistency**: unused pads are tied to GROUND in GDS (SPAD00_TIEGND/ASPAD00_TIEGND) with matching CDL; `padframe/unused_pad_ties.txt` and `README` consistent; no floating top-level ports.
- **Logo/layer 999/off-grid PDK cells**: Documented as SCL clarification requests in `reports/scl_pdk_issues.md` (no PDK cell renaming in build scripts; logo comes from frame as-is).

### Board notes (documented in README)
- 5V I/O; MISO needs level shifting for 3.3V MCU. MISO has no tri-state. MAC needs 2 extra SCLK edges after START. RESET_N has no on-chip pull-up; drive it on board. MOSI hold >= 7 ns after SCLK rising edge.

### Still required before tapeout
- Re-run full flow after fixes: `03_floorplan.sh` through `13_lvs.sh` (at least 11_gds, 12_drc, 13_lvs, 09_sta at min/max, 10_postlayout_sim with SDF).
- Regenerate chip GDS/CDL with updated build scripts and verify DRC/LVS clean.
- Confirm IPSH00 LVS with SCL (PDK issue). Confirm antenna rule deck with SCL.
- Obtain Silicon number block and apply final naming/MD5.
- Get written SCL confirmation for off-grid points in PDK pad/frame cells and logo/layer 999 handling.


## 2026-12-04 â€” Tapeout-readiness audit (workspace, no clean full rerun)

### Verified fixes
- **IPSH00 OUT1 tap fixed** in `tools/build_chip.py` (OUT1 M2 bar center x=224.15 Âµm in pad cell). Rebuilt chip GDS; extracted IPSH00 now 4-pin with OUT1 connected to core (`$6=RESET_N_CORE`, `$7=SCLK_CORE` in `padframe/OS0001_extracted.cir`).
- **IPSH00 CDL compensation**: added `tools/patch_pad_cdl.py` to append isolated-nwell diode D13 to patched copy of PDK pad CDL; integrated into `scripts/11_gds.sh`. Original PDK CDL untouched.
- **Unused pad physical termination**: 19 unused signal pads replaced with `SPAD00_TIEGND`/`ASPAD00_TIEGND` GDS variants (M2 strap PADIN->GROUND, PADIN label removed). `gen_cdl.py` instantiates matching subckts; SPAD00 OUT1 left NC. Unused pads not exposed as OS0001 top-level ports. `verify_chip.py` updated.
- **Full-chip LVS PASS**: `scripts/13_lvs.sh` PASS on 2026-12-04 workspace rebuild (`reports/morph_lvs_status.txt`).
- **STA script integrity**: removed silent `catch{}` around recovery/removal and write_sdf in `tcl/sta.tcl`. `scripts/10_postlayout_sim.sh` now fails on missing/failed SDF sim.
- **SDC**: corrected `SCL 180nm` comment to `SCL 0.8 Âµm CP8D`; recalculated MOSI min input delay from 7 ns to 10 ns with SPI-mode-0 justification (artificial max-hold violation was IO-constraint underestimation, not reg-reg).

### Still required (NOT READY)
- Complete clean rerun (00..15,17 as applicable) on same source revision; regenerate all deliverables from same run.
- Rerun DRC, STA (all corners), recovery/removal, and SDF-annotated sims; confirm recovery/removal reports non-empty.
- Silicon number `OS0001` confirmed by the designer as the issued number (top cell and filenames already use it).
- Confirm logo placement with SCL (EXTERNAL CONFIRMATION).
- Obtain SCL confirmation for IPSH00 cell-view compensation and antenna/off-grid/logo rules.
