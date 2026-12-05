# Contributing to levelkit

levelkit is a small open-hardware project: level-shifter bricks for the Raspberry Pi Pico 2. The IO-4 brick is at
the routed-board stage (see [`README.md`](README.md) and [`docs/plan.md`](docs/plan.md)); reviews of the circuit
are the most useful contribution right now.

By contributing you agree that your work is published under the licences listed in [`LICENSE.md`](LICENSE.md)
(CERN-OHL-P-2.0 for hardware, MIT for scripts, CC-BY-4.0 for documentation) and that you follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Build the IO-4 board

The only requirement is [Nix](https://nixos.org/download/) with the `nix-command` and `flakes` features
enabled. Nothing is installed globally: `nix develop` gives the pinned dev shell (`flake.lock`: KiCad,
Python, Freerouting, reuse, gh, the Pico toolchain), and the commands below resolve the same pinned tools
from the repo flake on their own. The first run downloads KiCad and its libraries (several GB).

```sh
source hardware/tools/kicad-env.sh
py hardware/io4/schematic.py                      # regenerate the schematic from nets.json + bom.csv
hardware/io4/route.sh                             # placement, Freerouting, pours, DRC, netlist check
hardware/tools/export_fab.sh --no-3d hardware/io4 # all checks, then Gerbers, CPL, BOM, PDF
py hardware/tools/selftest.py /tmp/lk-selftest    # self-test of the netlist checker
firmware/build.sh                                 # UF2 builds (not tracked)
hardware/gen/build.sh                             # the older mock-up boards and renders
```

| Output | Path | Tracked in git |
|---|---|---|
| Schematic, routed board | `hardware/io4/io4.kicad_sch`, `io4.kicad_pcb` | yes |
| Fabrication files | `hardware/fab/out/` | no (built per revision, attached to releases) |
| Firmware UF2 | `firmware/out/` | no |
| Mock-up boards and renders | `hardware/boards/lk-*.kicad_pcb`, `renders/lk-*.png` | yes |

The board and schematic are written by `hardware/io4/layout.py` / `schematic.py` through the KiCad `pcbnew`
Python API, from the golden netlist `hardware/io4/nets.json`. Do not edit the generated `.kicad_pcb` /
`.kicad_sch` files by hand: change the script and rebuild. Every check must pass: CI runs them on each pull
request (`.github/workflows/checks.yml`).

Without Nix: install KiCad 10, then set `KICAD_CLI`, `KICAD_FOOTPRINT_DIR`, `KICAD10_3DMODEL_DIR` and `PYTHONPATH`
(to the directory holding `pcbnew.py`) as `hardware/tools/kicad-env.sh` does.

## Propose a change

1. For anything larger than a typo, open an issue first (use the "Design review" template): say what you want
   to change and why, with the source.
2. Work on a branch, one topic per pull request.
3. If you change a generator script, rebuild and commit the regenerated files in the same change.
4. Keep the documents in step: a change of value, pinout or part must also appear in `docs/io4.md` and, if it
   changes a decision, in `docs/plan.md`. Add a line to `CHANGELOG.md` under "Unreleased".
5. Commit messages: a short imperative subject, conventional-commit style (`feat(io4): ...`, `fix(tools): ...`,
   `docs: ...`, `chore: ...`), then what changed and why. Do not add co-author or attribution trailers: the
   author line is enough and is public once pushed.

## Design rules

These are checked in review.

1. **Hand-solderable parts only.** TSSOP (0.65 mm pitch), SOT-23 family, SOD-123, 0603 passives and 4×0603
   arrays, through-hole headers. No QFN, DFN, BGA, 0402 or smaller, and no part that needs hot air or a
   stencil. The board must be buildable with an iron, and by an assembly service.
2. **Every claim is backed by a datasheet reference.** A pinout, voltage range, timing, current limit or
   behaviour ("high impedance when unpowered") comes with the manufacturer document number **with its
   revision** and the section or table, for example `SLVSCP5H, Feature Description` or `SCES936A §9.3.5`. Claims
   about a firmware cite the file and the branch or commit.
3. **Mark what is not checked.** Anything not yet verified against a datasheet is tagged `VERIFY` in code and
   listed under "to verify" or "to test" in the docs. Never present a guess as a fact.
4. **Never commit manufacturer files.** No datasheet PDFs, vendor 3D models, vendor images or
   application-note figures: cite the document number and link to the manufacturer's page. Short quotations
   with the source are fine. `datasheets/` is git-ignored for local copies.
5. **Only KiCad standard library footprints and 3D models**, or ones you drew yourself. A footprint taken from
   a vendor or a third-party library needs a compatible licence, recorded in
   [`docs/third-party.md`](docs/third-party.md).
6. **Stock firmware first.** A brick must work with an unmodified upstream firmware, or with a pin
   configuration only. No firmware fork is kept in this repository.
7. **Safe by default.** Without VREF the translators are off; a wrong switch position or a wrong wire must not
   damage the target or the Pico. State the worst case with numbers.
8. **Units and names.** SI units, signal names as on the silkscreen (S1–S4, VREF, GND), silkscreen in English.

## Language

English for code, commit messages, issues, pull requests and new documents. Dated French records are kept under
`docs/fr/` with a header pointing to the English reference.

## Personal data

Do not put names, e-mail addresses, home-directory paths or machine names in files. Your git author name and
e-mail are public once pushed: use a pseudonym or a no-reply address if you prefer.
