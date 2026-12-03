#!/usr/bin/env bash
# Génère les maquettes PCB des cartes level shifter v0.2 (ADR-0020 à ADR-0029) puis leurs rendus (KiCad 10 via nix).
#   modele/briques/generer.sh                  -> placement + rendus de toutes les briques
#   ROUTER=1 modele/briques/generer.sh         -> + routage automatique Freerouting (2 couches)
#   BRIQUES="uart spi" modele/briques/generer.sh
set -euo pipefail
cd "$(dirname "$0")"
KICAD=$(nix build --no-link --print-out-paths nixpkgs#kicad)
BASE=$(grep -o '/nix/store/[a-z0-9]*-kicad-base-[0-9.]*' "$KICAD/bin/kicad-cli" | head -1)
FPS=$(grep -o '/nix/store/[a-z0-9]*-kicad-footprints-[a-z0-9]*' "$KICAD/bin/kicad-cli" | head -1)
P3D=$(grep -o '/nix/store/[a-z0-9]*-kicad-packages3d-[a-z0-9]*' "$KICAD/bin/kicad-cli" | head -1)
export KICAD_FOOTPRINT_DIR="$FPS/share/kicad/footprints"
export KICAD10_3DMODEL_DIR="$P3D/share/kicad/3dmodels"
export PYTHONPATH="$BASE/lib/python3.14/site-packages"
export BRIQUES="${BRIQUES:-host-pico swd uart spi jtag i2c sonde scan power rs232}"

nix shell nixpkgs#python3 -c python3 generer.py
nix shell nixpkgs#python3 -c python3 verifier.py 2>&1 | grep -v "Debug: Adding duplicate"   # contrôle broche par broche contre le plan
if [[ "${ROUTER:-0}" == 1 ]]; then
  nix shell nixpkgs#python3 -c python3 router.py
fi

R=../rendus
CLI="$KICAD/bin/kicad-cli"
for b in $BRIQUES; do
  PCB="br-$b.kicad_pcb"
  "$CLI" pcb render --side top --quality high --width 1600 --height 1250 --use-board-stackup-colors \
    --background opaque -o "$R/br-$b-dessus.png" "$PCB"
  "$CLI" pcb render --side bottom --quality high --width 1600 --height 1250 --use-board-stackup-colors \
    --background opaque -o "$R/br-$b-dessous.png" "$PCB"
  "$CLI" pcb render --side top --quality high --width 1600 --height 1200 --use-board-stackup-colors \
    --rotate '-38,0,22' --zoom 0.85 --floor --perspective --background opaque -o "$R/br-$b-3d.png" "$PCB"
  "$CLI" pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --mode-single --fit-page-to-board \
    --exclude-drawing-sheet -o "$R/br-$b-plan.svg" "$PCB" >/dev/null
  "$CLI" pcb export step --subst-models --force -o "br-$b.step" "$PCB" >/dev/null
  echo "rendus : $R/br-$b-{dessus,dessous,3d}.png, $R/br-$b-plan.svg ; modèle 3D br-$b.step"
done
