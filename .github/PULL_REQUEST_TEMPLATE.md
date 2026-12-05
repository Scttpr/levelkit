## What and why

<!-- One or two sentences: what this changes and why. Link the issue if there is one. -->

## Checks

- [ ] `hardware/tools/export_fab.sh --no-3d hardware/io4` ends with "All checks passed" (or this PR is docs-only)
- [ ] `py hardware/tools/selftest.py <tmp>` passes
- [ ] `py hardware/tools/gen_golden.py --check` passes (or `nets.json` was regenerated on purpose)
- [ ] docs and `CHANGELOG.md` updated
- [ ] `nix shell nixpkgs#reuse -c reuse lint` passes (new files are covered by `REUSE.toml`)

## Design-rule reminder

Hand-solderable parts only; every claim backed by a datasheet reference (document number + revision + section);
anything not yet verified is marked `VERIFY`; no manufacturer files committed; KiCad standard library footprints
only; stock firmware first; safe by default (state the worst case with numbers).
