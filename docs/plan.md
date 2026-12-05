# levelkit: plan

Small, cheap level-shifter boards ("bricks") for a Raspberry Pi Pico 2, made for hardware hacking and repair on
unknown boards (clips and loose wires). Decided on 2026-12-02, revised 2026-12-03 after the technical review
([`review-2026-12-03.md`](review-2026-12-03.md)). Replaces `archive/v0.3/`.

## Principles

| Topic | Decision |
|---|---|
| Use case | Hardware hacking/repair: unknown pinouts, mostly 1.8 / 3.3 V, sometimes 5 V |
| Split | **One board per type of signal**, not per protocol. The chip fitted and the firmware choose the protocol. |
| Size | IO-4: 56 × 26 mm, 4 lines (48 mm until 2026-12-05, lengthened for room; the 26 mm along the headers is the carrier pitch). Double width only for 8-line bricks. |
| Host side | **Straight** 1×6 header, pins up (S1–S4, GND, 3V3, Pmod order). **No ID pin** (stock firmwares never read it). How it meets the carrier: decided with the carrier. |
| Target side | Plain Dupont 1×6, same order (S1–S4, GND, VREF). 220 Ω per push-pull line (not on open drain: it would eat the I²C low margin). |
| VREF | Always from the target. "VREF present" detector = TLV3012B comparator on VREF/2 (on ~0.97 V, off ~0.87 V): drives the translator enables and lights the VREF LED from 3V3. Without VREF the translators are off, which replaces the ARM switch. Target pull-ups are fed through a Schottky so live target lines cannot fake VREF. |
| Protection | TPD4E1U06 ESD array; series resistors on every branch (220 Ω TXU target side, 33 Ω LSF target side, 100 Ω TXU host side). VREF: 22 Ω inrush limiter, 5 V TVS, 22 k bleed. VREF max 5.5 V: sustained over-voltage or reversal damages the board. |
| Firmware | Stock firmwares, reflashed per task. None matches the pins out of the box: per-brick pin configs and a UF2 build script in `firmware/`. Pico 2 first, Pico 1 fits. |
| Carrier | Sockets A = GP2–5, B = GP6–9, C = GP16–19; spare GP20/21; VBUS/GND socket kept for POWER (later) |
| Parts | Hand-solderable only (TSSOP-14, SOT-23, 0603), so hand soldering or JLC assembly both work |
| Tools | Hand-drawn KiCad schematics + shared design blocks, manual layout, netlist checker, one build command |
| Order | Each board as its own design, all in one order (~$2 per 5 copies per design) |

## Signal types → boards (full map)

| # | Signal type | Protocols | Board | Firmware |
|---|---|---|---|---|
| 1 | Push-pull, fixed direction | UART, SPI flash, JTAG, AVR ISP, I²S, Wiegand | **IO-4, mode TXU** (TXU0204 UART, TXU0304 SPI/JTAG/ISP, chosen at assembly) | debugprobe (UART, stock), pico-uart-bridge, pico-serprog, dirtyJtag |
| 2 | Bidirectional | SWD, MDIO, slow eMMC/SD 1-bit | **IO-4, mode LSF** (auto-direction); later **DIR-8** (LXC8T245) for fast/quad buses | debugprobe stock (`PROBE_IO_RAW`, SWD ~1 MHz), custom PIO |
| 3 | Open drain, and 4-line probe | I²C, SMBus/PMBus, 1-Wire, UPDI, SWIM, logic probe | **IO-4, mode LSF** (LSF0204) | i2c-tiny-usb, pico-1wire, UPDI, logicanalyzer |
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
| Memory buses | DDR/LPDDR, parallel NOR, parallel NAND, eMMC 8-bit HS | too fast and/or 20–40+ lines | DDR SPD EEPROM (I²C), eMMC/SD 1-bit (IO-4 LSF / DIR-8) |
| USB | USB 2.0 HS sniffing, USB-PD | 480 Mb/s needs a dedicated sniffer; PD is BMC on CC with VBUS up to 20 V | USB FS sniffing works on the Pico directly (3.3 V, no brick) |
| Networks | Ethernet PHY, 100BASE-T1, FlexRay, MOST | dedicated PHY and magnetics | MDIO (IO-4 LSF / DIR-8) |
| Industrial / building | 4–20 mA, HART, ARINC 429, DALI, KNX, M-Bus | current loops, ±10 V or bus-powered PHYs | Modbus RTU / Profibus are RS-485 (PHY board) |
| Other | RF / IR, high-voltage programming (12 V PIC/AVR HVPP), logic capture above ~50 MHz | not logic-level, or beyond translator/Pico bandwidth | — |

Idea for later: a **passive breakout** (M.2 / PCIe x1 edge → Dupont 1×6) bringing out SMBus, PERST#, JTAG and 3.3 V
to IO-4, fast lanes left unconnected. No active parts.

## First order

| Board | Size | Notes |
|---|---|---|
| IO-4 | 56 × 26 mm | TXU0204 or TXU0304 **and** LSF0204 fitted, DPDT switch picks the mode. v0.4 after design review. Full proposal: [`io4.md`](io4.md) |
| Carrier | to redo | Next step: how a pins-up brick meets the Pico (sockets A = GP2–5, B = GP6–9, C = GP16–19 kept) |

Dropped on 2026-12-03: SWD-4 (SWD goes through IO-4 in LSF mode with stock debugprobe). Set aside for later: CAN,
POWER. Second order: 8-line probe, DIR-8 (eMMC, quad SPI), full JTAG (nRESET, nTRST on GP20/21), RS-485 / LIN /
K-line / RS-232 / CAN, POWER, GLITCH.

## What the 3D mock-ups changed or revealed

- **v0.1, 8-line bricks**: two 1×6 rows can't be stacked (bricks are thicker than 2.54 mm), so an 8-line brick is
  **double width, plugged into B + A side by side** (GP2–9 contiguous), not a 2×6 module.
- **v0.1, POWER needs VBUS**: Pmod carries only 3.3 V, so the carrier keeps a VBUS/GND socket next to C.
- **v0.1 → v0.2, ID pin dropped**: the 1×2 (ID, GND) widened every brick to 25 mm for a feature no stock firmware
  uses. Bricks are plain Pmod 1×6 again. A brick
  shifted by one pin would put 3V3 on GND: key it when the carrier is redone.
- **OD limit (solved 2026-12-03)**: with Vref_A tied to one of the two rails, the OD brick only handled targets below
  3.3 V. TI allows both sides to be pulled above Vref_A (SLVA675B §5.7: "On either the A-side or B-side, resistors
  can pull up to any voltage between Vref_A and 5 V"; LSF0102 SDLS972B Table 7-2 note 2). Vref_A is fixed at
  ~1.2 V, below both rails, and each side has its own pull-ups: one board covers 1.8, 3.3 and 5 V targets.
  LSF0204 (SLVSCP5H): Vref_A 0.8–4.5 V, Vref_B ≥ Vref_A + 0.8 V, I/O 0–5.5 V, ron 9 Ω at Vref_A = 1.0 V,
  EN VIH 0.8 × Vref_A. Low levels pass cleanly below Vref_A − 0.5 V (≈ 0.7 V, above I²C VOL 0.4 V).
- **"LSF0104" does not exist at TI** (no datasheet anywhere); the 4-bit part is the LSF0204, pin-compatible with
  the TXU0x04, hence the merged IO-4.

- **v0.2 → v0.3, both chips on one board**: TXU and LSF fitted together with a DPDT mode switch (see `io4.md`);
  straight headers, pins up; the board grows to 44 × 24 mm. SWD-4 dropped.

## To verify before the real design (VERIFY in the code)

See [`io4.md`](io4.md) "À tester sur table" for IO-4. Also:
- Pin configs per firmware (serprog, dirtyJtag, i2c-tiny-usb, logicanalyzer, blueTag); debugprobe runs stock.
- With the carrier: how the pins-up brick meets the Pico, pin 1 to pin 1.
- Later boards: SN65HVD230 (D), INA219 (SOT-23-8), adjustable LDO choice, PCM13 SP3T pad roles.
