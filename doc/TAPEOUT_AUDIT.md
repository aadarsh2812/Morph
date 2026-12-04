# echiphub / SCL tapeout guideline audit

Date: 2026-12-03
Scope: the pasted `PROCEDURE FOR TAPE OUT OF DESIGN IN SCL ... THROUGH echiphub.in`,
especially Section 3b (basic design guidelines) and Section 3III
(design verification guidelines). The checked GDS is the final Silicon-named
deliverable `deliverables/OS0001_morph_top_30112026_v0.gds`, the 3Ã—3 mm
assembled chip with top cell `OS0001`.

Run the repeatable check with:

```bash
cd "/home/gold/project morph"
SILICON_NO=OS0001 DESIGN_NAME=morph_top DATE=30112026 VERSION=v0 \
  bash scripts/18_tapeout_audit.sh
```

## 1. Status summary

| Requirement | Status | Evidence |
|---|---|---|
| GDSII format | PASS | KLayout reads the final GDS; dbu 0.001 Âµm; streamed from routed DEF and assembled with `tools/build_chip.py` |
| Layout grid: integer multiple of 0.005 Âµm | PASS for our layout; PDK-inherited off-grid geometry remains | Core GDS: 0/34,180 off-grid points. Final chip: top-cell 40/143 off-grid, nested 1836/42290 off-grid; all remaining off-grid points are inside PDK pad/frame cells or PDK frame labels |
| Window bottom-left at (0,0) | PASS | bbox = `(0, 0) .. (3000, 3000)` Âµm |
| Top-right rounded to even integer, no decimals | PASS | 3000 Âµm Ã— 3000 Âµm |
| Fixed die size | PASS | 3 mm Ã— 3 mm is one of the accepted sizes |
| Standard pad frame only | PASS | PDK `frame3mmx3mm.gds` and its original pad cells; 28 slots (24 signal + 4 power); no custom pad ring |
| Do not rename library cells | PASS | Patched Liberty has the same 59 cell names as raw PDK Liberty; raw PDK pad CDL has the same 27 `.SUBCKT` names |
| Do not use library names for custom cells | PASS | Final top cell is `OS0001`, the issued Silicon number; no library cell uses that name |
| Do not edit standard-cell / I/O libraries | PASS | PDK tree and pad-frame database are byte-identical to the 4Ã—4 backup; only generated working copies are patched (see Â§2) |
| Use latest DRC deck | LOCAL PASS / PORTAL UNVERIFIED | Local deck `$DRC_DECK` = `libs.tech/klayout/tech/drc/drc.lydrc`; DRC 0 violations. Please confirm on echiphub that this is the latest deck |
| Clean DRC database | PASS | `log/12_drc.log`, `reports/morph_top_drc.lyrdb`: 0 violations |
| LVS-clean design | WAIVED â€” documented PDK issue | Only PDK cell `IPSH00` fails to compare; SCLK/RESET_N intentionally use IPSH00. `reports/morph_top_lvs_status.txt` = `WAIVED:IPSH00`; see `reports/scl_pdk_issues.md` |
| Top cell name = exact Silicon number | PASS | Top cell is `OS0001` |
| GDS filename `<Silicon>_<Design>_<ddmmyyyy>_<version>.gds` | PASS | `deliverables/OS0001_morph_top_30112026_v0.gds` |
| DRC report name `<Silicon>_<Design>_<ddmmyyyy>_<version>_drc.txt` | PASS | `deliverables/OS0001_morph_top_30112026_v0_drc.txt`, 0 violations |
| MD5 checksum report | PASS | `deliverables/MD5SUMS.txt`; final GDS MD5 `f89bc07b97403d5d29ed84c61d816274` |
| Silicon No. GDS block inserted unchanged | PASS | `src/OS0001.gds` inserted as subcell `SILICON_BLOCK_OS0001`; top cell renamed `OS0001`. The block and SCL logo were translated (no scaling, no geometry edit) into the requested top-left area |
| Signed Design Tapeout Submission Form | NOT STARTED | Must be filled on the echiphub dashboard |

## 2. Patch audit

We did patch several *generated working copies* during the flow. None of them
rename library cells or alter the PDK master libraries:

| Patched file | What changed | Library cells renamed? | PDK master edited? |
|---|---|---|---|
| `syn/libpatch/cp8d_core_typ_patched.lib` | Trimmed padding inside quoted `next_state`, `clocked_on`, `clear`, `preset` expressions so Yosys maps the FF pins correctly | No â€” 59 cells before and after | No â€” written to `syn/libpatch/` |
| `syn/libpatch/cp8d_core_abc.lib` | Copy of the patched Liberty with `ADR100`, `CDRI00`, `CDRI01`, `DC2400`, `XOR300` removed for ABC only | No remaining names changed; 5 cells intentionally omitted from this ABC-only view | No â€” full patched Liberty is still used for DFF mapping, stats and P&R |
| `pnr/morph_top_core.cdl` via `tools/patch_core_cdl.py` | Rewrote OpenROAD's `_unconnected_*` CTS buffer power pins to `GROUND`/`VDD` | No cell names changed | No |
| Routed DEF via `tools/patch_def_drc.py` | DRC-only routing patch used for GDS streaming | No cell names changed | No |

The previous `padframe/io_pad_cp8d_patched.cdl` isolated-well patch is
**retired and must not be reintroduced**. SCLK and RESET_N now intentionally use
IPSH00 (Schmitt input); the raw PDK pad CDL is copied unchanged and the
IPSH00 GDS/CDL/LVS mismatch is reported to SCL as a PDK issue.

Verification performed:

- `diff -qr src/scl_cp8d` against `/home/gold/project morph_4x4_backup/src/scl_cp8d`: no differences.
- `diff -qr padframe/db` against the backup pad-frame database: no differences.
- Raw vs patched Liberty cell-name sets: identical (59 cells).
- Raw PDK pad CDL defines 27 `.SUBCKT` names; the chip CDL includes it unchanged.

## 2a. Pad-count clarification: 27 library cells vs 28 placed pads

There are two different counts, and they are easy to confuse:

- The PDK pad **CDL library** defines **27 pad subcircuits** (`.SUBCKT` cell types).
- The 3Ã—3 mm **frame GDS** places **28 pad instances**: 24 signal pads + 4 power pads, plus one SCL logo instance.
- Our assembled chip places the same 28 pads; `morph_top` uses 5 signal pads, leaves 19 signal pads spare, and uses all 4 power pads.

The pasted Annexure-I also lists **28 pads** for the 3 mm Ã— 3 mm die. So "27" is the number of pad cell definitions in the CDL, not the number of placed pads in the frame.

## 3. Grid interpretation

A strict scan of every coordinate in the final GDS finds off-grid points, but
they are inherited from the PDK-provided frame and pad cells:

- Original PDK `frame3mmx3mm.gds`: top-cell 41/62 off-grid points, nested cells 360/3096.
- Final assembled chip: top-cell 40/143 off-grid points, nested cells 1836/42290.
- Generated `pnr/morph_top_core.gds` (all our custom routing and standard-cell placement): 0/34180 off-grid points.

The top-cell count is unchanged from the PDK frame; the nested off-grid points
come only from the PDK pad/frame cells and the inserted Silicon block. Since
Section 3b also requires using the provided pad frame without editing library
cells, these off-grid coordinates should not be snapped locally. If echiphub
enforces the 0.005 Âµm rule on PDK cell internals, this needs clarification from
SCL/NIELIT rather than a local edit.

## 4. Signoff results and remaining actions

Verification results from the final run:

- KLayout DRC: **0 violations**.
- LVS: **`WAIVED:IPSH00`** â€” only the PDK IPSH00 cell fails to compare; all other subcircuits match. This is a PDK cell-view issue, not a design failure. Do not revert SCLK/RESET_N to SPAD00.
- STA signoff pairs: setup@max WNS **35.05 ns**, hold@min WNS **0.57 ns**, TNS **0.00 / 0.00 ns**. Max-corner hold WNS **-2.73 ns** is informational only.
- Antenna: **NOT a foundry signoff check** â€” CP8D tech LEF has no ANTENNA rules; the 0/0 result uses OpenROAD generic limits on global route.
- Post-layout gate simulation: zero-delay plus SDF-annotated min/max simulations pass.

Remaining actions before upload:

1. Fill and sign the **Design Tapeout Submission Form** on the echiphub dashboard.
2. Obtain SCL answers to the PDK clarifications in `reports/scl_pdk_issues.md` (IPSH00 LVS cell views, antenna rule deck, PDK off-grid confirmation, logo cell/layer 999).
3. Confirm on echiphub that the local DRC deck is the latest revision.
4. Upload the final GDS, DRC report, MD5 checksum report and signed form.

Final deliverable names:

```text
OS0001_morph_top_30112026_v0.gds
OS0001_morph_top_30112026_v0_drc.txt
MD5SUMS.txt
```

## 5. Pad change: IPSH00 on SCLK/RESET_N

SCLK and RESET_N use IPSH00 Schmitt-trigger input pads so slow/noisy board
edges cannot double-clock the core. The IPSH00 GDS contains an isolated n-well
island with its own substrate diode that the authoritative PDK pad CDL does not
model, so KLayout extracts an extra net and cannot match the `OUT1` pin. That is
a PDK cell-view inconsistency and is reported to SCL; it is **not** worked around
by editing the PDK or by reverting to SPAD00.

Used pads:

| Signal | Pad cell |
|---|---|
| `SCLK`, `RESET_N` | `IPSH00` (Schmitt) |
| `CS_N`, `MOSI` | `SPAD00` |
| `MISO` | `OTPD01` |

Consequences:

- `scripts/11_gds.sh` copies the raw PDK pad CDL and generates the chip CDL from it.
- `scripts/13_lvs.sh` classifies the run as `WAIVED:IPSH00` when that is the only failed subcircuit, and fails on any other mismatch.
- The fabrication GDS still contains unmodified PDK pad cells; nothing in the PDK or pad-frame database was edited.
- `tools/patch_core_cdl.py` is still used, but only to connect CTS `BUFF00` power pins to `GROUND`/`VDD` in the generated core CDL.

## 6. Technology node

The user confirmed that the same submission guidelines apply to the **CP8D
0.8 Âµm** PDK used by this project. No 1.2 Âµm port is required for this flow.
