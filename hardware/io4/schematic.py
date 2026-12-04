#!/usr/bin/env python3
"""IO-4 v0.4 schematic, generated from the golden netlist (hardware/io4/nets.json) and bom.csv.

    source hardware/tools/kicad-env.sh
    py hardware/io4/schematic.py         # writes io4.kicad_sch, io4.kicad_sym, sym-lib-table

One sheet, grouped by function. Every pin carries a short wire and a net label (connectivity is by label), NC pins
carry a no-connect flag, PWR_FLAGs mark the nets fed from the headers. Symbol UUIDs are uuid5(NS, ref), the same
as the footprint paths written by layout.py, so DRC schematic parity works without "Update PCB".
Stock symbols are copied from the KiCad library; TXU0x04, LSF0204, TLV3012B, TPD4E1U06 and the unidirectional TVS
are drawn here from scratch (io4.kicad_sym): the stock library has none of them (TXU0304PW exists, but with the 0304's fixed
directions, wrong for a TXU0204).
"""
import csv
import json
import os
import re
import uuid
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOLDEN = json.loads((HERE / "nets.json").read_text())
NS = uuid.UUID("6c8f0a52-3d4e-4b55-9a51-1f0c4e2a9b10")      # same namespace as layout.py
ROOT = uuid.uuid5(NS, "io4.kicad_sch")
G = 2.54


def symdir():
    fp = Path(os.environ["KICAD_FOOTPRINT_DIR"])            # .../kicad-footprints-*/share/kicad/footprints
    if os.environ.get("KICAD_SYMBOL_DIR"):
        return Path(os.environ["KICAD_SYMBOL_DIR"])
    cli = Path(os.environ["KICAD_CLI"]).read_text(errors="ignore")
    m = re.search(r"/nix/store/[a-z0-9]+-kicad-symbols-[a-z0-9]+", cli)
    assert m, "set KICAD_SYMBOL_DIR"
    return Path(m.group(0)) / "share/kicad/symbols"


def block(text, start):
    i = text.find(start)
    if i < 0:
        return None
    d = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            d += 1
        elif text[j] == ")":
            d -= 1
            if d == 0:
                return text[i:j + 1]


def u(*parts):
    return str(uuid.uuid5(NS, "/".join(map(str, parts))))


# ---------------------------------------------------------------- project symbols
def ic(name, ref, value, fp, ds, desc, left, right, top=(), bottom=(), hw=7.62):
    """Rectangular symbol. left/right/top/bottom: lists of (number, name, type) or None for a gap."""
    n = max(len(left), len(right))
    hh = (n + 1) * G / 2
    hh = round(hh / G + 0.49) * G
    def pins(seq, side):
        out = []
        k = len(seq)
        for i, p in enumerate(seq):
            if p is None:
                continue
            num, nm, typ = p
            off = (k - 1) * G / 2 - i * G
            if side == "L":
                x, y, a = -hw - G, off, 0
            elif side == "R":
                x, y, a = hw + G, off, 180
            elif side == "T":
                x, y, a = -off, hh + G, 270
            else:
                x, y, a = -off, -hh - G, 90
            hide = " (hide yes)" if typ == "no_connect" else ""
            out.append(f'(pin {typ} line (at {x:g} {y:g} {a}) (length 2.54){hide} '
                       f'(name "{nm}" (effects (font (size 1.27 1.27)))) '
                       f'(number "{num}" (effects (font (size 1.27 1.27)))))')
        return out
    body = pins(left, "L") + pins(right, "R") + pins(top, "T") + pins(bottom, "B")
    return f'''(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "{ref}" (at {-hw:g} {hh + 1.27:g} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
  (property "Value" "{value}" (at {-hw:g} {-hh - 1.27:g} 0) (effects (font (size 1.27 1.27)) (justify left top)))
  (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "{ds}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "{name}_0_1" (rectangle (start {-hw:g} {hh:g}) (end {hw:g} {-hh:g}) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "{name}_1_1" {" ".join(body)})
)'''


def project_symbols(stock):
    bi, pin, pout, pas, nc, inp = "bidirectional", "power_in", "output", "passive", "no_connect", "input"
    txu = ic("TXU0x04PW", "U", "TXU0x04PW", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
             "https://www.ti.com/lit/ds/symlink/txu0204.pdf",
             "4-bit fixed-direction translator, TXU0204 (2 in / 2 out) or TXU0304 (3 / 1), TSSOP-14, same pinout. "
             "Pins drawn bidirectional: the direction depends on the fitted part.",
             [("8", "OE", inp), None, ("2", "A1", bi), ("3", "A2", bi), ("4", "A3", bi), ("5", "A4", bi), None,
              ("6", "NC", nc)],
             [None, None, ("13", "B1", bi), ("12", "B2", bi), ("11", "B3", bi), ("10", "B4", bi), None,
              ("9", "NC", nc)],
             top=[("1", "VCCA", pin), ("14", "VCCB", pin)], bottom=[("7", "GND", pin)])
    lsf = ic("LSF0204PW", "U", "LSF0204PW", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
             "https://www.ti.com/lit/ds/symlink/lsf0204.pdf",
             "4-bit bidirectional pass-gate translator (open drain and push-pull), EN active high, TSSOP-14",
             [("8", "EN", inp), None, ("2", "A1", bi), ("3", "A2", bi), ("4", "A3", bi), ("5", "A4", bi), None,
              ("6", "NC", nc)],
             [None, None, ("13", "B1", bi), ("12", "B2", bi), ("11", "B3", bi), ("10", "B4", bi), None,
              ("9", "NC", nc)],
             top=[("1", "VREF_A", pas), ("14", "VREF_B", pas)], bottom=[("7", "GND", pin)])
    tlv = ic("TLV3012B", "U", "TLV3012B", "Package_TO_SOT_SMD:SOT-23-6",
             "https://www.ti.com/lit/ds/symlink/tlv3012b.pdf",
             "Nanopower comparator, push-pull output, 1.242 V reference, SOT-23-6 (DBV)",
             [None, ("3", "IN+", inp), ("4", "IN-", inp), ("5", "REF", pout), None],
             [None, None, ("1", "OUT", pout), None, None],
             top=[("6", "V+", pin)], bottom=[("2", "V-", pin)], hw=5.08)
    tpd = ic("TPD4E1U06DBV", "D", "TPD4E1U06DBV", "Package_TO_SOT_SMD:SOT-23-6",
             "https://www.ti.com/lit/ds/symlink/tpd4e1u06.pdf",
             "4-channel ESD protection, 0.8 pF, SOT-23-6 (DBV): IO 1 3 4 6, GND 2, pin 5 NC",
             [("1", "IO1", pas), ("3", "IO2", pas), ("4", "IO3", pas), ("6", "IO4", pas)], [("5", "NC", nc)],
             bottom=[("2", "GND", pas)], hw=5.08)
    st = "(stroke (width 0.254) (type default))"
    tvs = f'''(symbol "TVS_Unidir" (pin_numbers (hide yes)) (pin_names (offset 1.016) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "D" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
  (property "Value" "TVS_Unidir" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" "Unidirectional TVS diode (pin 1 cathode, pin 2 anode)" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "TVS_Unidir_0_1"
    (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) {st} (fill (type none)))
    (polyline (pts (xy -1.778 1.778) (xy -1.27 1.27) (xy -1.27 -1.27) (xy -0.762 -1.778)) {st} (fill (type none))))
  (symbol "TVS_Unidir_1_1"
    (pin passive line (at -3.81 0 0) (length 2.54) (name "K" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
    (pin passive line (at 3.81 0 180) (length 2.54) (name "A" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27))))))
)'''
    return {"TXU0x04PW": txu, "LSF0204PW": lsf, "TLV3012B": tlv, "TPD4E1U06DBV": tpd, "TVS_Unidir": tvs}


# ---------------------------------------------------------------- symbol choice per component
LIBSYM = {
    "C": "Device:C", "R": "Device:R", "RN": "Device:R_Pack04", "LED": "Device:LED", "TP": "Connector:TestPoint",
    "J": "Connector_Generic:Conn_01x06", "SW": "Switch:SW_DPDT_x2",
    "U1": "io4:TXU0x04PW", "U2": "io4:LSF0204PW", "U3": "io4:TLV3012B", "D1": "Device:D_Schottky",
    "D2": "io4:TPD4E1U06DBV", "D3": "io4:TVS_Unidir",
}
FPLIB = {
    "C_0603_1608Metric": "Capacitor_SMD", "R_0603_1608Metric": "Resistor_SMD", "LED_0603_1608Metric": "LED_SMD",
    "R_Array_Convex_4x0603": "Resistor_SMD", "TSSOP-14_4.4x5mm_P0.65mm": "Package_SO",
    "SOT-23-6": "Package_TO_SOT_SMD", "D_SOD-123": "Diode_SMD", "D_SOD-123F": "Diode_SMD",
    "PinHeader_1x06_P2.54mm_Vertical": "Connector_PinHeader_2.54mm",
    "SW_DPDT_CK_JS202011JCQN": "Button_Switch_SMD", "TestPoint_Pad_D1.0mm": "TestPoint",
}
# same values as on the board (layout.py VALUE), so parity is clean
VALUE = {"C8": "1n", "D1": "BAT54", "D2": "TPD4E1U06DBVR", "J1": "HOST 1x6", "J2": "TARGET 1x6",
         "LED1": "YG 0603", "RN1": "4k7", "RN2": "100", "RN3": "33", "RN4": "4k7", "SW1": "JS202011JCQN",
         "U1": "TXU0204PWR", "U2": "LSF0204PWR", "U3": "TLV3012B"}


def libsym(ref):
    if ref in LIBSYM:
        return LIBSYM[ref]
    return LIBSYM[re.match(r"[A-Z]+", ref).group(0)]


# ---------------------------------------------------------------- placement on the sheet (grid units, 2.54 mm)
# (x, y) of the symbol origin; SW1 has two units.
ROWS = {
    "HOST HEADER, 3V3 INPUT": (6, 8),
    "TXU (U1): PUSH-PULL PATH": (40, 8),
    "TARGET HEADER, PROTECTION": (118, 8),
    "LSF (U2): OPEN-DRAIN PATH": (40, 46),
    "VREF INPUT": (6, 46),
    "VREF PRESENT: COMPARATOR, LED": (40, 82),
    "MODE SWITCH": (6, 82),
    "TEST PADS": (128, 82),
    "POWER FLAGS": (118, 46),
}
PLACE = {
    "J1": (13, 18), "C2": (20, 18), "C1": (25, 18), "TP1": (29, 28), "RN1": (33, 18),
    "RN2": (46, 20), "U1": (62, 22), "C3": (51, 32), "C4": (73, 32), "R3": (41, 32),
    "R5": (82, 16), "R6": (87, 16), "R7": (92, 16), "R8": (97, 16),
    "RN4": (124, 18), "D1": (130, 30), "D2": (140, 22), "J2": (156, 20),
    "RN3": (82, 58), "U2": (62, 60), "C5": (51, 70), "C6": (73, 70), "R1": (46, 70), "R2": (56, 72),
    "R4": (88, 70),
    "R9": (12, 58), "D3": (12, 68), "R10": (22, 60), "C7": (27, 60),
    "U3": (50, 92), "R11": (62, 100), "R12": (68, 100), "C8": (74, 100), "R13": (80, 100), "R14": (86, 100),
    "R15": (92, 100), "C9": (98, 100), "R16": (104, 100), "R17": (110, 100), "LED1": (118, 88),
    "SW1": (12, 94), "SW1#2": (30, 94),
    "TP2": (130, 92), "TP3": (135, 92), "TP4": (140, 92), "TP5": (145, 92), "TP6": (150, 92), "TP7": (155, 92),
    "#FLG01": (122, 58), "#FLG02": (130, 58), "#FLG03": (138, 58),
}
FLAGS = {"#FLG01": "3V3", "#FLG02": "VREF", "#FLG03": "GND"}


def pins_of(symtext, name):
    """{unit: [(number, x, y, angle)]} from a library symbol."""
    out = {}
    for sub in re.finditer(r'\(symbol "' + re.escape(name) + r'_(\d+)_(\d+)"', symtext):
        unit = int(sub.group(1))
        body = block(symtext[sub.start():], sub.group(0))
        for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"', body, re.S):
            out.setdefault(unit, []).append((m.group(4), float(m.group(1)), float(m.group(2)), int(m.group(3))))
    return out


def bom_fields():
    f = {}
    with open(HERE / "bom.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            for ref in re.split(r"[,\s]+", row["Ref"].strip()):
                if ref and ref not in f:                     # U1: first line = default build variant
                    f[ref] = {"Manufacturer": row["Manufacturer"], "MPN": row["MPN"], "LCSC": row["LCSC"]}
    return f


def main():
    sd = symdir()
    stock = {lib: (sd / f"{lib}.kicad_sym").read_text() for lib in
             ("Device", "Connector", "Connector_Generic", "Switch", "power")}
    proj = project_symbols(stock)
    (HERE / "io4.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "levelkit_schematic_py") (generator_version "10.0")\n'
        + "\n".join(proj.values()) + "\n)\n")
    (HERE / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "io4")(type "KiCad")(uri "${KIPRJMOD}/io4.kicad_sym")'
        '(options "")(descr "IO-4 project symbols, drawn for this board"))\n)\n')

    def libtext(lid):
        lib, name = lid.split(":")
        t = proj[name] if lib == "io4" else block(stock[lib], f'(symbol "{name}"')
        assert t, lid
        assert "(extends" not in t, lid
        return name, t

    padnet = {rp: n for n, pads in GOLDEN["nets"].items() for rp in pads}
    nc = set(GOLDEN["no_connect"])
    bom = bom_fields()
    used, items = {}, []

    def wire(x1, y1, x2, y2):
        items.append(f'(wire (pts (xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})) (stroke (width 0) (type default)) '
                     f'(uuid "{u("w", x1, y1, x2, y2)}"))')

    def label(net, x, y, dx, dy):
        a, j = {(1, 0): (0, "left"), (-1, 0): (180, "right"), (0, -1): (90, "left"), (0, 1): (270, "right")}[(dx, dy)]
        # global labels: net names without the sheet path, identical to the board's
        items.append(f'(global_label "{net}" (shape passive) (at {x:g} {y:g} {a}) (fields_autoplaced yes) '
                     f'(effects (font (size 1.27 1.27)) (justify {j})) (uuid "{u("l", net, x, y)}") '
                     f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x:g} {y:g} 0) '
                     f'(effects (font (size 1.27 1.27)) (hide yes))))')

    def place(ref, lid, unit, value, fp, fields, key):
        name, t = libtext(lid)
        used[lid] = t
        X, Y = (v * G for v in PLACE[key])
        pins = pins_of(t, name)
        mine = pins.get(unit, []) + pins.get(0, [])
        props = [("Reference", ref, 0, -1, False), ("Value", value, 0, 1, False),
                 ("Footprint", fp, 0, 0, True), ("Datasheet", "", 0, 0, True)]
        props += [(k, v, 0, 0, True) for k, v in fields.items()]
        ptxt = []
        # reference / value: right of two-pin vertical parts and test points, above everything else
        xs = [p[1] for p in mine] or [0]
        ys = [p[2] for p in mine] or [0]
        tops = [p for p in mine if p[3] == 270]
        if lid in ("Device:R", "Device:C", "Connector:TestPoint") or ref.startswith("#"):
            pos = {"Reference": (X + 1.27, Y - 0.8), "Value": (X + 1.27, Y + 1.6)}
        elif tops:                                       # ICs: above the body, right of the supply pins
            top = Y - (max(p[2] for p in tops) - G)
            pos = {"Reference": (X + max(abs(p[1]) for p in tops) + 1.8, top - 3.4),
                   "Value": (X + max(abs(p[1]) for p in tops) + 1.8, top - 1.0)}
        else:
            top = Y - max(ys) - 2.0
            pos = {"Reference": (X - 2.54, top - 2.4), "Value": (X - 2.54, top)}
        for k, v, _, dy, hide in props:
            px_, py_ = pos.get(k, (X, Y))
            at = f"{px_:g} {py_:g} 0"
            h = " (hide yes)" if hide else ""
            just = "" if hide else " (justify left)"
            ptxt.append(f'(property "{k}" "{v}" (at {at}) (effects (font (size 1.27 1.27)){just}{h}))')
        pinuuids = " ".join(f'(pin "{n}" (uuid "{u("p", ref, n)}"))' for n, *_ in mine)
        sid = str(uuid.uuid5(NS, ref)) if unit == 1 else u("unit", ref, unit)
        items.append(f'''(symbol (lib_id "{lid}") (at {X:g} {Y:g} 0) (unit {unit}) (exclude_from_sim no) (in_bom {"no" if ref.startswith(("#", "TP")) else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp {"yes" if ref == "C8" else "no"}) (uuid "{sid}")
  {" ".join(ptxt)}
  {pinuuids}
  (instances (project "io4" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))''')
        for n, px, py, a in mine:
            x, y = X + px, Y - py                       # symbol y axis points up
            ox, oy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]
            if ref.startswith("#"):
                net = FLAGS[ref]
                ox, oy = 0, 1
            else:
                rp = f"{ref}.{n}"
                if rp in nc:
                    items.append(f'(no_connect (at {x:g} {y:g}) (uuid "{u("nc", ref, n)}"))')
                    continue
                net = padnet.get(rp)
                if net is None:
                    raise SystemExit(f"{rp}: pin not in the golden netlist")
            L = 2 * G if not ref.startswith("#") else G
            wire(x, y, x + ox * L, y + oy * L)
            label(net, x + ox * L, y + oy * L, ox, oy)

    # Mapping symbol pin numbers to footprint pads: identical for every part here (checked by check_netlist).
    for ref, comp in GOLDEN["components"].items():
        fp = f'{FPLIB[comp["footprint"]]}:{comp["footprint"]}'
        value = VALUE.get(ref, comp["value"])
        fields = bom.get(ref, {})
        if ref == "C8":
            fields = dict(fields, Note="DNP in bom.csv (optional filter)")
        place(ref, libsym(ref), 1, value, fp, fields, ref)
        if ref == "SW1":
            place(ref, libsym(ref), 2, value, fp, fields, "SW1#2")
    for ref in FLAGS:
        place(ref, "power:PWR_FLAG", 1, "PWR_FLAG", "", {}, ref)

    for title, (gx, gy) in ROWS.items():
        items.append(f'(text "{title}" (exclude_from_sim no) (at {gx * G:g} {gy * G:g} 0) '
                     f'(effects (font (size 2.54 2.54) (thickness 0.508) (bold yes)) (justify left bottom)) '
                     f'(uuid "{u("t", title)}"))')
    notes = ("Values, ratings and the reasoning behind each part: docs/io4.md and docs/design-review-io4.md. "
             "Netlist source of truth: hardware/io4/nets.json (this sheet is generated from it by schematic.py).")
    items.append(f'(text "{notes}" (exclude_from_sim no) (at {6 * G:g} {111 * G:g} 0) '
                 f'(effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{u("t", "notes")}"))')

    libs = []
    for lid, t in used.items():
        name = lid.split(":")[1]
        libs.append(t.replace(f'(symbol "{name}"', f'(symbol "{lid}"', 1))
    sch = f'''(kicad_sch (version 20250114) (generator "levelkit_schematic_py") (generator_version "10.0")
(uuid "{ROOT}")
(paper "A3")
(title_block (title "levelkit IO-4") (date "{date.today().isoformat()}") (rev "v0.4")
  (comment 1 "TXU0204/0304 + LSF0204 level shifter brick, mode switch, VREF from the target")
  (comment 2 "Generated by hardware/io4/schematic.py from nets.json; do not edit by hand"))
(lib_symbols
{chr(10).join(libs)}
)
{chr(10).join(items)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no)
)
'''
    (HERE / "io4.kicad_sch").write_text(sch)
    print(f"io4.kicad_sch: {len(GOLDEN['components'])} components, {sum(1 for i in items if i.startswith('(global_label'))} labels")


if __name__ == "__main__":
    main()
