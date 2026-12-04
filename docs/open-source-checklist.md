# Open-source release checklist

State of the repository on 2026-12-03 (levelkit v0.3, 3D mock-up, nothing manufactured), measured against the
[Open Source Hardware Definition 1.0](https://www.oshwa.org/definition/), the
[OSHWA certification requirements](https://certification.oshwa.org/requirements.html) and the
[OSHWA best practices](https://www.oshwa.org/sharing-best-practices/).

Status: **done**, **partial**, **missing**, **n/a** (not applicable today). Files owned by other parts of the
project (`README.md`, `docs/io4.md`, `hardware/`, `.gitignore`) were not edited: changes are proposed in section 6.

**Summary.** The repository can be published as a work-in-progress design once the owner has confirmed the
licences and decided on the git identity (section 1). It **cannot be OSHWA-certified yet**: certification is
for a real, buildable product, and there is no schematic, routed board, BOM or built unit.

## 1. Before publishing (privacy and third-party audit)

| Item | Status | Detail |
|---|---|---|
| No personal data in tracked files | done | No name, e-mail, `/home/…` path, host name or absolute local path in any tracked file or in any blob of the history. `.kicad_pro` files have empty `last_paths`; board title blocks are empty; PNG renders carry no text metadata |
| Git author identity | **owner decision** | All three commits are authored and committed as a pseudonym with an e-mail alias (`git log --format='%an %ae'`), set in the global git config. Both become public and permanent on push. Keep them, or re-author before the first push (3 commits, no remote: cheap now, impossible later). Timestamps are `+0100` |
| Commit trailers | **owner decision** | Each commit has a `Co-Authored-By:` trailer naming an AI assistant. Harmless, but public; keep or drop when re-authoring |
| No secrets | done | No key, token or password in files or history |
| No manufacturer datasheets | done | None tracked, none in history. `datasheets/` is ignored. `archive/v0.3/dossier.sh` builds a PDF that **appends datasheets**; that PDF is not tracked and must never be published |
| No vendor 3D models or images | done | 3D models are referenced by KiCad library path, not embedded. STEP exports (which embed KiCad models) are ignored. Renders show only KiCad library models, covered by the KiCad exception ([`third-party.md`](third-party.md)) |
| No copied text | done | Datasheet quotations are one sentence each, quoted and sourced. `archive/v0.3/explication.html` is original text and inline SVG; it loads no remote resource |
| No large binaries | done | Largest tracked file 635 kB (a `.kicad_pcb`); `.git` is 15 MB; the history holds 12 MB of render blobs, only 0.8 MB of them still current. Acceptable; a squashed first commit would shrink it |
| Archive is self-contained | partial | `archive/v0.3/` refers to files that were not imported: `docs/plan-briques.md`, `docs/scenario-pico.md`, ADR-0020 to 0037, audit ids, `calc/briques.py`, `scripts/fetch-datasheets.sh`, `archive/modele/`, and every image of `explication.html` (`../rendus/*.png`, broken). Its scripts use paths of the old tree (`modele/briques/`, `../rendus`) and will not run in place. Not a legal problem; say so in the archive README or drop the non-board files |
| Archive naming | partial | `archive/v0.3` (old project) and levelkit v0.3 (current) share a version number. Rename to `archive/standing-bricks-v0.3/` or explain in the README |

## 2. Open Source Hardware Definition 1.0

| # | Criterion | Status | Detail |
|---|---|---|---|
| 1 | Documentation: design files released, modification allowed | partial | Released: generator script and generated `.kicad_pcb`. Missing: schematic and routed layout (the real design does not exist yet) |
| 2 | Scope: say which parts are open | done | [`LICENSE.md`](../LICENSE.md) maps paths to licences and lists what is excluded |
| 3 | Necessary software: open, or interfaces documented | partial | All firmwares are open source ([`third-party.md`](third-party.md)). Pin configurations and the build script (`firmware/`) are announced in the plan, not written |
| 4 | Derived works allowed | partial | Yes under the proposed licences, **once confirmed** |
| 5 | Free redistribution, no royalty | partial | Same |
| 6 | Attribution may be required | done | "levelkit contributors"; notice text in `LICENSE.md` |
| 7, 8 | No discrimination against persons, groups or fields of use | done | No non-commercial or field restriction is proposed. Do not add one: NC or ND licences are not open hardware |
| 9 | Licence travels with the files | done | `LICENSES/` and `REUSE.toml` (`reuse lint` passes) |
| 10 | Licence not specific to a product | done | |
| 11 | Licence does not restrict other hardware or software | done | CERN-OHL-P, MIT and CC BY do not |
| 12 | Licence is technology-neutral | done | |

## 3. OSHWA certification

| Requirement | Status | Detail |
|---|---|---|
| A real hardware product, with a responsible party who can be contacted | missing | No board built. OSHWA needs a name and contact for the certifying party: a person or organisation, decided by the owner (the application contact need not be in the repository) |
| Hardware licence: open, declared | partial | CERN-OHL-P-2.0 proposed (accepted by OSHWA) |
| Software/firmware licence: OSI-approved, declared | partial | MIT proposed for scripts; upstream firmwares are MIT / GPL-3.0 |
| Documentation licence: open, declared | partial | CC-BY-4.0 proposed |
| Original design files public, in the preferred editable format | missing | Needs `.kicad_sch`, `.kicad_pcb` (routed), `.kicad_pro` for IO-4 and the carrier |
| Creator's work separated from third-party parts; proprietary parts identified | done | [`third-party.md`](third-party.md). All ICs are off-the-shelf parts with public datasheets, which the definition allows |
| No restriction contradicting the definition (NC, ND, field of use) | done | |
| Public URL of the documentation | missing | No remote yet |
| Certification mark and UID on the product and documentation | n/a | Assigned after certification (format: country code + number). Reserve silkscreen space for it |
| Certification is per hardware version; substantial changes need an update | n/a | Certify the first manufactured revision, not the mock-ups |

## 4. Best practices

| Item | Status | Detail |
|---|---|---|
| Overview: what it is, status, picture | done | `README.md` and renders. Add a render image inline in the README |
| Original design files, editable | partial | Generated `.kicad_pcb` and the generator. No schematic, no routing, no `.kicad_pro` for the current boards |
| Auxiliary files readable without the CAD tool | missing | Schematic PDF, Gerbers and drill files, position file, STEP, board drawing. Publish them as release assets or under `hardware/<board>/out/` |
| Bill of materials | partial | Value table in `docs/io4.md` (French) with manufacturer part numbers for the ICs and switch. Missing: a machine-readable BOM (CSV: reference, quantity, value, footprint, manufacturer, MPN, supplier number); the TVS has no exact part number yet |
| Assembly instructions | missing | Soldering order, TXU0204 or TXU0304 choice, switch orientation, inspection |
| Use and safety instructions | partial | Uses, modes, limits and wrong-position analysis are in `docs/io4.md` (French). No quick-start |
| Test procedure | partial | Bench test list in `docs/io4.md`; no results yet |
| Photos of the real board | missing | Renders only. Label them as renders until a board exists |
| Firmware and software | missing | `firmware/` (pin configurations, UF2 build script) not started |
| Licence stated clearly | partial | Done in files, **to be confirmed**; the README does not mention it yet |
| Version on the PCB silkscreen | done | `levelkit · IO-4 v0.3 mock-up` on the back of IO-4. `lk-carrier` and `lk-can` still say v0.2, `lk-power` has no version. For manufactured boards add the date or commit id |
| Licence and source URL on the silkscreen | missing | CERN-OHL v2 asks for a source-location notice with the product: add `CERN-OHL-P v2` and the repository URL (or a short URL / QR code) when the URL exists |
| Changelog and tagged releases | partial | [`CHANGELOG.md`](../CHANGELOG.md) seeded; no git tag |
| Contribution guide, code of conduct | done | [`CONTRIBUTING.md`](../CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](../CODE_OF_CONDUCT.md); the report contact is missing |
| Issue templates | n/a | Not added: no hosting platform is chosen, and `.github/` only works on GitHub. Add one "design review" template (claim, datasheet reference, proposed change) once the host is known |
| Reproducible build | partial | One command with Nix, but nixpkgs is not pinned (no `flake.nix`/`flake.lock`), so KiCad and the library versions drift |
| Design in a single language | partial | See section 5 |

### Open-hardware logo: rules of use

- The **open source hardware logo** (the gear) may be put on hardware that meets the definition, without asking
  anyone. It is a self-declaration: it must not suggest certification or endorsement by OSHWA. Do not use it on
  a board whose files are not published. KiCad ships it as `Symbol:OSHW-Logo…` footprints.
- The **OSHWA certification mark** (logo with a UID) is a different thing: only after certification, only with
  the UID assigned to this hardware, and only on the certified version.
- Today: no logo on the mock-ups. Add the gear on the first routed board published with its sources; add the
  certification mark only after certification.
- Do not put third-party logos (Raspberry Pi, Pmod, TI) on the silkscreen; names used to describe compatibility
  are fine.

## 5. Language recommendation

Today: English for `README.md`, `plan.md`, the scripts, the silkscreen and the commit messages; French for
`docs/io4.md` (the main design document), `docs/review-2026-12-03.md` and everything in `archive/v0.3/`.

**Recommended: English as the single reference language.**

- **Translate `docs/io4.md` to English** and make that the maintained version. It holds the BOM, the uses and the
  safety analysis: the parts a builder most needs, and the parts OSHWA reviewers and most contributors read.
- **Do not keep two live versions.** The document changes with every revision; two copies will diverge, and a
  wrong value in one of them is worse than no translation. If French is wanted, keep it as a dated snapshot in
  `docs/fr/` with a header pointing to the English reference.
- **Leave `docs/review-2026-12-03.md` in French**, as a dated record. It already has an English "superseded"
  header; add a five-line English summary of the findings at the top.
- **Leave `archive/v0.3/` as it is**, with a short English note in its README (old project, French, not
  maintained, references to files that are not in this repository).

The translation was not done as part of this work.

## 6. Changes proposed in files not edited here

| File | Proposal |
|---|---|
| `README.md` | Add a "License" section pointing to `LICENSE.md`; links to `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/third-party.md`; an inline render; a line "not affiliated with Raspberry Pi Ltd or Digilent"; say that the pictures are renders |
| `.gitignore` | Add KiCad and tool leftovers: `*.kicad_sch-bak`, `*.kicad_pcb-bak`, `_autosave-*`, `*.lck`, `~*.lck`, `*.dsn`, `*.ses` (Freerouting), `result` and `.direnv/` (Nix), editor and assistant folders (`.vscode/`, `.idea/`, `.claude/`). Decide whether fabrication outputs are tracked or built for releases |
| `archive/v0.3/.gitignore` | Its paths (`datasheets/*.pdf`, `modele/rendus/…`) belong to the old tree and match nothing here; remove it or reduce it to `__pycache__/` |
| `hardware/gen/build.sh` | `ROUTE=1` calls `route.py`, which is not in the repository (fails); the header comment still gives `BOARDS="txu4 can"` (txu4 no longer exists); `PYTHONPATH` hard-codes `python3.14`; nixpkgs is unpinned (add `flake.nix` + `flake.lock`) |
| `hardware/gen/mockup.py`, boards | Rebuild or remove `lk-carrier`, `lk-can`, `lk-power` (stale v0.2 silk, set aside); add SPDX headers if per-file notices are preferred over `REUSE.toml` |
| `docs/io4.md` | English translation (section 5); exact TVS part number; name the RP2040 i2c-tiny-usb port actually used |
| `docs/plan.md` | "Later boards" firmwares without a repository (pico-1wire, UPDI, PicoGlitcher-style): name them so their licences can be listed |

## 7. Proposed final layout

```
levelkit/
├── README.md               overview, status, picture, quick start, licence summary
├── LICENSE.md              which licence covers which path
├── LICENSES/               SPDX licence texts
├── REUSE.toml
├── CHANGELOG.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── flake.nix, flake.lock   pinned KiCad for the build (proposed)
├── docs/
│   ├── plan.md
│   ├── io4.md              English reference (to translate)
│   ├── assembly.md         soldering order, variants, inspection (to write)
│   ├── usage.md            quick start per protocol, safety limits (to write)
│   ├── testing.md          bench procedure and results (to write)
│   ├── third-party.md
│   ├── open-source-checklist.md
│   ├── reviews/2026-12-03.md
│   ├── fr/                 optional dated French snapshots
│   └── img/                photos of built boards, renders
├── hardware/
│   ├── io4/                io4.kicad_pro, .kicad_sch, .kicad_pcb, bom.csv
│   ├── carrier/
│   ├── lib/                project symbols/footprints, self-drawn only
│   └── mockup/             today's hardware/gen + hardware/boards, once the real design exists
├── firmware/               pin configurations + UF2 build script, no upstream source
└── archive/
    └── standing-bricks-v0.3/   old project, read-only
```

Fabrication outputs (Gerbers, drill, position, schematic PDF, STEP) attached to tagged releases
(`io4-v1.0`), one tag per manufactured revision, matching the silkscreen.

## 8. Decisions for the owner

1. Git identity for the public history: keep the current pseudonym and e-mail alias, or re-author before the
   first push; keep or drop the `Co-Authored-By` trailers.
2. Licences: confirm CERN-OHL-P-2.0 / MIT / CC-BY-4.0, or choose the reciprocal set (CERN-OHL-W or -S,
   CC-BY-SA-4.0). Then remove the "PROPOSED" notices in `LICENSE.md` and `REUSE.toml`.
3. Copyright holder: "levelkit contributors" or a name.
4. Hosting platform, repository URL, and a contact for code-of-conduct reports.
5. Language: translate `io4.md` to English (recommended) or keep it bilingual.
6. Archive: publish `archive/v0.3/` whole, boards only, or not at all; rename it.
7. Which RP2040 port of i2c-tiny-usb is used.
8. OSHWA certification: aim for it at the first manufactured IO-4, or not.
