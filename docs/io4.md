# IO-4 v0.4: full proposal

One brick, two translators fitted at the same time, a switch picks which one is active.
Straight headers on both sides (pins up). The carrier comes next.

v0.4 incorporates the independent review [`design-review-io4.md`](design-review-io4.md) (2 blockers,
11 corrections). Mock-up: `hardware/boards/lk-io4.kicad_pcb` (48 × 26 mm). Routed board: `hardware/io4/`,
renders `renders/lk-io4-*.png`, **56 × 26 mm, 47 footprints (40 parts + 7 test pads), 33 nets**, no courtyard
overlap. `hardware/tools/check_netlist.py` compares the schematic and the board against
`hardware/io4/nets.json`.

## Principle

```
HOST (1x6, pins up)                                                       TARGET (Dupont 1x6, pins up)
 S1..S4 ─┬─ RN1 4x4k7 → 3V3                           RN2 4x4k7 → PU_T ─|◄─ D3 ── VREF
         ├─ RN4 4x100 Ω ─ U1 TXU0204|0304 ─ 4x220 Ω ───┤
         └─────────────── U2 LSF0204 ────── RN3 4x33 Ω ┼─ D1 TPD4E1U06 ── S1..S4
                                                       │
 3V3 ── U1 VCCA, U2 Vref_B, U3 V+           VREF_T ── 22 Ω ── VREF ── TVS 5 V, 22 k bleed, 1 µF, U1 VCCB
 18 k / 10 k → U2 Vref_A = 1.18 V                                 │
                                   U3 TLV3012B : IN+ = VREF/2, IN− = 0.478 V, 3M3 hysteresis ── EN_RAW ── LED
                                                                    │
                                   SW1 : EN_RAW → U1 OE (TXU)  or  U2 EN (LSF) ; the other pulled to 0 by 10 k
```

The two chips are in parallel on the same lines. The one that is not selected has its OE/EN at 0:
- **TXU0x04, OE = 0**: all outputs high-impedance; its inputs remain (internal 5 MΩ pull-down).
- **LSF0204, EN = 0**: switch open, "high-impedance state exists between ports" (SLVSCP5H), Cio(off) 5–6 pF.

One mode at a time, one board for both modes. The only assembly choice is the TXU variant (0204 for UART,
0304 for SPI/JTAG/ISP): a silkscreen checkbox says which one is fitted.

## Pinout and channel swap

TXU0x04 and LSF0204 in PW have the same pinout: 1 supply/ref A, 2–5 A1–A4, 6 NC, 7 GND, 8 OE/EN active high,
9 NC, 10–13 B4–B1, 14 supply/ref B. A = Pico side, B = target side.

Channels 2 and 3 are swapped on both chips (S2 = channel 3, S3 = channel 2):

| Signal | Socket A GPIO | TXU0204 | TXU0304 | LSF0204 |
|---|---|---|---|---|
| S1 | GP2 | output | output | ⇄ |
| S2 | GP3 | input | output | ⇄ |
| S3 | GP4 | output | output | ⇄ |
| S4 | GP5 | input | input | ⇄ |

With the TXU0204, TX lands on an even GPIO and RX on the following odd one: a hardware UART of the RP2350 on
any socket (GP4/5, GP8/9, GP16/17).

## "VREF present": U3 TLV3012B

Push-pull comparator with a built-in 1.242 V reference (SBOS300C: OUT 1, V− 2, IN+ 3, IN− 4, REF 5, V+ 6),
powered from 3V3, fail-safe inputs, built-in hysteresis and POR.

- IN+ = VREF / 2 (100 k / 100 k); at most 2.75 V for VREF = 5.5 V, inside the input range (V+ + 0.2 V).
- IN− = REF × 100 / 260 = 0.478 V (160 k / 100 k).
- 3M3 from OUT to IN+: **turns on above ~0.97 V, off below ~0.87 V** (calculation, to be measured).
- 1 nF footprint on IN+ (optional) against chatter with loose wires.
- EN_RAW (output) lights the VREF LED from 3V3: it works from 1.1 V on the target side.

Why this change: v0.3 used an SN74LXC1T45 whose threshold is unspecified between 0.1 and 1.1 V. In LSF mode, a
Pico pin driven high can hold an unpowered target at about 0.6 V (reviewer's reading): or a bit more
(0.7–0.9 V, lightly loaded target): the 0.87 V turn-off threshold stays above that.

Edge on the LSF0204's EN: the datasheet asks for ≤ 10 ns/V. The TLV3012B (B version) specifies a 10 ns rise
time (20–80 %): the figure is met on both edges. To be confirmed on a scope.

## Phantom VREF: D3

In v0.3, the target pull-ups tied the lines to VREF. VREF wire unplugged and target lines high, VREF floated
up to ~3.15 V through them: translator enabled and LED on without VREF. Fix: the target pull-ups (RN2) are
fed from VREF **through a Schottky D3** (anode at VREF). The lines can no longer feed VREF. Idle high level:
VREF − 0.2 to 0.3 V (≥ 1.5 V for a 1.8 V target, above VIH = 1.17 V). The pull-ups are now permanent: in TXU
mode, RN2 no longer ties the four lines together through a floating common.

## The switch

C&K **JS202011JCQN**, SMD DPDT. Pole A (1-2-3, common 2): EN_RAW to U1 OE (TXU position) or U2 EN (LSF
position). OE_TXU and EN_LSF each have 10 k to GND: the chip that is not selected, and both during the
switching transition, are off. Pole B (4-5-6) wired in parallel with pole A: the C&K datasheet confirms that
2-1 closes together with 5-4 and 2-3 with 5-6. Silver contacts (6 V, 0.3 A), switched current 0.33 mA: two
contacts in parallel for reliability. The datasheet guarantees neither a minimum load nor a
break-before-make order: to be tested.

**Wrong position, nothing breaks**:
- TXU on an I²C bus: contention limited by 220 Ω (~15 mA at 3.3 V, ~23 mA at 5 V, above the recommended
  output current, below the absolute maximum). It does not work, no damage expected; do not leave it running.
- LSF on a UART or slow SPI: it works, with softer edges.
- Unsuitable firmware or TXU variant (a TXU output facing a Pico output): limited by RN4 (100 Ω, ~22 mA).

## Values

The references in this document (R1, D3…) are functional; those of the mock-up are numbered in placement
order. The BOM (`hardware/io4/bom.csv`) follows the mock-up.

| Function | Value | Role |
|---|---|---|
| U1 | TXU0204PWR **or** TXU0304PWR | push-pull, assembly choice |
| U2 | LSF0204PWR | open drain, bidirectional |
| U3 | TLV3012B (SOT-23-6) | "VREF present" comparator |
| D1 | TPD4E1U06DBVR | ESD on S1–S4 (VRWM 5.5 V) |
| D2 | SMF5.0A (SOD-123F) | TVS on VREF |
| D3 | low-leakage Schottky, e.g. BAT54, SOD-123 | target pull-up back-feed blocker |
| 4 × R | 220 Ω | series, TXU target side |
| RN1, RN2 | 4 × 4k7 | pull-ups, Pico side (→ 3V3) and target side (→ PU_T) |
| RN3 | 4 × 33 Ω | series, LSF target side |
| RN4 | 4 × 100 Ω | series, TXU Pico side |
| R | 18 k, 10 k | Vref_A = 1.18 V |
| R | 100 k, 100 k | VREF / 2 divider |
| R | 160 k, 100 k | 0.478 V threshold from REF |
| R | 3M3 | hysteresis |
| C | 1 nF (optional) | filter on IN+ |
| R | 22 Ω | VREF inrush limiter (not a fuse) |
| R | 22 k | VREF → GND bleed (VREF < 100 mV, wire unplugged) |
| R | 3 × 10 k | EN_RAW, OE_TXU, EN_LSF to GND |
| R | 1 k | LED |
| C | 6 × 100 nF, 2 × 1 µF | decoupling; 1 µF on 3V3 at the input and on VREF |
| LED | yellow-green 0603, Vf ≈ 2 V | VREF present |
| SW1 | C&K JS202011JCQN | TXU / LSF mode |
| J1, J2 | straight male header 1×6, 2.54 mm | host, target |
| TP | 7 pads, 1 mm | 3V3, VREF, VA, EN_RAW, OE_TXU, EN_LSF, GND |

Everything is hand-solderable (TSSOP-14, SOT-23-6, SOD-123, 0603, 4×0603 arrays).

## Assumed limits

- **VREF max 5.5 V.** A transient is absorbed by the TVS. A sustained over-voltage (12 V) or a reversal
  damages the board: no 5 V TVS keeps the chips below their 6.5 V absolute maximum. The 22 Ω does not protect.
- **12 V on a signal line** destroys D1 and probably U2. Measure before connecting.
- **LSF: targets 1.3–5.5 V** (below that, the line is pulled toward Vref_A). TXU: 1.1–5.5 V, but at
  1.1–1.2 V an unconnected TXU input has an undefined level (D3 drop).
- For I²C to a 1.8 V target, set the Pico outputs to 8–12 mA.
- Vref_A = 1.18 V puts the rising-edge inflection at about 1.2 V, in the threshold zone of 1.8 V targets:
  a risk on clocks (SWCLK, SCL) with loose wires, to be measured.
- Connect GND first. No keying.

## Uses

| Use | Mode | Chip | Pins (socket A) | Firmware (`firmware/build.sh`) |
|---|---|---|---|---|
| UART | TXU | 0204 | S3 = GP4 TX, S4 = GP5 RX | debugprobe, unmodified |
| SPI flash | TXU | 0304 | S1 SCK, S2 MOSI, S3 CS, S4 MISO | pico-serprog, 4 pins redefined |
| JTAG | TXU | 0304 | S1 TCK, S2 TMS, S3 TDI, S4 TDO | pico-dirtyJtag, board block added |
| SWD + UART | LSF | — | S1 SWCLK, S2 SWDIO, S3/S4 UART | debugprobe, unmodified; ~1 MHz, no nRESET |
| I²C, SMBus, 5 V DDC | LSF | — | S1 SDA, S2 SCL | rp2040-i2c-interface |
| 4-input probe | LSF | — | S1–S4 | logicanalyzer (gusmanb) or sigrok-pico |
| Pin finding | LSF | — | S1–S4 | blueTag, base GP2, 4 channels |
| 1-Wire, UPDI, SWIM, AVR ISP | — | — | — | no firmware chosen yet |

Details, commits and licences: [`firmware.md`](firmware.md). The 14 UF2 files (7 firmwares × Pico 2 and Pico)
build; none has run on hardware.

### Pin finding (blueTag)

- LSF mode mandatory (directions unknown). blueTag detects JTAG and SWD; **it has no UART scan**.
- 4 channels only (blueTag handles 16): JTAG if the 4 candidate points are already identified (24 orders
  tested), SWD among 4 points. On a 10–20 point connector, the wires have to be moved.
- The levelkit build starts at GP2 on 4 channels. Its adapter modes keep fixed pins GP0–4: to use them
  afterwards, reflash debugprobe. RP2350 support is "experimental" upstream.
- The 4k7 pull-ups are always active: they can pull up a configuration pin at target power-on.
- Better: a Pico directly for a 3.3 V target (16 channels), or the future 8-line probe.

## What remains

Checked against datasheets: U1/U2/U3/D1 pinouts, TXU VCC isolation, LSF0204 EN, the 200 k integrated on
Vref_B, pull-ups on both sides above Vref_A, TLV3012B input range and pinout.

Read from the datasheets by the team: C&K switch pole correspondence, SMF5.0A (breakdown 6.4–7.0 V, leakage
≤ 400 µA at 5 V), BAT54T1G for D3 (typical leakage ~0.05 µA at 5 V). Not guaranteed by the datasheet:
non-shorting contact of the switch.

Bench tests: [`bringup-io4.md`](bringup-io4.md). The points that decide the final layout:
1. Real comparator thresholds (rising, falling, slow ramp) and the EN edge shape.
2. LSF: 1.8 / 3.3 / 5 V targets at 400 kHz I²C, minimum voltage, VA with EN at 3.3 V (current into EN).
3. SWD through the LSF: maximum reliable speed, in particular to a 1.8 V target.
4. D3 reverse leakage: VREF < 100 mV with the lines at 5 V and the VREF wire unplugged.
5. Mating with the carrier (pins up): to be decided before routing.
