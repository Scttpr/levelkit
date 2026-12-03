#!/usr/bin/env bash
# Assemble modele/rendus/briques-vues.pdf (après generer.sh) : galerie 3D, principe, choix, familles, une page par brique.
# Tout vient de explication.html (à tenir à jour avec le plan et generer.py).
set -euo pipefail
cd "$(dirname "$0")"
nix shell nixpkgs#python3Packages.weasyprint nixpkgs#dejavu_fonts -c weasyprint explication.html ../rendus/briques-vues.pdf
echo "PDF : modele/rendus/briques-vues.pdf"
