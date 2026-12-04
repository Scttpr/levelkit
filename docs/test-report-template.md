# IO-4 test report

Copy this file to `reports/io4-<serial>-<date>.md` (or print it) and fill it in. Procedure, setups and the
reasoning behind each limit: [`bringup-io4.md`](bringup-io4.md) (IO-4 v0.4). Write the measured value even when
the test passes; write "n/a" with the reason when a test is not run. P/F = pass or fail.

| Field | Value |
|---|---|
| Board serial | |
| Design revision / PCB lot | |
| U1 fitted (marking) and variant box ticked | TXU0204 / TXU0304 |
| Optional 1 nF on U3 IN+ | fitted / not fitted |
| D3 part, LED part | |
| Date | |
| Tester | |
| Host | Pico 2 / Pico, chip stepping: |
| Firmware set (`firmware/out/SHA256SUMS` hash or build date) | |
| Scope (bandwidth) / probes | |
| Supply / DMM | |
| Wire length, estimated line capacitance | |
| Ambient temperature | |
| Scope of this run | full bring-up / production subset |

## First power-on

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| P1 | Visual, orientations (U1, U2, U3, D1, D2, D3, LED), no bridge | no defect | | |
| P2.1 | R 3V3–GND | > 5 kΩ | | |
| P2.2 | R VREF_T–GND | 15 to 21 kΩ | | |
| P2.3 | R VREF_T–3V3 | > 100 kΩ | | |
| P2.4 | R VREF_T–VREF pad | 21 to 23 Ω | | |
| P2.5 | R Sx_H–3V3, S1 / S2 / S3 / S4 | 4.4 to 5.0 kΩ | | |
| P2.6 | R S1_T–S2_T / S2_T–S3_T / S3_T–S4_T | 8.8 to 10.0 kΩ | | |
| P2.7 | D3: VREF pad → Sx_T conducts, reverse open | one way only | | |
| P2.8 | R Sx_H–Sx_T | > 1 MΩ | | |
| P2.9 | R OE_TXU–GND, SW1 = TXU / LSF | 4.5 to 5.5 kΩ / 9 to 11 kΩ | | |
| P2.10 | R EN_LSF–GND, SW1 = TXU / LSF | 9 to 11 kΩ / 4.5 to 5.5 kΩ | | |
| P2.11 | R Sx_T–GND | > 1 MΩ | | |
| P3.1 | I(3V3), no VREF | 0.08 to 0.5 mA | | |
| P3.2 | VA | 1.16 to 1.29 V | | |
| P3.3 | EN_RAW / OE_TXU / EN_LSF, no VREF | < 0.1 V | | |
| P3.4 | VREF pad, nothing connected | < 50 mV | | |
| P3.5 | Sx_H idle | > 3.2 V | | |
| P3.6 | LED, no VREF, 5 power cycles | never flashes | | |
| P3.7 | U3 IN− | 0.45 to 0.50 V | | |
| P4.1 | I(3V3), VREF = 3.3 V, SW1 = TXU / LSF | 1.5 to 3.0 mA | | |
| P4.2 | I(VREF) at 1.8 / 3.3 / 5.0 V | < 0.2 / < 0.3 / < 1 mA | | |
| P4.3 | LED, VREF present | on | | |
| P4.4 | Warm parts after 1 min at 5.0 V | none | | |

## Functional tests

### 1. Enable logic and VA

| Condition | Limit | EN_RAW | OE_TXU | EN_LSF | LED | P/F |
|---|---|---|---|---|---|---|
| VREF open, SW1 = TXU | all < 0.1 V, LED off | | | | | |
| VREF open, SW1 = LSF | all < 0.1 V, LED off | | | | | |
| VREF 0 V, SW1 = TXU | all < 0.1 V, LED off | | | | | |
| VREF 0 V, SW1 = LSF | all < 0.1 V, LED off | | | | | |
| VREF 1.1 V, SW1 = TXU | EN_RAW, OE_TXU > 3.0 V; EN_LSF < 0.1 V; on | | | | | |
| VREF 1.8 V, SW1 = TXU | same | | | | | |
| VREF 3.3 V, SW1 = TXU | same | | | | | |
| VREF 5.0 V, SW1 = TXU | same | | | | | |
| VREF 1.1 V, SW1 = LSF | EN_RAW, EN_LSF > 3.0 V; OE_TXU < 0.1 V; on | | | | | |
| VREF 1.8 V, SW1 = LSF | same | | | | | |
| VREF 3.3 V, SW1 = LSF | same | | | | | |
| VREF 5.0 V, SW1 = LSF | same | | | | | |

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 1.1 | SW1 moved 10 times: OE_TXU and EN_LSF both > 0.5 V | never | | |
| 1.2 | EN_LSF fall time when SW1 leaves LSF (record) | none | | |
| 1.3 | VA, SW1 = LSF: EN_LSF low / EN_LSF high / difference | difference < 30 mV | | |
| 1.4 | VA, SW1 = TXU, VREF present | as P3.2 | | |
| 1.5 | Pico power-up with VREF present: Sx_T pulse (record) | within rails ± 0.3 V | | |

### 2. VREF detector

Calculated: V_on 0.97 V, V_off 0.87 V.

| # | Check | Limit | SW1 = TXU | SW1 = LSF | P/F |
|---|---|---|---|---|---|
| 2.1 | V_on at 1 V/s | 0.90 to 1.05 V | | | |
| 2.2 | V_off at 1 V/s | 0.80 to 0.95 V | | | |
| 2.3 | Hysteresis | ≥ 0.07 V | | | |
| 2.4 | V_on / V_off at 0.01 V/s | within ± 30 mV of 2.1 / 2.2 | | | |
| 2.4 | V_on / V_off at 200 V/s (record) | none | | | |
| 2.5 | EN_RAW edges per ramp, 20 ramps, 1 V/s and 0.01 V/s | exactly 1 up, 1 down | | | |
| 2.6 | Edges with 50 mVpp ripple, 1 kHz / 100 kHz | exactly 1 each way | | | |
| 2.6 | Edges with 100 mVpp ripple, 1 kHz / 100 kHz (record) | none | | | |
| 2.7 | With the 1 nF fitted: V_on / V_off / edges with ripple (record) | none | | | |
| 2.8 | EN_RAW rise / fall, 20–80 % | ≤ 20 ns (≤ 10 ns/V), monotonic | | | |
| 2.8 | EN_LSF pad rise / fall, 20–80 % | ≤ 20 ns, monotonic | – | | |
| 2.9 | EN_RAW before V_on / after V_off | < 0.2 V | | | |
| 2.10 | S1_T while VREF < V_on | smooth, no oscillation | | | |
| 2.11 | S1_T / S1_H at the EN edges | within rails ± 0.3 V; S1_H ≥ 2.0 V | | | |
| 2.12 | Delay VREF step → EN_RAW (record) | none | | | |
| 2.13 | Supply current bump on a 0–5 V ramp | < 1 mA above idle | | | |

### 3. LED

| # | VREF | Limit | V across 1 kΩ | Lit, brightness | P/F |
|---|---|---|---|---|---|
| 3.1 | 1.1 V | lit; 1.0 to 1.5 V, within ± 5 % of the 3.3 V value | | | |
| 3.2 | 1.8 V | same | | | |
| 3.3 | 3.3 V | reference | | | |
| 3.4 | 5.0 V | same | | | |
| 3.5 | 0 V | off | | | |
| 3.6 | Visible in room light (record) | judgement | | | |

### 4. TXU mode: static levels and direction map

| # | Check | Limit | S1 | S2 | S3 | S4 | P/F |
|---|---|---|---|---|---|---|---|
| 4.1 | Output high at VREF 1.1 V | VREF ± 3 % | | | | | |
| 4.1 | Output high at VREF 1.8 V | VREF ± 3 % | | | | | |
| 4.1 | Output high at VREF 3.3 V | VREF ± 3 % | | | | | |
| 4.1 | Output high at VREF 5.0 V | VREF ± 3 % | | | | | |
| 4.2 | Output low at 1.8 / 3.3 / 5.0 V | < 0.12 / 0.20 / 0.30 V | | | | | |
| 4.3 | Output high into 1 kΩ, VREF 3.3 V | 2.57 to 2.75 V | | | | | |
| 4.4 | Input high → Sx_H | > 3.2 V | | | | | |
| 4.5 | Input low → Sx_H | < 0.2 V | | | | | |
| 4.6 | Input open: Sx_T / Sx_H | VREF − 0.05 to 0.35 V / > 3.2 V | | | | | |
| 4.7 | Input thresholds up / down, VREF 1.1 V; margin to idle level | 0.25 to 0.75 × VREF; ≥ 0.2 V | | | | | |
| 4.7 | Input thresholds up / down, VREF 1.8 V | 0.25 to 0.75 × VREF | | | | | |
| 4.7 | Input thresholds up / down, VREF 3.3 V | 0.25 to 0.75 × VREF | | | | | |
| 4.8 | Outputs with VREF = 0 V (10 kΩ to GND) | < 0.1 V | | | | | |
| 4.9 | Direction (out / in) | 0204: O I O I; 0304: O O O I | | | | | |
| 4.10 | RN4 element | 95 to 105 Ω | | | | | |

### 5. TXU mode: UART data rate (TXU0204)

Bad blocks out of 1024.

| # | Baud | Limit | Baseline (no brick) | 1.1 V | 1.8 V | 3.3 V | 5.0 V | P/F |
|---|---|---|---|---|---|---|---|---|
| 5.1 | 115 200 | 0 | | | | | | |
| 5.1 | 460 800 | 0 | | – | | | | |
| 5.1 | 921 600 | 0 | | – | | | | |
| 5.1 | 1 000 000 | 0 | | | | | | |
| 5.1 | 2 000 000 | 0 if baseline is 0 | | – | | | | |
| 5.1 | 3 000 000 | 0 if baseline is 0 | | – | | | | |

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 5.2 | S3_T rise / fall 10–90 %, 3.3 V | < 40 ns | | |
| 5.3 | S3_T high / low, 3.3 V | VREF ± 5 % / < 0.2 V | | |
| 5.4 | Overshoot | < 0.3 V | | |
| 5.5 | Loop delay GP4 → GP5 (record) | none | | |

### 6. TXU mode: SPI flash data rate (TXU0304)

Three reads identical and equal to the reference: OK / FAIL. Write the real frequency reported by flashrom.

| spispeed | Real frequency | Baseline 3.3 V (no brick) | 3.3 V flash | 1.8 V flash |
|---|---|---|---|---|
| 1M | | | | |
| 2M | | | | |
| 4M | | | | |
| 8M | | | | |
| 12M | | | | |
| 16M | | | | |
| 20M | | | | |
| 24M | | | | |
| 30M | | | | |

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 6.1 | Highest good speed, 3.3 V | ≥ 8 MHz | | |
| 6.2 | Highest good speed, 1.8 V | ≥ 4 MHz | | |
| 6.3 | JEDEC ID at 1M, 20 reads, 1.8 V / 3.3 V | 20 / 20 | | |
| 6.4 | SCK edges at the flash, 8 MHz | monotonic, overshoot < 0.3 V | | |
| 6.5 | VREF pad during a 20 MHz read: average drop / ripple | < 0.3 V / < 0.1 V | | |
| 6.6 | Erase / write / verify at half the 6.1 speed | verify OK | | |
| 6.7 | Levels at VREF = 5.0 V: high / low | VREF ± 5 % / < 0.3 V | | |
| 6.8 | Highest good speed with 100 Ω instead of 220 Ω (only if 6.1 < 10 MHz) | record | | |

### 7. TXU mode: JTAG (TXU0304, optional)

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 7.1 | IDCODE stable at 1 MHz, 20 detects | 20 / 20 | | |
| 7.2 | Highest frequency with 20 / 20 (record) | none | | |

### 8. LSF mode: static

| # | Check | Limit | 1.8 V | 3.3 V | 5.0 V | P/F |
|---|---|---|---|---|---|---|
| 8.1 | Idle Sx_H (worst of 4) | > 3.2 V | | | | |
| 8.2 | Idle Sx_T (worst of 4); VREF − Sx_T | ≥ 1.45 V at 1.8 V; within 0.35 V of VREF; ≤ VREF | | | | |
| 8.3 | Idle Sx_T with 1 MΩ to GND | ≥ 1.45 V | | – | – | |
| 8.4 | I(VREF) idle, LSF minus TXU position | within 20 µA | | | | |
| 8.5 | Sx_T with Sx_H at GND (worst of 4) | < 0.1 V | | | | |
| 8.6 | Sx_H with Sx_T at GND (worst of 4) | < 0.1 V | | | | |
| 8.7 | Current in the short | 1.02 / 1.34 / 1.70 mA ± 10 % | | | | |
| 8.8 | Series resistance of the LSF path | 35 to 55 Ω | | | | |
| 8.9 | Sx_H with Sx_T forced to 0.40 V | < 0.50 V | | | | |
| 8.10 | Lowest VREF with a correct idle level (record) | passes at 1.8 V | – | – | – | |

### 9. LSF mode: I²C

| # | Check | Limit | 1.8 V | 3.3 V | 5.0 V | P/F |
|---|---|---|---|---|---|---|
| 9.1 | Read-back errors, 100 kHz | 0 | | | | |
| 9.1 | Read-back errors, 400 kHz | 0 | | | | |
| 9.2 | SCL frequency, delay=10 / delay=2 | ≤ 100 / ≤ 400 kHz | | | | |
| 9.3 | Rise time at EEPROM 30–70 %, SCL / SDA | ≤ 300 ns | | | | |
| 9.4 | Rise time at GP2 / GP3 30–70 % | ≤ 300 ns | | | | |
| 9.5 | Rise time with +47 pF | record | | | | |
| 9.5 | Rise time with +100 pF | ≤ 1000 ns | | | | |
| 9.5 | Rise time with +220 pF | record | | | | |
| 9.5 | Largest added capacitance still clean at 400 kHz | record | | | | |
| 9.6 | Low level at EEPROM, Pico driving | ≤ 0.36 V (1.8 V), ≤ 0.4 V | | | | |
| 9.7 | Low level at EEPROM with 1.6 kΩ bus pull-ups; errors | ≤ 0.4 V; 0 | – | – | | |
| 9.8 | Low level at GP2, EEPROM driving | ≤ 0.4 V | | | | |
| 9.9 | High level at EEPROM / at Pico | ≥ 1.45 V at 1.8 V; VREF − 0.2 to 0.3 V / 3.3 V | | | | |
| 9.10 | SCL edge at 1.8 V between 0.5 and 1.3 V (screenshot) | monotonic, no step back > 50 mV | | – | – | |
| 9.11 | Peak on GP2 / GP3 | < 3.6 V | – | – | | |

### 10. LSF mode: 1-Wire

| # | Check | Limit | 3.3 V | 5.0 V | P/F |
|---|---|---|---|---|---|
| 10.1 | ROM search, 20 tries | 20 / 20 | | | |
| 10.2 | CRC errors on 100 conversions | 0 | | | |
| 10.3 | Low level at the sensor | < 0.3 V | | | |
| 10.4 | Recovery 0 → 70 % of VREF | < 5 µs | | | |
| 10.5 | With 3 m cable: recovery (record), CRC errors | 0 errors | | | |
| 10.6 | Idle level at the sensor | ≥ 2.9 V at 3.3 V | | – | |

### 11. LSF mode: SWD speed sweep

Three dumps identical and equal to the reference: OK / FAIL.

| Adapter speed | SWCLK on scope | Baseline (no brick) | 3.3 V | 1.8 V, 20 cm | 1.8 V, 30 cm | 5.0 V (optional) |
|---|---|---|---|---|---|---|
| 100 kHz | | | | | | |
| 250 kHz | | | | | | |
| 500 kHz | | | | | | |
| 1000 kHz | | | | | | |
| 1500 kHz | | | | | | |
| 2000 kHz | | | | | | |
| 4000 kHz | | | | | | |

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 11.1 | Highest good speed, 3.3 V | ≥ 500 kHz | | |
| 11.2 | SWCLK: Pico edge → 0.7 × VREF at target | < 350 ns | | |
| 11.3 | SWCLK / SWDIO low at target | < 0.3 V | | |
| 11.4 | Connect / halt / resume, 20 times | 20 / 20 | | |
| 11.5 | UART at 115200 during a dump | 0 errors | | |
| 11.6 | 1.8 V target: highest good speed, 20 / 30 cm | ≥ 500 kHz | | |
| 11.6 | 1.8 V target: SWCLK between 0.5 and 1.3 V (screenshot) | monotonic, no reversal > 50 mV | | |
| 11.7 | Highest good speed at 5.0 V (record) | none | | |

### 12. Wrong switch position

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 12.1 | Short current, TXU output, 1.8 V | ≤ 8.2 mA | | |
| 12.1 | Short current, TXU output, 3.3 V | ≤ 15.0 mA | | |
| 12.1 | Short current, TXU output, 5.0 V | ≤ 22.7 mA | | |
| 12.2 | 220 Ω temperature after 60 s at 5.0 V; value afterwards | < 85 °C; ± 1 % | | |
| 12.3 | All outputs shorted, 5.0 V: I(VREF_T), VREF pad, hottest part | < 70 mA; < 85 °C | | |
| 12.4 | Test 4.1–4.3 repeated | pass | | |
| 12.5 | LSF position, UART loopback at 115200, 1.8 / 3.3 / 5.0 V | 0 bad blocks | | |
| 12.5 | Highest clean baud rate in LSF position (record) | none | | |
| 12.6 | S3_T rise time 10–90 % in LSF position (record) | none | | |
| 12.7 | LSF, Pico low against 3.3 V through 100 Ω | ≤ 25 mA | | |
| 12.8 | LSF, Pico high against a grounded line (record) | < 50 mA | | |

### 13. Firmware / variant mismatch (TXU0204 board)

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 13.1 | GP3 high against TXU low: current | ≤ 33 mA | | |
| 13.2 | GP3 low against TXU high: current | ≤ 33 mA | | |
| 13.3 | GP3 voltage in 13.1 / 13.2 (record) | none | | |
| 13.4 | RN4 temperature after 13.1 | < 70 °C | | |
| 13.5 | pico-serprog on the 0204 board, 60 s: I(3V3) increase | ≤ 33 mA, no damage | | |
| 13.6 | S2 channel and GP3 work afterwards | pass | | |

### 14. Back-powering: Pico unpowered, target at 5.0 V

| # | Check | Limit | SW1 = TXU | SW1 = LSF | P/F |
|---|---|---|---|---|---|
| 14.1 | 3V3 pad | < 0.1 V | | | |
| 14.2 | Sx_H (worst of 4), EN_RAW | < 0.1 V | | | |
| 14.3 | I(VREF_T), lines high | < 1.5 mA | | | |
| 14.4 | Current into Sx_T at 5 V (worst of 4) | < 10 µA | | | |
| 14.5 | Current out of Sx_T at GND | 0.9 to 1.1 mA | | | |
| 14.6 | LED / Pico activity | none | | | |
| 14.7 | Pico plugged with target live: EN_RAW edges, Sx_T | one clean edge; within rails | | | |

### 15. Phantom VREF (VREF wire off, lines live)

| # | Check | Limit | SW1 = TXU | SW1 = LSF | P/F |
|---|---|---|---|---|---|
| 15.1 | Lines at 3.3 V: VREF pad / EN_RAW / LED | < 100 mV / < 0.1 V / off | | | |
| 15.2 | Lines at 5.0 V: VREF pad / EN_RAW / LED | < 100 mV / < 0.1 V / off | | | |
| 15.2 | Lines at 5.5 V: VREF pad / EN_RAW / LED | < 100 mV / < 0.1 V / off | | | |
| 15.3 | Lines at 5.0 V, board at 40–50 °C (temperature: ): VREF pad | < 100 mV | | | |
| 15.4 | Current from the line supply, 5.0 V, 4 lines | < 20 µA | | | |
| 15.5 | One line at 5.0 V: level of the open lines (record) | none | | | |
| 15.6 | Host activity: seen on Sx_T? VREF pad | no; < 100 mV | | | |
| 15.7 | Lines at 0 V: VREF pad | < 50 mV | | | |
| 15.8 | Current Sx_T → GND, VREF absent (worst of 4) | < 10 µA | | | |

### 16. Back-power latch (LSF, target off but wired)

Measured V_off from test 2.2: ______ V. Fill one column per diode / load case.

| # | Check | Limit | 1N4148, no load | 1N4148, 10 kΩ | Schottky, no load | Schottky, 10 kΩ | Schottky, 1 kΩ | P/F |
|---|---|---|---|---|---|---|---|---|
| 16.1 / 16.2 | VREF plateau after switch-off | ≤ V_off − 0.1 V | | | | | | |
| 16.3 | EN_RAW low within; falling edges | 2 s; exactly 1 | | | | | | |
| 16.4 | VREF after 5 s; EN_RAW over 60 s | < 100 mV; stays low | | | | | | |
| 16.5 | GP2 current latched / after release | – / < 10 µA | | | | | | |
| 16.6 | Same with a 1 kHz / 1 MHz clock on GP2 | as 16.3, 16.4 | | | | | | |
| 16.7 | Rail powered again | EN_RAW high once | | | | | | |

### 17. Hot-plug, removal, mode change

| # | Check | Limit | 1.8 V | 3.3 V | 5.0 V | P/F |
|---|---|---|---|---|---|---|
| 17.1 | VREF overshoot at plug-in | < VREF_T + 0.2 V | | | | |
| 17.2 | EN_RAW edges per plug-in, 10 plug-ins (record); with 1 nF | each edge as 2.8 | | | | |
| 17.3 | Sx_T before enable | no pulse > VREF + 0.3 V | | | | |
| 17.4 | Sx_T at enable, TXU output channel | no pulse < 0.7 × VREF | | | | |
| 17.5 | Sx_H at enable / disable | no pulse < 2.0 V on an idle-high line | | | | |
| 17.6 | t_off after pulling the wire; EN_RAW falling edges | record; exactly 1 | | | | |
| 17.7 | Sx_T during VREF decay (screenshot file) | no oscillation | | | | |
| 17.8 | SW1 moved with target connected: glitch length, peak | within rails ± 0.3 V | | | | |

### 18. Overvoltage sanity

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| 18.1 | I(VREF_T) at 5.5 V, 60 s; warm parts; tests 1 and 3 after | < 5 mA; none; pass | | |
| 18.2 | TXU, VREF 1.8 V, 5.0 V on an input channel: VREF change; Sx_H; pin current; other input line (record) | < 20 mV; 3.3 V | | |
| 18.3 | TXU, VREF 1.8 V, 5.0 V on an output channel, ≤ 5 s: pin current; VREF rise | ≤ 15 mA; record | | |
| 18.4 | LSF, VREF 1.8 V, 5.0 V on S1_T: VREF change; S1_H; S2_T–S4_T open / with target (record) | < 20 mV; < 3.6 V | | |
| 18.5 | LSF, four Sx_T at 5.5 V: I(3V3) change; VA change | < 20 µA; < 30 mV | | |
| 18.6 | Sacrificial board only: 12 V on VREF_T, 0.5 A limit, 10 s: part that failed; 3V3 and Sx_H peak | record; ≤ 3.6 V | | |

### 19. Firmware smoke tests

| # | Firmware | Check | Pico 2 | Pico 1 | P/F |
|---|---|---|---|---|---|
| 19.1 | debugprobe | enumerates, tests 5 and 11 ran | | | |
| 19.2 | pico-serprog | SCK S1, MOSI S2, CS S3, MISO S4 | | | |
| 19.3 | pico-dirtyJtag | enumerates; TCK S1, TMS S2, TDI S3, TDO S4 | | | |
| 19.4 | i2c-interface | enumerates; bus listed | | | |
| 19.5 | logicanalyzer | UART decoded on channels 1–4 | | | |
| 19.6 | sigrok-pico | UART decoded on D2–D5 | | | |
| 19.7 / 19.8 | blueTag | SWD scan correct, 5 wire orders | | | |
| 19.9 | blueTag | JTAG scan correct, 3 wire orders (optional) | | | |

## Production subset (every board)

| # | Check | Limit | Measured | P/F |
|---|---|---|---|---|
| Q1 | Visual; U1 marking = variant box | no defect | | |
| Q2 | R 3V3–GND / VREF_T–GND / VREF_T–3V3 | > 5 kΩ / 15 to 21 kΩ / > 100 kΩ | | |
| Q3 | VREF off: I(3V3); target side isolated; LED off | 0.08 to 0.5 mA; all low | | |
| Q4 | VREF off, target lines driven high: VREF pad | < 100 mV | | |
| Q5 | VREF 3.3 V, TXU: I(3V3); direction map | 1.5 to 3.0 mA; = variant box | | |
| Q6 | Loopback (UART 1 Mbaud or 4 MHz pattern) | 0 errors | | |
| Q7 | LED on (operator) | yes | | |
| Q8 | LSF: 4 lines, both directions; release time | pass; < 2 µs | | |
| Q9 | VREF off: isolated, LED off | pass | | |
| Q10 | Labelled, log line stored | – | | |

## Result

| Field | Value |
|---|---|
| Overall | pass / fail / pass with remarks |
| Failed or marginal items | |
| Deviations from the procedure | |
| Screenshots and dump files (paths) | |

## Answers to the open questions

| Question (`bringup-io4.md`, last section) | Answer from this run |
|---|---|
| 1. Detector: V_on, V_off, hysteresis, chatter with / without 1 nF, EN edge in ns/V | |
| 2. VA with EN_LSF high against low | |
| 3. Phantom VREF: worst VREF pad voltage, cold / warm | |
| 4. Back-power latch: drops out with a Schottky clamp and no load? | |
| 5. LSF: lowest target voltage; idle level at 1.8 V; capacitance limit at 400 kHz; low level on a 3 mA bus | |
| 6. SWD: highest speed at 3.3 V and 1.8 V; clock edge at 1.8 V | |
| 7. TXU input idle level against threshold at 1.1 V | |
| 8. One line above VREF: level of the other lines | |
| 9. Contention currents: host side, LSF branch, 220 Ω temperature | |
| 10. EN_RAW level under load | |
| 11. Rates to publish: UART / SPI 1.8 V / SPI 3.3 V / SWD | |
