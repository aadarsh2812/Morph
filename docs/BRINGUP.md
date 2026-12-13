# OS0001 SPI bring-up

Drive RESET_N, provide a common ground, and use compatible 5 V I/O levels. MISO drives the bus even while CS_N is high. Use a dedicated return line or external isolation if other slaves share MISO.

Use SPI Mode 0, MSB first. Assert CS_N for each three-byte row below and release it between rows. On a read, sample the returned byte during the third byte. Byte values are hexadecimal. Begin with a reset pulse and SCLK idle low.

| Operation | MOSI bytes | Expected observation |
|---|---|---|
| Clear accumulator | 02 00 02 | Accumulator and done flag clear |
| Load A0 = 3 | 02 10 03 | Signed 8-bit activation |
| Load W0 = −2 | 02 11 0E | Low nibble encodes signed −2 |
| Load A1 = 4 | 02 12 04 | Signed 8-bit activation |
| Load W1 = 1 | 02 13 01 | Low nibble encodes signed +1 |
| START | 02 00 01 | Accepted on rising edge 24 |
| Clock twice with CS_N high | Two SCLK pulses | First rising edge captures −2. Second commits the accumulator and sets done. |
| Read STATUS | 03 01 00 | 02 (done = 1, busy = 0) |
| Read RESULT0 | 03 20 00 | FF |
| Read RESULT1 | 03 21 00 | FF |
| Read RESULT2 | 03 22 00 | FF |
| Read RESULT3 | 03 23 00 | FE |

The four bytes reconstruct 0xFFFFFFFE: 3 × (−2) + 4 × 1 = −2. These values and the [waveform](figures/spi-timing.svg) were obtained in Icarus RTL simulation using the repository’s SPI transfer tasks. Waveform times are testbench stimulus times. Board timing assumptions are in the [SDC](../constraints/morph_top.sdc).
