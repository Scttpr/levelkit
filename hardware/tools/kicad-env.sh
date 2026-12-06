# Source this file: finds KiCad through nix and exports
#   KICAD_CLI            path of kicad-cli
#   PYTHONPATH           so that `import pcbnew` works
#   KICAD_FOOTPRINT_DIR  stock footprint libraries
#   KICAD{9,10}_3DMODEL_DIR
# and defines py(), a python3 that can import pcbnew (there is no python3 on PATH).
# Tools resolve from this repository's flake (flake.lock pins nixpkgs); set FLAKE=nixpkgs
# to use your registry instead. Set KICAD_CLI beforehand to use another KiCad
# (then PYTHONPATH etc. are left to you).
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
FLAKE=${FLAKE:-$ROOT}
if [[ -z "${KICAD_CLI:-}" ]]; then
  _kicad=$(nix build --no-link --print-out-paths "$FLAKE#kicad")
  _base=$(grep -o '/nix/store/[a-z0-9]*-kicad-base-[0-9.]*' "$_kicad/bin/kicad-cli" | head -1)
  _fps=$(grep -o '/nix/store/[a-z0-9]*-kicad-footprints-[a-z0-9]*' "$_kicad/bin/kicad-cli" | head -1)
  _p3d=$(grep -o '/nix/store/[a-z0-9]*-kicad-packages3d-[a-z0-9]*' "$_kicad/bin/kicad-cli" | head -1)
  export KICAD_CLI="$_kicad/bin/kicad-cli"
  export KICAD_FOOTPRINT_DIR="$_fps/share/kicad/footprints"
  export KICAD10_3DMODEL_DIR="$_p3d/share/kicad/3dmodels" KICAD9_3DMODEL_DIR="$_p3d/share/kicad/3dmodels"
  _site=$(echo "$_base"/lib/python3*/site-packages | awk '{print $1}')
  export PYTHONPATH="$_site${PYTHONPATH:+:$PYTHONPATH}"
  unset _kicad _base _fps _p3d _site
fi
py() {
  if [[ "$PYTHONPATH" == /nix/store/* ]] || ! command -v python3 >/dev/null 2>&1; then
    nix shell "$FLAKE#python3" -c python3 -B "$@"
  else
    python3 -B "$@"
  fi
}
