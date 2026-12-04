# Licensing

> **Status: PROPOSED, to be confirmed by the owner.** The owner has not chosen the licences yet. Until this
> notice is removed, nothing in this repository is licensed and all rights are reserved. The choices marked
> "proposed" below are a recommendation, not a grant.

Copyright © 2026 levelkit contributors.

levelkit uses a different licence for each kind of file, as is usual for open hardware. The full texts are in
[`LICENSES/`](LICENSES/), named by their [SPDX](https://spdx.org/licenses/) identifier. The machine-readable
map is [`REUSE.toml`](REUSE.toml) ([REUSE](https://reuse.software/) 3.3; `reuse lint` passes).

| What | Paths | Licence (proposed) | Alternatives |
|---|---|---|---|
| Hardware design files | `hardware/boards/`, `archive/v0.3/*.kicad_pcb`, `archive/v0.3/*.kicad_pro` | [CERN-OHL-P-2.0](LICENSES/CERN-OHL-P-2.0.txt) | CERN-OHL-W-2.0, CERN-OHL-S-2.0 |
| Scripts and repository configuration | `hardware/gen/`, `archive/v0.3/*.py`, `archive/v0.3/*.sh`, `.gitignore`, `REUSE.toml` | [MIT](LICENSES/MIT.txt) | Apache-2.0 |
| Documentation and renders | `README.md`, `docs/`, `renders/`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, this file, `archive/v0.3/README.md`, `archive/v0.3/explication.html` | [CC-BY-4.0](LICENSES/CC-BY-4.0.txt) | CC-BY-SA-4.0 |

Future schematics, layouts, fabrication outputs (Gerbers, BOM, position files) and STEP exports are hardware
design files. A future `firmware/` directory holding only pin configurations and a build script would be
"scripts"; the upstream firmwares keep their own licences (see [`docs/third-party.md`](docs/third-party.md)).

## Hardware: the three CERN-OHL v2 variants

- **CERN-OHL-P-2.0 (permissive)**: anyone may copy, modify, make and sell, including in closed products, as long
  as the copyright and licence notices are kept. Changes do not have to be published. Explicit patent licence.
- **CERN-OHL-W-2.0 (weakly reciprocal)**: changes to the licensed design itself must be published under the
  same licence. The design may be combined with separate designs under other terms (a larger board or system that
  only uses it through its interfaces), and those stay under their own licence.
- **CERN-OHL-S-2.0 (strongly reciprocal)**: the complete design that includes or derives from the licensed
  design must be published under the same licence, as with the GPL for software. Whoever distributes a product
  must offer the complete source to the recipients.

**Proposed: CERN-OHL-P-2.0.** levelkit is a small tool meant to be copied, modified and merged into other boards
without friction. The circuit is a few standard parts taken from datasheet reference designs, so there is little
to protect by reciprocity, and nobody is likely to check compliance. The permissive variant still requires
attribution and carries the warranty disclaimer and patent clause. Choose **W** instead if the owner wants every
published improvement of a brick to come back to the community; **S** only if derived products must stay open
as a whole.

## Scripts: MIT or Apache-2.0

**Proposed: MIT.** Short, known by everyone, and the same licence as most of the upstream firmwares. Apache-2.0
adds an explicit patent grant and a change-notice rule, which bring little for a few hundred lines of board
generator.

## Documentation and renders: CC BY 4.0 or CC BY-SA 4.0

**Proposed: CC-BY-4.0**, to match the permissive hardware licence: text and pictures can be reused anywhere with
credit. Choose CC-BY-SA-4.0 together with CERN-OHL-W or -S if the owner prefers reciprocity.

## Attribution

Suggested notice for copies and derivatives:

> levelkit, © 2026 levelkit contributors, CERN-OHL-P-2.0 (hardware), MIT (scripts), CC BY 4.0 (documentation).
> Source: <repository URL, to be added at publication>

CERN-OHL v2 asks for a source location notice on or with the product: print the repository URL and the licence
identifier on the PCB silkscreen once the URL exists (see [`docs/open-source-checklist.md`](docs/open-source-checklist.md)).

## Not covered by these licences

- KiCad library footprints and 3D models embedded in or shown through the board files and renders, upstream
  firmwares, and short quotations from manufacturer datasheets: see [`docs/third-party.md`](docs/third-party.md).
- Product and company names (Raspberry Pi, Pico, Pmod, Texas Instruments part numbers, KiCad, and others) are
  trademarks of their owners. They are used only to describe compatibility. levelkit is not affiliated with or
  endorsed by any of them.
- The licence texts in `LICENSES/` are the property of CERN, Creative Commons and their respective authors and
  are reproduced unmodified.

## Where the texts come from

| File | Source (fetched 2026-12-03) |
|---|---|
| `LICENSES/CERN-OHL-P-2.0.txt` | `https://ohwr.org/cern_ohl_p_v2.txt`, the plain-text link given on <https://cern-ohl.web.cern.ch/> |
| `LICENSES/CC-BY-4.0.txt` | <https://creativecommons.org/licenses/by/4.0/legalcode.txt> |
| `LICENSES/MIT.txt` | <https://spdx.org/licenses/MIT.txt> (template with `<year> <copyright holders>`, as REUSE expects; the actual notice is in `REUSE.toml`) |
