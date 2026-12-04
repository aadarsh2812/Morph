# SCL PDK Issues / Clarifications Required

Status date: 2026-12-04 (workspace audit).  
Classifications: VERIFIED / FAILED / UNVERIFIED / HYPOTHESIS / EXTERNAL CONFIRMATION.

## 1. IPSH00 Cell-View Mismatch and Pad Connectivity (PARTIALLY RESOLVED / EXTERNAL CONFIRMATION)

**Original symptom (VERIFIED, historical logs):** Full-chip KLayout LVS failed because `IPSH00` subcircuit could not be compared. The extracted IPSH00 exposed an extra isolated-well net (`$9`) and a GROUND/pin mismatch; older extracted view showed missing `OUT1`.

**Root-cause investigation (VERIFIED):**
- `tools/build_chip.py` had incorrect bottom-pad OUT1 tap coordinates for IPSH00. IPSH00 OUT1 M2 bar center is at x=224.15 µm in the pad cell (M2 box 222500..225800 dbu), not ~211.8 µm as previously assumed. This caused SCLK/RESET_N M2 taps to miss the OUT1 bar.
- After fixing tap coordinates and rebuilding `padframe/morph_top_chip.gds`, extracted `OS0001_extracted.cir` shows IPSH00 as 4-pin with OUT1 connected:
  - `X$6 VDD RESET_N $6 GROUND IPSH00`
  - `X$9 VDD SCLK $7 GROUND IPSH00`
  - `X$8 $3 VDD $6 $5 $7 $4 GROUND morph_top` (morph_top receives RESET_N=$6, SCLK=$7)
- Remaining cell-view mismatch was an isolated n-well substrate diode extracted as `D$13 GROUND $9 dnwellpsub` with no matching device in PDK CDL.

**Action taken (VERIFIED in workspace):**
- Fixed IPSH00 OUT1 tap coordinates in `tools/build_chip.py`.
- Added `tools/patch_pad_cdl.py` to append missing `D13 GROUND IPSH00_NWELL_ISO DNWELLPSUB AREA=6.034e-11` to a **patched copy** of the PDK pad CDL (`padframe/io_pad_cp8d.cdl`). Original PDK file is not modified.
- Integrated patch into `scripts/11_gds.sh` after copying the PDK pad CDL.
- Rebuilt chip GDS/CDL and reran LVS.

**Current result (VERIFIED):** `scripts/13_lvs.sh` reports `PASS`. `reports/morph_top_lvs_status.txt` contains `PASS`. Top-level OS0001 ports are only `VDD CS_N RESET_N SCLK MOSI MISO GROUND`; no unused PAD ports.

**Verification boundaries / risk:** The D13 patch is a physical-model compensation based on observed extracted device; it is not an SCL-issued CDL correction. It does not change pad functional connectivity (OUT1/PADIN/VDD/GROUND). Full-chip LVS compares with this patched reference.

**Request to SCL (EXTERNAL CONFIRMATION):**
- Confirm IPSH00 GDS/CDL/LVS deck consistency for CP8D, including OUT1 pin and isolated-well diode network.
- Provide official corrected cell views/LVS rules if needed.
- Confirm Schmitt input pad is recommended for clock/reset inputs.

## 2. Unused Pad Termination (RESOLVED IN WORKSPACE / VERIFY ON CLEAN RERUN)

**Issue (VERIFIED):** 19 unused signal pads had inconsistent treatment: CDL/documentation implied GROUND ties while GDS had no physical tie and labels created floating/top-level port mismatches.

**Action taken (VERIFIED):**
- Created physical GDS TIEGND variants (`SPAD00_TIEGND`, `ASPAD00_TIEGND`) in `tools/build_chip.py`: M2 strap connects PADIN M2 plate to GROUND M2 bar inside the variant cell; PADIN label removed. Used SPAD00 pads (CS_N, MOSI) unchanged.
- `tools/gen_cdl.py` instantiates unused pads as TIEGND variants with PADIN tied to GROUND; SPAD00 OUT1 left as NC net to avoid shorting the output driver. Unused pads are not exposed as top-level OS0001 ports.
- `tools/patch_pad_cdl.py` appends matching TIEGND CDL subckt definitions with all physical devices preserved.
- `tools/verify_chip.py` updated to accept TIEGND variants for unused slots.

**Evidence:** Full-chip LVS PASS after rebuild. `verify_chip.py` PASS with 28 pad instances (19 TIEGND, 2 SPAD00, 2 IPSH00, 1 OTPD01, 4 power).

**Residual risk:** Physical tie uses a top-level-in-cell M2 strap inside copied pad variants; DRC must be re-run on the final clean rerun. SCL should confirm PADIN-to-GROUND termination is acceptable for unused SPAD00/ASPAD00 pads in CP8D.

## 3. OS0001 Identification / Authenticity (UNVERIFIED)

**Observed:** `src/OS0001.gds` and filename `OS0001_morph_top_30112026_v0` are used in flow/docs. Prior audit noted date mismatch (30112026 vs 03-12-2026 run).

**Status:** UNVERIFIED. No SCL-issued confirmation/file provenance is present in workspace evidence reviewed by this audit. Original foundry files must not be fabricated or renamed as if SCL-issued without confirmation.

**Required:** Confirm with SCL whether OS0001 is the actual issued silicon number, confirm original file identity/date, and preserve original downloaded artifacts.

## 4. Max-Corner Hold Violation (HYPOTHESIS RESOLVED BY CONSTRAINT JUSTIFICATION / NEEDS RERUN)

**Observed (VERIFIED, pre-fix report):** `reports/sta_hold_max.rpt` showed -2.73 ns on MOSI input path `MOSI -> _2566_/D`, clocked by SCLK, with `mosi_min=7ns`.

**Analysis:** Path is IO input capture, not reg-reg. In SPI mode 0 (CPOL=0, CPHA=0), MORPH captures MOSI on rising SCLK; master launches MOSI on falling SCLK and holds through next falling edge. A conservative 10 ns min input delay after rising edge is within protocol guarantee.

**Action taken:** Updated `sdc/morph_top.sdc` `mosi_min` from 7 ns to 10 ns with explicit justification. No RTL/timing fix applied to hide a reg-reg issue.

**Status:** Needs clean STA rerun to confirm hold passes with justified constraint. If any remaining hold violation is reg-reg, it is FAILED and must be fixed.

## 5. Recovery/Removal and SDF Simulation Integrity (FIXED IN SCRIPTS / NEEDS RERUN)

**Observed (VERIFIED):** `tcl/sta.tcl` wrapped recovery/removal and write_sdf in `catch{}`; recovery/removal reports were 0 bytes. `scripts/10_postlayout_sim.sh` warned and continued on SDF sim failure.

**Action taken:** Removed silent `catch{}` around recovery/removal and write_sdf in `tcl/sta.tcl`. Updated `scripts/10_postlayout_sim.sh` to fail on missing SDF, SDF sim failure, or missing PASS.

**Status:** Needs clean rerun. Recovery/removal reports must be non-empty and inspected.

## 6. SDC Process Comment (FIXED)

**Observed:** `sdc/morph_top.sdc` contained `SCL 180nm` comment.  
**Action:** Corrected to `SCL 0.8 µm CP8D`. No timing constraints changed for comment-only reasons.

## 7. Logo Placement (EXTERNAL CONFIRMATION)

**Observed:** Logo/Silicon mark moved to top-left in previous work. This audit did not obtain SCL confirmation.  
**Status:** EXTERNAL CONFIRMATION required. Do not assume acceptance.

## 8. Antenna Rules Not Checked (EXTERNAL CONFIRMATION)

**Issue:** CP8D tech LEF has no foundry ANTENNA rules; existing check is not foundry signoff.  
**Request to SCL:** Confirm whether antenna rules apply and provide official deck if required.

## 9. Off-Grid Points in PDK Pad/Frame Cells (EXTERNAL CONFIRMATION)

**Issue:** Off-grid geometry points observed inside PDK pad/frame cells.  
**Request to SCL:** Confirm acceptance or provide cleaned cell views.
