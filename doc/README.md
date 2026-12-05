# Documentation index

| Document | Contents |
|---|---|
| `PLAN.md` | Implementation plan and measured record: 3 mm targets, directory layout, complete flow status, synthesis detail, physical flow, risks. |
| `SPEC.md` | `morph_top` specification: ports, 3-byte SPI protocol, register map, MAC datapath, reset domains, clocking, verification results. |
| `PADPLAN_3MM.md` | (see `../padframe/PADPLAN_3MM.md`) 3 mm / 28-slot pad plan: frame geometry, five-slot assignment, unused pads tied to `GROUND`, top-level wiring, generated artifacts. |
| `DESIGN_DECISIONS.md` | The five design decisions (negedge clock, async resets, no memory pass, density 0.50, grounded unused pads) and the ABC multi-output correction. |
| `TAPEOUT_AUDIT.md` | echiphub/SCL Section 3b/3III compliance audit: origin, grid, DRC/LVS (PASS, no waiver), Silicon-number naming and bottom-left placement, pad change. |
| `Readme_0.8u_digital.txt` | PDK-supplied digital flow notes. |
| `Reference Document for SCL's Digital Open Souce PDK (0.8um CMOS Process).pdf` | PDK reference manual. |

The top-level `README.md` is the entry point (status, quick start, tool
availability). `WORKLOG.md` at the project root is the chronological record of
commands run and results obtained. The previous 4×4 mm flow is archived at
`/home/gold/project morph_4x4_backup`.

All docs reflect the **actual** measured 3 mm flow: 1,325 cells, 3,140.35
Liberty units, 110 `DFCL11`, placement density 0.50 (49.12 % placed), 5 used
signal pads, 19 unused signal pads tied to `GROUND` in the chip CDL. Planning
assumptions of 100–300 cells, density 0.10, a 4 mm frame and
`$HOME/my_dtech_cp8d` were corrected after measurement.
