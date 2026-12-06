# Open-source release checklist

State of the repository on 2026-12-05 (levelkit v0.4: generated schematic + routed 2-layer board, nothing
manufactured), measured against the [Open Source Hardware Definition 1.0](https://www.oshwa.org/definition/),
the [OSHWA certification requirements](https://certification.oshwa.org/requirements.html) and the
[OSHWA best practices](https://www.oshwa.org/sharing-best-practices/).

Status: **done**, **partial**, **missing**, **n/a**. 

**Summary.** The repository is ready to be published as open source on GitHub as a work-in-progress design:
licences are confirmed (CERN-OHL-P-2.0 / MIT / CC-BY-4.0, the most permissive open set), `reuse lint` passes,
no personal data or secrets are in the tracked files or the history, CI runs the hardware checks, and the
community files (contributing, code of conduct, issue/PR templates, security policy) are in place. It **cannot
be OSHWA-certified yet**: certification is for a real, buildable product, and no board has been manufactured
or tested.

## 1. Before publishing (privacy and third-party audit)

| Item | Status | Detail |
|---|---|---|
| No personal data in tracked files | done | No name, e-mail, `/home/…` path, host name or absolute local path in any tracked file. `.kicad_pro` files have empty `last_paths`; board title blocks carry no author; PNG renders carry no text metadata |
| Git author identity | done | All commits are authored as a pseudonym with an e-mail alias (`scttpr <git.reformer354@passmail.net>`), set in the local git config; no AI co-author trailers remain in the history |
| No secrets | done | No key, token or password in files or history (scanned working tree and every commit) |
| No manufacturer datasheets | done | None tracked, none in history. `datasheets/` is ignored. `archive/v0.3/dossier.sh` builds a PDF that **appends datasheets**; that PDF is not tracked and must never be published |
| No vendor 3D models or images | done | 3D models are referenced by KiCad library path, not embedded. STEP exports (which embed KiCad models) are ignored. Renders show only KiCad library models, covered by the KiCad exception ([`third-party.md`](third-party.md)) |
| No copied text | done | Datasheet quotations are one sentence each, quoted and sourced. `archive/v0.3/explication.html` is original text and inline SVG; it loads no remote resource |
| No large binaries | done | Largest tracked file 897 kB (a `.kicad_pcb`); no UF2, Gerber zip or STEP is tracked (`firmware/out/`, `hardware/fab/out/`, `*.step` are ignored) |
| Archive is self-contained | done | `archive/v0.3/` carries an English header stating it is the abandoned previous project, in French, not maintained, and that its scripts reference files not present in this repository |
| Archive naming | done | The English header in `archive/v0.3/README.md` explains that this archive's v0.3 is unrelated to levelkit's mock-up v0.3 |

## 2. Open Source Hardware Definition 1.0

| # | Criterion | Status | Detail |
|---|---|---|---|
| 1 | Documentation: design files released, modification allowed | done | `hardware/io4/` (generated `io4.kicad_sch`, routed `io4.kicad_pcb`, project, golden netlist, BOM) + the generators; `hardware/boards/` mock-ups; `archive/v0.3/` |
| 2 | Scope: say which parts are open | done | [`LICENSE.md`](../LICENSE.md) maps paths to licences and lists what is excluded |
| 3 | Necessary software: open, or interfaces documented | done | All firmwares are open source and pinned by commit ([`firmware/README.md`](../firmware/README.md), [`docs/third-party.md`](third-party.md)); pin configurations and the build script are in `firmware/` |
| 4 | Derived works allowed | done | Yes, under CERN-OHL-P-2.0 / MIT / CC-BY-4.0 |
| 5 | Free redistribution, no royalty | done | Same |
| 6 | Attribution may be required | done | "levelkit contributors"; notice text in `LICENSE.md` |
| 7, 8 | No discrimination against persons, groups or fields of use | done | No non-commercial or field restriction. Do not add one: NC or ND licences are not open hardware |
| 9 | Licence travels with the files | done | `LICENSES/` and `REUSE.toml` (`reuse lint` passes, also in CI) |
| 10 | Licence not specific to a product | done | |
| 11 | Licence does not restrict other hardware or software | done | CERN-OHL-P, MIT and CC BY do not |
| 12 | Licence is technology-neutral | done | |

## 3. OSHWA certification

| Requirement | Status | Detail |
|---|---|---|
| A real hardware product, with a responsible party who can be contacted | missing | No board built. OSHWA needs a name and contact for the certifying party (the application contact need not be in the repository) |
| Hardware licence: open, declared | done | CERN-OHL-P-2.0 (accepted by OSHWA) |
| Software/firmware licence: OSI-approved, declared | partial | MIT for the scripts; upstream firmwares are MIT / GPL-3.0 (GPL is OSI-approved but not OSHWA-preferred for firmware; acceptable for the tool firmware) |
| Documentation licence: open, declared | done | CC-BY-4.0 |
| Original design files public, in the preferred editable format | done | `.kicad_sch`, routed `.kicad_pcb`, `.kicad_pro`, symbols, `nets.json`, `bom.csv` |
| Creator's work separated from third-party parts; proprietary parts identified | done | [`third-party.md`](third-party.md). All ICs are off-the-shelf parts with public datasheets, which the definition allows |
| No restriction contradicting the definition (NC, ND, field of use) | done | |
| Public URL of the documentation | partial | `https://github.com/scttpr/levelkit` — set in `LICENSE.md`, README and `SECURITY.md`; the repository must be created under this name at publication (rename and adjust if not) |
| Certification mark and UID on the product and documentation | n/a | Assigned after certification (format: country code + number). Reserve silkscreen space for it |
| Certification is per hardware version; substantial changes need an update | n/a | Certify the first manufactured revision, not the mock-ups |

## 4. Best practices

| Item | Status | Detail |
|---|---|---|
| Overview: what it is, status, picture | done | `README.md` with an inline render, labelled as a render |
| Original design files, editable | done | KiCad project + generators + golden netlist |
| Auxiliary files readable without the CAD tool | partial | Schematic PDF, Gerbers, drill, position files, BOM/CPL are built per revision by `hardware/tools/export_fab.sh` into `hardware/fab/out/` (ignored): attach them to the release of each manufactured revision |
| Bill of materials | done | Machine-readable `hardware/io4/bom.csv` (ref, qty, value, footprint, manufacturer, MPN, LCSC number, alternatives, notes) + `docs/bom-io4.md` |
| Assembly instructions | missing | Soldering order, TXU0204/TXU0304 choice, switch orientation, inspection: to write when the first board is assembled |
| Use and safety instructions | partial | Uses, modes, limits and wrong-position analysis in `docs/io4.md`; no quick-start yet |
| Test procedure | partial | Bench test plan in `docs/bringup-io4.md`, report template in `docs/test-report-template.md`; no results yet |
| Photos of the real board | missing | Renders only, labelled as renders in the README |
| Firmware and software | done | `firmware/`: pinned upstreams, pin patches, build script; UF2 binaries are not published (GPL ones would need a source offer — the repo is that offer) |
| Licence stated clearly | done | `README.md` License section, `LICENSE.md`, `REUSE.toml`, `CERN-OHL-P-2.0` on the board silkscreen |
| Version on the PCB silkscreen | done | `IO-4 … v0.4` on the back; add the date or commit id for manufactured revisions |
| Licence and source URL on the silkscreen | partial | `CERN-OHL-P-2.0` is printed on the back; the repository URL goes in the docs and releases (space is tight on a 56 × 26 mm board) |
| Changelog and tagged releases | partial | `CHANGELOG.md` kept up to date; **no git tags yet by policy: tags come with the first built and tested revision**, matching the silkscreen |
| Contribution guide, code of conduct | done | [`CONTRIBUTING.md`](../CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](../CODE_OF_CONDUCT.md) with a private reporting channel named |
| Issue templates, PR template, CI | done | `.github/ISSUE_TEMPLATE/` (design review, question), `.github/PULL_REQUEST_TEMPLATE.md`, `.github/workflows/checks.yml` (golden netlist, checker self-test, fabrication export, `reuse lint`) |
| Security policy | done | `SECURITY.md` with private reporting via GitHub |
| Reproducible build | done | One command with Nix; nixpkgs is pinned by `flake.lock` (rev `c555305170f8bdcc9d420912c04cdf3d6d61d08c`, 2026-12-01) for the dev shell, the hardware tools and the firmware toolchain (`NIXPKGS` defaults to the repo flake in `firmware/build.sh`); `nix flake update` is the only way it changes. Firmware upstreams are pinned by commit hash |
| Design in a single language | done | English is the reference language; the French design doc is a dated snapshot under `docs/fr/`, the dated French review keeps an English summary, the archive keeps an English header |

### Open-hardware logo: rules of use

- The **open source hardware logo** (the gear) may be put on hardware that meets the definition, without asking
  anyone. It is a self-declaration: it must not suggest certification or endorsement by OSHWA. Do not use it on
  a board whose files are not published. KiCad ships it as `Symbol:OSHW-Logo…` footprints.
- The **OSHWA certification mark** (logo with a UID) is a different thing: only after certification, only with
  the UID assigned to this hardware, and only on the certified version.
- Today: no logo on the boards. Add the gear on the first routed board published with its sources; add the
  certification mark only after certification.
- Do not put third-party logos (Raspberry Pi, Pmod, TI) on the silkscreen; names used to describe compatibility
  are fine.

## 5. Remaining decisions for the owner

1. Create the GitHub repository as `scttpr/levelkit` (the URL is already referenced in `LICENSE.md`,
   `SECURITY.md` and `CODE_OF_CONDUCT.md`), or rename it there and adjust those three files.
2. Enable "private vulnerability reporting" in the repository's Security tab (referenced by `SECURITY.md`).
3. OSHWA certification: aim for it at the first manufactured IO-4, or not.
4. Re-confirm at release time that the licences of the pinned upstream firmwares have not changed
   ([`docs/third-party.md`](third-party.md)); the RP2040 i2c-tiny-usb port used is
   Nicolai-Electronics/rp2040-i2c-interface, pinned in `firmware/README.md`.
