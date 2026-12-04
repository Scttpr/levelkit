#!/usr/bin/env bash
# Build the levelkit IO-4 firmwares from pinned upstream commits.
#
#   firmware/build.sh                 # everything, pico2 + pico
#   firmware/build.sh pico-serprog    # one firmware
#   BOARDS=pico2 firmware/build.sh    # one board
#
# For each firmware/<name>/ : fetch REPO at COMMIT (upstream.env), apply
# *.patch in name order, configure with CMake, copy the UF2 to firmware/out/.
# The toolchain comes from nix (pico-sdk with submodules, cmake, ninja,
# gcc-arm-embedded, picotool, pioasm, python3); nothing is installed.
#
# Environment:
#   NIXPKGS   flake ref for the toolchain          (default: nixpkgs)
#             pin it, e.g. github:NixOS/nixpkgs/<rev>, for a reproducible build
#   WORK      where upstream sources and build trees go
#             (default: ${XDG_CACHE_HOME:-~/.cache}/levelkit-fw)
#   OUT       where UF2 files go                    (default: firmware/out)
#   BOARDS    space-separated PICO_BOARD list       (default: "pico2 pico")
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
NIXPKGS=${NIXPKGS:-nixpkgs}
WORK=${WORK:-${XDG_CACHE_HOME:-$HOME/.cache}/levelkit-fw}
OUT=${OUT:-$HERE/out}
BOARDS=${BOARDS:-pico2 pico}
ALL="debugprobe pico-serprog pico-dirtyjtag bluetag i2c-interface logicanalyzer sigrok-pico"

# --- toolchain: re-exec inside a nix shell -----------------------------------
if [ -z "${LEVELKIT_FW_ENV:-}" ]; then
    command -v nix >/dev/null || { echo "nix is required (or set LEVELKIT_FW_ENV=1 with PICO_SDK_PATH, cmake, ninja, arm-none-eabi-gcc, picotool, python3 on PATH)" >&2; exit 1; }
    pkg() { nix build --no-link --print-out-paths "$NIXPKGS#$1" | head -n1; }
    sdk=$(nix build --no-link --print-out-paths --impure --expr \
        "(builtins.getFlake \"$NIXPKGS\").legacyPackages.\${builtins.currentSystem}.pico-sdk.override { withSubmodules = true; }")
    export PICO_SDK_PATH=$sdk/lib/pico-sdk
    export LEVELKIT_PICOTOOL_DIR=$(pkg picotool)/lib/cmake/picotool
    export LEVELKIT_PIOASM_DIR=$(pkg pioasm)/lib/cmake/pioasm
    export LEVELKIT_FW_ENV=1 NIXPKGS WORK OUT BOARDS
    exec nix shell "$NIXPKGS"#{cmake,ninja,gcc-arm-embedded,python3,git,gcc} \
        --command bash "${BASH_SOURCE[0]}" "$@"
fi

log() { printf '\n== %s\n' "$*"; }

# --- fetch + patch -----------------------------------------------------------
# Leaves a pristine, patched tree in $WORK/<name>/src (re-created when the pin
# or a patch changes).
prepare() {
    local name=$1 dir=$WORK/$1 REPO COMMIT LICENSE SUBDIR SUBMODULES p stamp
    # shellcheck disable=SC1090
    . "$HERE/$name/upstream.env"
    stamp=$(cat "$HERE/$name/upstream.env" "$HERE/$name"/*.patch 2>/dev/null | sha256sum | cut -c1-16)
    if [ "$(cat "$dir/.stamp" 2>/dev/null)" = "$stamp" ]; then return; fi
    rm -rf "$dir"; mkdir -p "$dir/src"
    git -C "$dir/src" init -q
    git -C "$dir/src" config core.autocrlf false
    git -C "$dir/src" remote add origin "$REPO"
    git -C "$dir/src" fetch -q --depth 1 origin "$COMMIT"
    git -C "$dir/src" checkout -q FETCH_HEAD
    [ "$(git -C "$dir/src" rev-parse HEAD)" = "$COMMIT" ] || { echo "$name: commit mismatch" >&2; exit 1; }
    for p in $SUBMODULES; do
        git -C "$dir/src" submodule update -q --init --recursive --depth 1 -- "$p"
    done
    for p in "$HERE/$name"/*.patch; do
        [ -e "$p" ] || continue
        # --ignore-whitespace: some upstreams use CRLF, the patches are LF
        git -C "$dir/src" apply --ignore-whitespace "$p"
        echo "   applied $(basename "$p")"
    done
    echo "$stamp" > "$dir/.stamp"
}

# --- configure + build one firmware for one board ----------------------------
# build <name> <board> <uf2 basename produced by upstream> [cmake args...]
build() {
    local name=$1 board=$2 uf2=$3; shift 3
    local dir=$WORK/$name SUBDIR
    SUBDIR=$(. "$HERE/$name/upstream.env"; echo "$SUBDIR")
    local b=$dir/build-$board
    log "$name / $board"
    rm -rf "$b"
    PICO_BOARD=$board cmake -S "$dir/src/$SUBDIR" -B "$b" -G Ninja \
        -DPICO_SDK_PATH="$PICO_SDK_PATH" -DPICO_BOARD="$board" \
        -Dpicotool_DIR="$LEVELKIT_PICOTOOL_DIR" -Dpioasm_DIR="$LEVELKIT_PIOASM_DIR" \
        -DCMAKE_BUILD_TYPE=Release "$@" > "$b.configure.log" 2>&1 \
        || { tail -n 30 "$b.configure.log"; return 1; }
    cmake --build "$b" > "$b.build.log" 2>&1 || { grep -B2 -A12 -m5 'error' "$b.build.log" || tail -n 30 "$b.build.log"; return 1; }
    mkdir -p "$OUT"
    [ -e "$OUT/.gitignore" ] || echo '*' > "$OUT/.gitignore"
    cp "$b/$uf2" "$OUT/$name-io4-$board.uf2"
    echo "   -> $OUT/$name-io4-$board.uf2"
}

# --- per-firmware recipes ----------------------------------------------------
fw_debugprobe()     { build debugprobe     "$1" "debugprobe_on_$1.uf2"; }   # stock pins, no patch
fw_pico-serprog()   { build pico-serprog   "$1" pico_serprog.uf2; }
fw_pico-dirtyjtag() { build pico-dirtyjtag "$1" dirtyJtag.uf2; }
fw_bluetag()        { build bluetag        "$1" blueTag.uf2; }
fw_i2c-interface()  { build i2c-interface  "$1" i2c_adapter.uf2; }
fw_sigrok-pico()    { build sigrok-pico    "$1" pico_sdk_sigrok.uf2; }
fw_logicanalyzer()  {                       # upstream derives PICO_BOARD from BOARD_TYPE
    case $1 in
        pico2) build logicanalyzer "$1" LogicAnalyzer.uf2 -DBOARD_TYPE=BOARD_PICO_2 ;;
        pico)  build logicanalyzer "$1" LogicAnalyzer.uf2 -DBOARD_TYPE=BOARD_PICO ;;
        *)     echo "logicanalyzer: no BOARD_TYPE for $1" >&2; return 1 ;;
    esac
}

# --- main --------------------------------------------------------------------
[ $# -gt 0 ] || set -- $ALL
ok=() failed=()
for name in "$@"; do
    declare -F "fw_$name" >/dev/null || { echo "unknown firmware: $name (known: $ALL)" >&2; exit 2; }
    log "$name: fetch"
    if ! prepare "$name"; then
        for board in $BOARDS; do failed+=("$name/$board (fetch or patch)"); done
        continue
    fi
    for board in $BOARDS; do
        if "fw_$name" "$board"; then ok+=("$name/$board"); else failed+=("$name/$board"); fi
    done
done

if [ -d "$OUT" ]; then (cd "$OUT" && sha256sum -- *.uf2 > SHA256SUMS 2>/dev/null || true); fi
log "built:  ${ok[*]:-none}"
echo "== failed: ${failed[*]:-none}"
echo "== toolchain: pico-sdk $(sed -n 's/.*PICO_SDK_VERSION_\(MAJOR\|MINOR\|REVISION\) \([0-9]*\).*/\2/p' "$PICO_SDK_PATH/pico_sdk_version.cmake" | paste -sd.), $(arm-none-eabi-gcc --version | head -n1)"
[ ${#failed[@]} -eq 0 ]
