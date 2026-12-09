# morph_top — Specification

## 1. Overview

`morph_top` is a two-lane, two-stage pipelined multiply-accumulate (MAC)
core with a small register-based SPI slave interface. It is a single-clock,
synchronous design with one asynchronous global reset and one compound
asynchronous SPI reset. The only top-level ports are five digital pads:

| Port | Direction | Description |
|---|---|---|
| `SCLK` | input | Shared SPI/MAC clock; samples MOSI on rising edge |
| `CS_N` | input | Active-low SPI select; asynchronously resets SPI parser when high |
| `MOSI` | input | SPI data in, sampled on rising `SCLK`, MSB first |
| `MISO` | output | SPI data out, launched on **falling** `SCLK` |
| `RESET_N` | input | Active-low global async reset for MAC + operand registers |

SPI Mode 0 is assumed: `CS_N` low for the whole 3-byte transaction, data
sampled on rising `SCLK`, MISO launched on falling `SCLK`, MSB first.
`CS_N` does **not** gate the clock: the MAC pipeline advances on every `SCLK`
edge regardless of `CS_N`.

## 2. Host protocol

Every transaction is exactly three bytes:

```
[SCLK rising] opcode   (0x02 write, 0x03 read)
[SCLK rising] address
[SCLK rising] data (write) or dummy byte (read)
```

An incomplete transaction (CS_N raised early) is discarded. Unknown opcodes,
unknown addresses and invalid control values are ignored. Invalid reads
return `0x00`.

| Opcode | Value | Action |
|---|---|---|
| WRITE | `0x02` | write `data` to `address` |
| READ  | `0x03` | capture `read_register(address)` at the address byte, shift it out during the data byte |

For a read, the captured byte is placed in `tx_shift` when the address byte
completes, and MISO presents `tx_shift[7]` on each falling `SCLK` of the data
byte. There is no burst mode or auto-increment; result bytes are read
individually.

## 3. Register map

| Address | Name | Access | Description |
|---|---|---|---|
| `0x00` | CONTROL | write | `0x01` = START MAC, `0x02` = clear accumulator; any other value ignored |
| `0x01` | STATUS | read | `{6'b0, done, busy}` — bit 1 `done`, bit 0 `busy` |
| `0x10` | A0 | write | signed 8-bit operand A for lane 0 |
| `0x11` | W0 | write | signed 4-bit weight for lane 0 (low nibble) |
| `0x12` | A1 | write | signed 8-bit operand A for lane 1 |
| `0x13` | W1 | write | signed 4-bit weight for lane 1 (low nibble) |
| `0x20` | RESULT0 | read | accumulator `[31:24]` |
| `0x21` | RESULT1 | read | accumulator `[23:16]` |
| `0x22` | RESULT2 | read | accumulator `[15:8]` |
| `0x23` | RESULT3 | read | accumulator `[7:0]` |

Operand registers are retained across SPI transactions (CS_N deassertion does
not clear them); only `RESET_N` clears them.

## 4. MAC datapath

```
a0[7:0] * w0[3:0]  -> signed 12-bit product0 -> sign-extend to 13 bits --+
                                                                         +--> 13-bit RCA -> partial_sum_reg
a1[7:0] * w1[3:0]  -> signed 12-bit product1 -> sign-extend to 13 bits --+

accumulator_reg[31:0] + sign_extend(partial_sum_reg[12:0]) -> 32-bit RCA -> accumulator_reg
```

- `morph_rca` is a parameterised ripple-carry adder with no flip-flops; it
  synthesises to an XOR/AND/OR gate tree. It is instantiated at WIDTH 13 and
  WIDTH 32.
- The pipeline is `IDLE -> STAGE1 (capture partial sum) -> STAGE2 (add to
  accumulator, set done) -> IDLE`. In IDLE, START is accepted on the final rising SCLK edge
  of the CONTROL write (`02 00 01`). The next two rising edges capture the
  partial sum and update the accumulator. A CLEAR in IDLE zeroes the accumulator and `done`.
- The 32-bit accumulator is signed two's complement; negative results are
  checked explicitly in simulation.

## 5. Reset domains

| Signal | Scope | HDL construct | Mapped cell |
|---|---|---|---|
| `RESET_N` | operands, MAC state, accumulator, done | `always @(posedge SCLK or negedge RESET_N)` | `DFCL11` async CLR |
| `spi_reset_n = RESET_N & ~CS_N` | SPI phase, bit count, shift registers, `read_active`, MISO | `always @(posedge/negedge SCLK or negedge spi_reset_n)` | `DFCL11` async CLR |

Synthesis maps **110 sequential cells, all `DFCL11`**; `DFFL11` count is zero,
confirming async resets are preserved.

## 6. Clocking and timing

- Target `SCLK`: **10 MHz / 100 ns** default in `sdc/morph_top.sdc`
  (`CLOCK_PERIOD` env-overridable).
- The CP8D library has only positive-edge flip-flops. Yosys inserts an
  `INVR00` on `SCLK` to clock the MISO register on the falling edge.
  `sdc/morph_top.sdc` **discovers this inverter structurally** (no hard-coded
  synthesis net names) and declares the inverted generated clock `SCLK_N`.
- The default SDC omits blanket false paths on RESET_N and CS_N. The optional
  worst-case SDC retains both exceptions. Archived V0 recovery/removal reports
  returned zero paths at every corner, so endpoint coverage remains unverified.
  [Archived evidence](V0-HANDOFF.md#reset-release)

## 7. Verification status

- RTL self-checking stress testbench: **14 signed arithmetic vectors** plus
  repeated accumulation, invalid address/opcode, incomplete write, paused
  clock, reset abort and invalid read checks.
- Gate-level simulation of `syn/morph_top_native.v` with CP8D cell models:
  **14 arithmetic vectors and 6 interface/pipeline edge cases pass** after
  excluding multi-output ABC cells.
- See `README.md`, `doc/PLAN.md` and `WORKLOG.md` for flow status and numbers.
