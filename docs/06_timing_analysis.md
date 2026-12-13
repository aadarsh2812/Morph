# Timing analysis

## Constraints used in the latest run

Run `20261212_155514_2e25de5` used `constraints/morph_top.sdc`, recorded in the run manifest by SHA-256. Its timing report identifies the SDC and lists the constraints applied.

- Primary clock: `SCLK`, 100 ns period (10 MHz target).
- Derived clock: structurally discovered inverted `SCLK_N` for the falling-edge MISO register.
- Clock uncertainty: 0.3 ns.
- Clock transition: 2 ns.
- Input delays: MOSI, CS_N and RESET_N have 5 ns maximum. MOSI has 10 ns minimum for its hold assumption. CS_N and RESET_N have 1 ns minimum.
- Output delays: MISO has 5 ns maximum and 1 ns minimum relative to `SCLK_N`.
- The nominal SDC has no false-path exceptions on RESET_N or CS_N, so recovery/removal checks are not intentionally cut.

Min and max delays are independent constraints. MOSI's 10 ns minimum and 5 ns maximum describe separate hold and setup assumptions in this project SDC. Review the SDC comments and protocol assumptions before changing them.

The best and worst SDC scenarios use different assumptions and must be identified explicitly when comparing results.

## Latest extracted timing results

OpenSTA used the routed netlist and extracted SPEF across MIN, TYP and MAX corners.

| Corner | Setup slack (ns) | Setup TNS (ns) | Hold slack (ns) | Hold TNS (ns) |
|---|---:|---:|---:|---:|
| MIN | 47.16 | 0.00 | 0.57 | 0.00 |
| TYP | 45.61 | 0.00 | 0.58 | 0.00 |
| MAX | 35.05 | 0.00 | 0.27 | 0.00 |

These are signed worst slacks from the local reports. The lowest setup slack is +35.05 ns at MAX; the lowest hold slack is +0.27 ns at MAX. Recovery and removal reports contain no paths at MIN, TYP or MAX, so their closure is unverified. No-path output must not be described as a pass.

## SDF simulation scope

Icarus 12.0 reports `SDF WARNING: INTERCONNECT not supported` during MIN and MAX post-layout simulations. It ignores SDF interconnect delay entries. OpenSTA's static analysis is separately based on extracted SPEF and includes interconnect parasitics for the reported setup/hold checks. Passing STA therefore does not mean Icarus applied all SDF wire delays.
