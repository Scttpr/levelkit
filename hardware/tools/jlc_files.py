#!/usr/bin/env python3
"""Helpers of export_fab.sh (standard library only): report summaries, JLCPCB CPL / BOM conversion, zip.

    jlc_files.py erc  erc.json                     summary; exit 1 if ERC errors
    jlc_files.py drc  drc.json                     summary; exit 1 if DRC errors, unconnected items or parity errors
    jlc_files.py cpl  pos.csv out.csv [--rotations cpl_rotations.csv] [--raw]
    jlc_files.py bom  bom.csv out.csv [--cpl cpl.csv] [--pos-all pos.csv] [--golden nets.json] [--pick REF=MPN]...
                                                   exit 1 unreadable bom.csv, 3 bom.csv does not match the board
    jlc_files.py zip  out.zip FILE...              flat zip (no directory inside), fixed timestamps
Add --strict to erc/drc to count warnings as failures.
"""
import csv
import json
import re
import sys
import zipfile
from pathlib import Path


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def _summary(items, what, strict):
    by = {}
    for v in items:
        by.setdefault((v.get("severity", "error"), v.get("type", "?")), []).append(v)
    for (sev, typ), vs in sorted(by.items()):
        print(f"  {sev:<7} {len(vs):>3} x {typ}: {vs[0].get('description', '')}")
        for v in vs[:3]:
            where = "; ".join(i.get("description", "") for i in v.get("items", [])[:2])
            print(f"            {where}")
        if len(vs) > 3:
            print(f"            ... {len(vs) - 3} more, see the report")
    n_err = sum(len(v) for (s, _), v in by.items() if s == "error")
    n_warn = sum(len(v) for (s, _), v in by.items() if s == "warning")
    print(f"  {what}: {n_err} error(s), {n_warn} warning(s)")
    return n_err + (n_warn if strict else 0)


def cmd_erc(path, strict=False):
    d = json.loads(Path(path).read_text())
    return 1 if _summary([v for s in d.get("sheets", []) for v in s.get("violations", [])], "ERC", strict) else 0


def cmd_drc(path, strict=False):
    d = json.loads(Path(path).read_text())
    bad = _summary(d.get("violations", []), "DRC violations", strict)
    unc = d.get("unconnected_items", [])
    if unc:
        nets = sorted({m for u in unc for i in u.get("items", [])
                       for m in re.findall(r"\[([^\]]+)\]", i.get("description", ""))}, key=natural)
        print(f"  UNROUTED: {len(unc)} missing connection(s) on {len(nets)} net(s): {', '.join(nets)}")
    par = d.get("schematic_parity", [])
    if par:
        _summary(par, "schematic parity", True)
    return 1 if (bad or unc or par) else 0


def cmd_cpl(src, dst, rotations=None, raw=False):
    rules = []
    if rotations and not raw:
        lines = [l for l in Path(rotations).read_text().splitlines() if l.strip() and not l.startswith("#")]
        for row in csv.DictReader(lines):
            rules.append((re.compile(row["pattern"]), float(row["offset"])))
    rows, changed, bottom = [], [], []
    with open(src, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rot = float(r["Rot"])
            side = r["Side"].strip().lower()
            off = next((o for rx, o in rules if rx.search(r["Package"])), 0.0)
            if side != "top" and off:
                bottom.append(r["Ref"])
                off = 0.0                       # bottom-side convention not handled: left as exported
            if off:
                changed.append((r["Ref"], r["Package"], rot, (rot + off) % 360))
            rows.append({"Designator": r["Ref"], "Mid X": f"{float(r['PosX']):.4f}", "Mid Y": f"{float(r['PosY']):.4f}",
                         "Layer": "Top" if side == "top" else "Bottom", "Rotation": f"{(rot + off) % 360:g}"})
    rows.sort(key=lambda r: natural(r["Designator"]))
    with open(dst, "w", newline="") as f:
        w = csv.DictWriter(f, ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writeheader()
        w.writerows(rows)
    print(f"  CPL: {len(rows)} placement(s) -> {dst}")
    if raw:
        print("  CPL: rotations left as exported by KiCad (--raw-rotations)")
    for ref, pkg, a, b in sorted(changed, key=lambda c: natural(c[0])):
        print(f"       rotation {ref:<5} {pkg:<28} KiCad {a:g} -> JLCPCB {b:g}")
    if bottom:
        print(f"  CPL WARNING: bottom-side parts with a known offset left unchanged, check by hand: {', '.join(bottom)}")
    if not rows:
        print("  CPL WARNING: no SMD footprint to place")
    return 0


def expand_refs(text):
    """'R3-R6', 'R3..R6', 'R3, R4 R5;R6', 'C1–C7' -> list of references."""
    out = []
    for tok in re.split(r"[,;\s]+", text.strip()):
        if not tok:
            continue
        m = re.fullmatch(r"([A-Za-z_]+)(\d+)(?:-|–|—|\.\.)([A-Za-z_]*)(\d+)", tok)
        if m and (not m.group(3) or m.group(3) == m.group(1)) and int(m.group(4)) >= int(m.group(2)):
            out += [f"{m.group(1)}{n}" for n in range(int(m.group(2)), int(m.group(4)) + 1)]
        else:
            out.append(tok)
    return out


_MULT = {"": 1.0, "r": 1.0, "k": 1e3, "m": 1e6, "g": 1e9, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6}


def rc_number(text):
    """First word of a value as a number: '4x4k7 host PU' -> 4700, '22R 1%' -> 22, '100n 50V' -> 1e-7; else None."""
    words = text.split()
    if not words:
        return None
    t = re.sub(r"^\d+x", "", words[0].lower().replace(",", "."))
    t = re.sub(r"(ohms?|Ω|ω|f)$", "", t)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([rkmgpnuµμ]?)(\d*)", t)
    if not m or (m.group(3) and "." in m.group(1)):
        return None
    whole, unit, frac = m.groups()
    return float(f"{whole}.{frac}" if frac else whole) * _MULT[unit]


def value_fits(board, bom_text):
    """Does the bom.csv line (Value + MPN) describe the part the board calls `board`? Numbers are compared as
    numbers; otherwise one distinctive word of the board value must appear in the BOM line. Connectors and test
    pads (J, TP) carry descriptive labels on the board and are compared by footprint only."""
    a, b = rc_number(board), rc_number(bom_text)
    if a is not None or b is not None:
        return a is not None and b is not None and abs(a - b) <= 1e-9 * max(a, b)
    words = [w for w in re.findall(r"[A-Za-z0-9.\-]{4,}", board)]
    return not words or any(w.lower() in bom_text.lower() for w in words)


def read_pos(path):
    """KiCad position file -> {ref: (value, footprint)}."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["Ref"]: (r["Val"], r["Package"]) for r in csv.DictReader(f)}


def cmd_bom(src, dst, cpl=None, golden=None, picks=(), pos_all=None):
    """bom.csv (Ref, Qty, Value, Footprint, Manufacturer, MPN, LCSC, JLC_type, Alt_MPN, Notes) -> JLCPCB BOM.
    A reference listed on several lines is a build variant (U1 = TXU0204PWR or TXU0304PWR): one line is kept,
    the first one unless picks says REF=<MPN, LCSC number or text of the Value>.
    The BOM is compared with the board (pos_all = KiCad position file of ALL footprints, cpl = the placed ones):
    a designator on one side only, or a line whose value/footprint is not the board's, is a BOM MISMATCH; the
    JLCPCB BOM is still written, the exit code is 3."""
    if not Path(src).read_text(encoding="utf-8-sig").strip():
        print(f"  BOM ERROR: {src} is empty")
        return 1
    with open(src, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        cols = {(c or "").strip().lower(): c for c in rd.fieldnames or []}
        miss = [c for c in ("ref", "value", "footprint", "lcsc") if c not in cols]
        if miss:
            print(f"  BOM ERROR: {src} has no column {', '.join(miss)} (found: {', '.join(rd.fieldnames or [])})")
            return 1
        rows = [{k: (r.get(c) or "").strip() for k, c in cols.items()} for r in rd]
    picks = dict(p.split("=", 1) for p in picks)
    lines = [(n, r, expand_refs(r["ref"])) for n, r in enumerate(rows, 2) if r["ref"]]
    warn, note, bad = [], [], []
    if not lines:
        print(f"  BOM ERROR: {src} has a header but no part")
        return 1
    board = read_pos(pos_all) if pos_all else None

    # build variants: the same reference on several lines
    by_ref = {}
    for n, r, refs in lines:
        for x in refs:
            by_ref.setdefault(x, []).append((n, r))
    dropped = set()
    for x, alts in sorted(by_ref.items(), key=lambda kv: natural(kv[0])):
        if len(alts) < 2:
            continue
        want = picks.pop(x, None)
        keep = alts[0]
        if want:
            hit = [a for a in alts if want.lower() in (a[1].get("mpn", "").lower(), a[1]["lcsc"].lower())
                   or want.lower() in a[1]["value"].lower()]
            if len(hit) != 1:
                print(f"  BOM ERROR: --pick {x}={want} matches {len(hit)} of the {len(alts)} lines of {x}")
                return 1
            keep = hit[0]
        names = [a[1].get("mpn") or a[1]["value"] for a in alts]
        msg = f"{x} has {len(alts)} variants ({', '.join(names)}): kept {keep[1].get('mpn') or keep[1]['value']}"
        (note if want else warn).append(msg + ("" if want else f" (first line); choose with --pick {x}=<MPN>"))
        dropped |= {(a[0], x) for a in alts if a is not keep}
    for x, want in picks.items():
        warn.append(f"--pick {x}={want}: {x} has no variants in {src}")

    placed = None
    if cpl:
        with open(cpl, newline="") as f:
            placed = {r["Designator"] for r in csv.DictReader(f)}
    out, extended = [], []
    for n, r, refs in lines:
        refs = [x for x in refs if (n, x) not in dropped]
        if not refs:
            continue
        if r.get("qty", "").isdigit() and int(r["qty"]) != len(refs):
            warn.append(f"line {n}: Qty {r['qty']} but {len(refs)} reference(s) ({r['ref']})")
        if placed is not None:
            off = [x for x in refs if x not in placed]
            gone = [x for x in off if board is not None and x not in board]
            if gone:
                bad.append(f"line {n}: {', '.join(gone)} ({r['value']}) is in bom.csv but NOT on the board")
            off = [x for x in off if x not in gone]
            if off:
                note.append(f"line {n}: {', '.join(off)} on the board but not in the CPL (through-hole or DNP): "
                            f"left out of the JLCPCB BOM, hand-soldered")
            for x in refs:
                if board is None or x not in board:
                    continue
                bval, bfp = board[x]
                if bfp.split(":")[-1] != r["footprint"].split(":")[-1]:
                    bad.append(f"line {n}: {x} footprint is {r['footprint'].split(':')[-1]} in bom.csv, {bfp} on the board")
                if not re.match(r"(J|TP)\d", x) and not value_fits(bval, r["value"] + " " + r.get("mpn", "")):
                    bad.append(f"line {n}: {x} is '{r['value']}' in bom.csv, '{bval}' on the board")
            refs = [x for x in refs if x in placed]
            if not refs:
                continue
        if not r["lcsc"]:
            bad.append(f"line {n}: {', '.join(refs)} ({r['value']}) has no LCSC number: left out, JLCPCB will "
                       f"NOT place it")
            continue
        if not re.fullmatch(r"C\d+", r["lcsc"]):
            warn.append(f"line {n}: {r['ref']}: '{r['lcsc']}' does not look like an LCSC number (C12345)")
        if r.get("jlc_type", "").lower().startswith("ext"):
            extended.append(",".join(refs))
        out.append({"Comment": r["value"], "Designator": ",".join(refs), "Footprint": r["footprint"],
                    "LCSC Part #": r["lcsc"], "_refs": refs})
    in_bom = {x for r in out for x in r["_refs"]}
    if placed is not None and placed - set(by_ref):
        bad.append("on the board (CPL) but not in bom.csv, will NOT be assembled: "
                   + ", ".join(f"{x} ({board[x][0]})" if board and x in board else x
                               for x in sorted(placed - set(by_ref), key=natural))
                   + ". Add them to bom.csv, or mark them Do Not Populate in KiCad")
    if golden:
        g = {x: c for x, c in json.loads(Path(golden).read_text())["components"].items()
             if not re.match(r"TP\d", x)}                    # test pads are copper, not parts
        listed = set(by_ref)
        if set(g) - listed:
            warn.append("in the golden netlist but not in bom.csv: " + ", ".join(sorted(set(g) - listed, key=natural)))
        if listed - set(g):
            warn.append("in bom.csv but not in the golden netlist: " + ", ".join(sorted(listed - set(g), key=natural)))
        for x in sorted(listed & set(g), key=natural):
            ok = {g[x]["footprint"].split(":")[-1]} | {a.split(":")[-1] for a in g[x].get("footprint_accept", [])}
            for n, r in by_ref[x]:
                fp = r["footprint"].split(":")[-1]
                if fp not in ok:
                    warn.append(f"line {n}: {x} footprint {fp} in bom.csv, {' or '.join(sorted(ok))} in the golden netlist")
                elif fp != g[x]["footprint"].split(":")[-1]:
                    note.append(f"line {n}: {x} footprint {fp} in bom.csv, {g[x]['footprint']} on the mock-up board "
                                f"(documented alternative, see doc_mismatches in the golden netlist)")
    with open(dst, "w", newline="") as f:
        w = csv.DictWriter(f, ["Comment", "Designator", "Footprint", "LCSC Part #"], extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print(f"  BOM: {len(out)} line(s), {len(in_bom)} part(s) -> {dst}")
    if extended:
        print(f"  BOM note: {len(extended)} extended part type(s), one loading fee each: {'; '.join(extended)}")
    for x in note:
        print(f"  BOM note: {x}")
    for x in warn:
        print(f"  BOM WARNING: {x}")
    for x in bad:
        print(f"  BOM MISMATCH: {x}")
    if bad:
        print(f"  BOM: {len(bad)} mismatch(es) between {src} and the board: the JLCPCB BOM above is NOT usable as is")
        return 3
    return 0


def cmd_zip(dst, files):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(files):
            info = zipfile.ZipInfo(Path(f).name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, Path(f).read_bytes())
    with zipfile.ZipFile(dst) as z:
        assert z.testzip() is None
        names = z.namelist()
    print(f"  ZIP: {len(names)} file(s) -> {dst}")
    for n in names:
        print(f"       {n}")
    return 0


def main(argv):
    strict = "--strict" in argv
    raw = "--raw" in argv
    argv = [a for a in argv if a not in ("--strict", "--raw")]
    opt, picks = {}, []
    while "--pick" in argv:
        i = argv.index("--pick")
        picks.append(argv[i + 1])
        del argv[i:i + 2]
    for flag in ("--rotations", "--cpl", "--golden", "--pos-all"):
        if flag in argv:
            i = argv.index(flag)
            opt[flag] = argv[i + 1]
            del argv[i:i + 2]
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "erc":
        return cmd_erc(args[0], strict)
    if cmd == "drc":
        return cmd_drc(args[0], strict)
    if cmd == "cpl":
        return cmd_cpl(args[0], args[1], opt.get("--rotations"), raw)
    if cmd == "bom":
        return cmd_bom(args[0], args[1], opt.get("--cpl"), opt.get("--golden"), picks, opt.get("--pos-all"))
    if cmd == "zip":
        return cmd_zip(args[0], args[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, UnicodeDecodeError, csv.Error, KeyError, ValueError) as e:
        print(f"  ERROR: jlc_files.py {' '.join(sys.argv[1:2])}: {type(e).__name__}: {e}")
        sys.exit(1)
