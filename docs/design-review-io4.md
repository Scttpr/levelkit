# IO-4 v0.3: independent design review (2026-12-03)

Scope: `docs/io4.md` (proposal), `docs/plan.md`, `docs/review-2026-12-03.md`, and the netlist carried by `io4()` in
`hardware/gen/mockup.py` (30 parts, 22 nets, checked pad by pad). Nothing was built or measured: every statement
below is either a datasheet quote or marked **[inference]**.

## Sources

| Short name | Document | Status |
|---|---|---|
| TXU0204 / TXU0304 | TI SCES936A / SCES935A | read |
| LSF0204 | TI SLVSCP5H | read |
| SLVA675B | TI app note "Voltage-Level Translation With the LSF Family" | read |
| LXC1T45 | TI SN74LXC1T45, SCES934A | read |
| TPD4E1U06 | TI SLVSBQ9E | read |
| RP2350 | Raspberry Pi RP2350 datasheet (Table 1683, erratum RP2350-E9) | downloaded, read |
| TLV3012 | TI SBOS300C (TLV3011/3012/B) | downloaded, read |
| MF-PSMF | Bourns MF-PSMF 0805 PTC | downloaded, read |
| C&K JS202011JCQN | switch datasheet | **not obtained** (vendor site refuses automated download) |
| SMF5.0A | 5 V TVS, SOD-123F | **not obtained** |
| BAT54 | Schottky | **not obtained** |

Anything said about the switch, the TVS and the Schottky is from memory and flagged as such. Firmware claims
(debugprobe pins, serprog, dirtyJtag, blueTag) were not reviewed.

One extraction caveat: in the LSF0204 table the "10 ns/V" figure for the EN edge rate sits between the TYP and MAX
columns in the text export; I could not tell which column it belongs to.

## Verdict

The netlist matches the datasheet pinouts and the supply ranges are respected. The concept (both translators in
parallel, one enabled) holds: I found no destructive contention between the two chips and no back-powering of an
unpowered Pico. The weak part is the **"VREF present" interlock**: it is defeated in LSF mode by the board's own
pull-ups, and its threshold is undefined. Several protection claims in `io4.md` are stronger than what the parts
guarantee.

## Findings (sorted by severity)

| ID | Severity | Finding | Fix | Bench needed |
|---|---|---|---|---|
| B1 | blocker | LSF mode: target pull-ups (RN2) back-feed the VREF net from any high target line. VREF wire off, lines idle high: VREF ≈ 3 V, U3 enables, LED lit. | Schottky in series with the RN2 common; bleed 22 k | confirm VREF < 100 mV with lines at 5 V |
| B2 | blocker until measured | U3 threshold is unspecified between 0.1 V and 1.1 V and has no specified hysteresis. In LSF mode a Pico pin driving high can back-power a switched-off target to about 0.6 V, inside that region: possible latch. | characterise U3; if it enables below about 0.9 V, replace with a comparator with reference (TLV3012B) | U3 on/off thresholds, ramp behaviour |
| S1 | should-fix | TXU mode: RN2 common floats, the four target lines are tied together through 4k7 + 4k7. | pull-ups permanently on (through the B1 diode), or a 4-way DIP switch | none |
| S2 | should-fix | 100 k bleed is marginal: U1 and U3 may source up to 1 µA each from their unpowered supply pin, giving up to 0.2 V, above the 100 mV isolation threshold. | 22 k | none |
| S3 | should-fix | LSF branch goes straight to the connector: no series resistance for ESD residual, push-pull contention or ringing. `io4.md` covers only two misuse cases. | 4 × 33 Ω between T and the LSF B pins | contention current, I²C low level |
| S4 | should-fix | Host side has no series resistance: a TXU A-side output against a Pico output (wrong variant or wrong firmware) is a hard short. | 4 × 100 Ω array between H and the U1 A pins | none |
| S5 | should-fix | R7 is not a fuse. At 12 V it sees about 1.1 W, the TVS about 1.6 W, and VREF sits at about 7 V, above the 6.5 V absolute maximum of U1 and U3. | chip fuse + larger TVS, or drop the claim | which part fails, and how |
| S6 | should-fix | LSF EN is driven to 3.3 V with Vref_A = 1.18 V. Inside absolute maximum and the ROC row, outside the application table (EN max = Vref_A). The "sharp edge" claim holds for the rising edge only. | verify EN input current; 10 k pull-downs | I(EN) at 3.3 V, VA shift |
| S7 | should-fix | Mode switch unverified: contact plating, non-shorting behaviour, pin-to-position mapping. Pole A carries 33 µA. Both translators on at once latches the B→A channels low. | read the C&K datasheet; 10 k pull-downs; use both poles in parallel | none |
| S8 | should-fix | TXU0204 and TXU0304 boards look identical; S2 direction differs. Silk says "S2/S3 crossed", which the user cannot use. | variant tick boxes and direction arrows on silk | none |
| S9 | should-fix | Fixed Vref_A = 1.2 V puts the kink of every rising edge at 1.2 V, in the threshold region of 1.8 V logic. Risk on clocks (SWCLK, SCL) with loose wires. | bench; document; keep 33 Ω (S3) | SWCLK into a 1.8 V target |
| S10 | should-fix | Straight headers, pins up, on both edges: the brick cannot seat in a carrier socket without being flipped, which hides switch, LED and silk. | decide host mating before layout; through-hole footprint, silk on both faces | none |
| S11 | should-fix | Only 100 nF parts. No bulk capacitor on 3V3 at the Pmod entry nor on VREF. | 1 µF on each | none |
| N1 | nice-to-have | "220 Ω limits to 15 / 23 mA, under the output limits": over the recommended output current, at the absolute maximum at 5.5 V. | reword, or 330 Ω | none |
| N2 | nice-to-have | LED: green types with Vf near 3 V will not light from 3.3 V through 1 k. | specify a yellow-green part, Vf ≈ 2.0 V | none |
| N3 | nice-to-have | No test points, no ground post. | GND loop near J2; pads on VREF, VA, EN_RAW, OE_TXU, EN_LSF | none |
| N4 | nice-to-have | I²C sink budget on a 5 V bus that already has stiff pull-ups. | optional per-line pull-up switch | none |
| N5 | nice-to-have | 12 V on a signal line destroys D1 and probably U2; nothing limits the current. | document; keep D1 easy to replace | none |
| N6 | nice-to-have | LSF range: targets below about 1.3 V are pulled up to Vref_A. | state "LSF 1.3–5.5 V" | lowest working target voltage |
| N7 | nice-to-have | No keying; one ground pin on the target header. | silk "GND first"; ground post | none |

## Details

### B1. The target pull-ups phantom-power VREF in LSF mode

Netlist: RN2 pads 5–8 = `PU_T`; SW1 pad 5 = `PU_T`, pad 6 = `VREF`. In the LSF position every target line is tied
to the VREF net through 4k7. The only load on VREF is R8 (100 k) plus leakage.

Case: VREF wire not connected (or fallen off), signal wires on a live 3.3 V I²C bus with 4k7 bus pull-ups. Two
lines, each 4k7 + 4k7, in parallel: 4.7 k from 3.3 V into 100 k. VREF ≈ 3.3 × 100 / 104.7 = **3.15 V**. A single
push-pull line at 5 V gives 5 × 100 / 104.7 = 4.8 V.

Consequences: U3 sees a valid VCCA, drives EN_RAW high, the LSF turns on and the LED says "VREF present". The
sentence in `plan.md`, "Without VREF the translators are off, which replaces the ARM switch", is false in LSF mode
whenever one target line is high. U1 VCCB is powered through the pull-ups as well. Nothing is overstressed (LSF I/O
"0 … 5.5 V", LSF0204 §7.3), but the interlock and the indicator are wrong. A 22 k bleed does not cure it (2.7 V).

Fix: a Schottky diode (BAT54-class, SOD-323 or SOD-123), anode on VREF, cathode on the RN2 common (via the switch
if the switch stays there). Idle-high level becomes VREF minus the diode drop at leakage current, roughly 0.1–0.2 V
**[inference, BAT54 datasheet not obtained]**: 1.6–1.7 V on a 1.8 V target, above VIH = 0.65 × 1.8 = 1.17 V.
Reverse leakage of the diode into the bleed must stay under 100 mV: with 22 k that allows 4.5 µA.

No other phantom path into VREF exists: TXU B pins are over-voltage tolerant without a diode to VCCB
("Input signals to this device can be driven above the supply voltage", TXU0204 §9.3.6), the TPD4E1U06 clamps to
ground only, the LSF has no connection to VREF.

### B2. U3 as detector: inside the ratings, but the threshold is unknown

What the datasheet supports:

- VCCA = A = DIR = VREF and VCCB = 3V3 are legal: "VCCA 1.1 … 5.5 V", "VI 0 … 5.5 V" (LXC1T45 §6.3). Pinout
  DBV: VCCA 1, GND 2, A 3, B 4, DIR 5, VCCB 6, as in the netlist.
- Below 100 mV: "if either VCC is less than 100 mV or disconnected with the complementary supply within the
  recommended operating conditions, then both I/O ports are weakly pulled-down and then set to the high-impedance
  state" (§8.1). The 100 k on EN_RAW is compatible ("If an external pull-up is required, then it should be no
  larger than 15 kΩ" concerns pull-ups only).
- Drive: IOH = –24 mA at VCCO = 3 V (§6.3). LED current (3.3 – 2.0) / 1 k = 1.3 mA. No issue.
- Ramp rate: "designed for glitch free power sequencing without any supply sequencing requirements such as ramp
  order or ramp rate" (§10).

What it does not support:

- Between 0.1 V and 1.1 V nothing is specified. The A input is tied to VCCA, so the input is "high" as soon as the
  part wakes up; the enable point is whatever the internal supply detector does. No hysteresis on that detector is
  specified. "Glitch-free" is defined as the output not going to the wrong rail; here the "right" level is high.
- **Back-power latch [inference]**: LSF mode, target switched off but still wired, Pico driving one line high
  (UART TX idle, SWCLK). While the LSF is on, the pass FET (gate at Vref_A + VTH ≈ 2.0 V) feeds the target pin up
  to about 1.2 V; through the target's input protection diode the dead rail rises to about 0.6 V. VREF is that
  rail. If U3 stays enabled at 0.6 V, the LSF never turns off and the Pico pin keeps feeding the target, limited
  only by the pin and the FET. Whether this happens depends on a number TI does not publish.
- With U1 the detector is redundant: the TXU has its own isolation ("outputs … disabled … when either supply is
  <100 mV or left floating", §9.3.5). U3 matters for the LSF and for the LED only.

Bench test before layout: sweep VREF 0 → 1.5 → 0 V slowly (seconds) and with a 10 ms ramp, record EN_RAW. Needed:
turn-on and turn-off voltage, any chatter.

Cleaner part if the result is bad: **TLV3012B** (SOT-23-6, push-pull, supply 1.65–5.5 V from 3V3, "Integrated
voltage reference: 1.242 V", "Fail-safe inputs", "Power-on-reset", built-in hysteresis 2 / 6 / 8 mV). Pinout OUT 1,
V– 2, IN+ 3, IN– 4, REF 5, V+ 6: not a drop-in on the U3 footprint. Wiring: IN+ = VREF / 2 (100 k / 100 k),
IN– = REF × 0.4 (150 k / 100 k from the REF pin) → threshold ≈ 1.0 V; add 2.2 M from OUT to IN+ for about 70 mV of
hysteresis. Cost: four or five resistors. Its edges are slower ("Rise time 100 ns", CL = 10 pF: about 30 ns/V), so
it does not meet the LSF 10 ns/V figure either; see S6 for why I do not consider that decisive. An open-drain
detector (TPS3710: "Open-Drain output", "Internal hysteresis: 5.5 mV") is worse on edges.

### S1. RN2 forms a resistor star between target lines in TXU mode

In the TXU position SW1 pad 4 is unconnected, so `PU_T` floats and the array is a star: any two target lines are
joined by 9.4 k. A line that the target holds high through a weak pull-up (open-drain output with 10 k) is dragged
to about 41 % of its rail when the two TXU outputs are low (4k7 + 4k7 ∥ 4k7 = 7.05 k to ground). An unconnected
TXU input follows the other lines instead of sitting at the 5 MΩ pull-down level.

Fix, preferred: connect the RN2 common permanently to VREF through the B1 diode. Pull-ups then exist in TXU mode
too: harmless for TXU outputs (4k7 against a ±10 mA driver), and useful for TXU inputs (an unconnected UART RX
idles high instead of reading a break; the datasheet asks for "no larger than 1 MΩ", §9.3.1.1). Pole B is then
free and should be paralleled with pole A (S7). If switchable pull-ups are wanted, only a per-line switch
(4-way SMD DIP) avoids the star.

### S2. Bleed resistor

TXU0204 §7.5, ICCB with VCCA = 5.5 V, VCCB = 0 V: –0.3 µA (25 °C), –1 µA (to 125 °C). LXC1T45 §6.5, ICCA with
VCCA = 0 V, VCCB = 5.5 V: –0.2 / –0.5 / –1 µA. Both pins sit on VREF. Worst case 2 µA × 100 k = 0.2 V; 0.5 µA at
25 °C gives 50 mV. The isolation feature needs "< 100 mV". Use 22 k (44 mV worst case; 0.23 mA taken from a 5 V
target). TVS leakage helps, but is not a guaranteed minimum.

### S3. LSF branch has no series element

- ESD: TPD4E1U06 clamps at "11 V" (IPP = 1 A) and "15 V" (3 A), §5.5. The LSF0204 I/O absolute maximum is 7 V and
  its own rating 2 kV HBM (§7.1, §7.2). The TXU sits behind 220 Ω; the LSF takes the residual directly.
- Contention: `io4.md` lists "TXU on I²C" and "LSF on UART". Missing: LSF mode with push-pull drivers on both ends
  in opposite states (pin finding, SWDIO turnaround, a target output wired to a Pico output). The LSF0204 note says
  "if either output is push-pull, data must be unidirectional or the outputs must be 3-state" (§10.2.1.2.1). The
  current is set by the Pico pin (default 4 mA drive, RP2350 Table 1683; short-circuit current is higher) and the
  FET; "Continuous channel current 128 mA" is the only LSF limit. **[inference]** a few tens of mA.
- Ringing: in LSF mode the Pico drives 20–30 cm wires through 6 Ω.

Fix: 4 × 33 Ω (one array) between the T node (connector, D1, RN2) and U2 pins 10–13. Low-level cost: Pico pulling a
5 V bus low sinks RN2 (1.06 mA) plus the bus pull-ups (up to 3 mA): 4 mA × (33 + about 10 Ω) = 0.17 V on top of the
Pico VOL. Target pulling low: only the host pull-up current (0.7 mA) crosses the resistor, 23 mV. 220 Ω remains
excluded, as the earlier review says.

### S4. Host-side contention

TXU0204 pins 4 and 5 (A3Y, A4Y) are outputs onto H2 and H4; on the TXU0304 only pin 5 is. A firmware built for the
other variant drives GP3 as an output into A3Y. No resistor is in that path. TXU0204 limits: IOH/IOL ±10 mA
recommended at 3 V, "Continuous output current ±25 mA" absolute. RP2350: "Maximum total IOVDD current 100 mA".
Fix: 4 × 100 Ω array between the H nets and U1 pins 2–5 only (not in the LSF path, where it would raise the low
level). 100 Ω × about 30 pF = 3 ns, no speed cost.

### S5. VREF input: 22 Ω and TVS

Assumed SMF5.0A figures **[from memory, not verified]**: VBR 6.4–7.0 V at 10 mA, 200 W for 10/1000 µs, leakage up
to 400 µA at 5 V.

At 12 V on VREF_T: I ≈ (12 – 7) / 22 = 0.23 A. R7 dissipates 1.1 W, eleven times the 0.1 W rating of an 0603
thick-film part; it will char and eventually open, in seconds, not milliseconds. The TVS dissipates about 1.6 W
in a SOD-123F package for the same time and commonly fails short. During all of it VREF is near 7 V: TXU0204 and
LXC1T45 both state "Supply voltage –0.5 … 6.5 V" absolute maximum. Which of R7, D2, U1, U3 dies first is not
predictable from datasheets. The statement "R7 burns instead of the TVS or the target supply" is unsupported.

Reverse polarity on VREF: the unidirectional TVS conducts forward, 0.2 A through R7 at –5 V, same outcome, and
VREF at about –0.8 V against a –0.5 V limit.

Options:
1. Keep the parts, change the claim: "VREF up to 5.5 V; a transient is absorbed; sustained over-voltage or
   reversal damages the board." R7 stays as inrush limiter (5 V / 22 Ω = 0.23 A peak into 200 nF).
2. Deterministic sacrificial part: fast 0603 chip fuse, 100–125 mA, in place of R7, and an SMA-size TVS
   (SMAJ5.0A class) that survives until the fuse clears. Still about 7 V on the ICs for milliseconds.
3. Resettable: Bourns MF-PSMF010/24X (0805, "24 V", hold 0.10 A, trip 0.30 A, 1.0–7.5 Ω, 1.5 s to trip at
   0.5 A). Too slow to protect a SOD-123F TVS by itself; needs the larger TVS and a bench test.

The clamp voltage of any 5 V stand-off TVS is above 6.5 V, so none of these keeps U1/U3 inside absolute maximum
at 12 V; they only decide what gets replaced.

### S6. LSF0204 enable

- Polarity and threshold as stated in `io4.md`: "LSF0204 H: Input or output … active High, referenced to Vref_A";
  "VIH (EN pin), Vref_A = 1.0 V to 1.5 V: 0.8 × Vref_A" (§7.5). With VA ≈ 1.22 V: VIH = 0.98 V, VIL = 0.37 V.
- Level: EN_RAW is 3.3 V. §7.3 allows "Vref_A/B/EN 0 … 5.5 V" and §7.1 "Input voltage –0.5 … 7 V"; Table 10-2
  (application section, "not part of the TI component specification") says "VI(EN) 0 … Vref_A", and SLVA675B §4
  says "pulled up to Vref_A". "The EN input circuit is designed to be supplied by Vref_A." The leakage spec
  (IIN ±1 µA) is tested only for "VEN = 0 to Vref_A". **[inference]** probably fine; if the pin has a clamp to
  Vref_A, U3 would lift VA through the 6.4 k divider. One measurement settles it: VA with EN high versus low.
  At Pico power-up EN reaches 3.3 V while VA is still charging (6.4 k × 100 nF = 0.64 ms).
- Edge rate: U3 gives a fast rising edge. The falling edge (VREF removed: U3 goes high-Z; or switch opened) is
  100 k × about 15 pF = 1.5 µs, roughly 1 µs/V, a hundred times the 10 ns/V figure. So the board already
  violates that figure on one edge; the lines are idle at those moments. Reduce R9, R11, R12 to 10 k (ten times
  faster, 0.33 mA load, more leakage margin: U3 Ioff ±2.5 µA × 50 k = 0.125 V today against VIL 0.37 V).
- If the measurement shows EN current: divider 1 k / 560 Ω from EN_RAW (359 Ω source, about 8 ns/V into 10 pF).

### S7. Mode switch

Not verified against the C&K datasheet: (a) "Q" in JS202011JCQN is, from memory, the silver contact option;
(b) non-shorting action; (c) which end position joins common 2 to terminal 1; (d) rating, from memory 0.3 A at
6 V DC.

- Pole A switches 3.3 V into 100 k: 33 µA. That is a dry circuit; silver contacts want milliamps. The sliding
  action wipes, and an open contact fails safe (selected chip stays off), so this is a reliability nuisance, not
  a hazard. Mitigation: 10 k pull-downs (0.33 mA), both poles in parallel once pole B is free (S1), gold variant
  if one exists.
- Break-before-make: during travel both enables are low through their pull-downs, both chips off, host lines high
  through RN1. Correct.
- If the switch were shorting, or a solder bridge joined pads 1 and 3: both chips on. A→B channels agree. B→A
  channels latch **[inference]**: target low → TXU drives H low → LSF passes that low back to T → TXU input stays
  low after the target releases. Check the datasheet for "non-shorting" and keep pads 1 and 3 apart in layout.
- Switching with a target connected is safe electrically; going LSF → TXU on an I²C bus gives the contention
  covered by the 220 Ω. The silk advice can stay.

### S9. Rising edges through the LSF with Vref_A = 1.2 V

SLVA675B §3: "the LSF device acts as a passive switch when the input signal is below Vref_A – 0.5 V"; above, "the
FET turns off and the pullup resistor … takes over". Every rising edge on the far side is fast up to about 1.2 V
and then an RC through 4k7. TI's own examples put Vref_A at the low-side supply; here it is fixed.

- 1.8 V target, clock driven by the Pico: the kink is at 1.2 V, VIH is 1.17 V, VIL 0.63 V. The edge is monotonic
  on paper; overshoot at the end of the fast part, on loose wires, lands on the threshold. **[inference]**
- 3.3 V target, 60 pF: 1.2 → 2.31 V takes 0.75 × 282 ns = 0.21 µs. Fine at 1 MHz.
- Pico side, 30 pF: 1.2 → 2.0 V (RP2350 VIH at 3.3 V: "2") takes 68 ns.
- I²C on the target side with only RN2: tr(30–70 %) = 0.85 × 4.7 k × C. 300 ns (400 kHz limit) at 75 pF,
  1000 ns (100 kHz) at 250 pF. Marginal at 400 kHz with long wires.

### LSF biasing numbers (item 4 of the brief)

- Vref_A node: 18 k / 10 k from 3V3 → 1.179 V open-circuit, source resistance 6.43 k, 100 nF.
- Bias current: the internal "200 KΩ" from Vref_B (§9.2) pulls the gate node to "Vref_A + VTH" (SLVA675B §2).
  The datasheet's "Leakage from Vref_B to Vref_A 3.5 µA" at 3.3 V / 1.8 V implies VTH ≈ 0.8 V. Here:
  (3.3 – 1.18 – 0.8) / 200 k ≈ 6.6 µA flowing out of the Vref_A pin into the divider: +42 mV. **VA ≈ 1.22 V.**
  The divider carries 118 µA and can sink it; a regulator output could not. Tolerance of the 200 k is not given.
- With 1 % resistors and 3V3 ±5 %: VA from 1.16 to 1.29 V.
- Vref_B – Vref_A = 2.08 V: meets "Vref_A + 0.8" and the "1.0 V higher … for best signal integrity" advice.
- Low-level transfer: on resistance "6 Ω" typical at Vref_A = 1.0 V, 10 mA. Target at VOL = 0.4 V, host pull-up
  current 0.7 mA: Pico sees about 0.41 V against VIL = 0.8 V. Margin is fine at 1.8, 3.3 and 5 V.
- Host pull-ups in TXU mode: 0.7 mA per low line against a ±10 mA output; no effect on the Pico input either. With
  RP2350-E9 ("Driving / pulling the pad input low with a low impedance source of 8.2 kΩ or less will overcome the
  erroneous leakage"; "The pad pull-up still works") the 4k7 to 3V3 is the safe choice.

### LSF B side at 5 V with Vref_B = 3.3 V (item 3 of the brief)

Allowed by the specification proper: "Input/output voltage 0 … 5.5 V" (§7.3), "5 V Tolerance I/O port" (§1), and
SLVA675B §5.7 "resistors can pull up to any voltage between Vref_A and 5 V", §5.3 "the level of Vref_B does not
affect the output signal". Contradicted by one line of the application table: "Vpu, pull-up supply voltage,
0 … Vref_B". Electrically the gate sits near 2 V and the body at ground, so a 5 V drain only turns the FET further
off **[inference]**. Bench: current into 3V3 and VA with all four B pins at 5.5 V.

### State matrix (item 3 of the brief)

| Pico | VREF | Mode | U1 TXU | U2 LSF | Result |
|---|---|---|---|---|---|
| off | any | any | VCCA = 0: outputs high-Z (§9.3.5) | Vref_A = Vref_B = 0: "all of data pins and EN pin are Hi-Z", Ioff ±1 µA at 5 V | No back-power of the Pico. U3 VCCB = 0 → EN_RAW low, LED off. Only µA leakages reach 3V3. |
| on | absent, target not wired | any | VCCB at bleed level: off | EN low: off | Correct, subject to S2. |
| on | absent, live lines wired | TXU | off | off | Correct; lines coupled through RN2 (S1). |
| on | absent, live lines wired | LSF | OE low | **turns on** | B1. |
| on | 1.8 V | TXU | active, 1.8 V outputs | off; A up to 3.3 V, B up to 5.5 V tolerated | OK. A 5 V line on a TXU input is tolerated ("VI 0 … 5.5 V"). |
| on | 1.8 V | LSF | OE low, high-Z | on | B side never driven above about 1.2 V by the FET; RN2 finishes to 1.8 V. See S9. |
| on | 3.3 V | TXU / LSF | as above | as above | OK. |
| on | 5 V | TXU | active | off, IIH 5 µA at 5 V | OK. D1 "VRWM 5.5 V", "VBR 6.5 V min": no margin above 5.5 V. |
| on | 5 V | LSF | OE low | on, B at 5 V | Allowed, see above. |
| on | off but target wired | LSF | — | on if U3 stays on | B2. |

Floating inputs: TXU inputs have "5 MΩ typical integrated weak pull-downs"; H lines are held by RN1; OE and EN by
R11, R12. None found floating except `PU_T` in TXU mode (S1).

## Claims in `io4.md` checked

| Claim | Result |
|---|---|
| TXU0x04 and LSF0204 share the PW pinout | Correct. TXU0204: A1, A2 inputs (2, 3), A3Y, A4Y outputs (4, 5), B1Y 13, B2Y 12, B3 11, B4 10. TXU0304: A1–A3 inputs, A4Y output. LSF0204: Vref_A 1, A1–A4 2–5, EN 8, B4–B1 10–13, Vref_B 14. |
| Crossing gives out / in / out / in (0204) and out / out / out / in (0304) | Correct against the netlist (pin 3 = H3, pin 4 = H2; pin 12 = S3 side, pin 11 = S2 side, on both chips). |
| TXU OE = 0: outputs high-Z, inputs with 5 MΩ pull-down | Correct (§9.3.1.1, Table 9-1). |
| LSF EN = 0: high impedance, Cio(off) 5–6 pF | Correct (5.0 typ, 6.0 max). |
| OE can be driven from the 3V3 domain | Correct: "the enable pin can be referenced to either VCCA or VCCB supply" (§9.3.2). |
| LXC isolation below 100 mV | Correct quote. The 0.1–1.1 V region is the issue (B2). |
| U3 gives the edge the LSF EN requires | Rising edge only (S6). |
| 220 Ω keeps wrong-mode contention "under the output limits" | Imprecise (N1): 15 mA exceeds the recommended 10 mA at 3 V; 5.5 V / 220 Ω = 25 mA equals the absolute maximum. The slave's own limit is ignored. |
| "Wrong position, nothing breaks" | Not shown for LSF mode with push-pull on both ends (S3). |
| 4k7 host pull-ups harmless in TXU mode | Correct. |
| Vref_A = 1.18 V | 1.22 V once the bias current is counted. |
| 200 k integrated on Vref_B; Vref_B direct to 3V3 | Correct. |
| TPD4E1U06 VRWM 5.5 V, IO on 1, 3, 4, 6, GND 2 | Correct. |
| LED works for a 1.8 V target | Correct, it runs from 3V3 through U3. |
| LSF range "~1.5–5 V" | Conservative; about 1.3 V minimum by calculation (N6). |
| 30 parts, 22 nets | Correct. LED and TVS pad polarity in the generator are consistent with KiCad conventions (pad 1 = cathode). |

## Other production items (item 7 of the brief)

- **S8, variants**: silk boxes "0204 ☐ 0304 ☐" and per-variant direction arrows beside S1–S4 on the target edge.
  Replace "S2/S3 crossed" (an internal detail) with the directions.
- **S10, mechanics**: a Pmod host expects a right-angle male header at the board edge. Pins-up needs a 6-way
  cable or an upside-down brick. A through-hole 1×6 footprint lets the header be fitted either way; put pin
  labels on both faces for the host side too (the generator does this for the back only). On the bench, two
  pins-up headers with wires will tip a 44 × 24 mm board: add two M2 holes or plan adhesive feet.
- **S11, decoupling**: 1 µF at J1 on 3V3 (cable inductance), 1 µF on VREF after R7 (TXU output bursts at 5 V;
  22 Ω × 10 mA is already 0.22 V of sag).
- **N2, LED**: state the part. InGaN "pure green" (Vf 2.7–3.2 V) will be dark at 3.3 V with 1 k.
- **N3, test points**: scope ground loop next to J2, pads on VREF, VA, EN_RAW, OE_TXU, EN_LSF.
- **N4, pull-up budget**: on a 5 V bus with 2k2 pull-ups, a slave sinks 2.3 + 1.06 (RN2) + 0.7 (RN1) = 4.0 mA,
  over the 3 mA of standard I²C parts.
- **N7, ground**: one GND pin for four signals and a reference. With loose wires the ground can make last; then
  the return path is D1 and the signal pins. Silk "GND first", plus the ground post.
- The fitted-but-disabled chip adds about 4 pF (TXU) or 6 pF (LSF) per line: irrelevant at these speeds.

## Not verifiable without a bench

1. U3 turn-on and turn-off voltage on VCCA, slow and fast ramps, chatter (B2).
2. LSF EN input current at 3.3 V with VA = 1.2 V; VA shift (S6).
3. LSF leakage with B at 5.5 V and Vref_B = 3.3 V (table inconsistency).
4. Contention current through the LSF, Pico high against a low driver and the reverse (S3).
5. SWCLK and SCL edge shape into a 1.8 V target with 20–30 cm wires (S9).
6. What fails, and how, with 12 V and with –5 V on VREF (S5).
7. Schottky reverse leakage at the chosen part and at 40 °C against the 22 k bleed (B1).
8. Switch: datasheet read for plating, non-shorting action and terminal mapping (S7).

## Recommended changes to the netlist

1. Add D3 (BAT54-class Schottky): anode VREF, cathode `PU_T`. Remove the switch from the pull-up path (RN2 common
   = `PU_T` permanently).
2. SW1: pole B in parallel with pole A (pad 4 = `OE_TXU`, pad 5 = `EN_RAW`, pad 6 = `EN_LSF`).
3. R8 bleed: 100 k → 22 k.
4. R9, R11, R12: 100 k → 10 k.
5. Add RN3, 4 × 33 Ω, between T1–T4 and U2 pins 13, 11, 12, 10 (new nets LB1–LB4).
6. Add RN4, 4 × 100 Ω, between H1–H4 and U1 pins 2, 4, 3, 5 (new nets XA1–XA4). U2 A pins stay on H1–H4.
7. R7 / D2: either keep and drop the "fuse" wording, or 0603 fast fuse 100–125 mA + SMA TVS. Decide after test 6.
8. Add 1 µF on 3V3 at J1 and 1 µF on VREF.
9. U3: keep the footprint only if bench test 1 shows enable above about 0.9 V with clean edges; otherwise
   TLV3012B with its divider resistors.
10. Add test pads (VREF, VA, EN_RAW, OE_TXU, EN_LSF) and a ground loop.
11. J1: through-hole footprint usable from either face; fix the mating scheme with the carrier before layout.
12. Silk: variant boxes, direction arrows, "GND first", "LSF 1.3–5.5 V", "VREF max 5.5 V".

## v0.4 follow-up (2026-12-03)

Re-review of the delta: rewritten `docs/io4.md` and the v0.4 `io4()` netlist. Same rules: datasheet quotes, or
**[inference]**. Still not obtained: C&K switch, SMF5.0A, BAT54 datasheets.

Netlist check of the new parts: RN3 (pads 1–4 = LB1–LB4, 8–5 = T1–T4) and RN4 (pads 1–4 = H1, H3, H2, H4,
8–5 = XA1, XA3, XA2, XA4) pair correctly on a convex 4×0603 array (1-8, 2-7, 3-6, 4-5) and keep the channel
crossing. D3 pad 2 (anode) = VREF, pad 1 (cathode) = PU_T. U3 pads match SBOS300C (OUT 1, V– 2, IN+ 3, IN– 4,
REF 5, V+ 6). Previous findings B1, S1, S2, S3, S4, S6 (pull-downs), S8, S11, N1, N2, N3, N6 are implemented;
S5 is closed by the changed wording. S7 (switch datasheet), S9 and S10 remain open as before.

**Correction to my v0.3 text**: I quoted "Rise time 100 ns" for the comparator. That line belongs to the
non-B parts (§6.8). The TLV3012B table (§6.10) gives "Output Rise Time, 20% to 80%, push-pull output, CL = 10 pF:
10 ns" and the same for fall. Over about 2 V that is roughly 5 ns/V: the TLV3012B **meets** the LSF0204 10 ns/V
figure, on both edges, because it drives EN_RAW low actively. `io4.md` ("~100 ns … environ 30 ns/V") repeats my
error and should be corrected. Only the switch-opening edge is still an RC (10 k × about 15 pF = 150 ns).

### Comparator: what checks out

| Point | Result |
|---|---|
| Thresholds | Confirmed: VTH = 1.242 × 100 / 280 = 0.4436 V. On: VTH × (1 + R1/R2 + R1/Rf) = 0.4436 × 2.0455 = **0.907 V**. Off: 0.907 – 3.3 × 100 k / 2.2 M = **0.757 V**. The 22 k bleed does not enter (VREF is a driven node); built-in hysteresis ("typically 6 mV") adds about ±6 mV at VREF. |
| Tolerances **[inference]** | REF "1.223 … 1.260 V", 1 % resistors, a few mV of offset referred ×2.05: on 0.87–0.95 V, off 0.72–0.80 V. |
| VREF up to 5.5 V | IN+ = 2.72 V, inside "(V+) + 0.2". With the TVS at 7 V: 3.5 V, still inside the 7 V absolute maximum. |
| 3V3 absent, VREF present | "Fail-Safe up to 5.5V independent of V+ voltage … the inputs are not clamped to V+". The only path to the 3V3 rail is IN+ node → 2M2 → OUT → output stage: at most 2.75 V / 2.2 M = 1.2 µA, and the 10 k on EN_RAW holds OUT at about 12 mV. No back-powering of U3 or of the Pico rail. |
| Input bias | "±10 pA" into 50 k: nothing. The divider loads VREF with 200 k (27 µA at 5.5 V). |
| REF pin | Load 280 k = 4.4 µA against "can sink or source up to 500 µA"; "stable with up to a 10-nF capacitive load". No capacitor is fitted on REF: correct, and none above 10 nF may be added there. |
| POR, 3V3 ramp | "The push-pull output TLV3012B will be low (sinking)" for "up to 1.9 ms after the minimum supply voltage threshold is crossed, or immediately when the supply voltage drops below minimum supply". EN stays low while VA (0.64 ms time constant) settles. Below the POR's own working voltage the 10 k pull-down holds the node. This is better than v0.3. |
| Output drive | LED 1.3 mA + 10 k 0.33 mA. "VOH from (V+), ISOURCE = 5 mA: 90 mV typ, 200 mV max" (at 5 V). The few tens of mV shift the off threshold by about 2 mV. |
| Unplugging VREF | 1.2 µF × (22 k ∥ 200 k) = 24 ms: the brick stays enabled 20–35 ms after the wire leaves. Harmless, and it debounces a loose contact. |

### Findings on the delta

| ID | Severity | Finding | Fix |
|---|---|---|---|
| F1 | should-fix | Off threshold (0.72–0.80 V) is too close to the level a back-powered target can reach. My v0.3 figure of "about 0.6 V" assumed a loaded rail. The LSF can lift a target pin to about Vref_A (1.22–1.29 V); a protection diode drops only 0.3–0.5 V at small currents, so a lightly loaded dead rail can sit at 0.7–0.9 V **[inference]**. The four host pull-ups alone supply up to 2 mA for this. | Raise both thresholds and narrow the hysteresis: IN– divider 160 k / 100 k (VTH = 0.478 V), feedback 3M3. On ≈ 0.97 V, off ≈ 0.87 V; with tolerances on ≤ 1.01 V (below 1.1 V – 5 % = 1.045 V), off ≥ 0.83 V. A residual case remains by principle; document "LED lit with the target off = back-power, unplug". Bench: power a target off with a Pico line held high, read VREF. |
| F2 | should-fix | D3 forward drop is not a constant 0.2 V. Idle with all lines high it carries only leakage (a few µA): about 0.1–0.2 V. As soon as one line is low it carries VREF / 4k7 (0.2–1 mA): about 0.25–0.32 V, and **all** other lines idle at VREF – 0.3 V **[BAT54 figures from memory]**. At 1.3 V (LSF minimum): 1.0 V against VIH = 0.65 × 1.3 = 0.85 V. At 1.1–1.2 V: 0.8–0.9 V against 0.72–0.78 V, and against a TXU input VT+ of up to 0.88 V at 1.1 V. | Acceptable from 1.3 V up. Below, open-drain lines are out of scope (LSF) and TXU lines are driven push-pull by one end, so only an **unconnected** TXU input at a 1.1–1.2 V target reads an undefined level. State it in `io4.md`; correct "VREF − ~0.2 V" to "0.1–0.3 V". |
| F3 | nice-to-have | D3 lets PU_T rise above VREF. A target line higher than VREF (5 V line, 1.8 V reference; or VREF wire off) lifts the common, and the other three lines are then pulled toward it through 9.4 k: up to (5.5 – 1.8) / 9.4 k = 0.4 mA into pins of the lower domain. The sentence "RN2 ne relie plus les quatre lignes" holds only while no line exceeds VREF – Vf. | Document. Current is limited; no part change. |
| F4 | nice-to-have | D3 leakage budget is larger than `io4.md` assumes. With U3 a comparator, VREF only has to stay below the off threshold, not below 100 mV: U1 is held off by OE, not by its supply isolation. Budget: about 0.7 V / 19.8 k = 35 µA. BAT54 (2 µA max at 25 V, 25 °C, from memory) passes with margin even warm. | Keep BAT54; bench item 4 in `io4.md` becomes "VREF < 0.5 V". |
| F5 | nice-to-have | RN3 and the I²C low level at 1.8 V. Pico pulling low: RN2 0.32 mA plus the bus pull-ups (0.8 mA with 2k2; 3 mA worst) through 33 Ω + about 12 Ω: 50–150 mV, plus the Pico VOL. Typical 0.2–0.3 V at the target against VIL = 0.54 V; the I²C VOL limit for VDD ≤ 2 V is 0.2 × VDD = 0.36 V, so the worst case is on the limit. Target pulling low: 0.7 mA × 45 Ω = 32 mV extra at the Pico, irrelevant against VIL = 0.8 V. | Keep 33 Ω. Set the Pico drive strength to 8 or 12 mA in the I²C/SWD pin configs (default is 4 mA). |
| F6 | nice-to-have | RN4 with RN1. RN1 sits on the Pico side: a TXU output driving low gives 3.3 × 100 / 4800 = 69 mV plus VOL at the Pico (VIL = 0.8 V). TXU A inputs draw nothing through 100 Ω. Levels are fine. Contention is 3.3 / (100 + two output resistances) ≈ 22 mA, not "~33 mA": above the recommended 10 mA, just under the 25 mA absolute maximum. | Correct the figure; 150 Ω would give margin (about 16 mA) at no speed cost. |
| F7 | nice-to-have | IN+ node is 50 k and 2 pF, next to a connector with loose wires. The 100–150 mV hysteresis and the 1.2 µF on VREF already cover supply noise; RF pickup on the node itself is the remaining path. | Footprint for 1 nF from VSENSE to GND (50 µs), fit if chatter is seen. Optionally 1 nF on VTH. Keep both nodes short and away from T1–T4. |
| F8 | nice-to-have | No test pad on 3V3 or on VSENSE/VTH. | Add 3V3; VTH is measurable at the resistor. |

### Blockers remaining

None in the circuit. Before drawing the real schematic, two inputs are still missing, both paperwork: the C&K
JS202011JCQN datasheet (terminal mapping, non-shorting action, plating: former S7) and the carrier mating
decision for J1 (former S10). F1 is a two-resistor value change and can be made now; its bench confirmation can
wait for the first boards.
