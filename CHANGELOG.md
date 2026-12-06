# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions are design revisions of the
3D mock-ups; no board has been manufactured yet. Seeded from the git history (three commits, all dated
2026-12-03); no git tags exist yet.

Not to be confused with `archive/v0.3/`: that directory is the last revision of the **previous** project
(standing bricks), kept for history. The levelkit version numbers below restart from v0.1.

## [Unreleased]

### Changed
- Licences confirmed as the most permissive open set: CERN-OHL-P-2.0 (hardware), MIT (scripts and repository
  configuration), CC-BY-4.0 (documentation and renders); GPL-3.0-only kept for the patches to GPL upstream
  firmwares. The "PROPOSED" notices are removed from `LICENSE.md` and `REUSE.toml`.
- `docs/io4.md` translated to English and made the reference version; the French text is kept as a dated
  snapshot in `docs/fr/`. English summary added to `docs/review-2026-12-03.md`, English note to
  `archive/v0.3/README.md`.
- `README.md`: licence section, render image, links to the community files, disclaimer of affiliation.
- Added `.github/` (CI workflow running the netlist self-test, golden-netlist check, fabrication export and
  `reuse lint`; "design review" and "question" issue templates; pull-request template) and `SECURITY.md`.
  `CODE_OF_CONDUCT.md` now names the private reporting channel.
- `docs/open-source-checklist.md` refreshed for v0.4.
- `.gitignore`: KiCad backup/lock/autosave files, Freerouting `.dsn`/`.ses`, `.direnv/`, editor and assistant
  folders. `archive/v0.3/.gitignore` reduced to `__pycache__/`.
- `hardware/gen/build.sh`: header no longer names the removed `txu4` board; `PYTHONPATH` follows the Python
  minor version instead of hard-coding `python3.14`.
- IO-4 back silkscreen carries `CERN-OHL-P-2.0` (source-location notice, CERN-OHL-P-2.0).
- Added `flake.nix` + `flake.lock`: nixpkgs is now pinned (rev `c555305170f8bdcc9d420912c04cdf3d6d61d08c`,
  2026-12-01). The flake exposes the tools as packages (`kicad`, `freerouting`, `reuse`, `gh`, `python3`,
  the Pico toolchain, `pico-sdk` with submodules) and a dev shell (`nix develop`, includes `gh`).
  `hardware/tools/kicad-env.sh`, `hardware/gen/build.sh`, `hardware/io4/route.sh` and `firmware/build.sh`
  resolve their tools from this flake by default (`FLAKE` / `NIXPKGS` still override).

### Added
- IO-4 KiCad project in `hardware/io4/`: schematic (`schematic.py`, project symbols for TXU0x04, LSF0204, TLV3012B,
  TPD4E1U06 and the unidirectional TVS) and 2-layer routed board (`layout.py`, `route.sh`: placement, Freerouting,
  GND fanout and pours on both layers, stitching vias). ERC 0, DRC 0 errors with the JLCPCB rules, schematic parity 0,
  board and schematic match `nets.json`; `export_fab.sh hardware/io4` writes the full JLCPCB set.
  See `docs/layout-io4.md`.
- `nets.json`: `dnp_ok` for optional parts (C8); `check_netlist.py` reports their DNP mark as a note.
- IO-4 board 56 × 26 mm (was 48 × 26: more room between the part groups), four rounded corners and a 2.2 mm
  keyring / M2 hole. Purple mask, white silkscreen, ENIG (stackup in the board file, used by the renders);
  exposed-copper "IO-4" (front) and "levelkit" (back) logos; back silkscreen redone as a pinout card. Board rerouted, same checks pass. Renders
  in `renders/` refreshed (the previous ones still showed the mock-up).

### Fixed
- `nets.json` carried a stale sha256 of the mock-up board (connectivity unchanged).
- `firmware/README.md`: the `NIXPKGS` default is the repository flake pinned by `flake.lock`, as in
  `firmware/build.sh` and `docs/firmware.md` (it no longer claims the machine's nixpkgs is used by default).
- Broken relative links: `docs/fr/io4-2026-12-05.md` (three links into `docs/`) now use `../`; the dead links
  in `archive/v0.3/README.md` are plain references again, matching its header note that those files are not in
  this repository.
- `archive/v0.3/explication.html`: the 30 `<img src="../rendus/…">` pointed at renders that are not in this
  repository; they are now named placeholders (`.ph`). The top-level README render stays repo-relative and
  tracked (`renders/lk-io4-3d.png`).
- Stale statements after the flake was added: `docs/open-source-checklist.md` still said nixpkgs was unpinned
  and listed "pin with a flake" as a remaining decision (now `done`, rev `c5553051…`); `docs/third-party.md`
  still called the RP2040 i2c-tiny-usb port a "candidate only" (chosen and pinned since 2026-12-03);
  `docs/plan.md` pointed at the French section name "À tester sur table" instead of `docs/io4.md`'s
  "What remains".

### Changed
- IO-4 v0.4 after an independent design review (`docs/design-review-io4.md`): TLV3012B comparator as "VREF
  present" detector (on ~0.97 V, off ~0.87 V) instead of the SN74LXC1T45; target pull-ups permanent and fed through a
  Schottky so target lines cannot fake VREF; 4 × 33 Ω on the LSF target side, 4 × 100 Ω on the TXU host side; 22 k
  bleed, 10 k enable pull-downs, 1 µF bulk capacitors, seven test pads; both switch poles in parallel; board is
  48 × 26 mm, 40 parts. The 22 Ω on VREF is no longer described as a fuse.

### Added
- Bill of materials, golden netlist and netlist checker, JLCPCB design rules and export script, firmware build
  script for seven upstream firmwares, bring-up and production test plan.
- Licensing proposal (`LICENSE.md`, `LICENSES/`, `REUSE.toml`), third-party notices, contribution guide, code of
  conduct, this changelog and an open-source release checklist.

## [0.3] - 2026-12-03 (mock-up, commit `d4c96fc`)

### Changed
- IO-4 is now the only brick: TXU0204/TXU0304 and LSF0204 fitted in parallel, a DPDT slide switch
  (C&K JS202011JCQN) picks the active chip and the target-side pull-ups.
- "VREF present" detector is an SN74LXC1T45 (sharp EN edge, LED driven from 3V3).
- Straight headers on both edges, pins up; board is 44 × 24 mm, 30 parts.

### Added
- Full IO-4 proposal in `docs/io4.md` (values, uses, pin finding, bench tests).

### Removed
- SWD-4: SWD goes through IO-4 in LSF mode with stock debugprobe.
- Stale carrier, CAN and POWER renders (the boards are kept; the carrier is to be redone).

## [0.2] - 2026-12-03 (mock-up, commit `6b21538`)

### Added
- Technical review against TI datasheets and firmware sources (`docs/review-2026-12-03.md`).
- Shared "VREF present" block (LED from 3V3, EN/OE), fuse resistor and bleed resistor on VREF.
- Out-of-scope protocol list in `docs/plan.md`.

### Changed
- TXU-4 and OD-4 merged into IO-4: TXU0x04 and LSF0204 share the same TSSOP-14 pinout.
- LSF0204 replaces the non-existent "LSF0104"; Vref_A fixed at about 1.18 V, targets from 1.5 to 5 V.
- SWD-4 redrawn to match debugprobe `PROBE_IO_OEN` (OEn, SWCLK, SWDIO = SWDI, nRESET).

### Removed
- ID pin: bricks are plain Pmod 1×6.
- CAN and POWER set aside for later.

## [0.1] - 2026-12-03 (mock-up, commit `4ab8207`)

### Added
- Plan (`docs/plan.md`), script-generated 3D mock-up boards (`hardware/gen/`, `hardware/boards/`) and renders.
- `archive/v0.3/`: the previous, abandoned design, kept for history.
