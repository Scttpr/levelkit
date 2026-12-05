#!/usr/bin/env bash
# IO-4: placement -> Freerouting -> pours and stitching -> DRC -> golden netlist check.
#   hardware/io4/route.sh            full run (rewrites io4.kicad_pcb)
#   PASSES=80 hardware/io4/route.sh  more autorouter passes
# Exit 1 if DRC reports an error or the board differs from nets.json.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd); FLAKE=${FLAKE:-$ROOT}   # repo flake (flake.lock pins nixpkgs)
source ../tools/kicad-env.sh
FR=$(nix build --no-link --print-out-paths "$FLAKE#freerouting")/bin/freerouting
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
py layout.py place 2>&1 | grep -v "Adding duplicate"
"$FR" -de io4.dsn -do "$TMP/io4.ses" --router.autorouter.max_passes="${PASSES:-50}" --gui.enabled=false \
  > "$TMP/fr.log" 2>&1 || { tail -20 "$TMP/fr.log"; exit 1; }
grep -E "Auto-routing stage completed" "$TMP/fr.log" | sed 's/.*INFO *//'
py layout.py import "$TMP/io4.ses" 2>&1 | grep -v "Adding duplicate"
rm -f io4.dsn
"$KICAD_CLI" pcb drc --refill-zones --save-board --severity-error --exit-code-violations -o "$TMP/drc.txt" io4.kicad_pcb \
  || { grep -A4 '^\[' "$TMP/drc.txt"; exit 1; }
echo "DRC: no error"
py ../tools/check_netlist.py nets.json io4.kicad_pcb --quiet
