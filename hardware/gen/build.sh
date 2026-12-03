#!/usr/bin/env bash
# levelkit mock-ups: generate boards (pcbnew API), optional autoroute, then renders.
#   hardware/gen/build.sh                 all boards
#   BOARDS="txu4 can" hardware/gen/build.sh
#   ROUTE=1 hardware/gen/build.sh         + Freerouting preview (2 layers)
set -euo pipefail
cd "$(dirname "$0")"
KICAD=$(nix build --no-link --print-out-paths nixpkgs#kicad)
BASE=$(grep -o '/nix/store/[a-z0-9]*-kicad-base-[0-9.]*' "$KICAD/bin/kicad-cli" | head -1)
FPS=$(grep -o '/nix/store/[a-z0-9]*-kicad-footprints-[a-z0-9]*' "$KICAD/bin/kicad-cli" | head -1)
P3D=$(grep -o '/nix/store/[a-z0-9]*-kicad-packages3d-[a-z0-9]*' "$KICAD/bin/kicad-cli" | head -1)
export KICAD_FOOTPRINT_DIR="$FPS/share/kicad/footprints"
export KICAD10_3DMODEL_DIR="$P3D/share/kicad/3dmodels" KICAD9_3DMODEL_DIR="$P3D/share/kicad/3dmodels"
export PYTHONPATH="$BASE/lib/python3.14/site-packages"
export BOARDS="${BOARDS:-io4}"   # carrier: next; can, power: set aside
nix shell nixpkgs#python3 -c python3 -B mockup.py 2>&1 | grep -v "Debug: Adding duplicate"
if [[ "${ROUTE:-0}" == 1 ]]; then nix shell nixpkgs#python3 -c python3 -B route.py; fi
R=../../renders; B=../boards; CLI="$KICAD/bin/kicad-cli"
for b in $BOARDS; do
  P="$B/lk-$b.kicad_pcb"
  "$CLI" pcb render --side top --quality high --width 1400 --height 1000 --use-board-stackup-colors --background opaque -o "$R/lk-$b-top.png" "$P" >/dev/null
  "$CLI" pcb render --side bottom --quality high --width 1400 --height 1000 --use-board-stackup-colors --background opaque -o "$R/lk-$b-bottom.png" "$P" >/dev/null
  "$CLI" pcb render --side top --quality high --width 1400 --height 1050 --use-board-stackup-colors --rotate '-40,0,25' --zoom 0.8 --perspective --floor --background opaque -o "$R/lk-$b-3d.png" "$P" >/dev/null
  "$CLI" pcb export step --subst-models --force -o "$B/lk-$b.step" "$P" >/dev/null 2>&1 || true
  echo "rendered $b"
done
