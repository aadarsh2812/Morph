# MORPH design decisions

This record covers the OS0001 V0 implementation in SCL CP8D 0.8 µm CMOS. The die-level release is identified in the [submission manifest](../deliverables/MANIFEST.txt). Where the worklog records a reason for a change, that reason is included below. The RTL establishes the architectural behavior.

## Arithmetic and execution

| Decision | Engineering consequence |
|---|---|
| Use two signed 8-bit activation × 4-bit weight lanes. | One START adds two products to the running total. Each product fits in 12 signed bits. Two lanes can each produce +1024 from −128 × −8, so their sum can reach +2048 and needs the 13th bit. |
| Register the 13-bit lane sum before the 32-bit accumulator addition. | Stage 1 ends at the partial-sum register. Stage 2 sign-extends that value and adds it to the accumulator. The RTL uses ripple-carry adders at both widths. Keeping the low 32 result bits gives wraparound on overflow. |
| Execute one command at a time. | The controller advances through IDLE, STAGE1 and STAGE2. START launches one operation, followed by two rising SCLK edges to commit the result. Software can poll busy/done and read the accumulator most-significant byte first, from RESULT0 through RESULT3. |

[Datapath, controller and result-byte mapping](../rtl/morph_top.v)

## SPI, clock and reset

| Decision | Integration consequence |
|---|---|
| Clock the SPI slave and the MAC from the host’s SCLK. | Both blocks advance from the same external clock. Pausing the clock pauses an in-flight MAC. The host must provide the two completion edges after START. |
| Use fixed three-byte Mode 0 transactions and a persistent operand register file. | Each read or write carries an opcode, an address and a data or dummy byte. Operands survive chip deselection, so the host can load each register in a separate transaction. |
| Sample MOSI on the rising edge and launch MISO on the falling edge. | The master samples returned data on the next rising edge. Timing analysis must account for opposite-edge paths. At the default 10 MHz target, the documented external MOSI hold assumption is 10 ns. MISO remains driven during deselection, which affects shared-bus wiring. |
| Reset the SPI parser with `RESET_N & ~CS_N` and retain global reset for the compute state. | Raising CS_N resets the parser at the transaction boundary. It leaves the operand registers and accumulator intact. Both asynchronous reset sources matter when reviewing reset release. All six archived recovery/removal queries returned “No paths found.” See the [corner-by-corner evidence](V0-HANDOFF.md#reset-release). |

[RTL](../rtl/morph_top.v) · [Timing constraints](../constraints/morph_top.sdc) · [Archived recovery report](../deliverables/reports/sta_recovery_max.rpt)

## Die, pads and implementation flow

| Decision | Reason or consequence |
|---|---|
| Move from the earlier 4 × 4 mm frame to the CP8D 3 × 3 mm frame. | The final 28-slot frame carries five functional signals, nineteen unused signal pads, two supply pads and two ground pads. Layout coordinates and bonding references must use this revision. |
| Use IPSH00 Schmitt inputs for SCLK and RESET_N. | The worklog records this change to reduce sensitivity to slow or noisy edges on clock and reset. The final assembly uses a corrected OUT1 metal tap at local x ≈ 224.15 µm. CS_N and MOSI use SPAD00, and MISO uses OTPD01. |
| Physically terminate unused pad inputs. | V0 keeps the original SPAD00 and ASPAD00 pad masters. The assembly adds a top-level M2 strap from PADIN to ground at each unused signal slot. The SPAD00 buffer output OUT1 remains open so the ground strap does not short the output driver. |
| Exclude XOR300 during ABC mapping. | The worklog traces this exclusion to detailed-router pin-access failures in the two-metal CP8D flow. Keeping this restriction in the synthesis flow prevents remapping into the troublesome cell on a rebuild. |

[Frame conversion and routing history](history/WORKLOG.md) · [Chip assembly](../scripts/11_chip_assembly/build_chip.py) · [Synthesis library preparation](../scripts/02_synthesis/make_abc_lib.py)

## Scope of tapeout evidence

The workspace applies a diode compensation to a copy of the IPSH00 pad CDL. The archived full-chip LVS run reports matching netlists with that reference. The project records SCL confirmation of the pad view as an outstanding item. [CDL patch](../scripts/11_chip_assembly/patch_pad_cdl.py) · [Archived LVS result](../deliverables/logs/13_lvs.log)

The antenna check used generic limits on global routing because the technology LEF supplied no foundry antenna rules. The archived report documents that scope and the request for SCL disposition. [Archived antenna report](../deliverables/reports/morph_top_antenna.rpt)

## Implementation rationale retained from the original decision record

### Negedge MISO flip-flop → inverted generated clock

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

### No `memory` Yosys pass

**Problem.** The reference bridge flow runs `memory` for its 8×8 FIFOs.

**Decision.** Omit it. `morph_top` has no Verilog arrays; `morph_rca` is a
generate-loop ripple-carry adder with no storage.

**Outcome.** Clean synthesis: 1 module, no memories, no `paramod`, no
`$_DFF_` primitives; `morph_rca` flattens entirely to combinational CP8D
gates.

### Placement density 0.50 for the 3 mm core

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

### Additional post-audit correction — ABC multi-output cells

The raw CP8D Liberty contains four combinational cells with more than one
output (`ADR100`, `DC2400`, `CDRI00`, `CDRI01`). ABC in Yosys 0.33 warns that
multi-output gates are unsupported, and a netlist containing `DC2400`
produced a wrong bit 30 for negative MAC results in gate-level simulation.
The flow now generates `cp8d_core_abc.lib` with those four cells removed and
uses it only for ABC; the full patched Liberty is still used for DFF mapping,
statistics and P&R. Gate-level simulation then passes all 14 arithmetic
vectors and 6 interface/pipeline edge cases.
