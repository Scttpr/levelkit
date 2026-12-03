# levelkit: plan

Small, cheap level-shifter boards ("bricks") for a Raspberry Pi Pico 2, made for hardware hacking and repair on
unknown boards (clips and loose wires). Decided on 2026-12-02. Replaces `archive/v0.3/`.

## Principles

| Topic | Decision |
|---|---|
| Use case | Hardware hacking/repair: unknown pinouts, mostly 1.8 / 3.3 V, sometimes 5 V |
| Split | **One board per type of signal**, not per protocol. The chip fitted and the firmware choose the protocol. |
| Size | 1×6 Pmod module, about 25 × 28 mm, 4 lines. Double width (two sockets) only for 8-line bricks. |
| Host side | Right-angle 1×6 Pmod header (S1–S4, GND, 3V3) + one empty pitch (key) + 1×2 (ID, GND) |
| Target side | Plain Dupont 1×6, same order (S1–S4, GND, VREF). 220 Ω per line, so a reversed plug does no harm. |
| VREF | Always from the target. Without VREF the target side of the translator is off, which replaces the ARM switch. VREF LED. |
| Protection | 220 Ω + TPD4E1U06 ESD array (fitted) + TVS on VREF. Never apply 12 V for long. |
| Firmware | Stock firmwares, reflashed per task. Pin files and a UF2 build script in `firmware/`. Pico 2 first, Pico 1 fits. |
| Carrier | Sockets A = GP2–5, B = GP6–9, C = GP16–19; spare GP20/21; ID on GP26/27/28 (ADC, 10 k pull-up, R to GND on the brick) |
| Parts | Hand-solderable only (TSSOP-14, SOT-23, 0603), so hand soldering or JLC assembly both work |
| Tools | Hand-drawn KiCad schematics + shared design blocks, manual layout, netlist checker, one build command |
| Order | Each board as its own design, all in one order (~$2 per 5 copies per design) |

## Signal types → boards (full map)

| # | Signal type | Protocols | Board | Firmware |
|---|---|---|---|---|
| 1 | Push-pull, fixed direction | UART, SPI flash, JTAG, AVR ISP, I²S, Wiegand, 4-line probe | **TXU-4** (TXU0204 / 0304 / 0104 chosen at assembly) | debugprobe, pico-uart-bridge, pico-serprog, dirtyJtag, logicanalyzer |
| 2 | Bidirectional, Pico sets the direction | SWD, eMMC/SD 1-bit, quad SPI, MDIO, PIC ICSP (LV) | **SWD-4** (LXC1T45), later **DIR-8** (LXC8T245) | debugprobe, custom PIO |
| 3 | Open drain | I²C, SMBus/PMBus, 1-Wire, UPDI, SWIM | **OD-4** (LSF0104) | i2c-tiny-usb, pico-1wire, UPDI |
| 4 | Needs a transceiver | CAN, LIN, RS-485, RS-232, K-line | **CAN** first, then one PHY board each | can2040, UART firmwares |
| 5 | Unknown pins | JTAG/SWD/UART pin finding | Pico direct (3.3 V) or OD-4 (1.8 V, slow) | blueTag |
| 6 | Power / attack | target supply, current, glitching | **POWER**, later **GLITCH** | INA219 reader, PicoGlitcher-style |

Out of scope: parallel NAND, USB-PD, RF, Ethernet PHY, high-voltage programming.

## First order

| Board | Size | Notes |
|---|---|---|
| Carrier | 104 × 46 mm | Pico 2 on sockets, sockets C B A + VBUS for POWER, RESET button |
| TXU-4 | 28 × 25 | one design, three chip options |
| SWD-4 | 28 × 25 | S1 SWCLK, S2 SWDIO, S3 DIR, S4 nRESET (open drain) |
| OD-4 | 28 × 25 | host pull-ups 10 k, target pull-ups 4k7 on a jumper |
| POWER | 34 × 34 | VBUS → TPS2553 (~150 mA) → LDO 1.8/3.3 or 5 V bypass → INA219 → LM66100 → VREF; off at power-up |
| CAN | 28 × 25 | SN65HVD230, 120 Ω termination jumper |

Second order: 8-line probe, DIR-8 (eMMC, quad SPI), full JTAG (nRESET, nTRST on GP20/21), RS-485 / LIN / K-line /
RS-232, GLITCH.

## What the 3D mock-up changed or revealed (v0.1)

- **ID pin**: the 1×6 Pmod has no free pin, so each socket gained a 1×2 (ID, GND) after a one-pitch key gap. It
  also gives the brick a second support point and keys it. Brick width therefore went from 15–20 mm to 25 mm.
- **8-line bricks**: two 1×6 rows can't be stacked (bricks are thicker than 2.54 mm), so an 8-line brick is
  **double width, plugged into B + A side by side** (GP2–9 contiguous), not a 2×6 module.
- **POWER needs VBUS**: Pmod carries only 3.3 V, so the carrier has a VBUS/GND socket next to C, and POWER plugs into
  C + VBUS.
- **OD-4 limit**: LSF needs VREFA < VREFB, so OD-4 handles targets below 3.3 V only. 5 V open-drain targets are an
  open item.

## To verify before the real design (VERIFY in the code)

- TXU0x04 outputs really off when VCCB (VREF) is absent (VCC isolation / Ioff).
- Pinouts: TPD4E1U06 (DBV), LSF0104 (PW), SN65HVD230 (D), INA219 (SOT-23-8), adjustable LDO choice (TLV75801P?),
  PCM13 SP3T pad roles.
- Default pins of each stock firmware against the A/B/C map (debugprobe, pico-serprog, dirtyJtag, logicanalyzer,
  blueTag, i2c-tiny-usb, can2040).
- How plug and socket handedness mate (pin 1 to pin 1) once both boards are drawn.
