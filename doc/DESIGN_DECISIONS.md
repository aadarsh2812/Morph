# The 5 Design Decisions — morph_top on CP8D

These are the five decisions with the largest impact on correctness, area and
signoff. Each states the problem, the decision, and the measured outcome in
this flow. (The full original explanation is in the planning session's
`design_decisions.md`; this is the project copy with actual results.)

## 1. Negedge MISO flip-flop → inverted generated clock

**Problem.** CP8D has only positive-edge flip-flops, but SPI Mode 0 requires
MISO to change on the falling `SCLK` edge. Yosys implements
`always @(negedge SCLK ...)` by inserting an inverter before the FF clock.
Timing tools would otherwise see an unclocked MISO path (silent false pass)
or an impossible half-cycle violation.

**Decision.** Declare the inverter output as an inverted generated clock in
the SDC: `create_generated_clock -name SCLK_N -source [get_ports SCLK]
-divide_by 1 -invert [get_nets <derived net>]`.

**Outcome.** Yosys inserts an `INVR00` on `SCLK` before the negedge `DFCL11`
that drives `MISO`. `sdc/morph_top.sdc` discovers that inverted net
structurally (through any `BUFF00` clock-tree cells), so the SDC survives
re-synthesis and CTS without hard-coded cell names.

## 2. `spi_reset_n = RESET_N & ~CS_N` → false paths on async assertion

**Problem.** Two independent active-low async resets feed `DFCL11.CLR'`.
`RESET_N` clears the MAC and operand registers; `spi_reset_n` clears the SPI
parser and MISO. STA cannot assign a meaningful setup/hold window to an async
assertion.

**Decision.** `set_false_path -from [get_ports RESET_N]` and
`set_false_path -from [get_ports CS_N]`. Recovery/removal on de-assertion is
left to signoff when pad delays are known.

**Outcome.** All 110 sequential cells mapped to `DFCL11` (async clear), zero
`DFFL11`, so RTL reset semantics are preserved in silicon. No tie cells were
generated (`VDDCON`/`VSSCON` count 0), so the plan's tie-cell false paths were
deliberately omitted rather than written against nonexistent instances.

## 3. No `memory` Yosys pass

**Problem.** The reference bridge flow runs `memory` for its 8×8 FIFOs.

**Decision.** Omit it. `morph_top` has no Verilog arrays; `morph_rca` is a
generate-loop ripple-carry adder with no storage.

**Outcome.** Clean synthesis: 1 module, no memories, no `paramod`, no
`$_DFF_` primitives; `morph_rca` flattens entirely to combinational CP8D
gates.

## 4. Placement density 0.50 for the 3 mm core

**Problem.** The approved plan assumed 100–300 cells and chose 0.10 on a
4 mm frame. After switching to the PDK 3 mm frame, synthesis produced 1,325
cells / 3,140.35 Liberty units. With every other CORE row deleted there are
39 usable rows (25.35 µm pitch) in the 2000×2000 µm core, so the usable row
area is about 1.9 mm² and the design needs roughly 49 % placement density.

**Decision.** Set `pl_target_density 0.50` in `tcl/config.tcl`. Too low a
density clusters cells toward the pad ring and lengthens wires; too high
packs them into a small area and hurts congestion and IR drop.

**Outcome.** Placement completed at **49.12 %** utilization (target 0.50),
final overflow 0.098361, routing closed with 0 DRT violations and the routed
core reported 51 % utilization over 1,974,136 µm².

## 5. Five signal pads, 19 unused → tied to GROUND, frame kept

**Problem.** The 3 mm frame has 24 signal slots. `morph_top` uses only five.
Deleting the others would change the PDK frame, power buses and bond openings.
Leaving the unused inputs floating would let them sit at an undefined level.

**Decision.** Keep the full frame and all pad cells. Keep the frame `PADn` /
`PADn_OUT` labels in the GDS, and tie the unused pad/core nets to `GROUND` in
the chip CDL. SCLK/RESET_N use `IPSH00` (Schmitt), CS_N/MOSI use `SPAD00`, and
MISO uses `OTPD01`. The raw PDK pad CDL is included unchanged; the only LVS
exception is the PDK's own IPSH00 cell-view mismatch.

**Outcome.** `tools/padmap.py` defines all 28 slots; GDS verification reports
28 pads + logo with all five assignments correct. `padframe/unused_pad_ties.txt`
lists the 19 grounded pads. KLayout LVS reports `WAIVED:IPSH00` — only the PDK
IPSH00 subcircuit fails to compare; everything else matches. DRC is 0.

## Additional post-audit correction — ABC multi-output cells

The raw CP8D Liberty contains four combinational cells with more than one
output (`ADR100`, `DC2400`, `CDRI00`, `CDRI01`). ABC in Yosys 0.33 warns that
multi-output gates are unsupported, and a netlist containing `DC2400`
produced a wrong bit 30 for negative MAC results in gate-level simulation.
The flow now generates `cp8d_core_abc.lib` with those four cells removed and
uses it only for ABC; the full patched Liberty is still used for DFF mapping,
statistics and P&R. Gate-level simulation then passes all 14 arithmetic
vectors and 6 interface/pipeline edge cases.
