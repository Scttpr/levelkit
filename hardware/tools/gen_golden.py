#!/usr/bin/env python3
"""Derive the golden netlist of IO-4 from the script-generated mock-up board, and cross-check it against
docs/io4.md (v0.4).

    source hardware/tools/kicad-env.sh
    py hardware/tools/gen_golden.py                 # rewrites hardware/io4/nets.json
    py hardware/tools/gen_golden.py --check         # only compares, exit 1 if nets.json is stale

Two independent sources are compared, neither is silently preferred:
  * the board  hardware/boards/lk-io4.kicad_pcb  (read with pcbnew: every REF.PAD -> net, value, footprint);
  * the prose  docs/io4.md, re-encoded by hand below.
docs/io4.md names parts by FUNCTION ("D3" = the Schottky, "RN4" = 4 x 100 R, "R 22 k"...), the board numbers them
by placement. So the encoding has two kinds of statements:
  * DOC_NAMED: the parts the doc names (ICs, diodes, arrays, switch, headers, LED) with the board designator
    that plays that role. The mapping is checked: value and footprint must fit, and every connection statement
    is evaluated through it.
  * DOC_CLAIMS: connections. Discrete resistors, capacitors and test pads are never referred to by designator:
    "one 22 k between VREF and GND" is satisfied by whichever board part has that value between those nets.
At the end every board component must have been claimed once, and every board pad must have been constrained by
some statement; whatever is left over is reported. Net *names* are not compared, only who is connected to whom.
Every disagreement is printed and stored in nets.json under "doc_mismatches". The connectivity written to
nets.json is always the board's; doc alternatives go to value_accept / footprint_accept, which
check_netlist.py accepts with a NOTE.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/boards/lk-io4.kicad_pcb"
OUT = ROOT / "hardware/io4/nets.json"
DOC = "docs/io4.md"
DOC_VERSION = "v0.4"

# ---------------------------------------------------------------- docs/io4.md, table "Valeurs": named parts
# doc name: (board designator, values the doc gives, footprint the doc implies or None, kind)
# kind "rc" = compare as a number, "part" = part number, "label" = the doc gives no orderable value
_ARR = "R_Array_Convex_4x0603"
_HDR = "PinHeader_1x06_P2.54mm_Vertical"
DOC_NAMED = {
    "U1": ("U1", ["TXU0204PWR", "TXU0304PWR"], "TSSOP-14_4.4x5mm_P0.65mm", "part"),
    "U2": ("U2", ["LSF0204PWR"], "TSSOP-14_4.4x5mm_P0.65mm", "part"),
    "U3": ("U3", ["TLV3012B"], "SOT-23-6", "part"),                 # "TLV3012B (SOT-23-6)"
    "D1": ("D2", ["TPD4E1U06DBVR"], "SOT-23-6", "part"),            # ESD array
    "D2": ("D3", ["SMF5.0A"], "D_SOD-123F", "part"),                # TVS on VREF
    "D3": ("D1", ["BAT54"], "D_SOD-123", "part"),                   # "Schottky ... type BAT54, SOD-123"
    "RN1": ("RN1", ["4k7"], _ARR, "rc"),                            # host pull-ups
    "RN2": ("RN4", ["4k7"], _ARR, "rc"),                            # target pull-ups
    "RN3": ("RN3", ["33"], _ARR, "rc"),                             # LSF series, target side
    "RN4": ("RN2", ["100"], _ARR, "rc"),                            # TXU series, host side
    "SW1": ("SW1", ["JS202011JCQN"], "SW_DPDT_CK_JS202011JCQN", "part"),
    "J1": ("J1", [], _HDR, "label"),
    "J2": ("J2", [], _HDR, "label"),
    "LED": ("LED1", [], "LED_0603_1608Metric", "label"),            # "jaune-vert 0603"
}
DOC_COUNTS = {"footprints": 47, "components": 40, "test pads": 7, "nets": 33}
_FP = {"R": "R_0603_1608Metric", "C": "C_0603_1608Metric", "TP": None}   # doc: "0603"; "pastilles 1 mm"
_ALL = ["1-8", "2-7", "3-6", "4-5"]                                 # the four resistors of a 4x0603 array

# ---------------------------------------------------------------- docs/io4.md, connections (doc names)
# ("same", text, [pads])                all these pads are on one net
# ("diff", text, [pads])                pads all on different nets
# ("nc",   text, [pads])                pads connected to nothing
# ("elem", text, a, array, b)           exactly one resistor of the named array sits between net(a) and net(b)
# ("part", text, prefix, value, n, a, b) exactly n not-yet-claimed board parts with that prefix and value sit
#                                       between net(a) and net(b); a = None: any net. For TP: one pad on net(b).
DOC_CLAIMS = [
    ("same", "3V3: host pin 6, U1 VCCA, U2 Vref_B, U3 V+", ["J1.6", "U1.1", "U2.14", "U3.6"]),
    ("same", "GND: both headers pin 5, U1/U2 pin 7, U3 V-, ESD array pin 2, TVS anode, LED cathode",
     ["J1.5", "J2.5", "U1.7", "U2.7", "U3.2", "D1.2", "D2.2", "LED.1"]),
    ("same", "S1 host = LSF channel 1 (pin 2), direct", ["J1.1", "U2.2"]),
    ("same", "S2 host = LSF channel 3 (pin 4), crossed", ["J1.2", "U2.4"]),
    ("same", "S3 host = LSF channel 2 (pin 3), crossed", ["J1.3", "U2.3"]),
    ("same", "S4 host = LSF channel 4 (pin 5), direct", ["J1.4", "U2.5"]),
    ("elem", "S1 host -> RN4 100 R -> TXU channel 1 (pin 2)", "J1.1", "RN4", "U1.2"),
    ("elem", "S2 host -> RN4 100 R -> TXU channel 3 (pin 4), crossed", "J1.2", "RN4", "U1.4"),
    ("elem", "S3 host -> RN4 100 R -> TXU channel 2 (pin 3), crossed", "J1.3", "RN4", "U1.3"),
    ("elem", "S4 host -> RN4 100 R -> TXU channel 4 (pin 5)", "J1.4", "RN4", "U1.5"),
    ("elem", "host pull-up S1 -> RN1 4k7 -> 3V3", "J1.1", "RN1", "J1.6"),
    ("elem", "host pull-up S2 -> RN1 4k7 -> 3V3", "J1.2", "RN1", "J1.6"),
    ("elem", "host pull-up S3 -> RN1 4k7 -> 3V3", "J1.3", "RN1", "J1.6"),
    ("elem", "host pull-up S4 -> RN1 4k7 -> 3V3", "J1.4", "RN1", "J1.6"),
    ("part", "TXU B1 (13) -> 220 R -> S1 target", "R", "220", 1, "U1.13", "J2.1"),
    ("part", "TXU B3 (11) -> 220 R -> S2 target", "R", "220", 1, "U1.11", "J2.2"),
    ("part", "TXU B2 (12) -> 220 R -> S3 target", "R", "220", 1, "U1.12", "J2.3"),
    ("part", "TXU B4 (10) -> 220 R -> S4 target", "R", "220", 1, "U1.10", "J2.4"),
    ("elem", "LSF B1 (13) -> RN3 33 R -> S1 target", "U2.13", "RN3", "J2.1"),
    ("elem", "LSF B3 (11) -> RN3 33 R -> S2 target", "U2.11", "RN3", "J2.2"),
    ("elem", "LSF B2 (12) -> RN3 33 R -> S3 target", "U2.12", "RN3", "J2.3"),
    ("elem", "LSF B4 (10) -> RN3 33 R -> S4 target", "U2.10", "RN3", "J2.4"),
    ("elem", "target pull-up S1 -> RN2 4k7 -> PU_T (D3 cathode)", "J2.1", "RN2", "D3.1"),
    ("elem", "target pull-up S2 -> RN2 4k7 -> PU_T (D3 cathode)", "J2.2", "RN2", "D3.1"),
    ("elem", "target pull-up S3 -> RN2 4k7 -> PU_T (D3 cathode)", "J2.3", "RN2", "D3.1"),
    ("elem", "target pull-up S4 -> RN2 4k7 -> PU_T (D3 cathode)", "J2.4", "RN2", "D3.1"),
    ("diff", "TPD4E1U06 IO pins 1, 3, 4, 6 on four different lines", ["D1.1", "D1.3", "D1.4", "D1.6"]),
    ("ioset", "TPD4E1U06 IOs are the target lines S1..S4 (any order)", ["D1.1", "D1.3", "D1.4", "D1.6"],
     ["J2.1", "J2.2", "J2.3", "J2.4"]),
    ("same", "VREF: U1 VCCB, TVS cathode, D3 anode", ["U1.14", "D2.1", "D3.2"]),
    ("part", "VREF_T (target pin 6) -> 22 R -> VREF", "R", "22", 1, "J2.6", "U1.14"),
    ("part", "22 k bleed VREF -> GND", "R", "22k", 1, "U1.14", "J1.5"),
    ("part", "1 uF on VREF", "C", "1u", 1, "U1.14", "J1.5"),
    ("part", "1 uF on 3V3 at the input", "C", "1u", 1, "J1.6", "J1.5"),
    ("part", "6 x 100 nF decoupling (the doc does not say where): one pad on GND", "C", "100n", 6, None, "J1.5"),
    ("part", "Vref_A divider: 18 k from 3V3 to U2 pin 1", "R", "18k", 1, "J1.6", "U2.1"),
    ("part", "Vref_A divider: 10 k from U2 pin 1 to GND", "R", "10k", 1, "U2.1", "J1.5"),
    ("part", "IN+ = VREF / 2: 100 k from VREF to U3 IN+ (3)", "R", "100k", 1, "U1.14", "U3.3"),
    ("part", "IN+ = VREF / 2: 100 k from U3 IN+ (3) to GND", "R", "100k", 1, "U3.3", "J1.5"),
    ("part", "hysteresis: 3M3 from U3 OUT (1) to IN+ (3)", "R", "3M3", 1, "U3.1", "U3.3"),
    ("part", "optional 1 nF footprint on U3 IN+ (3), to GND", "C", "1n", 1, "U3.3", "J1.5"),
    ("part", "IN- = REF x 100/260: 160 k from U3 REF (5) to IN- (4)", "R", "160k", 1, "U3.5", "U3.4"),
    ("part", "IN- = REF x 100/260: 100 k from U3 IN- (4) to GND", "R", "100k", 1, "U3.4", "J1.5"),
    ("same", "EN_RAW = U3 OUT (1) = SW1 commons (2, 5), poles in parallel", ["U3.1", "SW1.2", "SW1.5"]),
    ("same", "OE_TXU: SW1.1 = SW1.4 = U1 OE (8)", ["SW1.1", "SW1.4", "U1.8"]),
    ("same", "EN_LSF: SW1.3 = SW1.6 = U2 EN (8)", ["SW1.3", "SW1.6", "U2.8"]),
    ("part", "10 k from EN_RAW to GND", "R", "10k", 1, "U3.1", "J1.5"),
    ("part", "10 k from OE_TXU to GND", "R", "10k", 1, "U1.8", "J1.5"),
    ("part", "10 k from EN_LSF to GND", "R", "10k", 1, "U2.8", "J1.5"),
    ("part", "LED: 1 k from EN_RAW to the LED anode", "R", "1k", 1, "U3.1", "LED.2"),
    ("part", "test pad 3V3", "TP", None, 1, None, "J1.6"),
    ("part", "test pad VREF", "TP", None, 1, None, "U1.14"),
    ("part", "test pad VA", "TP", None, 1, None, "U2.1"),
    ("part", "test pad EN_RAW", "TP", None, 1, None, "U3.1"),
    ("part", "test pad OE_TXU", "TP", None, 1, None, "U1.8"),
    ("part", "test pad EN_LSF", "TP", None, 1, None, "U2.8"),
    ("part", "test pad GND", "TP", None, 1, None, "J1.5"),
    ("nc", "NC pins: U1/U2 pins 6 and 9, TPD4E1U06 pin 5",
     ["U1.6", "U1.9", "U2.6", "U2.9", "D1.5"]),
]

_MULT = {"": 1.0, "r": 1.0, "k": 1e3, "m": 1e6, "g": 1e9, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6}


def rc_number(text):
    """'4k7', '4.7k', '4700', '22R', '22 Ω', '100n', '100nF', '0.1uF', '2M2' -> float; None if not an R/C value.
    (Same rules as check_netlist.py; 'm' is read as mega, as on resistors.)"""
    t = text.strip().lower().replace(",", ".").replace(" ", "")
    t = re.sub(r"(ohms?|Ω|ω|f)$", "", t)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([rkmgpnuµμ]?)(\d*)", t)
    if not m or (m.group(3) and "." in m.group(1)):
        return None
    whole, unit, frac = m.groups()
    return float(f"{whole}.{frac}" if frac else whole) * _MULT[unit]


def same_rc(a, b):
    na, nb = rc_number(a), rc_number(b)
    return na is not None and nb is not None and abs(na - nb) <= 1e-9 * max(na, nb)


def rc_token(value):
    """'4x4k7 host PU' -> '4k7'; '22R' -> '22R'."""
    return re.sub(r"^\d+x", "", value.split()[0]) if value.split() else ""


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def read_board(path):
    import pcbnew
    b = pcbnew.LoadBoard(str(path))
    comps, pad_net = {}, {}
    for f in b.GetFootprints():
        ref = f.GetReference()
        pads = []
        for p in f.Pads():
            num = p.GetNumber()
            if not num:
                continue
            pads.append(num)
            pad_net[f"{ref}.{num}"] = p.GetNetname() or None
        comps[ref] = {"value": f.GetValue(), "footprint": str(f.GetFPID().GetLibItemName()),
                      "pads": sorted(set(pads), key=natural)}
    return comps, pad_net


def crosscheck(comps, pad_net):
    """Returns (disagreements, doc_info). doc_info: {board ref: {"doc_name", "values", "footprint", "kind"}}."""
    out = []
    info = {}                 # board ref -> what the doc says about it
    seen = set()              # board pads constrained by a statement
    nets = {}
    for pad, n in pad_net.items():
        if n:
            nets.setdefault(n, set()).add(pad)

    def board(pad):           # doc pad name -> board pad name
        ref, _, num = pad.partition(".")
        return f"{DOC_NAMED[ref][0]}.{num}"

    def net(pad):
        bp = board(pad)
        if bp not in pad_net:
            out.append(f"connection: doc pad {pad} = board {bp}, which does not exist")
            return None
        seen.add(bp)
        return pad_net[bp]

    # named parts: mapping, value, footprint
    for name, (ref, vals, fp, kind) in DOC_NAMED.items():
        if ref not in comps:
            out.append(f"component: doc {name} is mapped to {ref}, which is not on the board")
            continue
        if ref in info:
            out.append(f"component: board {ref} is mapped to two doc parts ({info[ref]['doc_name']}, {name})")
        info[ref] = {"doc_name": name, "values": vals, "footprint": fp, "kind": kind}
        bval = comps[ref]["value"]
        if kind == "rc":
            if not same_rc(rc_token(bval), vals[0]):
                out.append(f"VALUE: doc {name} = {vals[0]!r}, board {ref} = {bval!r}")
        elif kind == "part":
            alts = [a.split()[0] for a in bval.split("|")]
            if not all(any(v.upper().startswith(a.upper()) for v in vals) for a in alts):
                out.append(f"VALUE: doc {name} = {' or '.join(vals)}, board {ref} = {bval!r} (a label, not that part)")
        if fp and fp != comps[ref]["footprint"]:
            out.append(f"FOOTPRINT: doc {name} = {fp}, board {ref} = {comps[ref]['footprint']}")

    used_elem = {}
    for claim in DOC_CLAIMS:
        kind, text = claim[0], claim[1]
        if kind == "same":
            got = {p: net(p) for p in claim[2]}
            if len(set(got.values())) != 1 or None in got.values():
                out.append(f"connection: doc says '{text}' but the board has "
                           f"{ {board(p): n for p, n in got.items()} }")
        elif kind == "diff":
            got = [net(p) for p in claim[2]]
            if len(set(got)) != len(got) or None in got:
                out.append(f"connection: doc says '{text}' but the board has {got}")
        elif kind == "ioset":
            a, b = {net(p) for p in claim[2]}, {net(p) for p in claim[3]}
            if a != b:
                out.append(f"connection: doc says '{text}' but {sorted(map(str, a))} != {sorted(map(str, b))}")
        elif kind == "nc":
            for p in claim[2]:
                if net(p) is not None:
                    out.append(f"connection: doc says '{text}' but board {board(p)} is on net {pad_net[board(p)]}")
        elif kind == "elem":
            a, arr, b = claim[2], claim[3], claim[4]
            ref = DOC_NAMED[arr][0]
            ends = {net(a), net(b)}
            hits = [e for e in _ALL
                    if {pad_net.get(f"{ref}.{e.split('-')[0]}"), pad_net.get(f"{ref}.{e.split('-')[1]}")} == ends
                    and len(ends) == 2 and None not in ends]
            if len(hits) != 1:
                out.append(f"connection: doc says '{text}' but {len(hits)} resistor(s) of board {ref} sit between "
                           f"{board(a)} and {board(b)}")
                continue
            if (ref, hits[0]) in used_elem:
                out.append(f"connection: resistor {hits[0]} of board {ref} serves two statements: "
                           f"'{used_elem[ref, hits[0]]}' and '{text}'")
            used_elem[ref, hits[0]] = text
            seen.update(f"{ref}.{n}" for n in hits[0].split("-"))
        elif kind == "part":
            _, _, prefix, value, count, a, b = claim
            na, nb = (net(a) if a else None), net(b)
            hits = []
            for ref in sorted(comps, key=natural):
                if ref in info or not re.fullmatch(prefix + r"\d+", ref):
                    continue
                pn = [pad_net.get(f"{ref}.{n}") for n in comps[ref]["pads"]]
                if prefix == "TP":
                    ok = pn == [nb]
                else:
                    ok = (len(pn) == 2 and same_rc(rc_token(comps[ref]["value"]), value) and nb in pn
                          and (a is None or sorted(map(str, pn)) == sorted(map(str, [na, nb]))) and None not in pn)
                if ok:
                    hits.append(ref)
            if len(hits) < count:
                out.append(f"connection: doc says '{text}': {count} expected, {len(hits)} unclaimed board part(s) "
                           f"fit ({', '.join(hits) or 'none'})")
            elif len(hits) > count:
                out.append(f"connection: doc says '{text}': {count} expected, but {len(hits)} board parts fit "
                           f"({', '.join(hits)})")
            for ref in hits:
                info[ref] = {"doc_name": text, "values": [value] if value else [], "footprint": _FP[prefix],
                             "kind": "rc" if value else "label"}
                seen.update(f"{ref}.{n}" for n in comps[ref]["pads"])
                if _FP[prefix] and _FP[prefix] != comps[ref]["footprint"]:
                    out.append(f"FOOTPRINT: doc '{text}' = {_FP[prefix]}, board {ref} = {comps[ref]['footprint']}")

    for ref in sorted(set(comps) - set(info), key=natural):
        out.append(f"component: board {ref} ({comps[ref]['value']!r}, {comps[ref]['footprint']}) matches no "
                   f"statement of the doc")
    left = sorted((p for p in pad_net if p not in seen and p.split(".")[0] in info), key=natural)
    if left:
        out.append(f"coverage: board pads not constrained by any doc statement: {', '.join(left)}")
    n_tp = sum(1 for r in comps if r.startswith("TP"))
    got = {"footprints": len(comps), "components": len(comps) - n_tp, "test pads": n_tp, "nets": len(nets)}
    for k, v in DOC_COUNTS.items():
        if got[k] != v:
            out.append(f"count: board has {got[k]} {k}, doc says {v}")
    return out, info


def build(comps, pad_net, mismatches, info):
    nets = {}
    for pad, n in pad_net.items():
        if n:
            nets.setdefault(n, []).append(pad)
    golden_c = {}
    for ref in sorted(comps, key=natural):
        c = dict(comps[ref])
        d = info.get(ref, {"doc_name": None, "values": [], "footprint": None, "kind": "label"})
        if d["doc_name"] and d["doc_name"] != ref:
            c["doc"] = d["doc_name"]                # how docs/io4.md calls it (function, not designator)
        if d["kind"] == "label":
            c["value_free"] = True                 # descriptive label, nothing to compare
        else:
            acc = list(d["values"])
            if d["kind"] == "part":                # also the bare device names of the mock-up label
                acc += [t for t in (a.split()[0] for a in c["value"].split("|"))
                        if t not in acc and any(v.upper().startswith(t.upper()) for v in d["values"])]
            c["value_accept"] = [v for v in acc if v != c["value"]]
        if d["footprint"] and d["footprint"] != c["footprint"]:
            c["footprint_accept"] = [d["footprint"]]
        if "optional" in c["value"].lower():      # docs/io4.md: "(optionnel)"; bom.csv lists it DNP
            c["dnp_ok"] = True
        golden_c[ref] = c
    return {
        "format": 1,
        "board": "IO-4",
        "version": DOC_VERSION,
        "source": {
            "derived_from": str(BOARD.relative_to(ROOT)),
            "sha256": hashlib.sha256(BOARD.read_bytes()).hexdigest(),
            "generator": "hardware/tools/gen_golden.py (pcbnew); do not edit nets/components by hand",
            "cross_checked_against": DOC,
        },
        "notes": [
            "nets: every REF.PAD of each net, as on the mock-up board. Net names are informative: "
            "check_netlist.py compares connectivity and only notes renamed nets (--strict-names to enforce).",
            "Designators are the mock-up's (placement order) and bom.csv follows them; docs/io4.md names parts by "
            "function: 'doc' gives its name or statement for each component.",
            "components.value / footprint: verbatim from the board (footprint without library nickname). "
            "value_accept / footprint_accept: what docs/io4.md says, accepted too (reported as NOTE).",
            "value_free: the board value is a descriptive label (connectors, LED, test pads); not compared.",
            "dnp_ok: optional part (DNP in bom.csv); the design may mark it Do Not Populate (reported as NOTE).",
            "no_connect: pads that must stay unconnected (absent from the netlist or alone on their net).",
            "ignore_refs: reference patterns allowed IN ADDITION to the components below (more test points, "
            "fiducials, holes, logos); their pads are removed before comparing.",
        ],
        "ignore_refs": ["^TP\\d+$", "^FID\\d+$", "^H\\d+$", "^MH\\d+$", "^LOGO\\d*$", "^G\\d+$", "^REF\\*\\*$"],
        "components": golden_c,
        "nets": {n: sorted(nets[n], key=natural) for n in sorted(nets, key=natural)},
        "no_connect": sorted((p for p, n in pad_net.items() if n is None), key=natural),
        "doc_mismatches": mismatches,
    }


def dump(g):
    """JSON, one component / one net per line (reviewable diffs)."""
    def block(d):
        w = max(len(json.dumps(k)) for k in d)
        return "{\n" + ",\n".join(f"    {json.dumps(k) + ':':<{w + 1}} {json.dumps(v, ensure_ascii=False)}"
                                    for k, v in d.items()) + "\n  }"
    parts = []
    for k, v in g.items():
        if k in ("components", "nets"):
            parts.append(f"  {json.dumps(k)}: {block(v)}")
        elif isinstance(v, list) and k != "ignore_refs" and v and len(json.dumps(v)) > 100:
            parts.append(f"  {json.dumps(k)}: [\n" + ",\n".join("    " + json.dumps(x, ensure_ascii=False) for x in v) + "\n  ]")
        else:
            parts.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="do not write; exit 1 if nets.json differs")
    ap.add_argument("--board", type=Path, default=BOARD)
    ap.add_argument("-o", "--output", type=Path, default=OUT)
    a = ap.parse_args()
    comps, pad_net = read_board(a.board)
    mism, info = crosscheck(comps, pad_net)
    text = dump(build(comps, pad_net, mism, info))
    json.loads(text)
    n_nets = len({n for n in pad_net.values() if n})
    print(f"{a.board.name}: {len(comps)} footprints, {n_nets} nets, {len(pad_net)} pads, "
          f"{sum(1 for n in pad_net.values() if n is None)} unconnected pads")
    renamed = sorted((f"{d['doc_name']} = board {r}" for r, d in info.items()
                      if d["doc_name"] in DOC_NAMED and d["doc_name"] != r), key=natural)
    print(f"doc name -> board designator where they differ: {', '.join(renamed)}")
    print(f"cross-check against {DOC} ({DOC_VERSION}): {len(DOC_CLAIMS)} connection statements, "
          f"{len(DOC_NAMED)} named parts, {len(mism)} disagreement(s)")
    for m in mism:
        print("  -", m)
    if a.check:
        same = a.output.exists() and a.output.read_text() == text
        print(f"{a.output}: {'up to date' if same else 'STALE or missing'}")
        return 0 if same else 1
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(text)
    print(f"wrote {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
