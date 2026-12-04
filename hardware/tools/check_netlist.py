#!/usr/bin/env python3
"""Compare a drawn design against the golden netlist (hardware/io4/nets.json).

    check_netlist.py GOLDEN.json DESIGN [--strict-names] [--quiet]

DESIGN is one of
  * a KiCad XML netlist:  kicad-cli sch export netlist --format kicadxml -o io4.xml io4.kicad_sch
  * a .kicad_sch          (exported for you; needs KICAD_CLI, see hardware/tools/kicad-env.sh)
  * a .kicad_pcb          (read with pcbnew; needs PYTHONPATH, see hardware/tools/kicad-env.sh)

Reported as ERROR (exit code 1):
  missing / extra component, value or footprint mismatch, pad missing from the design,
  pad on the wrong net, unconnected pad, two golden nets shorted,
  missing net, extra net, single-pad net, pad of an unknown component on a known net,
  no-connect pad that is connected.
Reported as NOTE (exit code 0): renamed nets, values/footprints matched through the documented alternatives
(value_accept / footprint_accept), ignored references (test points, fiducials...).
Nets are matched by the pads they connect, not by name; --strict-names turns renamed nets into errors.
Exit codes: 0 identical, 1 differences, 2 usage or unreadable input.  Standard library only (+ pcbnew for a PCB).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

_MULT = {"": 1.0, "r": 1.0, "k": 1e3, "m": 1e6, "g": 1e9, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6}


def rc_number(text):
    """'4k7', '4.7k', '4700', '22R', '22 Ω', '100n', '100nF', '0.1uF' -> float; None if not an R/C value."""
    t = text.strip().lower().replace(",", ".").replace(" ", "")
    t = re.sub(r"(ohms?|Ω|ω|f)$", "", t)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([rkmgpnuµμ]?)(\d*)", t)
    if not m or (m.group(3) and "." in m.group(1)):
        return None
    whole, unit, frac = m.groups()
    return float(f"{whole}.{frac}" if frac else whole) * _MULT[unit]


def same_value(a, b):
    na, nb = rc_number(a), rc_number(b)
    if na is not None and nb is not None:
        return abs(na - nb) <= 1e-9 * max(na, nb, 1e-30)
    return re.sub(r"\s+", " ", a.strip()).casefold() == re.sub(r"\s+", " ", b.strip()).casefold()


def fp_name(fp):
    return fp.split(":")[-1].strip()


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def fmt(pads, limit=8):
    pads = sorted(pads, key=natural)
    return ", ".join(pads[:limit]) + (f", ... (+{len(pads) - limit})" if len(pads) > limit else "")


# ---------------------------------------------------------------- readers -> (components, pad_net)
# components: {ref: {"value", "footprint", "dnp"}}; pad_net: {"REF.PAD": net name or None}
def read_xml(path):
    root = ET.parse(path).getroot()
    if root.tag != "export" or root.find("nets") is None:
        raise ValueError(f"{path}: not a KiCad XML netlist (expected <export><components/><nets/>); "
                         "export with: kicad-cli sch export netlist --format kicadxml")
    comps, pad_net = {}, {}
    for c in root.iterfind("components/comp"):
        props = {p.get("name", "").lower() for p in c.iterfind("property")}
        if "exclude_from_board" in props:
            continue
        comps[c.get("ref")] = {"value": (c.findtext("value") or "").strip(),
                               "footprint": (c.findtext("footprint") or "").strip(), "dnp": "dnp" in props}
    for n in root.iterfind("nets/net"):
        for node in n.iterfind("node"):
            pad = f"{node.get('ref')}.{node.get('pin')}"
            if pad in pad_net and pad_net[pad] != n.get("name"):
                raise ValueError(f"{path}: {pad} listed on two nets ({pad_net[pad]}, {n.get('name')})")
            pad_net[pad] = n.get("name")
    return comps, {p: n for p, n in pad_net.items() if p.split(".")[0] in comps}


def read_pcb(path):
    try:
        import pcbnew
    except ImportError:
        raise ValueError("reading a .kicad_pcb needs pcbnew: source hardware/tools/kicad-env.sh and use py") from None
    board = pcbnew.LoadBoard(str(path))
    comps, pad_net = {}, {}
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref in comps:
            raise ValueError(f"{path}: reference {ref} used by two footprints")
        comps[ref] = {"value": f.GetValue(), "footprint": str(f.GetFPID().GetLibItemName()),
                      "dnp": bool(f.IsDNP()) if hasattr(f, "IsDNP") else False}
        for p in f.Pads():
            if not p.GetNumber():
                continue                                    # mechanical / NPTH pads
            pad, net = f"{ref}.{p.GetNumber()}", p.GetNetname() or None
            if pad_net.get(pad, net) != net:
                raise ValueError(f"{path}: pads numbered {pad} are on two nets ({pad_net[pad]}, {net})")
            pad_net[pad] = net if net else pad_net.get(pad)
    return comps, pad_net


def read_sch(path):
    cli = os.environ.get("KICAD_CLI")
    if not cli:
        raise ValueError("a .kicad_sch needs KICAD_CLI (source hardware/tools/kicad-env.sh), or export the netlist: "
                         "kicad-cli sch export netlist --format kicadxml")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "netlist.xml"
        r = subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", str(out), str(path)],
                           capture_output=True, text=True)
        if r.returncode or not out.exists():
            raise ValueError(f"kicad-cli netlist export failed:\n{r.stdout}{r.stderr}")
        return read_xml(out)


def read_design(path):
    suffix = Path(path).suffix.lower()
    if suffix == ".kicad_pcb":
        return read_pcb(path)
    if suffix == ".kicad_sch":
        return read_sch(path)
    return read_xml(path)


# ---------------------------------------------------------------- comparison
def compare(golden, comps, pad_net, strict_names=False):
    """Returns (errors, notes): lists of (category, message)."""
    err, note = [], []
    gcomp = golden["components"]
    gnets = {n: set(p) for n, p in golden["nets"].items()}
    g_net_of = {p: n for n, pads in gnets.items() for p in pads}
    no_connect = set(golden.get("no_connect", []))
    ignore = [re.compile(r) for r in golden.get("ignore_refs", [])]

    # ignored references (test points, fiducials...): dropped, but listed
    ignored = sorted((r for r in comps if r not in gcomp and any(x.search(r) for x in ignore)), key=natural)
    for r in ignored:
        on = sorted({n for p, n in pad_net.items() if p.split(".")[0] == r and n})
        note.append(("ignored", f"{r} ({comps[r]['value']}) not in the golden netlist, allowed by ignore_refs"
                                + (f"; on net {', '.join(on)}" if on else "")))
    comps = {r: c for r, c in comps.items() if r not in ignored}
    pad_net = {p: n for p, n in pad_net.items() if p.split(".")[0] not in ignored}

    # components
    for r in sorted(set(gcomp) - set(comps), key=natural):
        err.append(("missing-component", f"{r} ({gcomp[r]['value']}, {gcomp[r]['footprint']}) is not in the design"))
    for r in sorted(set(comps) - set(gcomp), key=natural):
        err.append(("extra-component", f"{r} ({comps[r]['value']}, {comps[r]['footprint'] or 'no footprint'}) "
                                       f"is not in the golden netlist"))
    for r in sorted(set(comps) & set(gcomp), key=natural):
        g, a = gcomp[r], comps[r]
        if not g.get("value_free"):
            if same_value(a["value"], g["value"]):
                pass
            elif any(same_value(a["value"], v) for v in g.get("value_accept", [])):
                note.append(("value", f"{r} value {a['value']!r} accepted (documented alternative of {g['value']!r})"))
            else:
                alt = "".join(f" or {v!r}" for v in g.get("value_accept", []))
                err.append(("value", f"{r} value is {a['value']!r}, expected {g['value']!r}{alt}"))
        if fp_name(a["footprint"]) == fp_name(g["footprint"]):
            pass
        elif fp_name(a["footprint"]) in map(fp_name, g.get("footprint_accept", [])):
            note.append(("footprint", f"{r} footprint {fp_name(a['footprint'])} accepted "
                                      f"(documented alternative of {g['footprint']})"))
        else:
            alt = "".join(f" or {v}" for v in g.get("footprint_accept", []))
            err.append(("footprint", f"{r} footprint is {fp_name(a['footprint']) or '(none)'}, "
                                     f"expected {g['footprint']}{alt}"))
        if a.get("dnp"):
            if g.get("dnp_ok"):
                note.append(("dnp", f"{r} is marked Do Not Populate (optional part)"))
            else:
                err.append(("dnp", f"{r} is marked Do Not Populate"))

    # design nets (ignored references already removed)
    anets = {}
    for p, n in pad_net.items():
        if n is not None:
            anets.setdefault(n, set()).add(p)

    # pads of golden components
    for r in sorted(set(comps) & set(gcomp), key=natural):
        want = {f"{r}.{n}" for n in gcomp[r]["pads"]}
        have = {p for p in pad_net if p.split(".")[0] == r}
        for p in sorted(have - want, key=natural):
            err.append(("extra-pad", f"{p} exists in the design (net {pad_net[p] or 'none'}) but not in the golden "
                                     f"footprint {gcomp[r]['footprint']}"))
        for p in sorted(want - have, key=natural):
            if p in no_connect:
                continue                                    # symbol without the NC pin: fine
            err.append(("missing-pad", f"{p} (golden net {g_net_of.get(p, '?')}) does not exist in the design"))

    # no-connect pads
    for p in sorted(no_connect, key=natural):
        n = pad_net.get(p)
        if n is not None and len(anets.get(n, ())) > 1:
            err.append(("no-connect", f"{p} must stay unconnected but is on net {n!r} with "
                                      f"{fmt(anets[n] - {p})}"))

    # golden nets -> design nets
    claimed = {}                                            # design net -> golden nets mainly mapped to it
    for gname in sorted(gnets, key=natural):
        gpads = gnets[gname]
        present = {p for p in gpads if p in pad_net}        # absent pads already reported
        groups = {}
        for p in present:
            groups.setdefault(pad_net[p], set()).add(p)
        floating = groups.pop(None, set())
        if present and not groups:
            err.append(("missing-net", f"net {gname}: none of its {len(gpads)} pads is connected ({fmt(gpads)})"))
            continue
        if not present:
            continue
        main = max(groups, key=lambda n: (len(groups[n]), n == gname, n))
        claimed.setdefault(main, []).append(gname)
        for p in sorted(floating, key=natural):
            err.append(("unconnected", f"{p} is not connected, expected on net {gname}"))
        for n in sorted(set(groups) - {main}):
            what = "single-pad net" if len(anets[n]) == 1 else f"with {fmt(anets[n] - groups[n])}"
            for p in sorted(groups[n], key=natural):
                err.append(("wrong-net", f"{p} is on net {n!r} ({what}), expected on net {gname} "
                                         f"with {fmt(gpads - {p}, 4)}"))
        for p in sorted(anets[main] - gpads, key=natural):
            if p.split(".")[0] not in gcomp:
                err.append(("extra-pad-on-net", f"{p} (not in the golden netlist) is on net {main!r} = golden net "
                                                f"{gname}"))
        if len(gpads) > 1 and len(anets[main]) == 1:
            err.append(("single-pad-net", f"net {main!r} connects only {fmt(anets[main])}; golden net {gname} "
                                          f"connects {fmt(gpads)}"))

    for n, gs in sorted(claimed.items()):
        if len(gs) == 1 and gs[0] != n:
            (err if strict_names else note).append(("net-name", f"golden net {gs[0]} is named {n!r} in the design"))
        if len(gs) > 1:
            err.append(("short", f"golden nets {' and '.join(sorted(gs, key=natural))} are one net ({n!r}) "
                                 f"in the design"))

    # design nets that correspond to nothing
    for n in sorted(set(anets) - set(claimed), key=natural):
        pads = anets[n]
        if all(p in g_net_of for p in pads):
            continue                                        # stray pieces, reported as wrong-net
        if len(pads) == 1:
            p = next(iter(pads))
            if p in no_connect:
                continue
            err.append(("single-pad-net", f"net {n!r} connects only {p}"))
        else:
            err.append(("extra-net", f"net {n!r} ({fmt(pads)}) is not in the golden netlist"))
    return err, note


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("golden", type=Path, help="golden netlist (hardware/io4/nets.json)")
    ap.add_argument("design", type=Path, help="KiCad XML netlist, .kicad_sch or .kicad_pcb")
    ap.add_argument("--strict-names", action="store_true", help="renamed nets are errors")
    ap.add_argument("-q", "--quiet", action="store_true", help="do not print notes")
    a = ap.parse_args()
    try:
        golden = json.loads(a.golden.read_text())
        for key in ("components", "nets"):
            if key not in golden:
                raise ValueError(f"{a.golden}: no '{key}' section")
        comps, pad_net = read_design(a.design)
    except (OSError, ValueError, ET.ParseError) as e:
        print(f"check_netlist: {e}", file=sys.stderr)
        return 2
    err, note = compare(golden, comps, pad_net, a.strict_names)
    n_nets = len({n for n in pad_net.values() if n})
    print(f"golden {a.golden}: {len(golden['components'])} components, {len(golden['nets'])} nets, "
          f"{sum(map(len, golden['nets'].values()))} connected pads")
    print(f"design {a.design}: {len(comps)} components, {n_nets} nets, "
          f"{sum(1 for n in pad_net.values() if n)} connected pads")
    if not a.quiet:
        for cat, msg in note:
            print(f"  NOTE  [{cat}] {msg}")
    for cat, msg in err:
        print(f"  ERROR [{cat}] {msg}")
    if err:
        kinds = {}
        for cat, _ in err:
            kinds[cat] = kinds.get(cat, 0) + 1
        print(f"FAIL: {len(err)} difference(s): " + ", ".join(f"{v} {k}" for k, v in sorted(kinds.items())))
        return 1
    print(f"PASS: design matches the golden netlist ({len(note)} note(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
