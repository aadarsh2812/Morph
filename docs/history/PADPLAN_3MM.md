# Pad plan (3 mm frame)

The flow uses the PDK `frame3mmx3mm.gds` / `frame3mmx3mm.cdl`: a 3000×3000 µm
die with 28 instances (24 signal slots + 4 power slots) and a logo. The core
is 2000×2000 µm at (500,500)–(2500,2500). The single source of truth is
[`tools/padmap.py`](../../scripts/11_chip_assembly/padmap.py).

## Used signal pads

| Slot | Frame label | Position (µm) | Signal | Cell | Core connection |
|---|---|---|---|---|---|
| B1 | PAD1 | (350.95, 304.90) | `CS_N` | `SPAD00` | OUT1 → core `CS_N` |
| B3 | PAD3 | (1050.95, 304.90) | `RESET_N` | `IPSH00` (Schmitt) | OUT1 → core `RESET_N` |
| B5 | PAD5 | (1750.95, 304.90) | `SCLK` | `IPSH00` (Schmitt) | OUT1 → core `SCLK` |
| R1 | PAD8 | (2695.10, 350.95) | `MOSI` | `SPAD00` | OUT1 → core `MOSI` |
| R4 | PAD10 | (2695.10, 1400.95) | `MISO` | `OTPD01` | IN1 ← core `MISO` |

The 3 mm frame numbers top pads right-to-left (PAD19..PAD13) and left pads
top-to-bottom (PAD24..PAD20), so the map is explicit rather than computed from
a pitch formula.

## Unused and power pads

| Unused cell | PADIN | OUT1 | Release evidence |
|---|---|---|---|
| SPAD00 | GROUND through a top-level M2 strap | Dedicated NC net per instance | B2 in the CDL uses NC_PAD2_OUT1 |
| ASPAD00 | GROUND through a top-level M2 strap | No OUT1 terminal | B7 in the CDL has GROUND, PADIN and VDD terminals |

The 19 unused signal slots retain the original pad-cell names. R3 and L5 are PVSS01. R5 and L3 are PVDD01. Positions refer to die slots. [Chip CDL](../../deliverables/cdl/morph_top_chip.cdl) · [Assembly straps](../../scripts/11_chip_assembly/build_chip.py) · [Pad map](../../deliverables/reports/morph_top_padmap.csv)

![M2 pad taps and M1 core connections in the V0 GDS](../figures/input-pad-detail.png)

## Top-level wiring notes

- Bottom pads: M2 wire + via to the core M1 pin. `SPAD00`'s OUT1 pin centre is
  at ~169.65 µm from origin; `IPSH00`'s OUT1 centre is at ~224.15 µm.
  - `CS_N` (B1, SPAD00): pad OUT1 at ~520.6 µm → core at 575.1 µm (jog right).
  - `RESET_N` (B3, IPSH00): pad OUT1 at ~1275.1 µm → core at 1275.1 µm (short jog right, avoiding internal net `_1099_` at x=1272.35..1274.35 µm with the via at x=1277.1 µm in the assembly script).
  - `SCLK` (B5, IPSH00): pad OUT1 at ~1975.1 µm → core at 1920.6 µm (jog left).
- Right pads: MOSI/MISO use M2 → via → M1 bridge → via → M2 to cross the two
  vertical M2 power buses. MOSI's `SPAD00` OUT1 pin is at y=520.625 µm and a
  riser carries it to the core pin at y=575.1 µm. MISO's M1 span is lifted to
  y=1583.65 µm to clear the horizontal M1 PDN rail at y=1568.2..1575.2 µm.
- Core VDD ties to the frame M1 VDD ring; core GROUND uses the existing M2
  GROUND ring (no M1 GND tie, which would short the supplies).

## Files in this directory

| File | Purpose |
|---|---|
| `db/Padframe_database/` | extracted 3 mm frame GDS/CDL and pad library GDS/CDL |
| `morph_top_chip.gds`, `morph_top_chip.cdl` | final assembled chip artifacts |
| `morph_top_core.gds`, `morph_top_core.cdl` | routed core copies used by LVS/submit |
| `morph_top_padmap.csv` | generated pad map |
| `morph_top_chip_manifest.txt` | assembly manifest |
| `unused_pad_ties.txt` | list of 19 unused pad nets tied to GROUND |
| `io_pad_cp8d.cdl`, `core_iolib_cp8d.cdl` | CDL includes (the I/O reference includes the IPSH00 compensation) |
| `morph_top_chip_extracted.cir` | KLayout-extracted netlist (LVS debug) |
