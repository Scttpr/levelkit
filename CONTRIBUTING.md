# Contributing to levelkit

levelkit is a small open-hardware project: level-shifter bricks for the Raspberry Pi Pico 2. It is at the 3D
mock-up stage (see [`README.md`](README.md) and [`docs/plan.md`](docs/plan.md)). Reviews of the circuit are the
most useful contribution right now.

By contributing you agree that your work is published under the licences listed in [`LICENSE.md`](LICENSE.md)
(proposed, to be confirmed by the owner) and that you follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Build the mock-up

The only requirement is [Nix](https://nixos.org/download/) with the `nix-command` and `flakes` features
enabled. KiCad and Python come from nixpkgs; nothing else is installed. The first run downloads KiCad and its
libraries (several GB).

```sh
hardware/gen/build.sh                             # IO-4: board, three renders, STEP
BOARDS="carrier can power" hardware/gen/build.sh  # older mock-ups (set aside)
```

| Output | Path | Tracked in git |
|---|---|---|
| Board | `hardware/boards/lk-<name>.kicad_pcb` | yes |
| Renders | `renders/lk-<name>-{top,bottom,3d}.png` | yes |
| 3D model | `hardware/boards/lk-<name>.step` | no (contains KiCad library models) |

The boards are written by `hardware/gen/mockup.py` through the KiCad `pcbnew` Python API. Do not edit the
generated `.kicad_pcb` files by hand: change the script and rebuild. This will change when the real schematic
and layout are drawn by hand in KiCad.

Without Nix: install KiCad 10, then set `KICAD_FOOTPRINT_DIR`, `KICAD10_3DMODEL_DIR` and `PYTHONPATH` (to the
directory holding `pcbnew.py`) as `build.sh` does, and run `mockup.py`.

## Propose a change

1. For anything larger than a typo, open an issue first: say what you want to change and why, with the source.
2. Work on a branch, one topic per change request.
3. If you change `mockup.py`, rebuild and commit the regenerated board and renders in the same change.
4. Keep the documents in step: a change of value, pinout or part must also appear in `docs/io4.md` and, if it
   changes a decision, in `docs/plan.md`. Add a line to `CHANGELOG.md` under "Unreleased".
5. Commit messages: a short imperative subject, then what changed and why.

A hosting platform has not been chosen yet; "issue" and "change request" mean whatever it provides.

## Design rules

These are checked in review.

1. **Hand-solderable parts only.** TSSOP (0.65 mm pitch), SOT-23 family, SOD-123, 0603 passives and 4×0603
   arrays, through-hole headers. No QFN, DFN, BGA, 0402 or smaller, and no part that needs hot air or a
   stencil. The board must be buildable with an iron, and by an assembly service.
2. **Every claim is backed by a datasheet reference.** A pinout, voltage range, timing, current limit or
   behaviour ("high impedance when unpowered") comes with the manufacturer document number **with its revision**
   and the section or table, for example `SLVSCP5H, Feature Description` or `SCES936A §9.3.5`. Claims about a
   firmware cite the file and the branch or commit.
3. **Mark what is not checked.** Anything not yet verified against a datasheet is tagged `VERIFY` in code and
   listed under "to verify" or "to test" in the docs. Never present a guess as a fact.
4. **Never commit manufacturer files.** No datasheet PDFs, vendor 3D models, vendor images or application-note
   figures: cite the document number and link to the manufacturer's page. Short quotations with the source are
   fine. `datasheets/` is git-ignored for local copies.
5. **Only KiCad standard library footprints and 3D models**, or ones you drew yourself. A footprint taken from
   a vendor or a third-party library needs a compatible licence, recorded in
   [`docs/third-party.md`](docs/third-party.md).
6. **Stock firmware first.** A brick must work with an unmodified upstream firmware, or with a pin configuration
   only. No firmware fork is kept in this repository.
7. **Safe by default.** Without VREF the translators are off; a wrong switch position or a wrong wire must not
   damage the target or the Pico. State the worst case with numbers.
8. **Units and names.** SI units, signal names as on the silkscreen (S1–S4, VREF, GND), silkscreen in English.

## Language

English for code, commit messages, issues and new documents. Some design documents are still in French; see
the language note in [`docs/open-source-checklist.md`](docs/open-source-checklist.md).

## Personal data

Do not put names, e-mail addresses, home-directory paths or machine names in files. Your git author name and
e-mail are public once pushed: use a pseudonym or a no-reply address if you prefer.
