# Licensing

Copyright © 2026 levelkit contributors.

levelkit uses a different licence for each kind of file, as is usual for open hardware. The full texts are in
[`LICENSES/`](LICENSES/), named by their [SPDX](https://spdx.org/licenses/) identifier. The machine-readable
map is [`REUSE.toml`](REUSE.toml) ([REUSE](https://reuse.software/) 3.3; `reuse lint` passes).

The licences below are the most permissive open licences for each kind of work: anyone may copy, modify,
make and sell, including in closed products, as long as the copyright and licence notices are kept.

| What | Paths | Licence | SPDX |
|---|---|---|---|
| Hardware design files | `hardware/boards/`, `hardware/io4/`, `hardware/fab/`, `archive/v0.3/*.kicad_pcb`, `archive/v0.3/*.kicad_pro` | [CERN Open Hardware Licence, permissive, v2.0](LICENSES/CERN-OHL-P-2.0.txt) | `CERN-OHL-P-2.0` |
| Scripts and repository configuration | `hardware/gen/`, `hardware/io4/*.py`, `hardware/io4/*.sh`, `hardware/tools/`, `firmware/build.sh`, `firmware/*/upstream.env`, `firmware/*/*.patch` (MIT upstreams), `.github/`, `.gitignore`, `archive/v0.3/*.py`, `archive/v0.3/*.sh`, `REUSE.toml` | [MIT](LICENSES/MIT.txt) | `MIT` |
| Documentation and renders | `README.md`, `LICENSE.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `docs/`, `renders/`, `firmware/README.md`, `archive/v0.3/README.md`, `archive/v0.3/explication.html` | [Creative Commons Attribution 4.0](LICENSES/CC-BY-4.0.txt) | `CC-BY-4.0` |
| Patches to GPL-3.0 upstream firmwares | `firmware/pico-serprog/`, `firmware/logicanalyzer/`, `firmware/sigrok-pico/` | [GPL v3.0 only](LICENSES/GPL-3.0-only.txt) — a patch to a GPL firmware is a derivative work and keeps the upstream licence | `GPL-3.0-only` |

Future schematics, layouts, fabrication outputs (Gerbers, BOM, position files) and STEP exports are hardware
design files (CERN-OHL-P-2.0). The upstream firmwares keep their own licences (see
[`docs/third-party.md`](docs/third-party.md)).

## Attribution

Suggested notice for copies and derivatives:

> levelkit, © 2026 levelkit contributors, CERN-OHL-P-2.0 (hardware), MIT (scripts), CC BY 4.0 (documentation).
> Source: <https://github.com/scttpr/levelkit>

CERN-OHL-P-2.0 asks for a source-location notice on or with the product: the IO-4 silkscreen carries the
licence identifier (`CERN-OHL-P-2.0`), and this repository is the source location.

## Not covered by these licences

- KiCad library footprints and 3D models embedded in or shown through the board files and renders, upstream
  firmwares, and short quotations from manufacturer datasheets: see [`docs/third-party.md`](docs/third-party.md).
- Product and company names (Raspberry Pi, Pico, Pmod, Texas Instruments part numbers, KiCad, and others) are
  trademarks of their owners. They are used only to describe compatibility. levelkit is not affiliated with or
  endorsed by any of them.
- The licence texts in `LICENSES/` are the property of CERN, Creative Commons, the Free Software Foundation
  and their respective authors, and are reproduced unmodified.

## Where the texts come from

| File | Source (fetched 2026-12-03) |
|---|---|
| `LICENSES/CERN-OHL-P-2.0.txt` | `https://ohwr.org/cern_ohl_p_v2.txt`, the plain-text link given on <https://cern-ohl.web.cern.ch/> |
| `LICENSES/CC-BY-4.0.txt` | <https://creativecommons.org/licenses/by/4.0/legalcode.txt> |
| `LICENSES/GPL-3.0-only.txt` | <https://spdx.org/licenses/GPL-3.0-only.txt> |
| `LICENSES/MIT.txt` | <https://spdx.org/licenses/MIT.txt> (template with `<year> <copyright holders>`, as REUSE expects; the actual notice is in `REUSE.toml`) |
