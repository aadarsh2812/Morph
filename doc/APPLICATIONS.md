# Application notes: embedded fixed-point arithmetic

MORPH is a two-lane signed multiply–accumulate (MAC) coprocessor intended to offload short, fixed-point dot products from an SPI host. Each START command adds two signed products to a 32-bit accumulator:

```text
ACC <- ACC + (A0 × W0) + (A1 × W1)
```

A0 and A1 are signed 8-bit integers; W0 and W1 are signed 4-bit integers. The lanes share a 13-bit registered partial sum and a signed 32-bit accumulator. This is an arithmetic building block, not a standalone digital signal processor or neural-network inference engine.

## Potential applications

| Domain | Example workload | MORPH contribution |
| --- | --- | --- |
| Healthcare | Small fixed-point ECG/EMG preprocessing filters | Accumulates filter coefficient–sample products; the host handles sampling and downstream interpretation. |
| Automotive | Low-rate sensor-signal conditioning | Computes fixed-point weighted sums; not a safety-certified automotive control device. |
| Edge AI / TinyML | Quantized dot products | Computes INT8 activation × INT4 weight pairs; the host manages model storage, layers and nonlinearities. |
| Industrial automation | Vibration, temperature or pressure signal filtering | Offloads short digital-filter calculations after host-side digitization and quantization. |
| Robotics | Sensor fusion preprocessing and weighted sums | Supplies two products per command for host-controlled arithmetic. |

These are **possible integration scenarios**, not validated application-level deployments or benchmarks.

## Worked example: eight-tap FIR filter

An eight-tap finite impulse response (FIR) filter calculates one output from eight sample/coefficient pairs:

```text
y[n] = h[0]x[n] + h[1]x[n-1] + ... + h[7]x[n-7]
```

Choose a valid signed-integer example:

| Tap k | Sample x[n-k] (INT8) | Coefficient h[k] (INT4) | Product |
| ---: | ---: | ---: | ---: |
| 0 | 12 | 1 | 12 |
| 1 | -4 | -2 | 8 |
| 2 | 7 | 3 | 21 |
| 3 | 3 | 1 | 3 |
| 4 | 8 | -1 | -8 |
| 5 | -2 | 2 | -4 |
| 6 | 5 | 0 | 0 |
| 7 | 1 | -3 | -3 |

The host clears the accumulator once for each output and dispatches four sequential MAC operations:

| MAC START | A0, W0 | A1, W1 | Addition | Accumulator after completion |
| --- | --- | --- | ---: | ---: |
| 1 | 12, 1 | -4, -2 | 20 | 20 |
| 2 | 7, 3 | 3, 1 | 24 | 44 |
| 3 | 8, -1 | -2, 2 | -12 | 32 |
| 4 | 5, 0 | 1, -3 | -3 | **29** |

The result is **29**, or `0x0000001D` when read as four result bytes. This calculation illustrates the architecture; it is **not** an archived RTL/board test vector.

### Host transaction sequence

1. Clear `ACC` with `02 00 02` (one three-byte Mode 0 SPI write).
2. For each row, write `A0` to address `0x10`, `W0` to `0x11`, `A1` to `0x12` and `W1` to `0x13` (one three-byte transaction per register). Write negative weights as 4-bit two's-complement values in the low nibble.
3. Write `02 00 01` to START. After the 24th rising SCLK edge accepting START, provide **two additional rising SCLK edges** to capture the partial sum and commit the accumulation. These extra edges may occur with `CS_N` high; SCLK still clocks the MAC.
4. Repeat step 2–3 four times, then read `RESULT0`–`RESULT3` at addresses `0x20`–`0x23` using independent three-byte read transactions. Optionally read STATUS (`0x01`) to check done/busy.

For this straightforward sequence, **four MAC operations require 16 operand-register write transactions, four START write transactions and eight post-START SCLK edges**. Clearing and reading the result add further SPI traffic. With a 24-clock, three-byte transaction for each register write and START, the 20 writes alone take 480 SCLK cycles. The four completion steps require another eight rising edges; the clear and four result reads add 120 more SPI bit clocks, for **608 SCLK cycles** in all, excluding chip-select gaps and any STATUS polling. This is an illustrative transaction count, **not a measured latency or throughput specification**.

If filter coefficients represent fractional numbers, the host must choose and document a fixed-point scale, manage rounding/saturation if required and interpret the signed result. The MAC itself performs integer arithmetic with 32-bit wraparound on overflow.

## MCU integration

![Microcontroller-to-MORPH integration architecture](figures/host-morph-integration.svg)

An ESP32 or STM32 can act as the SPI master. The host owns sample acquisition, operand sequencing, filter coefficients and all higher-level application behavior. MORPH owns the two-lane signed multiplication, registered partial sum and accumulator update.

**Electrical and protocol caveats:** The V0 padframe uses 5 V I/O, so a 3.3 V host needs appropriate level compatibility (especially on the MISO return). MISO remains actively driven even when `CS_N` is high; a shared SPI MISO net requires external isolation or a dedicated connection. Use SPI Mode 0, MSB first and separate three-byte transactions. The same SCLK clocks the MAC pipeline, so host clock control is part of the execution protocol.

The two multipliers can reduce arithmetic work performed directly by host firmware, but SPI traffic, clock sequencing and data transfers may exceed the time or energy saved on small filters. Any claimed benefit requires a measured microcontroller-only versus MORPH-assisted benchmark. Consult [the RTL](../rtl/morph_top.v), [SPI bring-up notes](BRINGUP.md) and [V0 handoff limitations](V0-HANDOFF.md) before building hardware.
