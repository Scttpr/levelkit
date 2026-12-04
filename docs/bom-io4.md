# IO-4 v0.4: bill of materials and sourcing

Machine-readable version: [`hardware/io4/bom.csv`](../hardware/io4/bom.csv). Design: [`io4.md`](io4.md).
Reference designators were re-derived from the regenerated board `hardware/boards/lk-io4.kicad_pcb`
(47 footprints) and a script checked every CSV row against it: 39 fitted parts, 1 optional part (C8, not fitted),
7 test pads (no BOM line). The CSV has 25 rows because U1 has two build variants on one footprint.

**All prices and stock figures were observed on 2026-12-03** and are in USD, excluding shipping, VAT and duties.
They will have moved by the time of ordering.

## Summary

- **JLC assembly is possible**: every chosen part had LCSC stock on 2026-12-03.
- **JLCPCB's own assembly stock could not be read** (see "Not verified"). LCSC stock is used as the indicator.
- **12 SMT lines are JLC "extended"**: 12 × $3 = $36 of fees per order (7 lines and $21 in v0.3). The new ones
  are the Schottky, the 33 Ω and 100 Ω arrays, and the 160 k and 3M3 resistors.
- **Parts only: about $5.20 per board at 5 boards, $4.05 at 50** (TXU0204 variant; $4.97 / $3.85 with TXU0304).
  v0.3 was $3.73 / $2.83. Almost all of the increase is the TLV3012B ($1.63–$2.04 against $0.48–$0.65 for the
  SN74LXC1T45 it replaces).
- **The Schottky must be the onsemi BAT54T1G**, not a generic BAT54W; see "D1" below.
- **The switch datasheet does not answer everything asked**: contact timing and minimum load are not specified.

## BOM

LCSC columns: stock, then unit price at qty 10 and qty 100. Where the minimum order is above 10, the price shown is
the one at the minimum order quantity (MOQ).

| Ref | Qty | Value | Footprint | Manufacturer, MPN | LCSC | JLC type | LCSC stock | @10 | @100 | Lifecycle |
|---|---|---|---|---|---|---|---|---|---|---|
| U1 (variant A) | 1 | TXU0204 | TSSOP-14 | TI TXU0204PWR | C4363888 | extended | 1,551 | 0.7705 | 0.6052 | Active |
| U1 (variant B) | (1) | TXU0304 | TSSOP-14 | TI TXU0304PWR | C4364118 | extended | 2,450 | 0.5459 | 0.4235 | Active |
| U2 | 1 | LSF0204 | TSSOP-14 | TI LSF0204PWR | C202288 | extended | 17,069 | 0.3457 | 0.2498 | Active |
| U3 | 1 | TLV3012B | SOT-23-6 | TI TLV3012BIDBVR | C20345924 | extended | **1,049** | 1.8012 | 1.4721 | Active |
| D1 | 1 | BAT54 Schottky | D_SOD-123 | onsemi BAT54T1G | C152458 | extended | 27,560 | 0.0271 (MOQ 20) | 0.0271 | not checked |
| D2 | 1 | TPD4E1U06 | SOT-23-6 | TI TPD4E1U06DBVR | C124691 | extended | 16,755 | 0.3822 (MOQ 5) | 0.3125 | Active |
| D3 | 1 | SMF5.0A TVS | D_SOD-123F | Littelfuse SMF5.0A | C151296 | extended | 29,315 | 0.1190 (MOQ 5) | 0.0945 | not checked |
| SW1 | 1 | DPDT slide | SW_DPDT_CK_JS202011JCQN | C&K JS202011JCQN | C221665 | extended | 1,846 | 0.8878 | 0.6841 | Active (DigiKey) |
| RN1, RN4 | 2 | 4 × 4.7 k, 5 % | R_Array_Convex_4x0603 | UNI-ROYAL 4D03WGJ0472T5E | C1980 | basic | 1,338,600 | MOQ 100 | 0.0068 | not checked |
| RN2 | 1 | 4 × 100 Ω, 5 % | R_Array_Convex_4x0603 | UNI-ROYAL 4D03WGJ0101T5E | C25506 | extended | 158,900 | MOQ 100 | 0.0086 | not checked |
| RN3 | 1 | 4 × 33 Ω, 5 % | R_Array_Convex_4x0603 | UNI-ROYAL 4D03WGJ0330T5E | C25508 | extended | 108,400 | 0.0098 (MOQ 50) | 0.0098 | not checked |
| R5–R8 | 4 | 220 Ω 1 % | R_0603 | UNI-ROYAL 0603WAF2200T5E | C22962 | basic | 1,979,900 | MOQ 100 | 0.0016 | not checked |
| R9 | 1 | 22 Ω 1 % | R_0603 | UNI-ROYAL 0603WAF220JT5E | C23345 | basic | 2,369,100 | MOQ 100 | 0.0014 | not checked |
| R10 | 1 | 22 k 1 % | R_0603 | UNI-ROYAL 0603WAF2202T5E | C31850 | basic | 376,600 | MOQ 100 | 0.0039 | not checked |
| R2, R3, R4, R16 | 4 | 10 k 1 % | R_0603 | UNI-ROYAL 0603WAF1002T5E | C25804 | basic | 10,153,800 | MOQ 100 | 0.0017 | not checked |
| R1 | 1 | 18 k 1 % | R_0603 | UNI-ROYAL 0603WAF1802T5E | C25810 | basic | 275,400 | MOQ 100 | 0.0018 | not checked |
| R11, R12, R15 | 3 | 100 k 1 % | R_0603 | UNI-ROYAL 0603WAF1003T5E | C25803 | basic | 6,359,500 | MOQ 100 | 0.0020 | not checked |
| R14 | 1 | 160 k 1 % | R_0603 | YAGEO RC0603FR-07160KL | C137793 | extended | 17,300 | MOQ 100 | 0.0020 | not checked |
| R13 | 1 | 3.3 M 1 % | R_0603 | UNI-ROYAL 0603WAF3304T5E | C26096 | extended | 213,400 | MOQ 100 | 0.0021 | not checked |
| R17 | 1 | 1 k 1 % | R_0603 | UNI-ROYAL 0603WAF1001T5E | C21190 | basic | 6,584,000 | MOQ 100 | 0.0015 | not checked |
| C1, C3–C6, C9 | 6 | 100 nF 50 V X7R | C_0603 | YAGEO CC0603KRX7R9BB104 | C14663 | basic | **4,100** | MOQ 100 | 0.0052 | not checked |
| C2, C7 | 2 | 1 µF 50 V X5R | C_0603 | Samsung CL10A105KB8NNNC | C15849 | basic | 1,535,850 | 0.0088 (MOQ 50) | 0.0088 | not checked |
| C8 | 1 | 1 nF 50 V X7R, **DNP, optional** | C_0603 | Samsung CL10B102KB8NNNC | C1588 | basic | 2,197,400 | 0.0054 (MOQ 50) | 0.0054 | not checked |
| LED1 | 1 | yellow-green 0603, Vf 2 V | LED_0603 | Lite-On LTST-C190KGKT | C125094 | extended | 333,380 | 0.0180 (MOQ 20) | 0.0180 | not checked |
| J1, J2 | 2 | header 1×6 straight 2.54 mm | PinHeader_1x06_P2.54mm_Vertical | XFCN PZ254V-11-06P | C492405 | extended (through-hole) | 109,160 | 0.0443 (MOQ 20) | 0.0443 | not checked |

Full KiCad footprint names (`lib:name`) are in the CSV. TP1–TP7 are bare pads.

U1 is one part per board: fit TXU0204PWR (UART) **or** TXU0304PWR (SPI, JTAG, ISP). A JLC assembly order takes one
BOM, so one order builds one variant. To get both from one order, leave U1 unfitted at JLC and solder it by hand.

C8 is optional (filter on VSENSE): it is excluded from the JLC BOM and from the cost totals.

### Second sources

| Ref | Alternative | Status |
|---|---|---|
| U1 | Nexperia NXU0204PWJ / NXU0304PWJ (TSSOP14, 0.9–5.5 V) | **Pinout not verified** (Nexperia site returned 403). DigiKey UK: NXU0204PWJ Active, 2,076 in stock. Candidate only. |
| U2 | Diodes Inc. LSF0204T14-13 | TSSOP-14 pinout checked against the Diodes datasheet (DS45775 Rev. 5-2): identical to the TI part, EN active high. Stock not checked. Avoid TI LSF0204**D**PWR (EN active low). |
| U3 | None in stock | TLV3012AIDBVR (older, non-B version): 6 pieces at LCSC, equivalence not verified. DigiKey holds 3,804 of the B part. |
| D1 | onsemi MMSD701T1G (C154790, stock 995, $0.1335 @50) | Tighter leakage limit, higher forward voltage; see "D1" below. |
| D2 | Same-MPN clones on LCSC: UMW (C19626382), TECH PUBLIC (C19829453), Leiditech (C2972541) | Not verified. DigiKey holds 6,304 of the TI part. |
| D3 | MDD SMF5.0A (C193402, stock 407,160, $0.0285 @20); TDSEMIC SMF5.0A (C46956403, stock 31,300) | Generic part. Alternates' datasheets not compared. |
| SW1 | **None found** | Four candidates checked in v0.3, none fits the pads; see "Switch". |
| RN1, RN4 | YAGEO YC164-JR-074K7L (C327044, stock 347,550) | Same convex 4×0603 format. |
| RN2 | YAGEO YC164-FR-07100RL (C136838, stock 82,450, $0.0172 @50) | Same format, 1 %. |
| RN3 | YAGEO YC164-JR-0733RL (C165956, stock 158,500, $0.0163 @50) | Same format. |
| R14 | UNI-ROYAL 0603WAF1603T5E (C22813) | JLC "preferred extended" per the mirror, but **0 stock at LCSC**. |
| R13 | YAGEO RC0603FR-073M3L (C141688, stock 11,300) | |
| Other R | YAGEO RC0603FR-07 series | Standard parts, stock not checked. |
| C1… | Samsung CL10B104KB8NNNC (C1591, stock 1,297,400, JLC extended) | Any 0603 100 nF X7R ≥ 16 V. |
| LED1 | Hubei KENTO KT-0603YG (C2289, stock 118,800, $0.0108 @50, Vf 2.0–2.2 V); Everlight 19-21SYGC/S530-E1/4T (C2986051, stock 134,500, Vf 1.7–2.4 V) | Listing data, datasheets not opened. |
| J1, J2 | BOOMELE 2.54-1x6P (C37208); CONNFLY DS1021-1x6SF11-B (C7430362) | Any 2.54 mm header strip. |

### Other distributors (DigiKey, 2026-12-03)

| Part | Stock | @10 | @100 | Status |
|---|---|---|---|---|
| TXU0204PWR | 54,574 | 0.753 | 0.598 | Active |
| TXU0304PWR | 10,074 | 0.710 | 0.564 | Active |
| LSF0204PWR | 4,371 | 0.894 | 0.716 | Active |
| TLV3012BIDBVR | 3,804 | 2.073 | 1.702 | Active |
| TPD4E1U06DBVR | 6,304 | 0.587 | 0.381 | Active |
| JS202011JCQN | 12,825 | 0.807 | 0.669 | Active |

DigiKey lists a 26-week manufacturer lead time on all five TI parts.

## D1: low-leakage Schottky

Requirement: reverse leakage under about 4 µA at 5 V, 25–60 °C, in SOD-123.

**Choice: onsemi BAT54T1G.** On typical figures it has about 80 times margin. No datasheet seen guarantees a
maximum at 60 °C, so the worst case is an extrapolation.

| Part | Datasheet leakage figures | At 5 V, 60 °C | Forward voltage | Verdict |
|---|---|---|---|---|
| onsemi BAT54T1G (BAT54T1/D Rev. 10) | "Reverse Leakage (VR = 25 V): typ 0.5, max 2.0 µAdc" at 25 °C. Figure 3 (typical): about 0.003 µA at 5 V, 25 °C; about 0.3 µA at 5 V, 85 °C | about 0.05 µA typical (read between the curves). Worst case not specified; scaling the 2 µA limit by the curves gives roughly 6 µA | 0.22 V typ at 0.1 mA, 0.29 V typ / 0.32 V max at 1 mA | **Chosen.** Matches the ~0.2 V drop assumed in `io4.md` |
| onsemi MMSD701T1G (MMSD301T1/D Rev. 6) | "Reverse Leakage (VR = 35 V): typ 9.0, max 200 nAdc" at 25 °C | Not specified; the limit is 10 times tighter than the BAT54T1G, so the same scaling stays under 4 µA | 0.42 V typ / 0.5 V max at 1 mA | Alternative if a guaranteed margin matters more than the drop. Only 995 at LCSC. The 30 V MMSD301T1G (0.38 V typ at 1 mA) is at 0 stock |
| Vishay BAT43W (85661 Rev. 1.9) | max 0.5 µA at 25 V, 25 °C; max 100 µA at 25 V, 100 °C. Fig. 3 (typical): about 0.1 µA at 5 V, 25 °C; about 0.8 µA at 50 °C; about 6 µA at 75 °C | about 2 µA typical | 0.26–0.33 V at 2 mA | Too close to the limit |
| Diodes BAT46W (DS30044 Rev. 20-2) | max 5.0 µA at 1.5 V, TJ = 60 °C; max 7.5 µA at 10 V, TJ = 60 °C | 5 to 7.5 µA maximum | 0.25 V max at 0.1 mA | **Fails** on its guaranteed figure |
| B5819W class (1 A, SOD-123) | LCSC listings give 50 µA to 1 mA maximum at 30–40 V, 25 °C; datasheets not opened | — | — | **Fails**, as expected |

Generic "BAT54W" parts in SOD-123 (R+O C7502705, FUXINSEMI C915628) list the same 2 µA at 25 V but their curves
were not checked: do not substitute without measuring. Measure the leakage of the fitted part warm before trusting
the phantom-VREF fix.

## Switch (SW1): datasheet answers

Source: C&K JS series datasheet, drawing dated 29 Jun 2016, copy hosted by LCSC. The current Littelfuse revision
could not be opened (403).

**Which terminals are joined.** The JS202011JCQN circuit diagram (page I-56, bottom view) numbers the terminals
1-2-3 on one row and 5-6-7 on the other, with "C: COMMON PIN" on 2 and 6. It draws one contact bar across 1–2 and
one across 5–6, with an arrow toward 3 and 7. So both poles move together and to the same side:

| Position | C&K terminals | KiCad pads |
|---|---|---|
| one end | 2–1 and 6–5 | 2–1 and 5–4 |
| other end | 2–3 and 6–7 | 2–3 and 5–6 |

The answer to the question is yes: 2-1 together with 5-4, and 2-3 together with 5-6. KiCad pads 4-5-6 are C&K
terminals 5-6-7 (pad 4 sits opposite pad 1). Pole B can therefore be wired in parallel with pole A.

**Which way the lever points for each position is not stated.** The drawing says "Shown in position" with the letter
missing. Check with a meter on the first part before fixing the TXU / LSF silkscreen.

**Break-before-make.** Not stated in the datasheet. DigiKey lists "Contact Timing: Not Specified". Keep the 10 k
pull-downs on both enables, which make the design safe either way.

**Contacts and ratings**, quoted from the specification block:
- "CONTACTS: Copper alloy, silver plated." "TERMINALS: Brass, silver plated"
- "CONTACT RATING: 6 VDC @ 0.3A"
- "CONTACT RESISTANCE: 70 mΩ max."
- "ELECTRICAL LIFE: 5,000 make-and-break cycles"
- No minimum current or dry-circuit rating is given.

**The "Q" option.** This datasheet copy has no ordering-code key, so what "Q" stands for could not be confirmed.
The only contact material it names for the series is silver plate.

**Gold variant.** None found. The datasheet does not mention gold for any JS part. One distributor listing
reportedly describes the gull-wing JS202011SCQN as gold; that contradicts the datasheet, was not confirmed, and
that part does not fit the footprint anyway.

Consequence: the switch carries about 0.3 mA at 3.3 V into a 10 k load, a dry circuit on silver contacts with no
rated minimum. Wiring pole B in parallel is worth doing.

**Footprint** (unchanged from v0.3): the KiCad footprint (6 pads 1.0 × 1.6 mm, x = −2.5 / 0 / +2.5, y = ±1.2 mm)
matches the recommended layout (pitch 2.5, pad width 1.0, 0.8 gap between rows, 4 overall). Not drop-in:
JS202011SCQN, SHOU HAN MST22D18G2 and Hroparts K3-2235S (gull-wing, rows 3.0–4.1 mm apart); JS202011JAQN
(right-angle, needs two extra Ø0.9 mm holes).

## TVS (D3): SMF5.0A datasheet figures

Littelfuse SMF series datasheet, revised 06/07/17, row SMF5.0A:

| Parameter | Value |
|---|---|
| Reverse stand-off voltage VR | 5.0 V |
| Breakdown voltage VBR at IT = 10 mA | 6.40 V min, 7.00 V max |
| Maximum clamping voltage VC at Ipp | 9.2 V at 21.7 A |
| Maximum reverse leakage IR at VR | 400 µA |
| Peak pulse power | 200 W, 10/1000 µs waveform |

Also stated: "Typical failure mode due to exceeding maximum ratings is a short circuit condition".

Two things follow. The 400 µA maximum leakage at 5 V is larger than the 227 µA drawn by the 22 k bleed, so the TVS
can be the main load on a 5 V target's VREF. And breakdown starts at 6.4 V with clamping up to 9.2 V, which
confirms the limit already written in `io4.md`: the TVS does not keep the chips under 6.5 V.

## Cost per board

### Parts only (LCSC prices, 2026-12-03)

| | 5 boards | 50 boards |
|---|---|---|
| U1 TXU0204PWR | 0.8714 | 0.6763 |
| U3 TLV3012BIDBVR | 2.0443 | 1.6292 |
| U2, D1, D2, D3, SW1 | 2.0648 | 1.5219 |
| Passives, LED, headers | 0.2193 | 0.2193 |
| **Per board, TXU0204 variant** | **$5.20** | **$4.05** |
| Per board, TXU0304 variant | $4.97 | $3.85 |
| Actual basket with minimum order quantities (TXU0204) | $31.35 ($6.27 per board) | $203.50 ($4.07 per board) |

The basket line buys full minimum quantities (100 of each resistor value, 20 diodes, LEDs and headers).

### JLCPCB PCB + assembly: estimate, 2026-12-03

**This is an estimate, not a quote.** Fees are from the JLCPCB assembly FAQ read on 2026-12-03 (setup $8, stencil
$1.50, $3 per extended part type, $0.0017 per SMT joint). Part prices are assumed equal to LCSC, which JLC does not
guarantee. The bare PCB price is the ~$2 for 5 pieces from `plan.md`, not re-quoted for the 48 × 26 mm board; the
50-piece PCB price is a guess. SMT on one side, headers soldered by hand, C8 not fitted, 134 SMT joints per board.

| | 5 boards | 50 boards |
|---|---|---|
| PCB, 48 × 26 mm, 2 layers | ~2 | ~10 (guess) |
| Setup + stencil | 9.50 | 9.50 |
| Extended part fees, 12 × $3 | 36.00 | 36.00 |
| SMT joints | 1.14 | 11.39 |
| SMT parts (TXU0204 variant) | ~25.6 | ~197.9 |
| Headers, bought separately | 0.89 | 4.43 |
| **Total, estimate** | **~$75 (~$15 per board)** | **~$269 (~$5.4 per board)** |

At 5 boards, fixed fees are 61 % of the bill; hand-soldering 5 boards from an LCSC basket costs about $33 with the
PCBs. Four of the twelve extended fees ($12) come from passives: RN2, RN3, R13, R14. If the UNI-ROYAL 160 k comes
back in stock, its "preferred extended" status may waive one fee on economic assembly (not verified).

## Risks

| Risk | Detail | Mitigation |
|---|---|---|
| TLV3012B: single source, low stock, 40 % of the parts cost | 1,049 at LCSC, 3,804 at DigiKey, no second source in stock. | Buy for the whole run at once. |
| Single-source switch | JS202011JCQN is the only part found for this land pattern. LCSC 1,846, DigiKey 12,825. | Buy spares, or redraw for the gull-wing family before layout is frozen. |
| Switch contacts on a dry circuit | Silver plate, no minimum load rating, no gold version, contact timing unspecified. | Parallel pole B; keep the pull-downs. |
| Lever direction unknown | The drawing does not say which end is which position. | Check with a meter before final silkscreen. |
| Schottky leakage not guaranteed hot | BAT54T1G: 0.05 µA typical at 5 V, 60 °C, but no maximum specified at that point. | Fit the onsemi part only; measure warm; fall back to MMSD701T1G. |
| Other single-source TI silicon | U1, D2 have no verified second source; U2 has one (Diodes). 26-week lead times at DigiKey. | Order ICs for the whole run. Verify the Nexperia NXU pinout. |
| 160 k: usual part out of stock | UNI-ROYAL C22813 at 0; the BOM uses YAGEO C137793 (17,300). | Check both on the order day. |
| 100 nF basic part low at LCSC | C14663 shows 4,100 at LCSC; JLC's assembly stock was not readable. | If JLC flags a shortage, swap to C1591 (extended, +$3). |
| Low TXU0204 stock | 1,551 at LCSC, 54,574 at DigiKey. | Check on the order day. |
| TVS leakage | Up to 400 µA at 5 V, more than the bleed resistor. | Accept, or note it in the user documentation. |
| Extended fees | 12 lines, $36 per order. | Hand-fit some passives, or accept. |
| NRND / obsolete | None found among the parts whose lifecycle was checked (5 TI parts and the switch). | — |

Closed since v0.3: the TVS footprint is now `D_SOD-123F`, and the LED is a 2 V yellow-green type.

## Not verified

- **JLCPCB assembly-library stock and JLC part prices.** The `jlcpcb.com/partdetail` pages returned the library
  type but no stock or price. One attempt to query JLCPCB's parts-search backend directly was refused by the
  tool's permission system and was not retried.
- **JLC basic/extended type** was read on the JLCPCB page for U1 (both), U2, D2, D3, SW1, the 4.7 k array, 220 Ω
  and 100 nF. For every part new in v0.4 and the remaining resistors, LED and headers it comes only from the
  third-party mirror `jlcsearch.tscircuit.com` (data stamped 2026-11-01 to 2026-12-02). The mirror agreed with the
  JLCPCB page on every part read both ways.
- **LCSC stock and prices** were read from the JSON that LCSC's own product page loads
  (`wmsc.lcsc.com/ftps/wm/product/detail`), because the HTML page shows neither to a text fetch.
- **Switch**: current Littelfuse datasheet (403), meaning of "Q", contact timing, lever direction per position,
  minimum load.
- **Schottky maximum leakage at 60 °C**: not in any datasheet opened; the worst-case figures above are scaled from
  typical curves.
- **TLV3012B datasheet** was not opened here; pinout and thresholds are taken from `io4.md`.
- **Mouser**: search page timed out, nothing taken from Mouser.
- **TI.com stock and prices**: lifecycle only; inventory needs a login. TLV3012BIDBVR "Active" comes from a search
  result of the TI page and from DigiKey.
- **Nexperia NXU0204PW / NXU0304PW pinout**: site returned 403, Farnell copy timed out.
- **Lifecycle of passives, LED, diodes, headers**: not checked individually.
- **LED, header, array and TVS-alternate datasheets** were not opened; values quoted are LCSC listing data.
- **JLC minimum board size for assembly**, economic-versus-standard eligibility, and the PCB price: not checked.

## Sources (all read 2026-12-03)

- LCSC product pages, `https://www.lcsc.com/product-detail/<LCSC number>.html`, for every LCSC number above, e.g.
  <https://www.lcsc.com/product-detail/C20345924.html>, <https://www.lcsc.com/product-detail/C152458.html>
- JLCPCB part pages, `https://jlcpcb.com/partdetail/<LCSC number>`, e.g. <https://jlcpcb.com/partdetail/C4363888>
- JLCPCB assembly fees: <https://jlcpcb.com/help/article/pcb-assembly-faqs>
- Third-party JLC library mirror: <https://jlcsearch.tscircuit.com/api/search?q=C20345924>
- TI lifecycle: <https://www.ti.com/product/TXU0204/part-details/TXU0204PWR>,
  <https://www.ti.com/product/TXU0304/part-details/TXU0304PWR>,
  <https://www.ti.com/product/LSF0204/part-details/LSF0204PWR>,
  <https://www.ti.com/product/TPD4E1U06/part-details/TPD4E1U06DBVR>,
  <https://www.ti.com/product/TLV3012B/part-details/TLV3012BIDBVR> (search result only)
- DigiKey: <https://www.digikey.com/en/products/detail/texas-instruments/TXU0204PWR/14641466>,
  <https://www.digikey.com/en/products/detail/texas-instruments/TXU0304PWR/14641423>,
  <https://www.digikey.com/en/products/detail/texas-instruments/LSF0204PWR/5056060>,
  <https://www.digikey.com/en/products/detail/texas-instruments/TLV3012BIDBVR/19236305>,
  <https://www.digikey.com/en/products/detail/texas-instruments/TPD4E1U06DBVR/3929533>,
  <https://www.digikey.com/en/products/detail/c-k/JS202011JCQN/6137637>,
  <https://www.digikey.co.uk/en/products/detail/nexperia-usa-inc/NXU0204PWJ/25021317>
- Datasheets, LCSC-hosted copies, `https://datasheet.lcsc.com/datasheet/pdf/<hash>.pdf?productCode=<LCSC number>`
  as linked from each product page: C&K JS series (C221665,
  <https://datasheet.lcsc.com/datasheet/pdf/facc684708fd3febef29363c3f43748d.pdf?productCode=C221665>),
  Littelfuse SMF (C151296), onsemi BAT54T1G (C152458), onsemi MMSD301T1/MMSD701T1 (C154790),
  Vishay BAT42W/BAT43W (C917491), Diodes BAT46W (C83152), SHOU HAN MST22D18G2 (C2906280),
  Hroparts K3-2235S (C223858)
- Diodes LSF0204 datasheet: <https://www.diodes.com/datasheet/download/LSF0204.pdf>
