# Security Policy

## Reporting a vulnerability

Please report security issues **privately**, not in a public issue:

- Open a [private vulnerability report](https://github.com/scttpr/levelkit/security/advisories/new) on the
  repository (Security tab → "Report a vulnerability"), or
- send a direct message to the repository owner on GitHub.

You will get an acknowledgement within 7 days. Please give us a reasonable time to investigate and publish a
fix before any public disclosure.

## Scope

What we consider in scope:

- the CI workflow and build scripts in this repository (`.github/workflows/`, `firmware/build.sh`,
  `hardware/tools/`): anything that could execute attacker-controlled code or leak a secret in CI;
- the firmware build: `firmware/build.sh` fetches upstream repositories at pinned commits over HTTPS — a
  compromised upstream or a MITM on a non-pinned reference would be in scope;
- the published fabrication files, if a flaw in them could damage hardware (the board is a tool that connects
  to unknown, possibly hostile targets: its own protection limits are documented in `docs/io4.md`, and a
  claim there that turns out wrong is a security-relevant bug for the user).

Out of scope: physical attacks on a target device, social engineering, and issues in third-party upstream
firmware repositories (report those upstream).

## Safe-harbor note

levelkit is a hardware-hacking tool: connecting it to a target applies voltages to that target. The
documented limits (VREF max 5.5 V, never 12 V on a signal line, GND first) are safety instructions; a design
flaw that violates them is reportable under this policy.
