# Fabrication: from the KiCad files to a JLCPCB order

Target: JLCPCB, 2 layers, FR-4 1.6 mm, 1 oz, purple mask, ENIG, IO-4 v0.4 = 56 × 26 mm (rounded corners, 2.2 mm keyring hole), parts on the
top side only.
Written 2026-12-03 (updated the same day for IO-4 v0.4). On 2026-12-04 `export_fab.sh hardware/io4` ran on the real
schematic and routed board (`hardware/io4/io4.kicad_sch/.kicad_pcb`, see [`layout-io4.md`](layout-io4.md)): all checks
passed and every output was written.
What could not be verified is listed [at the end](#not-verified).

| File | Role |
|---|---|
| `hardware/io4/nets.json` | Golden netlist of IO-4 v0.4: 47 footprints (40 components + 7 test pads; value, footprint, pads), 33 nets, 8 no-connect pads |
| `hardware/tools/gen_golden.py` | Rebuilds `nets.json` from the mock-up board and cross-checks it against `docs/io4.md` |
| `hardware/tools/check_netlist.py` | Compares a schematic netlist or a board with `nets.json` |
| `hardware/tools/selftest.py` | Proves the checker: mock-up passes, corrupted copies fail |
| `hardware/tools/export_fab.sh` | The one command: ERC, DRC, netlist checks, Gerbers, drill, CPL, BOM, PDF, renders, STEP |
| `hardware/tools/jlc_files.py`, `kicad-env.sh` | Helpers of the above (CPL/BOM conversion, zip; KiCad through nix) |
| `hardware/fab/jlcpcb.kicad_dru` | JLCPCB limits as KiCad custom design rules |
| `hardware/fab/cpl_rotations.csv` | Rotation offsets applied to the CPL |
| `hardware/fab/out/` | Outputs (git-ignored) |

## 1. Running the tools

KiCad 10 comes from nix, exactly as in `hardware/gen/build.sh`; nothing to install. There is no `python3` on
PATH: `kicad-env.sh` defines `py`.

```sh
# everything, for the real board (stops before exporting if a check fails)
hardware/tools/export_fab.sh hardware/io4
hardware/tools/export_fab.sh --pick U1=TXU0304PWR hardware/io4     # BOM for the TXU0304 variant

# the mock-up: unrouted, so DRC fails; --mockup exports anyway and tags every output NOT FOR FABRICATION
hardware/tools/export_fab.sh --mockup --golden hardware/io4/nets.json --bom hardware/io4/bom.csv \
    hardware/boards/lk-io4.kicad_pcb

# netlist check alone
source hardware/tools/kicad-env.sh
py hardware/tools/check_netlist.py hardware/io4/nets.json hardware/io4/io4.kicad_sch     # exports the netlist itself
py hardware/tools/check_netlist.py hardware/io4/nets.json hardware/io4/io4.kicad_pcb
"$KICAD_CLI" sch export netlist --format kicadxml -o /tmp/io4.xml hardware/io4/io4.kicad_sch
py hardware/tools/check_netlist.py hardware/io4/nets.json /tmp/io4.xml                   # same, by hand

py hardware/tools/gen_golden.py --check     # nets.json still matches the mock-up board and the doc cross-check
py hardware/tools/selftest.py /tmp/lk-selftest
```

### What `export_fab.sh` does

1. **ERC** on `NAME.kicad_sch` (errors fail, warnings are listed; `--strict` makes warnings fail), then the
   schematic netlist against `BOARD_DIR/nets.json`.
2. **Design rules**: `NAME.kicad_dru` must exist next to the board and be identical to
   `hardware/fab/jlcpcb.kicad_dru` (KiCad only loads rules from that place). Once:
   `cp hardware/fab/jlcpcb.kicad_dru hardware/io4/io4.kicad_dru`.
3. **DRC** with zones refilled and schematic parity; any error, any unrouted connection, any parity issue fails.
   Then the board against `nets.json`.
4. If anything failed: nothing is exported, exit code 1. With `--mockup` the export continues, files are named
   `NAME-MOCKUP-*`, and `NOT-FOR-FABRICATION.txt` (also inside the zip) lists the failed checks; exit code stays 1.
5. **Gerbers** (F/B copper, paste, silk, mask, Edge.Cuts; Protel extensions, soldermask subtracted from silk, zone
   fills checked) and **Excellon drill** (mm, decimal, absolute origin, PTH and NPTH separate, alternate oval mode),
   zipped flat as `NAME-gerbers.zip`. These are the settings of JLCPCB's KiCad guide
   (<https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-8>, read 2026-12-03); X2
   attributes are left on (the guide does not mention them). An empty NPTH file is left out of the zip.
6. **CPL** `NAME-cpl.csv`: KiCad position file (SMD only, DNP excluded, mm) with the columns JLCPCB asks for
   (`Designator, Mid X, Mid Y, Layer, Rotation`) and the offsets of `cpl_rotations.csv` applied; every changed
   rotation is printed. `--raw-rotations` keeps KiCad's angles, `--with-tht` adds the through-hole headers.
7. **BOM** `NAME-bom.csv` (`Comment, Designator, Footprint, LCSC Part #`) from `BOARD_DIR/bom.csv`
   (columns `Ref, Qty, Value, Footprint, Manufacturer, MPN, LCSC, JLC_type, Alt_MPN, Notes`). No `bom.csv`: a
   message, no BOM, the rest is still produced. A reference on several lines is a build variant (U1): one line is
   kept, the first unless `--pick U1=<MPN>`. Through-hole parts (headers) are left out and listed; extended parts
   are counted. `bom.csv` is compared with the board designator by designator, and each difference is printed as
   `BOM MISMATCH`: a part on the board but not in `bom.csv` (fix: add it, or mark it Do Not Populate in KiCad,
   e.g. the optional 1 nF), a line of `bom.csv` whose designator is not on the board, a value or footprint that is
   not the board's (a BOM written for another revision shows up here: designators are renumbered by placement),
   a line without LCSC number. With any mismatch, or an empty/unreadable `bom.csv` (`BOM ERROR`), Gerbers and CPL
   are still written, the BOM goes to `reports/NAME-bom-REJECTED.csv` and the run exits 1.
8. **Schematic PDF, renders (top, bottom, 3D), STEP** (`--no-3d` skips the slow ones).

Outputs go to `hardware/fab/out/NAME/` (`--out DIR` to change), reports (ERC, DRC, netlist checks, drill maps,
KiCad position file) to `reports/` below it.

### The golden netlist

`nets.json` is generated, not typed: `gen_golden.py` loads the mock-up board with pcbnew and writes every
`REF.PAD` per net, plus value, footprint and pad list per component. It then replays `docs/io4.md` against the
board and stores every disagreement under `doc_mismatches`.

`docs/io4.md` (v0.4) names parts by function, the board numbers them by placement, and `bom.csv` follows the
board. The cross-check therefore never relies on a resistor's designator: "one 22 k between VREF and GND" is
satisfied by whichever board part has that value between those nets, each board part may serve one statement
only, and at the end every board component and every board pad must be covered by a statement. For the parts the
doc does name, the mapping is explicit in the script and written to `nets.json` (`"doc"` field):

| `io4.md` | Board, `nets.json`, `bom.csv` | Part |
|---|---|---|
| D1 | D2 | TPD4E1U06 ESD array |
| D2 | D3 | SMF5.0A TVS on VREF (`D_SOD-123F`) |
| D3 | D1 | BAT54 Schottky, anode VREF, cathode PU_T (`D_SOD-123`) |
| RN2 | RN4 | 4 × 4k7 target pull-ups |
| RN4 | RN2 | 4 × 100 Ω, TXU host side |
| RN1, RN3 | RN1, RN3 | 4 × 4k7 host pull-ups, 4 × 33 Ω LSF target side |
| LED | LED1 | |

**Use the board's designators in the schematic.** Result on 2026-12-03 (board of 23:33, 47 footprints, 33 nets):

- **Connectivity: no disagreement** over 57 statements: crossed channels 2/3 on both chips and through both series
  arrays, comparator dividers (100 k / 100 k, 160 k / 100 k, 3M3, optional 1 nF), D1 direction, pull-ups on PU_T,
  switch pole A, pole B unconnected, seven test pads, counts (47 = 40 + 7, 33 nets).
- **Footprints: no disagreement** (the v0.3 TVS mismatch is gone: `D_SOD-123F` on both sides).
- **One value label**: SW1 is `MODE TXU | LSF` on the board, `JS202011JCQN` in the doc; both are accepted.
- The doc's spellings are accepted as alternatives (`value_accept`): `22` for `22R`, `4k7` for `4x4k7 target PU`,
  `TXU0204PWR`/`TXU0304PWR`, `TPD4E1U06DBVR`...; `4k7` = `4.7k` = `4700`, `100n` = `100nF` = `0.1uF`, `3M3` = `3.3M`.
  J1, J2, LED1 and TP1–TP7 have descriptive labels only: their value is not compared.
- The doc does not say where the six 100 nF go; the statement only requires one pad on GND.

How the checker compares:

- Nets are matched by the pads they connect, not by name. A renamed net is a NOTE (`--strict-names`: an error).
- Errors: missing/extra component, value, footprint (library nickname ignored), DNP, pad missing from the symbol,
  pad on the wrong net, unconnected pad, two golden nets shorted, missing net, extra net, single-pad net, pad of
  an unknown component on a known net, no-connect pad that is connected.
- The eight NC pads (U1.6, U1.9, U2.6, U2.9, D2.5, SW1.4, SW1.5, SW1.6) may be absent from the symbol or carry a
  no-connect flag. Wiring SW1 pole B later (planned once the C&K pinout is checked) needs a new golden.
- TP1–TP7 are part of the golden and checked like any part. Further references matching `ignore_refs` (`TPn`,
  `FIDn`, `Hn`, `MHn`, `LOGOn`, `Gn`) are allowed and listed as NOTE: extra test points `TP8`..., fiducials
  `FID1`..., holes `H1`...
- Exit code 0 = identical, 1 = differences, 2 = unreadable input.

If the design changes on purpose, change `io4()` in `hardware/gen/mockup.py`, run `hardware/gen/build.sh`, then
`py hardware/tools/gen_golden.py` and review the diff of `nets.json` (one net per line). The connection statements
in `gen_golden.py` must be updated together with `docs/io4.md`.

## 2. Design rules (`hardware/fab/jlcpcb.kicad_dru`)

Source of every value: <https://jlcpcb.com/capabilities/pcb-capabilities>, read on 2026-12-03 (the page has no
revision date). It was read through an automated fetch tool, twice, with matching results; nobody compared the
numbers with the page by eye. Re-read it before ordering.

| Rule | Value | Row of the page |
|---|---|---|
| Track width / spacing | ≥ 0.10 / 0.10 mm | Min. track width and spacing (1 oz, 1–2 layers) |
| Pad to pad, different nets | ≥ 0.15 mm | SMD pad-to-pad clearance |
| Copper to board edge | ≥ 0.2 mm | Routed: copper clearance from routed board edges |
| Plated hole | 0.15 – 6.3 mm | Drill Diameter, 2-layer |
| Non-plated hole | ≥ 0.5 mm | Min. Non-plated holes |
| Via hole / diameter | ≥ 0.15 / 0.25 mm | Min. Via hole size/diameter |
| Via at standard price (warning) | hole ≥ 0.3, diameter ≥ 0.45 mm | same row, remark "will cost more" |
| PTH pad annular ring | ≥ 0.18 mm (0.25 recommended) | PTH annular ring, 2-layer 1 oz |
| Hole to hole | ≥ 0.45 mm (via to via 0.2 mm) | Pad / Via Hole-to-Hole Spacing |
| Hole to copper of another net | via 0.2, PTH 0.28 (0.35 recommended), NPTH 0.2 mm | via / PTH / NPTH to track |
| Silk text height / stroke | ≥ 1.0 mm / ≥ 0.15 mm | Legend: Minimum text height, Minimum Line Width |
| Silk to pad | ≥ 0.15 mm | Legend: Pad To Silkscreen |

Not expressible as custom rules, check by hand: solder mask bridge ≥ 0.10 mm (green; 0.13 mm for other colours, set for IO-4 in purple; Board
Setup → Solder Mask/Paste → minimum web width), silk graphic line width ≥ 0.15 mm, plated slot ≥ 0.5 mm wide.
"Hole to copper" is my reading of the page's via/PTH/NPTH-to-track figures as hole wall to copper.

Tested on a copy of the mock-up with deliberate faults: track 0.08 mm, spacing 0.055 mm, copper 0.045 mm from the
edge, via 0.1/0.2 mm, via holes 0.13 mm apart were reported as errors, a 0.2/0.4 mm via as a warning. The rules for
pad-to-pad, annular ring, hole-to-copper, NPTH and silk-to-pad load without error but were not triggered by a test.

The values above are limits. Draw IO-4 well inside them: tracks 0.2–0.25 mm (0.4 mm or more for 3V3, VREF and
GND stubs), spacing ≥ 0.2 mm, vias 0.3 / 0.6 mm, copper ≥ 0.3 mm from the edge.

## 3. Ordering at JLCPCB

Upload `io4-gerbers.zip`. The option names below are from memory of the order form, not re-read on 2026-12-03:
match them by meaning.

| Option | Choice | Why |
|---|---|---|
| Base material / layers | FR-4, 2 | |
| Dimensions | 56 × 26 mm (check what the upload detects) | must match Edge.Cuts |
| Quantity | 5 | plan: 5 PCBs, some with TXU0204, some with TXU0304 |
| Delivery format | Single PCB | no panel |
| Thickness | 1.6 mm | |
| Colour / silkscreen | Purple / white | the look; mask bridge 0.13 mm, TSSOP gaps are 0.20 mm. May cost more or ship later than green: check the quote |
| Surface finish | ENIG | the exposed-copper logos come out gold, flat pads. Extra cost over HASL; HASL works too (silver logos) |
| Outer copper weight | 1 oz | |
| Via covering | Tented | set the vias tented in the board too |
| Min via hole / diameter | default (0.3 mm class) | keep vias ≥ 0.3 / 0.45 mm to avoid the surcharge |
| Board outline tolerance | ±0.2 mm (regular) | |
| Mark on PCB | "Remove mark" if free, otherwise "specify position" with a `JLCJLCJLCJLC` text under a header | keeps the order number off the silk labels |
| Electrical test | Flying probe, fully tested | |
| Gold fingers, castellated holes, edge plating | No | |
| Confirm production file | Yes for the first order | catches a wrong layer mapping |

Assembly (optional: every part is hand-solderable):

| Option | Choice |
|---|---|
| PCBA type / side | Economic, top side |
| Quantity | 2 or 5 |
| Tooling holes | Added by customer if two were placed, otherwise added by JLCPCB (check where they land) |
| Confirm parts placement | Yes: the only reliable check of the rotations |
| Files | `io4-bom.csv`, `io4-cpl.csv` |

One order = one U1 variant (`--pick`). The headers J1/J2 are through-hole and left out by default: solder them by
hand, pins up. `export_fab.sh` counts the extended part types of `bom.csv` (one loading fee each): the ICs, diodes,
switch and LED are likely to cost more in fees than in parts for 5 boards. Hand assembly of those, JLC for the
0603 parts and arrays, is the cheap split. On 2026-12-03 the v0.4 `bom.csv` (23:36) matched the v0.4 board with no
`BOM MISMATCH`; the earlier v0.3 file, run against the same board, was rejected with one line per wrong part.

## 4. Rotations to check in the CPL

KiCad and JLCPCB do not share the zero orientation of several packages. `export_fab.sh` adds the offsets of
`hardware/fab/cpl_rotations.csv` (community table of JLCKicadTools, commit 50ab537 of 2024-09-11; not from JLCPCB)
and prints each change. The right offset depends on the LCSC part chosen, so **check every line below in
JLCPCB's placement preview** (pin-1 dot of the part on the pin-1 mark of the silk) and fix the CPL or the table.

| Parts | Footprint | Offset applied | Check in the preview |
|---|---|---|---|
| U1, U2 | TSSOP-14 | +270° | pin 1 towards the host side, as the silk mark; both chips same way |
| U3, D2 | SOT-23-6 | −90° | pin 1 dot; **least certain**: the same table said 180° in older revisions |
| D3 (TVS) | SOD-123F | 0° | cathode bar on the VREF pad (pad 1), not on GND |
| D1 (BAT54) | SOD-123 | 0° | cathode bar on the PU_T pad (pad 1), anode on VREF; reversed, the target pull-ups are dead |
| RN1–RN4 | R_Array_Convex_4x0603 | +90° | long axis along the four pads; a 90° error is obvious, 180° is harmless |
| LED1 | LED 0603 | 0° | cathode mark on the GND pad (pad 1) |
| SW1 | JS202011JCQN | 0° | body centred on the six pads, actuator free; the part is symmetric, a 180° placement changes nothing |
| R, C 0603 | | 0° | nothing |

A 180° error on U1/U2/U3 or the TVS puts supply pins on signal pins or shorts VREF: it is the one mistake here that destroys parts.

## 5. Layout checklist (hand-drawn board)

Schematic and footprints
- [ ] Designators as in `nets.json` (board numbering, not the functional names of `io4.md`: table in section 1):
      R1–R17, C1–C9, RN1–RN4, U1–U3, D1–D3, LED1, SW1, J1, J2, TP1–TP7; extra parts named `TP8`..., `FIDn`, `Hn`.
- [ ] SW1 footprint and pole/position mapping compared with the C&K drawing (not verified, see `io4.md`); pole B
      (pads 4, 5, 6) left unconnected with no-connect flags; U1/U2 pins 6 and 9 and D2 pin 5 flagged too.
- [ ] C8 (optional 1 nF on VSENSE) marked Do Not Populate if it is not to be fitted, so that it leaves the CPL.
- [ ] `check_netlist.py` passes on the schematic before layout starts, and on the board before ordering.

Decoupling and placement
- [ ] One 100 nF per supply pin, on the same side, within ~2 mm of the pin, track pin → capacitor → via, not
      pin → via → capacitor. From the nets of the golden: 3V3 has four 100 nF (C1, C3, C6, C9) for J1.6, U1.1
      (VCCA), U2.14 (Vref_B), U3.6 (V+); VREF has C4 for U1.14 (VCCB); VA has C5 at U2.1 with R1/R2 next to it.
      Which 3V3 capacitor serves which pin is a placement choice: the doc does not say.
- [ ] Bulk: C2 (1 µF) at the 3V3 pin of J1; C7 (1 µF) on VREF after R9, next to D3.
- [ ] Each capacitor's GND pad has its own via to the bottom pour, next to the pad.
- [ ] R9 (22 Ω), then D3 (TVS) and C7, directly at J2.6, before VREF goes anywhere else; D3's GND pad straight
      into the pour with a via. D2 (ESD) between J2 and everything else on S1–S4, short GND return.
- [ ] Series parts close to the chip they protect: R5–R8 (220 Ω) at U1's B pins, RN2 (100 Ω) at U1's A pins,
      RN3 (33 Ω) at U2's B pins. RN1 and RN4 (pull-ups) need no special care; D1 next to RN4.
- [ ] Comparator: VSENSE (R11, R12, R13, C8) and VTH (R14, R15) are 50–100 kΩ nodes. Keep them a few millimetres
      long, the resistors against U3 pins 3, 4, 5, away from S1–S4 and from EN_RAW; GND pour around and under
      them; nothing else on REF (U3.5) than R14.
- [ ] R3, R4 (10 k pull-downs) near U1.8 and U2.8, not near the switch: the pins stay defined if the switch
      track is cut.

Ground
- [ ] Bottom layer: solid GND pour, as few tracks as possible; no slot cut across the path under S1–S4.
- [ ] Top layer: GND pour in the free areas, stitched to the bottom every ~5–8 mm and at each end of any long
      island; remove isolated copper islands (zone setting).
- [ ] GND via beside pin 7 of U1 and U2, pin 2 of U3 and D2, and at pin 5 of both headers.
- [ ] Thermal reliefs on the header GND pins (hand soldering); check the "starved thermal" DRC message: the
      mock-up has two (D2.2, U3.2).
- [ ] Pour clearance ≥ 0.2 mm; copper ≥ 0.3 mm from the edge.

Slide switch
- [ ] No via, no exposed copper and no silkscreen under the body of SW1 (metal frame, flux trap); tracks under it
      only if covered by mask and not between the pad rows if avoidable.
- [ ] Keep-out for the actuator travel and for a fingertip: nothing taller than the switch within ~3 mm of the
      actuator side; the 8.5 mm tall headers must not block it.
- [ ] If the C&K drawing shows locating pegs for this suffix, add the NPTH holes (the KiCad footprint has none:
      the mock-up's NPTH drill file is empty) and keep copper ≥ 0.2 mm from them.
- [ ] Switch near an edge but ≥ 1 mm inside it, so that pushing it does not lever the pads.

Silkscreen (text height ≥ 1.0 mm, stroke ≥ 0.15 mm; the v0.4 mock-up is at 1.0 mm, its DRC still reports 7 silk
overlaps and 1 silk clipped by the mask: labels need room)
- [ ] Board name `levelkit IO-4`, version and date (`v1.0 2026-xx`), on the top or bottom.
- [ ] Pin-1 marks: a dot or triangle outside the body outline of U1, U2, U3, D2, still visible once the part is
      soldered; `1` at pin 1 of J1 and J2; cathode mark for D1, D3 and LED1.
- [ ] Pin names beside both headers on both sides: `S1 S2 S3 S4 GND 3V3` (host), `S1 S2 S3 S4 GND VREF` (target);
      `HOST` and `TARGET`.
- [ ] Mode labels at each end of the switch travel: `TXU` and `LSF`, matching the real switch positions
      (pole A: 2–1 = TXU, 2–3 = LSF); `VREF` at the LED.
- [ ] Warning: `NO 12 V`, `VREF MAX 5.5 V`, `GND FIRST` (v0.4 limits: a held 12 V or a reversed VREF damages
      the board), ranges `TXU 1.1–5.5 V · LSF 1.3–5.5 V`, "S2/S3 crossed".
- [ ] Tick box for the fitted U1 variant, as `io4.md` asks: `U1: [ ] 0204 [ ] 0304`.
- [ ] Licence and OSHW: licence identifier (as in `LICENSE.md`), project URL; the OSHWA gear logo only together
      with a certification UID once the board is certified, otherwise the words "open hardware".
- [ ] No silk on pads or over vias meant for probing; `--subtract-soldermask` clips it, check what is left is
      readable in the render.
- [ ] Room for JLCPCB's order number if "specify position" is used.

Assembly aids
- [ ] If assembled by JLCPCB: three fiducials (`FID1`–`FID3`, 1 mm copper dot, 2 mm mask opening, no copper or
      silk in the opening), two on a diagonal plus one, asymmetric; two tooling holes if there is room.
- [ ] Test pads TP1–TP7 (1 mm, in the golden): 3V3, VA (1.18 V), GND, OE_TXU, EN_LSF, EN_RAW, VREF, each labelled
      on the silk and reachable with a probe once the headers are fitted; TP GND where a ground clip holds.
      The bring-up (`bringup-io4.md`) needs a scope on VREF and EN_RAW at the same time. No test pad on VSENSE
      or VTH (a probe would shift them).
- [ ] Headers: pin 1 square pad, 2.54 mm grid position chosen with the carrier in mind; board corners rounded.

## 6. Pre-order checklist

- [ ] `hardware/tools/export_fab.sh hardware/io4` ends with "All checks passed" (exit code 0), no `--mockup`.
- [ ] No `NOT-FOR-FABRICATION.txt` in the output directory or in the zip; the zip has 10 or 11 files
      (9 Gerbers, PTH drill, NPTH drill if any).
- [ ] `reports/drc.rpt`: 0 errors, 0 unconnected; every remaining warning read and accepted.
- [ ] `reports/netlist-check-sch.txt` and `-pcb.txt`: PASS; NOTE lines read.
- [ ] JLCPCB capabilities page re-read; `jlcpcb.kicad_dru` still matches it.
- [ ] Zip opened in a Gerber viewer (KiCad GerbView or JLCPCB's preview): outline closed, 56 × 26 mm, drills on the
      pads, silk readable, mask openings on every pad, bottom text mirrored correctly.
- [ ] Render checked: pin-1 marks, labels, switch legend the right way round.
- [ ] 1:1 paper print with the real parts laid on it: switch, TSSOPs, SOD-123 and SOD-123F, headers.
- [ ] Stackup in the board file: 2 layers, 1.6 mm, HAL lead-free; vias tented.
- [ ] No `BOM MISMATCH` line: `bom.csv` is the one of this board revision.
- [ ] `bom.csv`: LCSC numbers re-checked for stock on the day; U1 variant chosen (`--pick`); BOM warnings read.
- [ ] CPL rotations checked in JLCPCB's preview (section 4).
- [ ] Bring-up tests of `bringup-io4.md` done, or the order knowingly placed as a prototype.
- [ ] Version and date on the silk match the git tag; outputs archived with the tag.

## Not verified

- The full pipeline now runs on the real v0.4 board (2026-12-05, KiCad 10.0.8 via nix): ERC 0 errors / 0
  warnings, schematic parity OK, schematic and board netlists PASS against `nets.json`, DRC 0 errors (7
  `lib_footprint_mismatch` warnings on the test pads, local overrides), Gerbers/CPL/BOM/PDF written. The
  ERC-failure and BOM-mismatch paths are exercised by `hardware/tools/selftest.py` and the `--mockup` runs.
- The Gerber zip was not uploaded to JLCPCB; the files were only checked for presence and coordinates.
- Rotation offsets come from a community table and were not checked against JLCPCB's preview.
- JLCPCB order-form option names, fiducial and tooling-hole dimensions, and the "Remove mark" price are from
  memory, not from a page read on 2026-12-03.
- Design-rule values: see section 2 (automated reading of the page, not proof-read by a person).
- LCSC numbers, stock and part choices in `bom.csv` were not checked by these tools; re-check on the order day.
