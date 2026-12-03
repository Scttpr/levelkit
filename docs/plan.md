# levelkit: plan

Small, cheap level-shifter boards ("bricks") for a Raspberry Pi Pico 2, made for hardware hacking and repair on
unknown boards (clips and loose wires). Decided on 2026-12-02, revised 2026-12-03 after the technical review
([`review-2026-12-03.md`](review-2026-12-03.md)). Replaces `archive/v0.3/`.

## Principles

| Topic | Decision |
|---|---|
| Use case | Hardware hacking/repair: unknown pinouts, mostly 1.8 / 3.3 V, sometimes 5 V |
| Split | **One board per type of signal**, not per protocol. The chip fitted and the firmware choose the protocol. |
| Size | Plain **Pmod 1×6** module, 36 × 19.5 mm, 4 lines. Double width (two sockets) only for 8-line bricks. |
| Host side | Right-angle 1×6 Pmod header (S1–S4, GND, 3V3). **No ID pin** (stock firmwares never read it), so bricks also fit any Pmod host. |
| Target side | Plain Dupont 1×6, same order (S1–S4, GND, VREF). 220 Ω per push-pull line (not on open drain: it would eat the I²C low margin). |
| VREF | Always from the target. Shared "VREF present" block: low-Vth MOSFET → VREF LED lit from 3V3 (works at 1.8 V) and EN/OE of the translator. Without VREF the translator is off, which replaces the ARM switch. |
| Protection | TPD4E1U06 ESD array (fitted) + 220 Ω on push-pull lines. VREF: 22 Ω fuse resistor → 5 V TVS, 100 k bleed to GND. Never apply 12 V for long. |
| Firmware | Stock firmwares, reflashed per task. None matches the pins out of the box: per-brick pin configs and a UF2 build script in `firmware/`. Pico 2 first, Pico 1 fits. |
| Carrier | Sockets A = GP2–5, B = GP6–9, C = GP16–19; spare GP20/21; VBUS/GND socket kept for POWER (later) |
| Parts | Hand-solderable only (TSSOP-14, SOT-23, 0603), so hand soldering or JLC assembly both work |
| Tools | Hand-drawn KiCad schematics + shared design blocks, manual layout, netlist checker, one build command |
| Order | Each board as its own design, all in one order (~$2 per 5 copies per design) |

## Signal types → boards (full map)

| # | Signal type | Protocols | Board | Firmware |
|---|---|---|---|---|
| 1 | Push-pull, fixed direction | UART, SPI flash, JTAG, AVR ISP, I²S, Wiegand | **IO-4, TXU population** (TXU0204 UART, TXU0304 SPI/JTAG/ISP, TXU0104 4 outputs) | debugprobe (UART), pico-uart-bridge, pico-serprog, dirtyJtag |
| 2 | Bidirectional, Pico sets the direction | SWD, eMMC/SD 1-bit, quad SPI, MDIO, PIC ICSP (LV) | **SWD-4** (2 × LXC1T45 + LVC1G07), later **DIR-8** (LXC8T245) | debugprobe `PROBE_IO_OEN`, custom PIO |
| 3 | Open drain, and 4-line probe | I²C, SMBus/PMBus, 1-Wire, UPDI, SWIM, logic probe | **IO-4, LSF population** (LSF0204) | i2c-tiny-usb, pico-1wire, UPDI, logicanalyzer |
| 4 | Needs a transceiver | CAN, LIN, RS-485, RS-232, K-line | later: one PHY board each (CAN set aside) | can2040, UART firmwares |
| 5 | Unknown pins | JTAG/SWD/UART pin finding | Pico direct (3.3 V) or IO-4 LSF (slow) | blueTag |
| 6 | Power / attack | target supply, current, glitching | later: **POWER**, **GLITCH** | INA219 reader, PicoGlitcher-style |

### Out of scope

Rule: a Pico (150 MHz, PIO) behind a 100–200 Mb/s translator cannot carry multi-gigabit differential links, wide
parallel buses, or non-logic electrical layers. Their **slow side signals** usually can, and that is where the bricks help.

| Kind | Protocols | Why out | Side signals still covered |
|---|---|---|---|
| Gb/s serial links | PCIe, SATA/SAS, USB 3, Thunderbolt | 1.5–16 Gb/s differential, AC-coupled, impedance-controlled; needs an FPGA with transceivers | PCIe SMBus, PERST#/CLKREQ#/WAKE# (IO-4 LSF), slot JTAG (IO-4 TXU); drive/SSD debug UART and JTAG (IO-4 TXU) |
| Video | HDMI/DVI, DisplayPort, MIPI DSI/CSI, LVDS panels | TMDS / D-PHY / LVDS lanes | DDC/EDID and camera CCI (I²C, IO-4 LSF, 5 V DDC included), CEC, HPD |
| Memory buses | DDR/LPDDR, parallel NOR, parallel NAND, eMMC 8-bit HS | too fast and/or 20–40+ lines | DDR SPD EEPROM (I²C), eMMC/SD 1-bit (SWD-4/DIR-8) |
| USB | USB 2.0 HS sniffing, USB-PD | 480 Mb/s needs a dedicated sniffer; PD is BMC on CC with VBUS up to 20 V | USB FS sniffing works on the Pico directly (3.3 V, no brick) |
| Networks | Ethernet PHY, 100BASE-T1, FlexRay, MOST | dedicated PHY and magnetics | MDIO (SWD-4/DIR-8) |
| Industrial / building | 4–20 mA, HART, ARINC 429, DALI, KNX, M-Bus | current loops, ±10 V or bus-powered PHYs | Modbus RTU / Profibus are RS-485 (PHY board) |
| Other | RF / IR, high-voltage programming (12 V PIC/AVR HVPP), logic capture above ~50 MHz | not logic-level, or beyond translator/Pico bandwidth | — |

Idea for later: a **passive breakout** (M.2 / PCIe x1 edge → Dupont 1×6) bringing out SMBus, PERST#, JTAG and 3.3 V
to IO-4, fast lanes left unconnected. No active parts.

## First order (3 designs)

| Board | Size | Notes |
|---|---|---|
| Carrier | 104 × 46 mm | Pico 2 on sockets, Pmod 1×6 sockets C B A + VBUS (for POWER later), RESET button |
| IO-4 | 36 × 19.5 | One PCB, two populations (below). Channels 2 and 3 crossed: S2 = ch3, S3 = ch2. |
| SWD-4 | 36 × 19.5 | debugprobe `PROBE_IO_OEN` (below), target 1.65–5.5 V |

### IO-4 populations

TXU0104/0204/0304 and LSF0204 have the same PW (TSSOP-14) pinout: pin 1 supply/ref A, A1–A4 2–5, NC 6, GND 7,
OE/EN active high 8, NC 9, B4–B1 10–13, pin 14 supply/ref B. A = host, B = target.

| Part | TXU population | LSF population |
|---|---|---|
| Chip | TXU0204 (UART: out, in, out, in after the crossing) / TXU0304 (SPI, JTAG, ISP: out, out, out, in) / TXU0104 (4 out) | LSF0204 |
| Pin 1 | 0 Ω to 3V3 (VCCA) | Vref_A ≈ 1.18 V: 18 k / 10 k from 3V3 |
| Pin 14 | 0 Ω to VREF (VCCB) | 0 Ω to 3V3 (Vref_B; 200 k is inside the LSF0204) |
| Pin 8 | OE ← "VREF present" | EN ← "VREF present" (sharp edge: EN wants ≤ 10 ns/V) |
| Series, target side | 220 Ω | 0 Ω |
| Pull-ups host (4 × 10 k array) | not fitted | fitted |
| Pull-ups target (4 × 4k7, PU jumper) | not fitted | fitted |
| Target range | 1.1–5.5 V | ~1.5–5 V (both sides pulled above Vref_A, SLVA675B §5.7) |

The crossing makes a hardware UART fit any socket (RP2350 UART pairs are TX even / RX odd GPIO: GP4/5 on A,
GP8/9 on B, GP16/17 on C).

### SWD-4 (debugprobe `PROBE_IO_OEN`)

| Pmod | GPIO (A) | debugprobe define | Circuit |
|---|---|---|---|
| S1 | GP2 | `PROBE_PIN_SWDIOEN` | DIR of the SWDIO LXC; 100 k pull-up to 3V3 (idle = read) |
| S2 | GP3 | `PROBE_PIN_SWCLK` | LXC1T45, A = Pico, DIR tied to VCCA (A→B) |
| S3 | GP4 | `PROBE_PIN_SWDIO` and `PROBE_PIN_SWDI` | LXC1T45 mounted backwards: A = target (VCCA = VREF), B = Pico. DIR high = read = OEn high, no inverter |
| S4 | GP5 | `PROBE_PIN_RESET` | SN74LVC1G07 powered from VREF, 10 k pull-up to 3V3 on the Pico side |

Target labels: S1 nc, S2 SWCLK, S3 SWDIO (100 k pull-up to VREF), S4 nRST. debugprobe's CDC UART moves to another
socket (IO-4 TXU0204).

Set aside for later: CAN, POWER. Second order: 8-line probe, DIR-8 (eMMC, quad SPI), full JTAG (nRESET, nTRST on
GP20/21), RS-485 / LIN / K-line / RS-232 / CAN, POWER, GLITCH.

## What the 3D mock-ups changed or revealed

- **v0.1, 8-line bricks**: two 1×6 rows can't be stacked (bricks are thicker than 2.54 mm), so an 8-line brick is
  **double width, plugged into B + A side by side** (GP2–9 contiguous), not a 2×6 module.
- **v0.1, POWER needs VBUS**: Pmod carries only 3.3 V, so the carrier keeps a VBUS/GND socket next to C.
- **v0.1 → v0.2, ID pin dropped**: the 1×2 (ID, GND) widened every brick to 25 mm for a feature no stock firmware
  uses. Bricks are plain Pmod 1×6 again. Keying relies on the right-angle header and a clear pin-1 mark; a brick
  shifted by one pin would put 3V3 on GND (space the sockets, mark pin 1).
- **OD limit (solved 2026-12-03)**: with Vref_A tied to one of the two rails, the OD brick only handled targets below
  3.3 V. TI allows both sides to be pulled above Vref_A (SLVA675B §5.7: "On either the A-side or B-side, resistors
  can pull up to any voltage between Vref_A and 5 V"; LSF0102 SDLS972B Table 7-2 note 2). Vref_A is fixed at
  ~1.2 V, below both rails, and each side has its own pull-ups: one board covers 1.8, 3.3 and 5 V targets.
  LSF0204 (SLVSCP5H): Vref_A 0.8–4.5 V, Vref_B ≥ Vref_A + 0.8 V, I/O 0–5.5 V, ron 9 Ω at Vref_A = 1.0 V,
  EN VIH 0.8 × Vref_A. Low levels pass cleanly below Vref_A − 0.5 V (≈ 0.7 V, above I²C VOL 0.4 V).
- **"LSF0104" does not exist at TI** (no datasheet anywhere); the 4-bit part is the LSF0204, pin-compatible with
  the TXU0x04, hence the merged IO-4.

## To verify before the real design (VERIFY in the code)

- Bench: IO-4 LSF with 1.8 / 3.3 / 5 V targets, I²C 400 kHz and 1-Wire; lowest usable target with Vref_A = 1.18 V.
- Bench: SWD-4 with `PROBE_PIN_SWDI == PROBE_PIN_SWDIO` in OEN mode (nothing in the code forbids it, untested).
- Pick the low-Vth N-MOSFET for the VREF block (Vgs(th) ≤ 1 V, fully on at 1.5 V; e.g. Si2302-class) and check
  the EN edge on a scope while plugging VREF.
- Pin configs per firmware (debugprobe OEN board file, serprog, dirtyJtag, i2c-tiny-usb, logicanalyzer, blueTag).
  serprog and dirtyJtag use PIO, so any pin order works after a rebuild.
- How plug and socket handedness mate (pin 1 to pin 1) once both boards are drawn.
- Later boards: SN65HVD230 (D), INA219 (SOT-23-8), adjustable LDO choice, PCM13 SP3T pad roles.
