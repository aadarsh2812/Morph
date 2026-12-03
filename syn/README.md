# Synthesis notes — `morph_top` on SCL CP8D

## Run

```bash
cd "/home/gold/project morph"
bash scripts/01_synthesis.sh
```

This patches the Liberty, generates the ABC-safe Liberty, runs Yosys and
writes `syn/native_synth.log` plus `syn/morph_top_native.v`.

## Measured result (Yosys 0.33)

```
=== morph_top ===
   Number of wires:               1362
   Number of cells:               1325
     DFCL11                        110
   Chip area for module '\morph_top': 3140.350000
```

- 1 module (`morph_top`), no memories, no `DFFL11` (0), no tie cells
  (`VDDCON`/`VSSCON` = 0).
- `morph_rca` (WIDTH 13 and 32) is pure combinational and flattens to CP8D
  gates — there is **no `memory` pass** in `native_synth.ys` because the design
  has no Verilog arrays.
- `DFCL11` async-clear FFs are preserved for both reset domains
  (`RESET_N` and `spi_reset_n = RESET_N & ~CS_N`).

## Why two Liberty files

### 1. `syn/libpatch/cp8d_core_typ_patched.lib` (full library)

The raw PDK Liberty writes FF expressions with padding inside the quoted
signal names (`next_state : " D " ; clocked_on : " C  " ;`). Yosys can map
zero DFFs with such a file. `syn/make_patched_lib.sh` trims those names and is
required for **all** Yosys/OpenROAD reads. The patched file is used for DFF
mapping, `stat -liberty` and P&R/CTS.

### 2. `syn/libpatch/cp8d_core_abc.lib` (ABC-safe subset)

The CP8D Liberty contains four combinational cells with more than one output:

| Cell | Function |
|---|---|
| `ADR100` | 2-to-4 address decoder |
| `DC2400` | 2-to-4 decoder |
| `CDRI00`, `CDRI01` | dual-output clock/data cells |

ABC warns that multi-output gates are unsupported and its mapping of
`DC2400` produced a wrong bit 30 for negative MAC results in gate-level
simulation. `syn/make_abc_lib.py` removes those four cells from the ABC view
only. Gate-level simulation of the resulting netlist passes all 14 arithmetic
vectors (including negative results) and 6 interface/pipeline edge cases.

Do not swap the full patched Liberty into the `abc -liberty` line: the gate
sim regression will return.

## Versions

| Tool | Version | Status |
|---|---|---|
| `yosys` (system) | 0.33 | Full flow works, ~10–20 s, baseline numbers above |
| `yowasp-yosys` | 0.71 | Not installed here; its bundled ABC crashes on CP8D Liberty (per reference notes) |
| `iverilog`/`vvp` | installed | RTL + gate simulation pass |

## Area interpretation

| Conversion | Area | Fraction of 4 mm² core |
|---|---|---|
| 3,140.35 × 296.6 µm² (row footprint) | 0.93 mm² | 23.3 % |
| 3,140.35 × 378.5 µm² (full cell) | 1.19 mm² | 29.7 % |

The approved plan's 100–300 cell estimate, 0.10 density and 4 mm frame were
wrong. The final 3 mm core uses 39 usable CORE rows and
`pl_target_density = 0.50` (`tcl/config.tcl`), reaching 49.12 % placed
utilization and 51 % routed utilization.

## Files

| File | Purpose |
|---|---|
| `make_patched_lib.sh` | trim `next_state`/`clocked_on`/`clear`/`preset` in the PDK Liberty |
| `make_abc_lib.py` | remove multi-output cells for ABC |
| `native_synth.ys` | Yosys script (no `memory` pass) |
| `native_synth.ys` | Yosys synthesis script (used by `scripts/01_synthesis.sh`) |
| `cp8d_core_typ_patched.lib` | generated full patched Liberty |
| `cp8d_core_abc.lib` | generated ABC-safe Liberty |
| `morph_top_native.v` | synthesized gate-level netlist |
| `native_synth.log` | full synthesis log |

`scripts/02_gate_sim.sh` compiles this netlist with the PDK Verilog models and
`tb/tb_morph_gate.v`; its log is `scripts/gate.log`.
