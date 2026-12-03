#!/usr/bin/env bash
# Dossier complet des briques -> modele/rendus/briques-dossier.pdf (après generer.sh) :
#   couverture + sommaire · explications et vues 3D (explication.html) · scénario Pico + plan + ADR-0020/0021 · plans PCB 1:1 ·
#   fiches composants · datasheets officielles en annexe (si présentes : scripts/fetch-datasheets.sh).
# Le PDF contient les datasheets (copyright fabricant) : il n'est pas versionné (.gitignore).
set -euo pipefail
cd "$(dirname "$0")"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
nix shell nixpkgs#python3 nixpkgs#pandoc nixpkgs#python3Packages.weasyprint nixpkgs#qpdf nixpkgs#dejavu_fonts -c bash -c "
  set -e
  python3 dossier.py '$T' > '$T/datasheets.txt'
  weasyprint '$T/dossier-debut.html' '$T/debut.pdf'
  weasyprint explication.html '$T/explication.pdf'
  weasyprint '$T/dossier-suite.html' '$T/suite.pdf'
  qpdf --empty --pages '$T/debut.pdf' '$T/explication.pdf' '$T/suite.pdf' \$(cat '$T/datasheets.txt') -- ../rendus/briques-dossier.pdf
"
echo "PDF : modele/rendus/briques-dossier.pdf ($(wc -l < "$T/datasheets.txt" 2>/dev/null || echo 0) datasheets en annexe)"
