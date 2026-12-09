# echiphub / SCL tapeout guideline audit

Date: 2026-12-05

Scope: the pasted `PROCEDURE FOR TAPE OUT OF DESIGN IN SCL ... THROUGH
echiphub.in`, especially Section 3b (basic design guidelines) and Section 3III
(design verification guidelines). The checked GDS is the final Silicon-named
deliverable `deliverables/gds/OS0001_MORPH_05122026_V0.gds`, the 3×3 mm
assembled chip with top cell `OS0001`.

Run the repeatable check with:

```bash
# From the repository root
SILICON_NO=OS0001 DESIGN_NAME=morph_top DATE=05122026 VERSION=V0 \
  bash scripts/18_tapeout_audit.sh
```

This is the dated audit record. For the archived V0 results, reset coverage and open foundry items, see the [handoff evidence](V0-HANDOFF.md).

## 1. Status summary

| Requirement | Status | Evidence |
|---|---|---|
| GDSII format | PASS | KLayout reads the final GDS; dbu 0.001 µm; streamed from routed DEF and assembled with `tools/build_chip.py` |
| Layout grid: integer multiple of 0.005 µm | Final-file audit evidence open | The archived stage-18 log identifies an earlier GDS by name and MD5. See the [release identity and evidence](V0-HANDOFF.md). |
| Window bottom-left at (0,0) | PASS | bbox = `(0, 0) .. (3000, 3000)` µm |
| Top-right rounded to even integer, no decimals | PASS | 3000 µm × 3000 µm |
| Fixed die size | PASS | 3 mm × 3 mm is one of the accepted sizes |
| Standard pad frame only | PASS | PDK `frame3mmx3mm.gds` and its original pad cells; 28 slots (24 signal + 4 power); no custom pad ring |
| Do not rename library cells | PASS | PDK cell names unchanged; only generated working copies are patched |
| Do not use library names for custom cells | PASS | Final top cell is `OS0001`; no library cell uses that name |
| Do not edit standard-cell / I/O libraries | PASS | PDK tree and pad-frame database remain unmodified; only generated working copies are patched |
| Use latest DRC deck | LOCAL PASS / PORTAL UNVERIFIED | Local deck `$DRC_DECK`; DRC 0 violations. Confirm on echiphub that this is the latest deck |
| Clean DRC database | PASS | `log/12_drc.log`, `reports/morph_top_drc.lyrdb`: 0 violations |
| LVS-clean design | PASS | `log/13_lvs.log` contains `Congratulations! Netlists match`; `reports/morph_top_lvs_status.txt` = `PASS`; no waiver |
| Top cell name = exact Silicon number | PASS | Top cell is `OS0001` |
| GDS filename `<Silicon>_<Design>_<ddmmyyyy>_<version>.gds` | PASS | `deliverables/gds/OS0001_MORPH_05122026_V0.gds` |
| DRC report name `<Silicon>_<Design>_<ddmmyyyy>_<version>_drc.txt` | PASS | `deliverables/reports/OS0001_MORPH_05122026_V0_drc.txt`, 0 violations |
| MD5 checksum report | PASS | `deliverables/reports/OS0001_MORPH_05122026_V0.md5`; final GDS MD5 `5f87136da32256dfd25608a3606adb5e` |
| Silicon No. GDS block inserted unchanged | PASS | `src/OS0001.gds` inserted as subcell `SILICON_BLOCK_OS0001`; top cell renamed `OS0001`; block and SCL logo translated (no scaling, no geometry edit) to the clear bottom-left area at `(60,150)` µm, following the SCL bottom-left placement rule and clearing the ~48 µm frame metal band |
| Signed Design Tapeout Submission Form | NOT STARTED | Must be filled on the echiphub dashboard |

## 2. Patch audit

Several generated working copies are patched during the flow. None rename
library cells or alter the PDK master libraries:

| Patched file | What changed | Library cells renamed? | PDK master edited? |
|---|---|---|---|
| `syn/libpatch/cp8d_core_typ_patched.lib` | Trimmed padding inside quoted `next_state`, `clocked_on`, `clear`, `preset` expressions so Yosys maps the FF pins correctly | No — 59 cells before and after | No — written to `syn/libpatch/` |
| `syn/libpatch/cp8d_core_abc.lib` | Copy of the patched Liberty with `ADR100`, `CDRI00`, `CDRI01`, `DC2400`, `XOR300` removed for ABC only | No remaining names changed; 5 cells intentionally omitted from this ABC-only view | No — full patched Liberty is still used for DFF mapping, stats and P&R |
| `pnr/morph_top_core.cdl` via `tools/patch_core_cdl.py` | Rewrote OpenROAD's `_unconnected_*` CTS buffer power pins to `GROUND`/`VDD` | No cell names changed | No |
| Routed DEF via `tools/patch_def_drc.py` | DRC-only routing patch used for GDS streaming | No cell names changed | No |
| `padframe/io_pad_cp8d.cdl` via `tools/patch_pad_cdl.py` | Documented IPSH00 isolated-well/substrate-diode model compensation for LVS; original PDK file untouched | No | No — generated copy only |

Verification performed:

- `diff -qr src/scl_cp8d` against the backup PDK: no differences.
- `diff -qr padframe/db` against the backup pad-frame database: no differences.
- Raw vs patched Liberty cell-name sets: identical (59 cells).

## 2a. Pad-count clarification: 27 library cells vs 28 placed pads

- The PDK pad **CDL library** defines **27 pad subcircuits**.
- The 3×3 mm **frame GDS** places **28 pad instances**: 24 signal pads + 4 power pads, plus one SCL logo instance.
- `morph_top` uses 5 signal pads, leaves 19 signal pads tied to GROUND, and uses all 4 power pads.

## 3. Grid interpretation

A strict scan of every coordinate in the final GDS finds off-grid points, but
they are inherited from the PDK-provided frame and pad cells:

- Final assembled chip: top-cell 10/113 off-grid points, nested cells 1980/43324.
- Generated core GDS (all custom routing and standard-cell placement): 0 off-grid points.

The remaining off-grid points come from the PDK pad/frame cells and the inserted
Silicon block. Since Section 3b also requires using the provided pad frame
without editing library cells, these coordinates are not snapped locally. If
echiphub enforces the 0.005 µm rule on PDK cell internals, this needs
clarification from SCL/NIELIT rather than a local edit.

## 4. Signoff results and remaining actions

Verification results from the current run:

- KLayout DRC: **0 violations**.
- LVS: **PASS** / `Netlists match`, **no waiver**.
- STA signoff pairs: setup@max WNS **35.05 ns**, hold@min WNS **0.57 ns**, TNS **0.00 / 0.00 ns**.
- Post-layout gate simulation: **PASS** — zero-delay plus SDF-annotated min/max at 10 MHz. The logs show the SDF design/timescale and a measured MISO clock-to-out of **6.0 ns** (min) / **15.0 ns** (max), proving cell timing was applied.
- Antenna: local OpenROAD generic check reports 0/0; apply the SCL-provided antenna rule deck for foundry signoff.

Remaining actions before upload:

1. Fill and sign the **Design Tapeout Submission Form** on the echiphub dashboard.
2. Confirm the submission date (`04-12-2026`), PDK version string, and DRC deck revision with SCL/NIELIT. The Silicon number `OS0001` is confirmed by the designer and is already used for the top cell and all deliverable filenames.
3. Upload the final GDS, DRC report, MD5 checksum report and signed form.

Final deliverable names:

```text
OS0001_MORPH_05122026_V0.gds
OS0001_MORPH_05122026_V0_drc.txt
OS0001_MORPH_05122026_V0.md5
```

## 5. Pad change: IPSH00 on SCLK/RESET_N

SCLK and RESET_N use IPSH00 Schmitt-trigger input pads so slow/noisy board
edges cannot double-clock the core. The project CDL copy applies the documented
IPSH00 isolated-well/substrate-diode compensation; the original PDK cell view
is not modified. Full-chip LVS is PASS with no waiver.
