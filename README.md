# levelkit

Small, cheap level-shifter bricks for a Raspberry Pi Pico 2, made for hardware hacking on unknown boards.

**Status: v0.4, design reviewed, not yet drawn or built.** One brick, **IO-4**: a TXU0204/0304 (push-pull) and an
LSF0204 (open drain, bidirectional) fitted together, a slide switch picks the mode. The board in
`hardware/boards/` is a script-generated, unrouted mock-up that carries the intended netlist; the real schematic
and layout will be drawn by hand in KiCad and checked against it. The carrier comes next.

| Mode | Chip | Covers |
|---|---|---|
| TXU | TXU0204 / TXU0304 (assembly choice) | UART, SPI flash, JTAG |
| LSF | LSF0204 | I²C, SMBus, SWD, 4-line probe, pin finding |

Target side 1.1–5.5 V (TXU) or 1.3–5.5 V (LSF), reference always taken from the target.

## Where things are

| | |
|---|---|
| Design, values, limits | [`docs/io4.md`](docs/io4.md) (French) |
| Independent design review and v0.4 follow-up | [`docs/design-review-io4.md`](docs/design-review-io4.md) |
| Bill of materials, sourcing, cost | [`hardware/io4/bom.csv`](hardware/io4/bom.csv), [`docs/bom-io4.md`](docs/bom-io4.md) |
| Golden netlist and checker | [`hardware/io4/nets.json`](hardware/io4/nets.json), `hardware/tools/check_netlist.py` |
| Fabrication (JLCPCB rules, export, checklists) | [`docs/fabrication.md`](docs/fabrication.md), `hardware/tools/export_fab.sh`, `hardware/fab/` |
| Firmware builds (7 upstream firmwares, pinned commits) | [`docs/firmware.md`](docs/firmware.md), `firmware/build.sh` |
| Bring-up and production tests | [`docs/bringup-io4.md`](docs/bringup-io4.md), [`docs/test-report-template.md`](docs/test-report-template.md) |
| Plan, protocol map, out of scope | [`docs/plan.md`](docs/plan.md) |
| Licences (proposed), third parties, release checklist | [`LICENSE.md`](LICENSE.md), [`docs/third-party.md`](docs/third-party.md), [`docs/open-source-checklist.md`](docs/open-source-checklist.md) |
| Previous project (standing bricks) | `archive/v0.3/` |

## Build

Everything runs through nix (KiCad, Python, the Pico toolchain).

```sh
hardware/gen/build.sh                     # IO-4 mock-up board, renders, STEP
source hardware/tools/kicad-env.sh
py hardware/tools/check_netlist.py hardware/io4/nets.json hardware/boards/lk-io4.kicad_pcb
firmware/build.sh                         # UF2 files in firmware/out/ (not tracked)
```

## What is not done

No schematic, no routed board, no built unit: nothing has been measured. The open bench questions are listed in
`docs/bringup-io4.md` and at the end of `docs/io4.md`. The licences are proposed, not yet granted.
