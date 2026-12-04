# IO-4 bring-up and validation plan

Bench procedure for the first assembled IO-4 boards (v0.4 design, [`io4.md`](io4.md), which integrates
[`design-review-io4.md`](design-review-io4.md)), then the short regression run on every board. Results go into a
copy of [`test-report-template.md`](test-report-template.md). Firmware files and host commands:
[`firmware.md`](firmware.md).

**Nothing in this plan has been measured yet.** Every "expected" value is computed from the values in `io4.md`
and from typical part behaviour; values marked *(est.)* depend on data that still has to be read on the bench
(wire capacitance, propagation delays, diode drop and leakage). Where a measurement disagrees with an
expectation, record the measurement and stop to understand it before going on: the expectation may be the wrong
one.

Assumed stray capacitance on a target line: 15 cm Dupont wire, one target pin, one 10× probe ≈ 45 pF
(≈ 30 pF without the probe). Recompute the timing expectations if the setup differs.

## Names used

Parts are named by function, as in `io4.md` (the BOM follows the mock-up numbering instead).

| Name | Where to probe |
|---|---|
| 3V3 | test pad 3V3, or J1 (host header, order S1 S2 S3 S4 GND 3V3) |
| VREF_T | J2 pin VREF (target header, order S1 S2 S3 S4 GND VREF), before the 22 Ω |
| VREF | test pad VREF (after the 22 Ω: U1 VCCB, TVS, 22 k bleed, 1 µF, detector divider) |
| VA | test pad VA (U2 Vref_A, 18 k / 10 k divider) |
| EN_RAW | test pad EN_RAW (U3 output, LED) |
| OE_TXU, EN_LSF | test pads (U1 pin 8, U2 pin 8, each with 10 k to GND) |
| GND | test pad GND: use it for the scope ground spring |
| PU_T | common of RN2, cathode of D3 (no pad; reached on the array) |
| Sx_H / Sx_T | line x on the host header / on the target header |

Series parts: RN4 (4 × 100 Ω) between Sx_H and U1; 4 × 220 Ω between U1 and Sx_T; RN3 (4 × 33 Ω) between U2
and Sx_T. Pull-ups: RN1 (4k7) from Sx_H to 3V3; RN2 (4k7) from Sx_T to PU_T, which is fed from VREF through the
Schottky D3. The target pull-ups are permanent: present in both SW1 positions.

## Equipment

- Bench supply 0 to 5.5 V with adjustable current limit, used as the target rail (VREF). A second output, or a
  second supply, for the first 3V3 power-on and for forcing line levels.
- Multimeter with 10 MΩ input, µA and mA ranges. Note its burden voltage on the mA range.
- Oscilloscope, 2 channels minimum (4 preferred), ≥ 200 MHz to resolve the 10 ns enable edge (a 100 MHz scope
  can only show "under about 5 ns/V or not"), 10× probes with short ground springs.
- Function generator able to output 0 to 2 V and 0 to 5 V ramps from 0.01 Hz to 100 Hz (test 2). Its 50 Ω output
  drives VREF directly.
- Raspberry Pi Pico 2 as host, a second Pico (Pico 1 preferred, see the jig section) as target and SWD target.
- Targets: SPI NOR flash 3.3 V (W25Q32JV class) and 1.8 V (W25Q32JW class) on breakouts; I²C EEPROM working
  from 1.7 to 5.5 V at 400 kHz (AT24C256C class); DS18B20; a 1.8 V SWD target (needed for test 11.6); optional
  JTAG target.
- Resistors 100 Ω, 1 kΩ, 1.6 kΩ, 10 kΩ, 1 MΩ; capacitors 47 pF, 100 pF, 220 pF (bus loading), 1 nF 0603 (the
  optional IN+ filter), 10 µF; one 1N4148 and one small Schottky (dead-target model, test 16); 10, 20 and 30 cm
  Dupont wires.
- Thermocouple or IR thermometer; hot-air source for a 40 to 50 °C check (test 15.3).
- Both U1 variants: at least one board with a TXU0204 and one with a TXU0304.

## First power-on

Do these in order on each new board, before it meets a Pico or a target.

### P1. Visual

Under magnification: U1/U2 pin 1 orientation (both TSSOP-14 have the same footprint and pinout: check the
marking, a swapped pair is the likeliest assembly error), U3/D1 orientation (both SOT-23-6), D2 cathode toward
VREF, D3 anode toward VREF, LED polarity, the four resistor arrays seated, no bridge on the 0.65 mm pins, no
bridge between the two outer SW1 pads of a pole (it would enable both translators), SW1 moves and clicks in
both positions. Check that the silkscreen variant box ticked (0204 / 0304) matches the U1 marking: it changes
tests 4 to 7 and 13. Note whether the optional 1 nF on U3 IN+ is fitted.

Pass: no defect. Record the U1 marking.

### P2. Resistance, unpowered

Nothing connected. Measure in both polarities and keep the higher reading (protection structures conduct in one
direction on some meters).

| # | Between | SW1 | Expected | Pass |
|---|---|---|---|---|
| P2.1 | 3V3 – GND | any | ≈ 28 kΩ (18 k + 10 k) or lower through the ICs | > 5 kΩ. Below 100 Ω: short, stop |
| P2.2 | VREF_T – GND | any | ≈ 19.8 kΩ (22 Ω + 22 k ∥ 200 k) | 15 to 21 kΩ |
| P2.3 | VREF_T – 3V3 | any | no DC path | > 100 kΩ |
| P2.4 | VREF_T – VREF pad | any | 22 Ω | 21 to 23 Ω |
| P2.5 | each Sx_H – 3V3 | any | 4.7 kΩ (RN1) | 4.4 to 5.0 kΩ, all four |
| P2.6 | S1_T – S2_T, S2_T – S3_T, S3_T – S4_T | any | 9.4 kΩ (two RN2 elements through PU_T) | 8.8 to 10.0 kΩ, same in both positions |
| P2.7 | VREF pad (+) – any Sx_T (−), diode range | any | D3 forward drop + 4.7 kΩ: conducts. Reversed leads: open | conducts one way only (D3 fitted the right way round) |
| P2.8 | each Sx_H – same Sx_T | any | open (both translators off) | > 1 MΩ |
| P2.9 | OE_TXU – GND | TXU / LSF | 5 kΩ (10 k ∥ 10 k of EN_RAW) / 10 kΩ | 4.5 to 5.5 kΩ / 9 to 11 kΩ |
| P2.10 | EN_LSF – GND | TXU / LSF | 10 kΩ / 5 kΩ | 9 to 11 kΩ / 4.5 to 5.5 kΩ |
| P2.11 | each Sx_T – GND | any | open | > 1 MΩ |

P2.9 and P2.10 prove pole A of SW1 is wired as drawn and that the silkscreen matches the positions. The unpowered
comparator output hangs on EN_RAW: if P2.9 / P2.10 read low in one polarity only, keep the other polarity.

### P3. First 3V3 power-on, no Pico, no VREF

Bench supply 3.30 V, current limit 20 mA, on J1 3V3/GND. Nothing on J2.

| # | Measure | Expected | Pass |
|---|---|---|---|
| P3.1 | I(3V3) | 0.12 to 0.20 mA (118 µA in the VA divider, a few µA for U3 and its reference divider, IC quiescent) | 0.08 to 0.5 mA |
| P3.2 | VA | 1.22 V (3.3 × 10/28 = 1.18 V, lifted about 40 mV by the LSF bias current) | 1.16 to 1.29 V |
| P3.3 | EN_RAW, OE_TXU, EN_LSF | 0 V | < 0.1 V each |
| P3.4 | VREF pad | 0 V | < 50 mV |
| P3.5 | each Sx_H | 3.3 V (pull-ups) | > 3.2 V |
| P3.6 | LED | off, also during the 3V3 rise (switch the supply on and off five times) | never flashes |
| P3.7 | U3 IN− (junction of the 160 k / 100 k divider), 10 MΩ meter | 0.478 V unloaded (1.242 V × 100 / 260); the meter loads it by about 0.6 % | 0.45 to 0.50 V |

### P4. First VREF power-on

Keep 3V3 on. Second supply on VREF_T/GND, current limit 20 mA, 3.30 V. Lines open. Repeat in both SW1 positions.

| # | Measure | Expected | Pass |
|---|---|---|---|
| P4.1 | I(3V3) | ≈ 2.0 mA: P3.1 + LED (3.3 V − 2.0 V) / 1 kΩ ≈ 1.2 mA + 0.33 mA (EN_RAW 10 k) + 0.33 mA (OE_TXU or EN_LSF 10 k) | 1.5 to 3.0 mA |
| P4.2 | I(VREF) at 1.8 / 3.3 / 5.0 V | bleed 22 k + detector divider 200 k: 0.09 / 0.17 / 0.25 mA; at 5 V add the TVS leakage (data sheet maximum is several hundred µA) | < 0.2 / < 0.3 / < 1 mA; record |
| P4.3 | LED | on | on |
| P4.4 | no part warm after 1 minute at VREF = 5.0 V | – | none above ambient + 5 K |

Each line held low adds 0.70 mA to I(3V3) (RN1) and about (VREF − 0.3 V) / 4.7 kΩ to I(VREF) (RN2 through D3),
in both SW1 positions.

Only now plug the brick on the Pico (carrier or wires). Check pin 1 to pin 1: a brick shifted by one pin puts
3V3 on GND. Connect GND first.

## Functional tests

Unless stated: host = Pico 2 on USB, VREF from the bench supply limited to 100 mA, 15 cm wires, scope ground on
the GND pad.

### 1. Enable logic and VA

Setup: DMM on the EN_RAW, OE_TXU, EN_LSF pads. Steps: for VREF_T = open, then 0 V (shorted to GND), then 1.1,
1.8, 3.3 and 5.0 V, read the three pads in each SW1 position.

| VREF_T | SW1 | EN_RAW | OE_TXU | EN_LSF | LED |
|---|---|---|---|---|---|
| open or 0 V | TXU | < 0.1 V | < 0.1 V | < 0.1 V | off |
| open or 0 V | LSF | < 0.1 V | < 0.1 V | < 0.1 V | off |
| 1.1 / 1.8 / 3.3 / 5.0 V | TXU | > 3.0 V | > 3.0 V (= EN_RAW ± 20 mV) | < 0.1 V | on |
| 1.1 / 1.8 / 3.3 / 5.0 V | LSF | > 3.0 V | < 0.1 V | > 3.0 V (= EN_RAW ± 20 mV) | on |

Pass: all rows. EN_RAW is the comparator output loaded with about 1.9 mA (LED and two 10 k): record its level;
if it is under 3.0 V the TLV3012B output is too weak for this load and the LED resistor must grow.

Further checks:

| # | Measure | Expected | Pass |
|---|---|---|---|
| 1.1 | SW1 moved ten times at VREF = 3.3 V, scope on OE_TXU and EN_LSF | break before make | the two pads are never above 0.5 V together |
| 1.2 | EN_LSF fall time when SW1 leaves LSF (the contact opens, the 10 k discharges the pin) | 10 k × pin capacitance ≈ 0.15 µs; this edge is not made by the comparator | record (no limit) |
| 1.3 | **VA with EN_LSF low and high** (review item S6): SW1 = LSF, read VA with VREF absent, then with VREF = 3.3 V (EN_LSF ≈ 3.2 V) | no change: the EN pin should not conduct into Vref_A | VA changes by less than 30 mV (30 mV across the 6.4 kΩ divider would be 4.7 µA of EN current) |
| 1.4 | VA with SW1 = TXU, VREF present (EN_LSF low) | same as P3.2 | reference value for 1.3 |
| 1.5 | Pico power-up with VREF already present, SW1 = LSF: scope VA and EN_LSF | EN_LSF reaches 3.3 V while VA is still charging (≈ 0.6 ms) | no line pulse on Sx_T beyond the rails by more than 0.3 V; record |

If 1.3 fails, the fix proposed in the review is a divider from EN_RAW to EN_LSF; do not go on to the LSF tests
before deciding.

### 2. VREF detector: thresholds, slow ramp, chatter, edge shape

U3 is a TLV3012B comparator supplied from 3V3: IN+ = VREF / 2 (100 k / 100 k), IN− = 0.478 V (160 k / 100 k on
the 1.242 V reference), 3M3 from the output to IN+. Calculated: turn-on when VREF rises above 0.97 V, turn-off
when it falls below 0.87 V. An optional 1 nF footprint sits on IN+ (50 kΩ × 1 nF = 50 µs).

Setup: generator on VREF_T, triangle 0 to 2.0 V. Scope: VREF pad, EN_RAW pad, one target line S1_T with 10 kΩ
to GND, one host line. Trigger on EN_RAW at 1.6 V, both slopes, then zoom on the edge. SW1 in TXU, then LSF.
Host lines idle high. Run the whole table without the 1 nF first.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 2.1 | V_on: VREF at the EN_RAW rising edge, ramp 1 V/s | 0.97 V | 0.90 to 1.05 V (must be under 1.1 V, the lowest target) |
| 2.2 | V_off: VREF at the falling edge, ramp 1 V/s | 0.87 V | 0.80 to 0.95 V |
| 2.3 | hysteresis V_on − V_off | 0.10 V | ≥ 0.07 V |
| 2.4 | V_on and V_off at 0.01 V/s and at 200 V/s (10 ms ramp) | same within the comparator delay | within ± 30 mV of 2.1 / 2.2 at 0.01 V/s; record at 200 V/s |
| 2.5 | EN_RAW edges per ramp, 20 consecutive ramps at 1 V/s and at 0.01 V/s | 1 up, 1 down | exactly 1 each |
| 2.6 | chatter: add 50 mVpp, then 100 mVpp, 1 kHz and 100 kHz, to a 0.01 V/s ramp | none with 50 mVpp; 100 mVpp equals the hysteresis, so chatter is possible | exactly 1 edge each way with 50 mVpp; record with 100 mVpp |
| 2.7 | if 2.5 or 2.6 shows more than one edge: fit the 1 nF on IN+ and repeat 2.1 to 2.6 | chatter removed for ripple above a few kHz; thresholds unchanged; turn-on delayed by about 50 µs | record with and without |
| 2.8 | EN_RAW rise and fall time (20 to 80 %, and 10 to 90 %) | 10 ns (20 to 80 %) from the data sheet: about 5 ns/V, inside the 10 ns/V the LSF0204 quotes for EN, on both edges | ≤ 20 ns (20 to 80 %), i.e. ≤ 10 ns/V; monotonic, no plateau. Measure on the EN_LSF pad with SW1 = LSF as well |
| 2.9 | EN_RAW level before V_on and after V_off | 0 V | < 0.2 V |
| 2.10 | S1_T while VREF < V_on (10 kΩ to GND) | TXU off, LSF off; RN2 lifts the line to about (VREF − drop) × 10 / 14.7 | follows that divider smoothly; no step, no oscillation |
| 2.11 | S1_T and S1_H at the EN_RAW edges, lines idle | TXU: output channel takes over. LSF: no visible change | no pulse beyond the rails by more than 0.3 V; no pulse below 2.0 V on an idle-high host line |
| 2.12 | delay from VREF crossing V_on (fast step) to EN_RAW | comparator propagation delay, µs range | record |
| 2.13 | 0 to 5 V ramp at 1 V/s: I(3V3), I(VREF) | no bump | no step above P4.1 / P4.2 by more than 1 mA |

### 3. LED

Steps: VREF_T = 1.1, 1.8, 3.3, 5.0 V, then 0 V, both SW1 positions.

Pass: LED lit with the same brightness at the four voltages (it is fed from 3V3), off at 0 V. Voltage across
the 1 kΩ LED resistor equal within ± 5 % at the four voltages and between 1.0 and 1.5 V (yellow-green LED,
Vf ≈ 2 V; a reading under 0.6 V means a green InGaN part was fitted). Judge visibility in room light.

### 4. TXU mode: static levels and direction map

Setup: SW1 = TXU. Host pins driven by hand (wire Sx_H to GND or leave it on its pull-up) with the Pico in
BOOTSEL mode (all GPIOs high-impedance). DMM on the other side.

| # | Step | Expected | Pass |
|---|---|---|---|
| 4.1 | Output channels (0204: S1, S3; 0304: S1, S2, S3): Sx_H open, read Sx_T at VREF = 1.1 / 1.8 / 3.3 / 5.0 V | VREF | VREF ± 3 % |
| 4.2 | Same channels, Sx_H to GND | the TXU sinks the RN2 current through 220 Ω: about 0.08 / 0.15 / 0.24 V at 1.8 / 3.3 / 5.0 V | < 0.12 / 0.20 / 0.30 V |
| 4.3 | Same channels, Sx_H open, 1 kΩ from Sx_T to GND, VREF = 3.3 V | ≈ 2.67 V (220 Ω + output resistance against 1 kΩ, RN2 helping slightly) | 2.57 to 2.75 V (checks the 220 Ω and the drive) |
| 4.4 | Input channels (0204: S2, S4; 0304: S4): Sx_T to VREF, read Sx_H | 3.3 V | > 3.2 V |
| 4.5 | Same channels, Sx_T to GND | TXU sinks 0.7 mA from RN1 through RN4 (100 Ω): about 0.1 V | < 0.2 V |
| 4.6 | Same channels, Sx_T open | **high**: RN2 holds the line at VREF − 0.2 to 0.3 V, so an unconnected UART RX idles high (changed from v0.3) | Sx_T = VREF − 0.05 to 0.35 V; Sx_H > 3.2 V |
| 4.7 | Input thresholds: sweep Sx_T 0 → VREF → 0 slowly at VREF = 1.1, 1.8 and 3.3 V | switching points between 0.3 and 0.7 × VREF, with hysteresis | both inside 0.25 to 0.75 × VREF; record. The upper point must be at least 0.2 V below the idle level of 4.6: check this at 1.1 V in particular, where the idle level is only about 0.85 V |
| 4.8 | VREF_T to 0 V, repeat 4.1 with 10 kΩ from Sx_T to GND | high-impedance | < 0.1 V |
| 4.9 | Direction map equals the variant box on the silkscreen | 0204: out, in, out, in. 0304: out, out, out, in | exact match (checks the channel 2/3 crossing) |
| 4.10 | Sx_H – U1 side of RN4, each line, unpowered | 100 Ω | 95 to 105 Ω |

### 5. TXU mode: UART data rate (TXU0204)

Setup: debugprobe firmware, SW1 = TXU, jumper S3_T to S4_T (TX loops back through two channels, 100 Ω twice and
220 Ω once). Scope on S3_T. Do not open the CMSIS-DAP interface (`firmware.md`, rule 2). Loopback tool: any that
sends 1 MiB of random bytes and compares, for example:

```python
import os, serial, sys          # nix shell nixpkgs#python3Packages.pyserial
s = serial.Serial(sys.argv[1], int(sys.argv[2]), timeout=2)
bad = 0
for _ in range(1024):
    blk = os.urandom(1024); s.write(blk); bad += s.read(1024) != blk
print("bad blocks:", bad)
```

Steps: 115200, 460800, 921600, 1 000 000, 2 000 000, 3 000 000 baud at VREF = 1.8, 3.3, 5.0 V (and 1.1 V at
115200 and 1 M). First run the same sweep with the brick removed and GP4 wired to GP5: that baseline shows what
the firmware and USB path can do, and a rate that fails there is not a brick failure.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 5.1 | bad blocks, each rate and voltage | 0 up to 3 Mbaud (bit time 333 ns, edges ≈ 20 ns) | 0 at every rate that passes the baseline, at 1.8 / 3.3 / 5.0 V; 0 at 115200 with 1.1 V |
| 5.2 | S3_T rise and fall, 10 to 90 %, 3.3 V | 2.2 × 220 Ω × C ≈ 15 ns (30 pF) to 22 ns (45 pF) | < 40 ns |
| 5.3 | S3_T high / low levels | VREF / about 0.15 V at 3.3 V (see 4.2) | within 5 % of VREF; < 0.2 V at 3.3 V |
| 5.4 | overshoot at S3_T | small, the 220 Ω damps the wire | < 0.3 V beyond the rails |
| 5.5 | delay GP4 → GP5 through the loop | two channels + RC *(est. 15 to 40 ns at 3.3 V)* | record |

### 6. TXU mode: SPI flash data rate (TXU0304)

Setup: pico-serprog firmware, SW1 = TXU, flash breakout powered by the bench supply (same rail as VREF_T),
wires S1 SCK, S2 MOSI, S3 CS, S4 MISO, WP# and HOLD# tied to VCC. Scope on SCK and MISO at the flash, and on
the VREF pad.

Steps: for `spispeed` = 1M, 2M, 4M, 8M, 12M, 16M, 20M, 24M, 30M: `flashrom ... -r a.bin`, again to `b.bin`,
compare, and compare with a reference image read once at 1M. Note the real frequency flashrom prints. Do it
with the 3.3 V flash, the 1.8 V flash, and, as a baseline, the 3.3 V flash wired straight to GP2–GP5.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 6.1 | highest speed with three identical reads, 3.3 V | MISO is sampled half a period after the launching edge; round trip = SCK RC (≈ 20 ns) + flash clock-to-out (≈ 6 to 8 ns) + two TXU delays + RN4 (≈ 3 ns each way) *(est. 12 to 20 MHz)* | ≥ 8 MHz; record the maximum |
| 6.2 | same at 1.8 V | slower TXU and flash *(est. 8 to 12 MHz)* | ≥ 4 MHz; record the maximum |
| 6.3 | JEDEC ID read at 1M at 1.8 and 3.3 V, 20 times | constant | 20 / 20 |
| 6.4 | SCK at the flash, 3.3 V, 8 MHz | edges 15 to 22 ns, monotonic through the thresholds | no non-monotonic edge between 30 and 70 %; overshoot < 0.3 V |
| 6.5 | VREF pad droop during a 20 MHz read (dynamic current through the 22 Ω, with 1 µF behind it) | average drop ≈ 0.2 V, little ripple *(est.)* | < 0.3 V average, < 0.1 V ripple |
| 6.6 | erase, write a random image, verify at the 6.1 maximum divided by 2 | passes | verify OK |
| 6.7 | 5 V: levels only (no 5 V flash). VREF = 5.0 V, scope SCK/MOSI/CS during a probe attempt | 5.0 V / about 0.25 V swings | high within 5 % of VREF, low < 0.3 V |

6.1 compared with the baseline shows the cost of the brick (two series resistors and the switched-off LSF0204
on each line). If 6.1 is below 10 MHz, repeat with 100 Ω in place of 220 Ω on one board and record the gain.

### 7. TXU mode: JTAG (TXU0304, optional)

Setup: pico-dirtyJtag firmware, any JTAG target at 3.3 V. Steps: `openFPGALoader --cable dirtyJtag --freq F
--detect` 20 times at F = 1, 3, 6, 10, 15 MHz.

Pass: the same IDCODE 20 / 20 at 1 MHz. Record the highest frequency with 20 / 20 *(est. ≥ 6 MHz)*.

### 8. LSF mode: static levels, isolation, series resistance, minimum target voltage

Setup: SW1 = LSF, Pico in BOOTSEL mode, lines open, DMM. VREF = 1.8, 3.3, 5.0 V.

| # | Step | Expected | Pass |
|---|---|---|---|
| 8.1 | idle: read Sx_H | 3.3 V | > 3.2 V |
| 8.2 | idle: read Sx_T (10 MΩ meter), and PU_T | **VREF minus the D3 drop: VREF − 0.2 to 0.3 V** (less with only the meter's fraction of a µA). At 1.8 V: 1.5 to 1.6 V or a little more | at 1.8 V: ≥ 1.45 V (target VIH is 1.17 V); at 3.3 / 5.0 V: within 0.35 V of VREF; never above VREF |
| 8.3 | idle level with a 1 MΩ load to GND on Sx_T, VREF = 1.8 V (models a few µA of input leakage) | 1.5 to 1.6 V | ≥ 1.45 V |
| 8.4 | I(VREF) idle, LSF against TXU position | no current exchanged between the rails | within 20 µA of each other |
| 8.5 | Sx_H to GND, read Sx_T | (33 Ω + Ron) × RN2 current ≈ 15 to 45 mV | < 0.1 V |
| 8.6 | Sx_T to GND, read Sx_H | (33 Ω + Ron) × 0.7 mA ≈ 30 mV | < 0.1 V |
| 8.7 | current in the short of 8.5 or 8.6 | (VREF − 0.3 V) / 4.7 kΩ + 0.70 mA ≈ 1.02 / 1.34 / 1.70 mA at 1.8 / 3.3 / 5.0 V | ± 10 % (checks RN1, RN2, D3) |
| 8.8 | series resistance of the LSF path: add 1 kΩ from Sx_T to VREF_T, Sx_H to GND, read Sx_T; R = V / I, I ≈ VREF / 1 kΩ + RN2 current | 33 Ω + 6 to 15 Ω | 35 to 55 Ω |
| 8.9 | low level pass-through: force Sx_T to 0.40 V, read Sx_H | 0.40 V + 0.7 mA × 43 Ω ≈ 0.43 V | < 0.50 V (under the Pico's 0.8 V input low limit) |
| 8.10 | minimum target voltage: lower VREF from 1.8 V in 0.1 V steps to 1.1 V; at each step repeat 8.2, 8.4 and 8.5 | `io4.md` gives 1.3 V as the lower limit; with the D3 drop the idle level is then about 1.0 to 1.1 V, below VA: the host side may start to hold the line | must pass at 1.8 V; record the lowest VREF where the idle level is still VREF − 0.2 to 0.3 V and I(VREF) is not negative |

### 9. LSF mode: I²C at 100 and 400 kHz

Setup: i2c-interface firmware, SW1 = LSF, EEPROM powered from the VREF rail, no pull-ups other than the
brick's (remove or note any on the breakout), S1 SDA, S2 SCL. Scope on SDA and SCL at the EEPROM and on GP2/GP3.
VREF = 1.8, 3.3, 5.0 V; `delay=10` (100 kHz) and `delay=2` (400 kHz).

Steps: `i2cdetect`, then write 4 KiB of random data and read it back ten times. Measure on the scope during the
transfer. Then add 47, 100, 220 pF from SCL to GND and repeat the rise time and the transfer. Then the heavy-bus
case of 9.7.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 9.1 | device found at 0x50, 10 read-backs | no error | 0 errors at 100 and 400 kHz, three voltages |
| 9.2 | SCL frequency on the scope | ≤ 100 kHz, ≤ 400 kHz | within the mode's limit |
| 9.3 | rise time at the EEPROM, 30 to 70 % of VREF, no added capacitance | 0.85 × 4.7 kΩ × 45 pF ≈ 180 ns; faster below 1.2 V where both pull-ups work together; slightly longer at 1.8 V because the line ends 0.2 to 0.3 V under VREF | ≤ 300 ns (fast mode limit) |
| 9.4 | rise time on GP2/GP3, 30 to 70 % of 3.3 V | 0.85 × 4.7 kΩ × ≈ 20 pF ≈ 80 ns | ≤ 300 ns |
| 9.5 | rise time with +47 / +100 / +220 pF | ≈ 370 / 580 / 1060 ns: 400 kHz is out of specification above about 75 pF total with the brick's pull-ups alone | record; ≤ 1000 ns up to +100 pF (standard mode). State the measured capacitance limit for 400 kHz |
| 9.6 | low level at the EEPROM when the Pico drives (address bits), brick pull-ups only | Pico low level + 43 Ω × RN2 current (0.3 to 1.0 mA): 0.05 to 0.15 V | ≤ 0.36 V at 1.8 V (0.2 × VDD), ≤ 0.4 V at 3.3 / 5 V |
| 9.7 | **effect of the 33 Ω on a heavy bus**: VREF = 5.0 V, add 1.6 kΩ from SDA and SCL to VREF_T (3.1 mA, the I²C maximum, on top of RN2: 4.1 mA in total); low level at the EEPROM when the Pico drives | 4.1 mA × 43 Ω = 0.18 V on top of the Pico low level (≈ 0.1 V): about 0.27 V | ≤ 0.4 V; 0 errors at 100 and 400 kHz |
| 9.8 | low level on GP2 when the EEPROM drives (ACK, read data) | EEPROM low level + 0.7 mA × 43 Ω ≈ 30 mV | ≤ 0.4 V |
| 9.9 | high levels | VREF − 0.2 to 0.3 V at the EEPROM, 3.3 V at the Pico | at 1.8 V: ≥ 1.45 V at the EEPROM (0.7 × VDD = 1.26 V) |
| 9.10 | SCL rising edge at the EEPROM at VREF = 1.8 V (review item S9) | fast part ends near 1.2 V, inside the 0.54 to 1.26 V threshold zone, then RC up to 1.5 to 1.6 V | monotonic between 0.5 and 1.3 V, no step back of more than 50 mV; screenshot |
| 9.11 | 5 V only: no overshoot on GP2/GP3 above 3.3 V | isolation | < 3.6 V peak |

### 10. LSF mode: 1-Wire

No 1-Wire firmware is selected yet, so this test uses MicroPython on the host Pico as a test tool (`onewire`
and `ds18x20` modules, data on GP2). DS18B20 powered from VREF, data on S1_T, no pull-up besides RN2.
VREF = 3.3 and 5.0 V (the DS18B20 does not work at 1.8 V; a 1.8 V 1-Wire part is needed to cover that case).

| # | Measure | Expected | Pass |
|---|---|---|---|
| 10.1 | ROM search | 1 device | found 20 / 20 |
| 10.2 | 100 temperature conversions | no CRC error | 0 errors |
| 10.3 | low level at the sensor during a master low | 30 to 80 mV | < 0.3 V |
| 10.4 | recovery time 0 → 70 % of VREF at the sensor | 1.2 to 1.4 × 4.7 kΩ × 50 pF ≈ 0.3 µs | < 5 µs |
| 10.5 | same with 3 m of cable (≈ 150 to 300 pF) | 1 to 2 µs | record; 0 CRC errors on 100 conversions |
| 10.6 | idle level at the sensor at 3.3 V | 3.0 to 3.1 V (DS18B20 data-line high threshold is 2.2 V) | ≥ 2.9 V |

### 11. LSF mode: SWD speed sweep

Setup: debugprobe firmware, SW1 = LSF, target = second Pico powered by its own USB, VREF_T on the target's 3V3,
S1 SWCLK, S2 SWDIO, GND. Scope on SWCLK and SWDIO at the target.

Steps: for adapter speed 100, 250, 500, 1000, 1500, 2000, 4000 kHz: read 64 KiB at 0x10000000 three times
(`probe-rs read`, or OpenOCD `dump_image`) and compare the three dumps and a reference taken at 100 kHz. Note
the SWCLK frequency actually seen on the scope (the firmware rounds the divider). Baseline: same sweep with
GP2/GP3 wired directly to the target.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 11.1 | highest speed with 3 identical dumps, 3.3 V | the Pico pushes the line quickly to about VA (1.2 V), the 4k7 pull-up finishes toward 3.0 to 3.1 V: ≈ 120 to 220 ns more to reach 2.0 to 2.3 V at 45 pF *(est. 1 to 2 MHz)* | ≥ 500 kHz; record the maximum (design goal ≈ 1 MHz) |
| 11.2 | SWCLK rising edge at the target | two slopes: fast to ≈ 1.2 V, then τ ≈ 4.7 kΩ × C ≈ 210 ns | time from the Pico edge to 0.7 × VREF < 350 ns |
| 11.3 | SWCLK and SWDIO low level at the target | 43 Ω × RN2 current: < 0.1 V | < 0.3 V |
| 11.4 | connect / halt / resume, 20 times at the 11.1 maximum divided by 2 | no error | 20 / 20 |
| 11.5 | UART on S3/S4 at 115200 while a 11.1 dump runs | both work together | 0 UART errors, dump identical |
| 11.6 | **1.8 V SWD target, 20 and 30 cm wires** (review item S9): sweep as 11.1; SWCLK at the target pin | the fast part of the edge ends at about 1.2 V, right at the target's threshold (VIH 1.17 V): any overshoot or ring-back there can double-clock | monotonic between 0.5 and 1.3 V (no reversal over 50 mV); 3 identical dumps at ≥ 500 kHz; record the maximum |
| 11.7 | optional: 5 V SWD target | later threshold crossing (slower) | record the maximum |

### 12. Wrong switch position

| # | Case and steps | Expected | Pass |
|---|---|---|---|
| 12.1 | TXU position on an open-drain bus. SW1 = TXU, host line open (high), short one output-channel Sx_T to GND and read the voltage across its 220 Ω. VREF = 1.8 / 3.3 / 5.0 V, 10 s each | VREF / (220 Ω + R_out) ≈ 7.5 / 14 / 21 mA from the TXU (RN2 adds up to 1 mA in the short, not in the 220 Ω) | ≤ 8.2 / 15.0 / 22.7 mA (never above VREF / 220 Ω). This is above the recommended TXU output current: keep it short |
| 12.2 | same, VREF = 5.0 V, one line, 60 s; temperature of the 220 Ω | ≈ 0.10 W in a 0603 rated 0.1 W | record; < 85 °C; resistance unchanged afterwards (± 1 %) |
| 12.3 | same, all output channels shorted together, 5.0 V, 10 s; read the VREF pad and I(VREF_T) | the 22 Ω drops with the current: VREF sags by ≈ 0.8 V (two lines, 35 mA) to 1.1 V (three lines, 49 mA) | I(VREF_T) < 70 mA; nothing above 85 °C |
| 12.4 | after 12.1–12.3 repeat test 4.1–4.3 | unchanged | pass |
| 12.5 | LSF position on a push-pull link: UART loopback of test 5 with SW1 = LSF, 1.8 / 3.3 / 5.0 V | works with slow rising edges | 0 bad blocks at 115200; record the highest clean rate *(est. 1 to 2 Mbaud at 3.3 V)* |
| 12.6 | LSF position, rise time 10 to 90 % of S3_T | two-slope edge, tail τ ≈ 210 ns | record |
| 12.7 | **LSF position, push-pull against push-pull, Pico low, target high**: MicroPython, GP2 output low; S1_T tied to VREF_T = 3.3 V through 100 Ω (a 100 Ω driver), 5 s. Read the voltage across the 100 Ω | 3.3 V / (100 + 33 + Ron + pad ≈ 25 Ω) ≈ 20 mA | ≤ 25 mA; GP2 works afterwards |
| 12.8 | **same, Pico high, target low**: GP2 output high, S1_T to GND through the mA meter, 5 s | the pass FET is fully on with its source at 0 V: the current is set by the Pico pad and 33 Ω + Ron *(est. 15 to 40 mA)* | record; < 50 mA; GP2 works afterwards |

Test 12.7 with a stiff source instead of the 100 Ω stays under "do not test": the bound is then 3.3 V / 43 Ω.

### 13. Firmware or TXU variant does not match (host-side contention)

Purpose: a Pico pin driving a line whose TXU channel points toward the Pico. In v0.4 RN4 (100 Ω) limits it to
3.3 V / 100 Ω = 33 mA at most.

Setup: TXU0204 board, SW1 = TXU, VREF = 3.3 V. MicroPython on the host. Read the current as the voltage between
S2_H and the U1 side of RN4 (or as the I(3V3) increase of Pico + brick).

| # | Step | Expected | Pass |
|---|---|---|---|
| 13.1 | S2_T to GND (TXU drives the A side low), GP3 output high, 10 s | 3.3 V / (100 Ω + TXU ≈ 20 Ω + pad ≈ 25 Ω) ≈ 23 mA | ≤ 33 mA |
| 13.2 | S2_T open (pulled high by RN2, TXU drives high), GP3 output low, 10 s | same magnitude, opposite direction | ≤ 33 mA |
| 13.3 | GP3 voltage during 13.1 and 13.2 | between the rails | record |
| 13.4 | RN4 temperature after 13.1 | 100 Ω × (23 mA)² ≈ 53 mW in one element of the array | record; < 70 °C |
| 13.5 | real case: pico-serprog on the TXU0204 board, `flashrom` probe at 1M with S2_T open | GP3 (MOSI) idles low against the TXU driving high: 13.2 for as long as the firmware runs | no damage after 60 s; I(3V3) increase ≤ 33 mA |
| 13.6 | after the test: test 4.4–4.6 on S2, and GP3 still works as output and input | unchanged | pass |

13.5 is new with the permanent pull-ups: in v0.3 an open TXU input read low and agreed with an idle-low MOSI;
now it reads high, so the mismatch draws current continuously, not only while data toggles.

### 14. Back-powering: Pico unpowered, target powered

Setup: brick on the Pico, Pico USB unplugged. VREF_T = 5.0 V, the four Sx_T tied to VREF_T through 1 kΩ each.
Then the same with the four Sx_T tied to GND. Both SW1 positions.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 14.1 | voltage on the 3V3 pad | 0 V (U3 inputs are fail-safe; its IN+ sits at 2.5 V with no supply) | < 0.1 V |
| 14.2 | voltage on each Sx_H, on EN_RAW | 0 V | < 0.1 V |
| 14.3 | I(VREF_T), lines high | bleed + divider 0.25 mA + TVS leakage | < 1.5 mA |
| 14.4 | current into each Sx_T held at 5 V | TXU and LSF leakage, D1 leakage | < 10 µA per line |
| 14.5 | current out of each Sx_T held at GND | (5 V − 0.3 V) / 4.7 kΩ = 1.0 mA: the target pull-ups work with the Pico off, in both positions | 0.9 to 1.1 mA (expected behaviour, to document) |
| 14.6 | LED, Pico LED | off | off; the Pico does not enumerate or blink |
| 14.7 | plug the Pico USB while the target is powered; scope 3V3, EN_RAW, one Sx_T | EN_RAW goes high once, after 3V3 is up (comparator power-on reset) | one clean edge; no reset loop; no pulse on Sx_T beyond the rails |

### 15. Phantom VREF: VREF wire off, target lines live

This is review blocker B1. D3 must keep the lines from feeding the VREF net.

Setup: Pico powered and idle, VREF_T wire **not connected**. All four Sx_T tied to a bench supply (stiff source:
worst case). DMM on the VREF pad (10 MΩ). Both SW1 positions.

| # | Step | Expected | Pass |
|---|---|---|---|
| 15.1 | lines at 3.3 V: VREF pad, EN_RAW, LED | D3 reverse leakage × 19.8 kΩ: a few mV to tens of mV | VREF < 100 mV; EN_RAW < 0.1 V; LED off |
| 15.2 | lines at 5.0 V, and at 5.5 V | same; 100 mV corresponds to 5 µA through D3, U1 and D1 together | VREF < 100 mV; EN_RAW < 0.1 V; LED off |
| 15.3 | 15.2 with the board warmed to 40–50 °C (Schottky leakage roughly doubles every 10 K) | higher | VREF < 100 mV; record. If it fails only warm, the diode type must change |
| 15.4 | current drawn from the line supply, 5.0 V, four lines | leakage only | < 20 µA in total |
| 15.5 | one line at 5.0 V, the other three open: voltage on the open lines | PU_T is lifted by the live line; the open lines follow it through 9.4 kΩ | record (expected, documented behaviour) |
| 15.6 | host activity (flashrom probe in TXU, I²C scan in LSF) during 15.1 | translators off | Sx_H activity does not appear on a 10 kΩ-loaded Sx_T; VREF stays < 100 mV |
| 15.7 | lines at 0 V, open VREF wire: VREF pad | 0 V | < 50 mV |
| 15.8 | current from each Sx_T to GND with VREF absent, host line high and low | leakage | < 10 µA |

### 16. Back-power latch: LSF mode, target switched off but still wired

This is review item B2. While the LSF is on, a Pico pin at high level feeds the target line up to about VA; the
target's input protection passes that to its dead rail, which is the brick's VREF. `io4.md` expects 0.6 V, or
0.7 to 0.9 V on a lightly loaded target. The detector must drop out (V_off ≈ 0.87 V) and the LSF must release.

Dead-target model on the bench: VREF_T on a rail node with 10 µF to GND; a diode from S1_T (anode) to that rail
node (cathode); the bench supply feeds the rail node through a switch or a removable wire. Run it with a 1N4148
(ordinary clamp, about 0.6 V) and with a Schottky (about 0.25 V, the hard case), and with rail loads of none
(only the brick's 22 k), 10 kΩ and 1 kΩ.

Steps: SW1 = LSF, rail at 3.3 V, MicroPython on the host with GP2 output **high** (also repeat with debugprobe
idle: UART TX high on S3, so move the diode to S3_T). Scope: VREF pad, EN_RAW, S1_T, and the voltage across a
100 Ω inserted in the GP2 wire. Open the supply switch.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 16.1 | VREF plateau after switch-off, 1N4148, each load | at most VA − 0.6 V ≈ 0.6 V, lower with a load | below the measured V_off by ≥ 0.1 V |
| 16.2 | same with the Schottky | up to VA − 0.25 V ≈ 0.95 V with no load: this can sit above V_off (0.87 V) | record the plateau for each load; pass if below V_off − 0.1 V, otherwise note the smallest load that makes it drop out |
| 16.3 | EN_RAW | falls once when VREF crosses V_off; τ ≈ 20 kΩ × (1 µF + 10 µF) ≈ 0.2 s with the brick's bleed alone | low within 2 s; exactly one falling edge; LED off |
| 16.4 | after EN_RAW is low: VREF, S1_T | decay to 0 V | VREF < 100 mV within 5 s; no re-enable (EN_RAW stays low for 60 s) |
| 16.5 | current from GP2 before and after release | µA to a few mA while latched, zero after | < 10 µA after release |
| 16.6 | same sequence with GP2 toggling at 1 kHz and at 1 MHz (a running clock) | same | 16.3 and 16.4 still met |
| 16.7 | power the rail again | normal start, as test 17 | EN_RAW high once; lines back to normal |

If 16.2 does not drop out without a load, the options are a higher threshold (IN− divider) or a lower VA; decide
with the numbers of test 2.

### 17. Hot-plug of VREF, removal, and mode change

Setup: Pico powered, firmware idle, lines connected to a powered target or to 10 kΩ pull-downs. Scope, single
shot on EN_RAW: VREF pad, EN_RAW, one Sx_T, one Sx_H. Plug and pull the VREF wire by hand 10 times at 1.8, 3.3
and 5.0 V, both SW1 positions.

| # | Measure | Expected | Pass |
|---|---|---|---|
| 17.1 | VREF rise at plug-in | τ = 22 Ω × ≈ 1.2 µF ≈ 26 µs; inrush peak VREF / 22 Ω = 82 / 150 / 227 mA | no overshoot above VREF_T + 0.2 V |
| 17.2 | EN_RAW edges per plug-in | 1 (a loose wire bounces; the 26 µs time constant and the hysteresis should merge most bounces) | record the count over 10 plug-ins; each edge as 2.8. If more than one edge is common, repeat with the 1 nF on IN+ |
| 17.3 | Sx_T before enable | RN2 already pulls the line toward VREF − drop as soon as VREF is there | no pulse above VREF + 0.3 V |
| 17.4 | Sx_T at enable, SW1 = TXU, output channel | from pulled-up to driven high (host line idles high): no edge on an idle line | no pulse below 0.7 × VREF on an idle-high line |
| 17.5 | Sx_H at enable and disable | stays at 3.3 V (LSF) or follows the TXU input channel | no pulse below 2.0 V on a line that should stay high |
| 17.6 | removal: time from pulling the wire to EN_RAW low | VREF decays through 19.8 kΩ × 1.2 µF = 24 ms: about 17 ms from 1.8 V, 32 ms from 3.3 V, 42 ms from 5 V | record t_off; EN_RAW falls exactly once (this is the slow-ramp case of test 2) |
| 17.7 | removal: Sx_T while VREF decays | TXU outputs and pull-ups follow the falling VREF | no oscillation; screenshot |
| 17.8 | SW1 moved with VREF present and the target connected, 10 times each way | both translators off during travel; lines stay at their pull-up levels | no pulse beyond the rails by more than 0.3 V; record the glitch length |

### 18. Overvoltage sanity (non-destructive)

| # | Step | Expected | Pass |
|---|---|---|---|
| 18.1 | VREF_T = 5.5 V for 60 s, lines open, both positions | I(VREF_T) rises (TVS leakage) | < 5 mA; TVS and 22 Ω not warm; tests 1 and 3 still pass |
| 18.2 | TXU position, VREF = 1.8 V: 5.0 V through 100 Ω on an **input** channel Sx_T | the TXU input accepts it; the current goes into RN2 and lifts PU_T (D3 blocks it from VREF) | VREF unchanged within 20 mV; Sx_H = 3.3 V; record the pin current and the level of the other input line |
| 18.3 | TXU position, VREF = 1.8 V: 5.0 V on an **output** channel Sx_T, ≤ 5 s | the 220 Ω bounds it: at most (5.0 − 1.8) / 220 = 14.5 mA, some of it into the 1.8 V rail | ≤ 15 mA; record whether VREF rises (use a supply that can sink, or a 100 Ω load on VREF) |
| 18.4 | LSF position, VREF = 1.8 V: 5.0 V through 100 Ω on S1_T, other lines open | no current into the 1.8 V rail (D3). PU_T rises toward 5 V and **the other three idle lines follow it through 9.4 kΩ**, above the 1.8 V rail | VREF unchanged within 20 mV; S1_H < 3.6 V; record the voltage on S2_T–S4_T, open and with a 1.8 V target connected (see open questions) |
| 18.5 | LSF position, Vref_B = 3.3 V: all four Sx_T at 5.5 V (review bench item 3): I(3V3) and VA against idle | FET off; no change | I(3V3) within 20 µA; VA within 30 mV |

**Do not test on a board that must survive:**

- ESD: no ESD gun, piezo igniter or charged-cable zaps. The TPD4E1U06 is trusted on its data sheet; a real ESD
  test needs a calibrated IEC 61000-4-2 setup.
- 12 V on VREF. The 22 Ω is an inrush limiter, not a fuse: about 0.23 A flows, 1.1 W in the 0.1 W resistor,
  about 1.6 W in the TVS, and VREF sits near 7 V, above the 6.5 V absolute maximum of U1.
- Reverse voltage on VREF: the TVS conducts forward, (5 V − 0.8 V) / 22 Ω ≈ 190 mA, 0.8 W in the 22 Ω.
- More than 5.5 V on VREF or on any S pin; 12 V on a signal line destroys D1 and probably U2.
- A TXU output shorted at 5 V for more than 60 s (test 12.2 already runs the 220 Ω at its rating).
- LSF position against a stiff push-pull source with no resistor (test 12.7 without its 100 Ω).
- 3V3 fed from the bench supply while the Pico is also powered.

If the failure mode at 12 V must be known (review bench item 6), do it last, once, on a sacrificial board: 12 V
limited to 0.5 A on VREF_T for 10 s, host side powered from a bench 3.3 V supply (not a Pico), then record which
part failed and how, and whether 3V3 and the host lines stayed within 3.6 V.

### 19. Firmware smoke tests

One line per UF2 in `firmware/out/`, on a Pico 2 with the brick (and the `pico` files on a Pico 1 where one is
at hand). These tell the firmware questions apart from the hardware questions above.

| # | Firmware | Check | Pass |
|---|---|---|---|
| 19.1 | debugprobe | enumerates 2e8a:000c; covered by tests 5 and 11 | tests 5 and 11 ran |
| 19.2 | pico-serprog | scope: SCK on S1, MOSI on S2, CS on S3; covered by test 6 | pins as documented |
| 19.3 | pico-dirtyJtag | enumerates 1209:c0ca; TCK on S1, TMS on S2, TDI on S3 during `--detect` | pins as documented |
| 19.4 | i2c-interface | enumerates 1c40:0534, bus appears in `i2cdetect -l`; covered by test 9 | bus present |
| 19.5 | logicanalyzer | capture a 115200 baud UART frame on each of channels 1 to 4 (LSF, 3.3 V) | decoded correctly on the 4 channels |
| 19.6 | sigrok-pico | same on D2 to D5 with sigrok-cli or PulseView | decoded correctly |
| 19.7 | blueTag, Pico 2 build | LSF, target = Pico (SWD on two of the four wires): `s` scan, 5 different wire orders | SWCLK / SWDIO reported correctly 5 / 5 |
| 19.8 | blueTag, Pico 1 build | same | 5 / 5 |
| 19.9 | blueTag | `j` scan on a JTAG target, 3 wire orders (optional) | 3 / 3 |

RP2350 note: early RP2350 (A2 stepping, erratum E9) can latch an input pad near 2.1 V when its internal
pull-down is on; the brick's 4k7 pull-ups on GP2–GP5 mask it. Record the chip stepping printed by
`picotool info -d` if 19.7 fails and 19.8 passes.

## Production test: every assembled board, under 5 minutes

Goal: catch assembly faults (wrong or rotated part, bridge, open joint, wrong U1 variant), not characterise
the design.

| Step | What | Time | Pass |
|---|---|---|---|
| Q1 | Visual: orientation of U1, U2, U3, D1, D2, D3, LED; bridges; U1 marking matches the ticked variant box | 40 s | no defect |
| Q2 | DMM: 3V3–GND > 5 kΩ, VREF_T–GND 15 to 21 kΩ, VREF_T–3V3 > 100 kΩ | 30 s | all three |
| Q3 | Plug on the jig. Jig, VREF off: I(3V3) 0.08 to 0.5 mA; host pattern 0101 / 1010 on S1–S4, target side reads all low; LED off | 10 s | isolation, no VREF |
| Q4 | Jig, VREF off, the jig drives the four target lines high: VREF pad (pogo pin, read by an ADC pin) stays < 100 mV, host still isolated | 5 s | phantom-VREF check (D3 present and the right way round) |
| Q5 | Jig, VREF on (3.3 V), SW1 = TXU: I(3V3) 1.5 to 3.0 mA; walk a 1 and a 0 host → target and target → host on each line; the direction map must be exactly "out in out in" (0204) or "out out out in" (0304) | 10 s | map = variant box |
| Q6 | UART loopback through the jig at 1 Mbaud, 64 KiB (0204), or a clocked pattern at 4 MHz on S1/S2/S3 → S4 (0304) | 10 s | 0 errors |
| Q7 | Operator: LED on? (key press) Then moves SW1 to LSF (the jig waits for the map to change) | 15 s | yes |
| Q8 | Jig, SW1 = LSF: each line idles high on both sides; each side pulls low in turn and the other side reads low; release time to high on the target side < 2 µs | 10 s | 4 lines, both directions |
| Q9 | Jig, VREF off again: both sides isolated as in Q3; LED off | 5 s | pass |
| Q10 | Label the board: serial, U1 variant, date; append the jig log line to the lot file | 20 s | – |

About 3 minutes with handling. The numeric limits are deliberately wide; anything marginal goes to the full
bring-up procedure.

### Jig idea

- **Host side**: a Pico 2 (the "DUT host") on a carrier or a 1×6 socket, GP2–GP5 = S1–S4. The brick's 3V3 pin
  is fed through a 47 Ω resistor from the host 3V3, with both ends on two ADC pins (GP26, GP27): 2 mA reads as
  94 mV, a short as a collapsed rail, without harming anything.
- **Target side**: a second Pico (the "jig target") with a 1×6 socket or pogo pins on J2. Wiring: S1_T → GP2,
  S2_T → GP3, S3_T → GP5, S4_T → GP4 (S3/S4 crossed so that the host's UART1 TX on GP4 lands on the target's
  UART1 RX on GP5), GND → GND, VREF_T → GP6. One pogo pin on the VREF test pad → GP28 (ADC) for Q4.
- **VREF from a GPIO**: GP6 driven high at 12 mA drive strength supplies 3.3 V to VREF (the brick draws about
  0.17 mA idle, up to 2.7 mA with four lines low: expect up to 0.1 V of droop). Switched to input it is "VREF
  absent" (the 22 k bleed pulls it down), so the jig switches VREF by itself for Q3, Q4, Q5 and Q9. Add 100 kΩ
  from each target-side line to GND on the jig so that an isolated line reads low without internal pull-downs.
- Use a **Pico 1 (RP2040) as jig target**, or a Pico 2 with external pull-downs only: RP2350 erratum E9 makes
  internal pull-downs unreliable on early chips.
- **Software**: MicroPython on both Picos and one script on the PC that talks to the two REPLs (`mpremote`),
  runs Q3 to Q9, asks the operator for the LED and the switch, and prints PASS / FAIL with the measured
  currents and the detected U1 variant. Not written yet. The DUT host needs no levelkit firmware for this test.
- Limits of this jig: VREF is only 0 or 3.3 V (no threshold, 1.8 V or 5 V check), no rise-time measurement
  finer than about 1 µs, no leakage measurement below a few µA. A board that passes is assembled correctly; it
  is not characterised.

## Open questions this plan should close

Collected here so that the report can answer them one by one.

1. Comparator thresholds, hysteresis, chatter with and without the 1 nF, and the EN edge against 10 ns/V
   (tests 2, 17.2, 17.6).
2. VA with EN_LSF at 3.3 V: does the LSF0204 EN pin draw current (test 1.3).
3. Phantom VREF: D3 leakage against the 22 k bleed, cold and warm (test 15).
4. Back-power latch: does the detector drop out with a Schottky-clamped, unloaded target (test 16.2).
5. LSF: lowest target voltage (8.10); idle level at 1.8 V with D3 (8.2, 8.3, 9.9); I²C capacitance limit at
   400 kHz (9.5); low level on a 3 mA bus with the 33 Ω (9.7).
6. SWD: highest reliable speed, and the 1.2 V kink on clocks into a 1.8 V target (11.1, 11.6, 9.10).
7. TXU at a 1.1 V target: the idle level of an input line is about 0.85 V; is it above the TXU input threshold
   with margin (4.7).
8. One line above VREF lifts PU_T and pulls the other idle lines above the target rail through 9.4 kΩ, because
   D3 no longer lets VREF clamp it (tests 15.5, 18.2, 18.4). To judge from the measured levels on a 1.8 V
   target with a 3.3 V or 5 V line nearby.
9. Contention currents with the new resistors: host side, including the continuous case 13.5; LSF branch
   (12.7, 12.8); the 220 Ω at its power rating during a 5 V short (12.2).
10. Comparator output level under the LED and 10 k loads (test 1).
11. Highest usable rates to print in `io4.md`: UART, SPI at 1.8 / 3.3 V, SWD at 1.8 / 3.3 V.
12. Still to be read on a data sheet, not on the bench: SW1 pole mapping and non-shorting action, SMF5.0A
    leakage, the D3 part.
