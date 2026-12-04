#!/usr/bin/env bash
# levelkit: checks + every file JLCPCB needs, in one command.
#
#   hardware/tools/export_fab.sh [options] BOARD_DIR | BOARD.kicad_pcb
#
#   hardware/tools/export_fab.sh hardware/io4                                   the real board
#   hardware/tools/export_fab.sh --mockup --golden hardware/io4/nets.json \
#                                hardware/boards/lk-io4.kicad_pcb               the script-generated mock-up
#
# Steps (KiCad through nix, as hardware/gen/build.sh):
#   1 ERC on NAME.kicad_sch, netlist of the schematic against the golden netlist      (skipped without schematic)
#   2 design rules file NAME.kicad_dru identical to hardware/fab/jlcpcb.kicad_dru
#   3 DRC on NAME.kicad_pcb (zones refilled, schematic parity if there is a schematic), board against the golden
#     netlist
#   -- any failure stops here (exit 1) unless --mockup --
#   4 Gerbers + Excellon drill, zipped flat for JLCPCB
#   5 position file -> JLCPCB CPL; BOARD_DIR/bom.csv -> JLCPCB BOM (skipped with a message if there is no bom.csv;
#     a bom.csv that does not match the board, designator by designator, is reported and makes the run fail)
#   6 schematic PDF, renders (top, bottom, 3D), STEP
#
# Options:
#   --mockup           keep going after failed checks; every output is tagged NOT FOR FABRICATION
#   --strict           ERC / DRC warnings fail too
#   --out DIR          output directory (default hardware/fab/out/NAME)
#   --golden FILE      golden netlist (default BOARD_DIR/nets.json if it exists)
#   --bom FILE         BOM source (default BOARD_DIR/bom.csv)
#   --pick REF=MPN     build variant to put in the JLCPCB BOM when bom.csv lists REF on several lines
#                      (--pick U1=TXU0304PWR; default: the first line); repeatable
#   --with-tht         also put through-hole parts in the CPL and BOM (default: SMD only, headers soldered by hand)
#   --raw-rotations    do not apply hardware/fab/cpl_rotations.csv to the CPL
#   --no-3d            skip renders and STEP (slow)
# Exit: 0 files written and all checks passed; 1 a check failed (with --mockup: files written anyway); 2 usage.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FAB=$(cd "$HERE/../fab" && pwd)
BOMBAD=0 MOCKUP=0 STRICT="" OUT="" GOLDEN="" BOM="" RAW="" NO3D=0 INPUT="" SMD=(--smd-only) PICKS=()
usage() { sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mockup) MOCKUP=1 ;;
    --strict) STRICT="--strict" ;;
    --out) OUT=$2; shift ;;
    --golden) GOLDEN=$2; shift ;;
    --bom) BOM=$2; shift ;;
    --pick) PICKS+=(--pick "$2"); shift ;;
    --with-tht) SMD=() ;;
    --raw-rotations) RAW="--raw" ;;
    --no-3d) NO3D=1 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "unknown option $1" >&2; usage >&2; exit 2 ;;
    *) [[ -z "$INPUT" ]] || { echo "one board at a time" >&2; exit 2; }; INPUT=$1 ;;
  esac
  shift
done
[[ -n "$INPUT" ]] || { usage >&2; exit 2; }

if [[ -d "$INPUT" ]]; then
  DIR=$(cd "$INPUT" && pwd)
  shopt -s nullglob; pcbs=("$DIR"/*.kicad_pcb); shopt -u nullglob
  if [[ ${#pcbs[@]} -ne 1 ]]; then
    echo "$INPUT: ${#pcbs[@]} .kicad_pcb file(s); give the board file itself" >&2; exit 2
  fi
  PCB=${pcbs[0]}
elif [[ -f "$INPUT" && "$INPUT" == *.kicad_pcb ]]; then
  DIR=$(cd "$(dirname "$INPUT")" && pwd); PCB="$DIR/$(basename "$INPUT")"
else
  echo "$INPUT: not a directory or a .kicad_pcb" >&2; exit 2
fi
NAME=$(basename "$PCB" .kicad_pcb)
SCH="$DIR/$NAME.kicad_sch"; [[ -f "$SCH" ]] || SCH=""
if [[ -z "$GOLDEN" && -f "$DIR/nets.json" ]]; then GOLDEN="$DIR/nets.json"; fi
if [[ -n "$GOLDEN" && ! -f "$GOLDEN" ]]; then echo "$GOLDEN: no such file" >&2; exit 2; fi
[[ -n "$BOM" ]] || BOM="$DIR/bom.csv"
OUT=${OUT:-$FAB/out/$NAME}
mkdir -p "$OUT/reports" "$OUT/gerbers"
OUT=$(cd "$OUT" && pwd); REP="$OUT/reports"; GBR="$OUT/gerbers"
# stale outputs of a previous run must not end up in the zip
rm -f "${GBR:?}"/* "${OUT:?}"/NOT-FOR-FABRICATION.txt "${OUT:?}"/*.zip "${OUT:?}"/*.csv

# shellcheck source=kicad-env.sh
source "$HERE/kicad-env.sh"
quiet() { grep -v -e 'Debug: Adding duplicate' || true; }
cli() { "$KICAD_CLI" "$@" 2>&1 | quiet; return "${PIPESTATUS[0]}"; }
pyq() { py "$@" 2>&1 | quiet; return "${PIPESTATUS[0]}"; }
step() { printf '\n== %s\n' "$*"; }
FAILED=()
fail() { FAILED+=("$1"); echo "  FAILED: $1"; }

echo "board   $PCB"
echo "kicad   $("$KICAD_CLI" version)"
echo "output  $OUT"

# ------------------------------------------------------------------ 1 schematic
if [[ -n "$SCH" ]]; then
  step "ERC  $SCH"
  cli sch erc --format report --severity-error --severity-warning -o "$REP/erc.rpt" "$SCH" >/dev/null || true
  if cli sch erc --format json --severity-error --severity-warning -o "$REP/erc.json" "$SCH" >/dev/null \
     && [[ -f "$REP/erc.json" ]]; then
    pyq "$HERE/jlc_files.py" erc "$REP/erc.json" $STRICT || fail "ERC errors (see $REP/erc.rpt)"
  else
    fail "ERC could not run"
  fi
  if [[ -n "$GOLDEN" ]]; then
    step "schematic netlist against $GOLDEN"
    if cli sch export netlist --format kicadxml -o "$REP/netlist.xml" "$SCH" >/dev/null; then
      if ! pyq "$HERE/check_netlist.py" "$GOLDEN" "$REP/netlist.xml" | tee "$REP/netlist-check-sch.txt"; then
        fail "schematic differs from the golden netlist"      # pipefail: the checker's exit code
      fi
    else
      fail "netlist export"
    fi
  fi
else
  step "no $NAME.kicad_sch next to the board: ERC, schematic netlist check, parity and PDF skipped"
fi

# ------------------------------------------------------------------ 2 design rules
step "design rules"
if [[ ! -f "$DIR/$NAME.kicad_dru" ]]; then
  fail "no $NAME.kicad_dru: DRC ran WITHOUT the JLCPCB rules (cp hardware/fab/jlcpcb.kicad_dru $DIR/$NAME.kicad_dru)"
elif ! cmp -s "$DIR/$NAME.kicad_dru" "$FAB/jlcpcb.kicad_dru"; then
  fail "$NAME.kicad_dru differs from hardware/fab/jlcpcb.kicad_dru"
else
  echo "  $NAME.kicad_dru = hardware/fab/jlcpcb.kicad_dru"
fi

# ------------------------------------------------------------------ 3 board
step "DRC  $PCB"
PARITY=(); [[ -z "$SCH" ]] || PARITY=(--schematic-parity)
cli pcb drc --format report --severity-error --severity-warning --refill-zones "${PARITY[@]}" \
  -o "$REP/drc.rpt" "$PCB" >/dev/null || true
if cli pcb drc --format json --severity-error --severity-warning --refill-zones "${PARITY[@]}" \
     -o "$REP/drc.json" "$PCB" >/dev/null && [[ -f "$REP/drc.json" ]]; then
  pyq "$HERE/jlc_files.py" drc "$REP/drc.json" $STRICT || fail "DRC errors or unrouted nets (see $REP/drc.rpt)"
else
  fail "DRC could not run"
fi
if [[ -n "$GOLDEN" ]]; then
  step "board netlist against $GOLDEN"
  if ! pyq "$HERE/check_netlist.py" "$GOLDEN" "$PCB" | tee "$REP/netlist-check-pcb.txt"; then
    fail "board differs from the golden netlist"
  fi
else
  step "no golden netlist (BOARD_DIR/nets.json or --golden): netlist check skipped"
fi

TAG=""
if [[ ${#FAILED[@]} -gt 0 ]]; then
  printf '\n%d check(s) failed:\n' "${#FAILED[@]}"; printf '  - %s\n' "${FAILED[@]}"
  if [[ $MOCKUP -eq 0 ]]; then
    echo "Nothing exported. Fix the board, or use --mockup to export anyway (not for fabrication)."
    exit 1
  fi
  TAG="-MOCKUP"
  { echo "NOT FOR FABRICATION: exported with --mockup although these checks failed:"
    printf '  - %s\n' "${FAILED[@]}"; } > "$OUT/NOT-FOR-FABRICATION.txt"
  echo "--mockup: exporting anyway, outputs tagged NOT FOR FABRICATION"
fi

# ------------------------------------------------------------------ 4 gerbers + drill
step "Gerbers + drill"
LAYERS="F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
cli pcb export gerbers --layers "$LAYERS" --subtract-soldermask --check-zones -o "$GBR/" "$PCB" >/dev/null
cli pcb export drill --format excellon --excellon-units mm --excellon-zeros-format decimal \
  --excellon-oval-format alternate --drill-origin absolute --excellon-separate-th \
  --generate-map --map-format pdf -o "$GBR/" "$PCB" >/dev/null
shopt -s nullglob
for f in "$GBR"/*.pdf; do mv -f "$f" "$REP/"; done
for f in "$GBR"/*.gbrjob; do mv -f "$f" "$REP/"; done
for ext in gtl gbl gtp gbp gto gbo gts gbs gm1; do
  found=("$GBR"/*."$ext")
  [[ ${#found[@]} -eq 1 && -s "${found[0]}" ]] || { echo "  missing Gerber .$ext"; exit 1; }
done
for f in "$GBR"/*.drl; do grep -q '^X' "$f" || mv -f "$f" "$REP/"; done      # empty NPTH file: keep it out of the zip
drills=("$GBR"/*.drl)
[[ ${#drills[@]} -gt 0 ]] || { echo "  no drill file"; exit 1; }
shopt -u nullglob
[[ -z "$TAG" ]] || cp "$OUT/NOT-FOR-FABRICATION.txt" "$GBR/"
pyq "$HERE/jlc_files.py" zip "$OUT/$NAME$TAG-gerbers.zip" "$GBR"/*
for d in "${drills[@]}"; do
  echo "  $(basename "$d"): $(grep -c '^X' "$d" || true) hole(s), $(grep -c '^T[0-9]*C' "$d" || true) tool(s)"
done

# ------------------------------------------------------------------ 5 assembly files
step "CPL + BOM (JLCPCB assembly)"
cli pcb export pos --format csv --units mm --side both "${SMD[@]}" --exclude-dnp \
  -o "$REP/$NAME-pos-kicad.csv" "$PCB" >/dev/null
pyq "$HERE/jlc_files.py" cpl "$REP/$NAME-pos-kicad.csv" "$OUT/$NAME$TAG-cpl.csv" \
  --rotations "$FAB/cpl_rotations.csv" $RAW
if [[ -f "$BOM" ]]; then
  GOLD=(); [[ -z "$GOLDEN" ]] || GOLD=(--golden "$GOLDEN")
  cli pcb export pos --format csv --units mm --side both -o "$REP/$NAME-pos-all-kicad.csv" "$PCB" >/dev/null
  if ! pyq "$HERE/jlc_files.py" bom "$BOM" "$OUT/$NAME$TAG-bom.csv" --cpl "$OUT/$NAME$TAG-cpl.csv" \
       --pos-all "$REP/$NAME-pos-all-kicad.csv" "${GOLD[@]}" "${PICKS[@]}"; then
    BOMBAD=1
    echo "  FAILED: $BOM is unreadable or does not match the board (BOM MISMATCH / BOM ERROR lines above)"
    if [[ $MOCKUP -eq 0 ]]; then
      mv -f "$OUT/$NAME$TAG-bom.csv" "$REP/$NAME-bom-REJECTED.csv" 2>/dev/null || true
      echo "  Gerbers and CPL are written; no JLCPCB BOM. Fix bom.csv and run again."
    fi
  fi
else
  echo "  BOM: $BOM not found: no JLCPCB BOM written (a bare-board order needs only the Gerber zip)"
fi

# ------------------------------------------------------------------ 6 documentation
step "PDF, renders, STEP"
if [[ -n "$SCH" ]]; then
  cli sch export pdf -o "$OUT/$NAME-schematic.pdf" "$SCH" >/dev/null && echo "  $NAME-schematic.pdf"
fi
if [[ $NO3D -eq 0 ]]; then
  R=(pcb render --quality high --width 1400 --use-board-stackup-colors --background opaque)
  cli "${R[@]}" --side top --height 1000 -o "$OUT/$NAME-top.png" "$PCB" >/dev/null && echo "  $NAME-top.png"
  cli "${R[@]}" --side bottom --height 1000 -o "$OUT/$NAME-bottom.png" "$PCB" >/dev/null && echo "  $NAME-bottom.png"
  cli "${R[@]}" --side top --height 1050 --rotate '-40,0,25' --zoom 0.8 --perspective --floor \
    -o "$OUT/$NAME-3d.png" "$PCB" >/dev/null && echo "  $NAME-3d.png"
  if cli pcb export step --subst-models --force -o "$OUT/$NAME.step" "$PCB" >/dev/null && [[ -s "$OUT/$NAME.step" ]]; then
    echo "  $NAME.step"
  else
    echo "  STEP export failed (3D models missing?)"; [[ $MOCKUP -eq 1 ]] || exit 1
  fi
else
  echo "  --no-3d: renders and STEP skipped"
fi

step "done: $OUT"
ls -1 "$OUT" | sed 's/^/  /'
if [[ -n "$TAG" ]]; then
  [[ $BOMBAD -eq 0 ]] || echo "bom.csv does not match the board (see BOM MISMATCH lines)"
  echo "NOT FOR FABRICATION (${#FAILED[@]} failed check(s), see NOT-FOR-FABRICATION.txt)"
  exit 1
fi
if [[ $BOMBAD -eq 1 ]]; then
  echo "Board checks passed, but bom.csv does not match the board: bare-board order only, no assembly files."
  exit 1
fi
echo "All checks passed. Upload $NAME-gerbers.zip (+ $NAME-bom.csv and $NAME-cpl.csv for assembly)."
