# Third-party notices

What levelkit uses that it does not own, and under which terms. Upstream licences were read from the
repositories on 2026-12-03 (default branch). Check again before a release: they can change.

levelkit **does not redistribute** any firmware source or binary, any datasheet, or any library file as such.

## KiCad standard libraries (symbols, footprints and 3D models)

| Item | Where it appears here | Licence |
|---|---|---|
| [kicad-footprints](https://gitlab.com/kicad/libraries/kicad-footprints) | Copied into every `.kicad_pcb` (`hardware/boards/`, `hardware/io4/`, `archive/v0.3/`) by the generator scripts | CC-BY-SA-4.0 with the KiCad library exception |
| [kicad-symbols](https://gitlab.com/kicad/libraries/kicad-symbols) | Copied into `hardware/io4/io4.kicad_sch` (its `lib_symbols` cache) by `hardware/io4/schematic.py`: R, C, LED, D_Schottky, R_Pack04, Conn_01x06, TestPoint, SW_DPDT_x2, PWR_FLAG. The project library `hardware/io4/io4.kicad_sym` is self-drawn | CC-BY-SA-4.0 with the KiCad library exception |
| [kicad-packages3D](https://gitlab.com/kicad/libraries/kicad-packages3D) | Referenced by path (`${KICAD10_3DMODEL_DIR}/…`), not embedded; visible in `renders/*.png`; embedded in the STEP exports (git-ignored) | CC-BY-SA-4.0 with the KiCad library exception |

The exception, from the libraries' `LICENSE.md`:

> To the extent that the creation of electronic designs that use 'Licensed Material' can be considered to be
> 'Adapted Material', then the copyright holder waives article 3 of the license with respect to these designs
> and any generated files which use data provided as part of the 'Licensed Material'.

Consequences for this repository:

- Board files, renders, Gerbers and STEP exports are "electronic designs" and "generated files": they do not
  have to be CC-BY-SA and need no attribution inside the design. They are published under the project's own
  licences ([`LICENSE.md`](../LICENSE.md)).
- The exception does **not** cover redistributing the libraries, or parts of them, **as a collection**. Do not
  add a `footprints/` or `3dmodels/` directory copied from KiCad; if a project library is ever needed, keep only
  self-drawn or modified parts there, under CC-BY-SA-4.0 with the same exception and attribution.
- Footprint descriptions inside the board files contain links to manufacturer and standards documents (JEDEC,
  IPC, C&K, E-Switch, and others). They are links written by the KiCad librarians, not copied material.
- KiCad itself (GPL-3.0-or-later) is a tool used to build; it is not distributed here.

All footprints used so far come from the KiCad 10 standard library. No vendor footprint or vendor 3D model is in
the repository.

## Firmware (upstream, used stock or rebuilt with a pin configuration)

| Project | Upstream | Licence | Notes |
|---|---|---|---|
| debugprobe | <https://github.com/raspberrypi/debugprobe> | MIT ("unless otherwise indicated in individual files") | Bundles ARM CMSIS-DAP (Apache-2.0) and FreeRTOS-Kernel (MIT, submodule); built with pico-sdk (BSD-3-Clause) and TinyUSB (MIT) |
| pico-serprog | <https://github.com/stacksmashing/pico-serprog> | **GPL-3.0** (`COPYING`) | README: based on the Raspberry Pi `spi_flash` example (BSD-3-Clause), licensed GPLv3 because of code influenced by stm32-vserprog |
| pico-dirtyJtag | <https://github.com/phdussud/pico-dirtyJtag> | MIT | © 2021-2023 Patrick Dussud and contributors |
| blueTag | <https://github.com/Aodrulez/blueTag> | MIT (project code, "unless otherwise stated") | Bundles TinyUSB (MIT) and ARM CMSIS_5 (Apache-2.0). RP2350 builds are marked experimental upstream |
| i2c-tiny-usb (original, AVR) | <https://github.com/harbaum/I2C-Tiny-USB> | **GPL** (stated in `firmware/main.c`; `firmware/COPYING`; version to confirm) | Defines the USB protocol used by the Linux `i2c-tiny-usb` kernel driver. It does not run on a Pico |
| i2c-tiny-usb for RP2040 | <https://github.com/Nicolai-Electronics/rp2040-i2c-interface> | MIT (`LICENSE_MIT`) | Independent re-implementation of the protocol for the RP2040. **Chosen and pinned** as `i2c-interface` at commit `b46ae69a74c5b985fd07bb00ddfeebca6c0d586e` ([`firmware/README.md`](../firmware/README.md)); re-confirm the licence at release time |

Also named in `docs/plan.md`, not yet used:

| Project | Upstream | Licence |
|---|---|---|
| pico-uart-bridge | <https://github.com/Noltari/pico-uart-bridge> | MIT |
| logicanalyzer | <https://github.com/gusmanb/logicanalyzer> | GPL-3.0 |
| can2040 | <https://github.com/KevinOConnor/can2040> | GPL-3.0 |
| pico-sdk | <https://github.com/raspberrypi/pico-sdk> | BSD-3-Clause |
| TinyUSB | <https://github.com/hathach/tinyusb> | MIT |

"pico-1wire", "UPDI" and "PicoGlitcher-style" in the plan do not name a specific repository yet: add them here
when one is chosen.

Consequences:

- Pin configuration files and a build script written for levelkit can stay under the project's script licence
  as long as they hold no upstream code. A **patch** to a GPL firmware, or a header copied from it and edited, is
  a derivative work and must be GPL-3.0.
- If prebuilt UF2 files are ever published (release assets), each binary carries its upstream licence. For the
  GPL-3.0 ones (pico-serprog, logicanalyzer, can2040) the exact corresponding source, with the levelkit
  configuration, must be offered with them; for MIT, BSD and Apache the notices must be included. Simplest:
  publish the build script and no binaries.

## Manufacturer documentation

The design documents cite Texas Instruments datasheets and application notes by number and revision (SCES937B,
SCES936A, SCES935A, SCES934A, SCES296AG, SLVSBQ9E, SLVSCP5H, SDLS972B, SLVA675B), the C&K JS202011JCQN
datasheet and Raspberry Pi documentation. A few short sentences are quoted, in quotation marks with their
source, to support a design decision. No datasheet, figure, table or vendor model is reproduced; `datasheets/`
is git-ignored. Get the documents from the manufacturers' sites.

## Trademarks

Raspberry Pi and Pico are trademarks of Raspberry Pi Ltd. Pmod is a trademark of Digilent, Inc.; levelkit only
follows the published Pmod 1×6 pin order and is not a certified Pmod product. Qwiic (SparkFun), Texas
Instruments part names, C&K, KiCad and the other names belong to their owners. They are used to describe
compatibility only.
