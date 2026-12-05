#!/usr/bin/env python3
"""IO-4 v0.4 layout: placement, net classes, routing (Freerouting), ground pours, silkscreen.

    source hardware/tools/kicad-env.sh
    py hardware/io4/layout.py place            # placement only -> io4.kicad_pcb (unrouted) + io4.dsn
    py hardware/io4/layout.py import io4.ses   # import routing, pours, stitching, teardrops -> io4.kicad_pcb
    hardware/io4/route.sh                      # both steps plus Freerouting, DRC and the netlist check

Netlist: hardware/io4/nets.json (golden). Designators, values and footprints follow it (and bom.csv).
2 layers, FR-4 1.6 mm, purple mask, ENIG, all parts on top (one-sided SMT assembly), headers through-hole.
"""
import json
import os
import sys
import uuid
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
FP_DIR = Path(os.environ["KICAD_FOOTPRINT_DIR"])
PCB = HERE / "io4.kicad_pcb"
DSN = HERE / "io4.dsn"
GOLDEN = json.loads((HERE / "nets.json").read_text())
W, H = 56.0, 26.0
NS = uuid.UUID("6c8f0a52-3d4e-4b55-9a51-1f0c4e2a9b10")   # schematic symbol UUIDs: uuid5(NS, ref)

LIB = {
    "C_0603_1608Metric": "Capacitor_SMD", "R_0603_1608Metric": "Resistor_SMD", "LED_0603_1608Metric": "LED_SMD",
    "R_Array_Convex_4x0603": "Resistor_SMD", "TSSOP-14_4.4x5mm_P0.65mm": "Package_SO",
    "SOT-23-6": "Package_TO_SOT_SMD", "D_SOD-123": "Diode_SMD", "D_SOD-123F": "Diode_SMD",
    "PinHeader_1x06_P2.54mm_Vertical": "Connector_PinHeader_2.54mm",
    "SW_DPDT_CK_JS202011JCQN": "Button_Switch_SMD", "TestPoint_Pad_D1.0mm": "TestPoint",
}
# orderable values on the copper (the golden file accepts them through value_accept)
VALUE = {"C8": "1n", "D1": "BAT54", "D2": "TPD4E1U06DBVR", "J1": "HOST 1x6", "J2": "TARGET 1x6",
         "LED1": "YG 0603", "RN1": "4k7", "RN2": "100", "RN3": "33", "RN4": "4k7", "SW1": "JS202011JCQN",
         "U1": "TXU0204PWR", "U2": "LSF0204PWR", "U3": "TLV3012B"}
DNP = {"C8"}                  # optional filter (bom.csv: DNP); nets.json allows it (dnp_ok)

# ---------------------------------------------------------------- placement (x, y, rotation), mm, top side
# Floor plan: host header left, target header right, power pins (3V3 / VREF) at the top row, S4..S1 below.
# U1 (TXU) above U2 (LSF) in the middle, both A sides facing the host. Comparator, LED and mode switch in the
# bottom band. All coordinates on a 0.05 mm grid. 56 mm long: the groups (host parts, U1/U2, middle, target
# parts) are 1.5-2.5 mm further apart than on the first 48 mm layout, so labels and probes have room.
Y6 = 3.4                      # header pin 6 (power); pin n at Y6 + (6 - n) * 2.54
P = 2.54
PLACE = {
    # connectors
    "J1": (2.2, Y6 + 5 * P, 180), "J2": (W - 2.2, Y6 + 5 * P, 180),
    # host side
    "C2": (6.6, 2.0, 0), "C1": (6.6, 4.0, 0), "TP1": (9.6, 2.2, 0),
    "RN1": (7.2, 12.2, 0),
    "RN2": (12.9, 7.7, 0),
    # U1 TXU and its parts
    "U1": (18.5, 8.0, 0), "C3": (15.7, 3.9, 180), "C4": (21.3, 3.9, 0),
    "R3": (24.1, 11.3, 0),
    "R5": (25.9, 5.3, 0), "R7": (25.9, 6.8, 0), "R6": (25.9, 8.3, 0), "R8": (25.9, 9.8, 0),
    # U2 LSF and its parts
    "U2": (18.5, 16.8, 0), "C5": (15.7, 12.6, 180), "C6": (20.9, 12.6, 0),
    "R1": (10.9, 18.6, 90), "R2": (12.5, 18.6, 90), "TP2": (10.9, 21.4, 0),
    "R4": (24.1, 19.6, 0),
    "RN3": (25.1, 16.2, 0),
    # target side
    "RN4": (35.5, 12.4, 180), "D1": (35.5, 7.0, 0),
    "D2": (48.4, 12.3, 0),
    # VREF input
    "R9": (48.6, 2.2, 180), "D3": (44.4, 2.4, 180), "R10": (40.4, 2.2, 0), "C7": (40.4, 4.0, 0),
    "TP7": (35.4, 2.4, 0),
    # VREF-present comparator, LED
    "U3": (44.6, 20.4, 0), "C9": (44.6, 17.2, 0),
    "R11": (40.6, 18.2, 0), "R12": (40.6, 19.8, 0), "R13": (40.6, 21.4, 0), "C8": (40.6, 23.0, 0),
    "R14": (48.6, 20.4, 0), "R15": (48.6, 22.0, 180),
    "R16": (44.6, 23.6, 0), "R17": (48.0, 24.2, 0), "LED1": (51.4, 24.2, 180),
    # mode switch
    "SW1": (31.1, 22.8, 0),
    # test pads
    "TP3": (6.4, 22.6, 0), "TP4": (27.5, 13.1, 0), "TP5": (21.5, 23.6, 0), "TP6": (35.1, 18.2, 0),
}

POWER = {"GND", "3V3", "VREF", "VREF_T", "PU_T"}


def mm(v):
    return pcbnew.FromMM(v)


def build():
    for f in (PCB, HERE / "io4.kicad_pro"):
        f.unlink(missing_ok=True)
    (HERE / "io4.kicad_pro").write_text(json.dumps(PRO, indent=2) + "\n")
    b = pcbnew.NewBoard(str(PCB))
    nets = {}

    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(b, n)
            b.Add(nets[n])
        return nets[n]

    padnet = {}
    for n, pads in GOLDEN["nets"].items():
        for rp in pads:
            padnet[rp] = n
    from schematic import bom_fields
    fields = bom_fields()
    fields["C8"] = dict(fields.get("C8", {}), Note="DNP in bom.csv (optional filter)")
    for ref, comp in GOLDEN["components"].items():
        fpname = comp["footprint"]
        f = pcbnew.FootprintLoad(str(FP_DIR / f"{LIB[fpname]}.pretty"), fpname)
        assert f, fpname
        f.SetFPID(pcbnew.LIB_ID(LIB[fpname], fpname))
        f.SetReference(ref)
        f.SetValue(VALUE.get(ref, comp["value"]))
        x, y, r = PLACE[ref]
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        f.SetOrientationDegrees(r)
        f.SetPath(pcbnew.KIID_PATH(f"/{uuid.uuid5(NS, ref)}"))
        f.SetSheetname("Root")
        f.SetSheetfile("io4.kicad_sch")
        if ref.startswith("TP"):          # stock ring is 0.14 mm from the pad: below JLC's 0.15
            for g in list(f.GraphicalItems()):
                if g.GetLayer() == pcbnew.F_SilkS:
                    f.Remove(g)
        if ref in DNP:
            f.SetDNP(True)
        b.Add(f)
        # reference on the assembly drawing (F.Fab) only; functional labels go on the silkscreen
        f.Reference().SetLayer(pcbnew.F_Fab)
        f.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
        f.Reference().SetTextThickness(mm(0.08))
        f.Reference().SetPosition(f.GetPosition())
        f.Value().SetVisible(False)
        for k, v in fields.get(ref, {}).items():   # same fields as the schematic symbol (parity)
            f.SetField(k, v)
            fld = f.GetField(k)
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab)
        for p in f.Pads():
            rp = f"{ref}.{p.GetNumber()}"
            n = padnet.get(rp)
            if n:
                p.SetNet(net(n))
            elif rp in GOLDEN["no_connect"]:       # the name eeschema gives an NC pin's lone net
                p.SetNet(net(f"unconnected-({ref}-NC-Pad{p.GetNumber()})"))
    outline(b)
    silk(b)
    logos(b)
    return b


def seg(b, x1, y1, x2, y2, layer, wd):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    s.SetLayer(layer)
    s.SetWidth(mm(wd))
    b.Add(s)


# Board shape: four rounded corners, and a keyring / M2 hole in the free bottom-left corner, on the centre of
# that corner's arc.
R_CORNER = 2.5
HOLE = (R_CORNER, H - R_CORNER, 1.1)  # keyring / M2 hole: centre x, y, radius (a cut-out, no footprint, no net)
# exposed-copper logos (gold with ENIG): text, x, y, height, side; each gets a copper keep-out
LOGOS = [("IO-4", 27.8, 2.5, 2.4, "F"), ("levelkit", W / 2, 2.7, 2.4, "B")]


def arc(b, cx, cy, sx, sy, deg, layer, wd=0.1):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy)))
    s.SetStart(pcbnew.VECTOR2I(mm(sx), mm(sy)))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T), True)
    s.SetLayer(layer)
    s.SetWidth(mm(wd))
    b.Add(s)


def circle(b, cx, cy, r, layer, wd=0.1):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy)))
    s.SetEnd(pcbnew.VECTOR2I(mm(cx + r), mm(cy)))
    s.SetLayer(layer)
    s.SetWidth(mm(wd))
    b.Add(s)


CORNERS = ((W - R_CORNER, R_CORNER, 270), (W - R_CORNER, H - R_CORNER, 0),      # centre, start angle
           (R_CORNER, H - R_CORNER, 90), (R_CORNER, R_CORNER, 180))              # (y down, clockwise)


def outline(b):
    import math
    L, r = pcbnew.Edge_Cuts, R_CORNER
    seg(b, r, 0, W - r, 0, L, 0.1)
    seg(b, W, r, W, H - r, L, 0.1)
    seg(b, W - r, H, r, H, L, 0.1)
    seg(b, 0, H - r, 0, r, L, 0.1)
    for cx, cy, a in CORNERS:
        t = math.radians(a)
        arc(b, cx, cy, cx + r * math.cos(t), cy + r * math.sin(t), 90, L)
    circle(b, *HOLE, L)


def board_poly():
    """The outline as a polygon for the pours, arcs as short chords."""
    import math
    pts = []
    for cx, cy, a in CORNERS:
        for k in range(0, 91, 10):
            t = math.radians(a + k)
            pts.append((cx + R_CORNER * math.cos(t), cy + R_CORNER * math.sin(t)))
    return pts


def netclasses(b):
    ds = b.GetDesignSettings()
    ns = ds.m_NetSettings
    d = ns.GetDefaultNetclass()
    d.SetTrackWidth(mm(0.2))
    d.SetClearance(mm(0.15))
    d.SetViaDiameter(mm(0.6))
    d.SetViaDrill(mm(0.3))
    pw = pcbnew.NETCLASS("Power")
    pw.SetTrackWidth(mm(0.4))
    pw.SetClearance(mm(0.2))
    pw.SetViaDiameter(mm(0.6))
    pw.SetViaDrill(mm(0.3))
    ns.SetNetclass("Power", pw)
    for n in POWER:
        ns.SetNetclassPatternAssignment(n, "Power")
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_SolderMaskMinWidth = mm(0.13)     # coloured mask: 0.13 mm web (0.10 is for green only)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.45)
    b.SynchronizeNetsAndNetClasses(True)


def text(b, t, x, y, size=1.0, back=False, bold=False, layer=None, rot=0, knockout=False, thick=None):
    s = pcbnew.PCB_TEXT(b)
    s.SetText(t)
    s.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    s.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    s.SetTextThickness(mm(thick or (0.2 if bold else 0.15)))
    s.SetLayer(layer if layer is not None else (pcbnew.B_SilkS if back else pcbnew.F_SilkS))
    s.SetMirrored(back)
    s.SetTextAngleDegrees(rot)
    s.SetIsKnockout(knockout)
    b.Add(s)
    return s


def poly(b, pts, layer, wd=0.15):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_POLY)
    s.SetPolyPoints([pcbnew.VECTOR2I(mm(x), mm(y)) for x, y in pts])
    s.SetLayer(layer)
    s.SetWidth(mm(wd))
    s.SetFilled(True)
    b.Add(s)


def wave(b, x0, y0, amp, n, period, layer):
    """Square wave in silkscreen from (x0, y0) (low level), `n` periods."""
    x, pts, h = x0, [(x0, y0)], period / 2
    for _ in range(n):
        pts += [(x + h * 0.5, y0), (x + h * 0.5, y0 - amp), (x + h * 1.5, y0 - amp), (x + h * 1.5, y0)]
        x += period
    pts.append((x, y0))
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg(b, x1, y1, x2, y2, layer, 0.15)


def logo_box(t, x, y, h):
    """Box round a logo text (stroke font: about 0.85 h per character), plus margin."""
    w = len(t) * 0.85 * h
    return x - w / 2 - 0.4, y - h / 2 - 0.5, x + w / 2 + 0.4, y + h / 2 + 0.5


def logos(b):
    """Exposed-copper logotypes: the same text on copper and on the mask layer (an opening shaped like the
    text), so they come out gold with ENIG. The copper is on no net; a keep-out keeps tracks, vias and the
    GND pour away from it."""
    for t, x, y, h, side in LOGOS:
        cu, mask = (pcbnew.F_Cu, pcbnew.F_Mask) if side == "F" else (pcbnew.B_Cu, pcbnew.B_Mask)
        for layer in (cu, mask):
            text(b, t, x, y, h, back=(side == "B"), layer=layer, thick=0.35)
        x1, y1, x2, y2 = logo_box(t, x, y, h)
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetLayer(cu)
        ol = z.Outline()
        ol.NewOutline()
        for px, py in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            ol.Append(mm(px), mm(py))
        z.SetZoneName(f"logo {t}")
        b.Add(z)


def silk(b):
    ys = {n: Y6 + (6 - n) * P for n in range(1, 7)}
    F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
    # front: header pin 1 marks, HOST / TARGET, the mode switch positions, a ring round the keyring hole
    text(b, "1", 2.2, ys[1] + 2.4, 1.0, bold=True)
    text(b, "1", W - 2.2, ys[1] + 2.4, 1.0, bold=True)
    text(b, "HOST", 4.3, 19.6, 1.0, bold=True, rot=90)
    text(b, "TARGET", W - 4.3, 20.0, 1.0, bold=True, rot=90)
    text(b, "TXU", 29.1, 19.9, 1.0, bold=True)
    text(b, "LSF", 34.1, 19.9, 1.0, bold=True)
    for layer in (F, B):
        circle(b, *HOLE[:2], HOLE[2] + 0.55, layer, 0.15)
    # back: pin names of both headers (the front is dense), pin 1 as a knockout tag
    for n, t in zip(range(1, 7), ["S1", "S2", "S3", "S4", "GND", "3V3"]):
        text(b, t, 5.0, ys[n], 1.0, back=True, bold=(n == 1), knockout=(n == 1))
    for n, t in zip(range(1, 7), ["S1", "S2", "S3", "S4", "GND", "VREF"]):
        text(b, t, W - 5.4, ys[n], 1.0, back=True, bold=(n == 1), knockout=(n == 1))
    cx = W / 2                # "levelkit" in gold copper above (LOGOS)
    text(b, "IO-4  4-channel level shifter  v0.4", cx, 5.3, 1.0, back=True)
    seg(b, cx - 15, 6.5, cx + 15, 6.5, B, 0.15)
    # mode table, read from the back (mirrored: x decreases left to right): tag, uses, target range
    for y, tag, use, rng in ((8.1, "TXU", "UART SPI JTAG", "1.1-5.5V"),
                             (10.0, "LSF", "I2C SWD 1-Wire", "1.3-5.5V")):
        text(b, tag, cx + 12.4, y, 1.0, back=True, bold=True, knockout=True)
        text(b, use, cx + 1.0, y, 1.0, back=True)
        text(b, rng, cx - 11.0, y, 1.0, back=True)
    seg(b, cx - 15, 11.4, cx + 15, 11.4, B, 0.15)
    # U1 variant: tick the fitted one
    text(b, "U1 [ ] TXU0204 S1> S2< S3> S4<", cx, 12.9, 1.0, back=True)
    text(b, "   [ ] TXU0304 S1> S2> S3> S4<", cx, 14.7, 1.0, back=True)
    # level-shift graphic: the host's 3V3 swing on the host side, the target's swing on the target side
    wave(b, cx - 15.0, 19.2, 1.0, 2, 3.2, B)
    wave(b, cx + 8.6, 19.2, 2.0, 2, 3.2, B)
    seg(b, cx - 7.2, 18.2, cx + 7.2, 18.2, B, 0.15)          # double arrow between them
    poly(b, [(cx + 7.2, 17.8), (cx + 8.1, 18.2), (cx + 7.2, 18.6)], B)
    poly(b, [(cx - 7.2, 17.8), (cx - 8.1, 18.2), (cx - 7.2, 18.6)], B)
    text(b, "3V3", cx - 11.8, 20.8, 1.0, back=True)
    text(b, "VREF", cx + 11.8, 20.8, 1.0, back=True)
    # warning, knockout so that it stands out
    text(b, "GND FIRST - NEVER 12 V", cx, 23.5, 1.0, back=True, bold=True, knockout=True)
    # licence notice on the product (CERN-OHL-P-2.0 source-location requirement); the repo URL is in LICENSE.md
    text(b, "CERN-OHL-P-2.0", 10.0, 1.5, 1.0, back=True)


PRO = {
    "meta": {"filename": "io4.kicad_pro", "version": 3},
    "board": {"design_settings": {"rules": {
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3,
        "min_copper_edge_clearance": 0.5, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.45,
        "solder_mask_to_copper_clearance": 0.0, "min_silk_clearance": 0.15, "min_text_height": 1.0,
        "min_text_thickness": 0.15}}},
    "net_settings": {
        "meta": {"version": 4},
        "classes": [
            {"name": "Default", "priority": 2147483647, "track_width": 0.2, "clearance": 0.15,
             "via_diameter": 0.6, "via_drill": 0.3, "microvia_diameter": 0.3, "microvia_drill": 0.1,
             "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
             "wire_width": 6, "bus_width": 12, "line_style": 0,
             "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"},
            {"name": "Power", "priority": 0, "track_width": 0.4, "clearance": 0.2,
             "via_diameter": 0.6, "via_drill": 0.3, "microvia_diameter": 0.3, "microvia_drill": 0.1,
             "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
             "wire_width": 6, "bus_width": 12, "line_style": 0,
             "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"},
        ],
        "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in sorted(POWER)],
    },
}


STACKUP = """\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "Purple") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "Purple") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
"""


def save(b):
    """Save, then write the stackup (the Python API does not expose it): purple mask on both sides, white
    silkscreen, ENIG. The renders take their colours from it (--use-board-stackup-colors)."""
    b.SetCopperLayerCount(2)
    pcbnew.SaveBoard(str(PCB), b)
    t = PCB.read_text()
    if "(stackup" not in t:
        PCB.write_text(t.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1))


def edge_keepout(b, side=1.0, ends=0.7):
    """No tracks or vias near the board edge (the autorouter ignores the copper-to-edge setting): `side` mm on
    the header edges so no track squeezes between a header and the edge, `ends` mm top and bottom. Pours
    may still fill it."""
    for x1, y1, x2, y2 in ((0, 0, side, H), (W - side, 0, W, H), (0, 0, W, ends), (0, H - ends, W, H)):
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            ol.Append(mm(x), mm(y))
        z.SetZoneName("edge keepout")
        b.Add(z)
    hx, hy, hr = HOLE                     # keyring hole: no tracks or vias round it (the pour keeps clear)
    k = hr + 1.0
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((hx - k, hy - k), (hx + k, hy - k), (hx + k, hy + k), (hx - k, hy + k)):
        ol.Append(mm(x), mm(y))
    z.SetZoneName("keyring keepout")
    b.Add(z)


def gnd_fanout(b):
    """One via per SMD ground pad, as close as the neighbours allow (0.4 mm stub): every decoupling capacitor
    and IC ground pin reaches the bottom plane directly. Ground is then left out of the autorouter."""
    gnd = b.FindNet("GND")
    gc = gnd.GetNetCode()
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    obst = [p for p in pads if p.GetNetCode() != gc]
    vias = []
    edge = 0.8
    keepouts = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()
                and not z.GetZoneName().startswith("edge")]      # logos, keyring hole
    made, failed = 0, []
    import math
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() != gc or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            c = p.GetPosition()
            fc = f.GetPosition()
            bb = p.GetBoundingBox()
            hx, hy = bb.GetWidth() / 2, bb.GetHeight() / 2
            out = (c.x - fc.x, c.y - fc.y)
            if abs(out[0]) >= abs(out[1]):
                major = (1 if out[0] >= 0 else -1, 0)
                minor = (0, 1 if out[1] >= 0 else -1)
            else:
                major = (0, 1 if out[1] >= 0 else -1)
                minor = (1 if out[0] >= 0 else -1, 0)
            dirs = [major, minor, (-minor[0], -minor[1]),
                    (major[0] + minor[0], major[1] + minor[1]), (major[0] - minor[0], major[1] - minor[1])]
            placed = False
            for extra in (0.45, 0.6, 0.8, 1.0):
                for d in dirs:
                    n = math.hypot(*d)
                    ux, uy = d[0] / n, d[1] / n
                    reach = abs(ux) * hx + abs(uy) * hy
                    vp = pcbnew.VECTOR2I(int(c.x + ux * (reach + mm(extra))), int(c.y + uy * (reach + mm(extra))))
                    if not (mm(edge) <= vp.x <= mm(W - edge) and mm(edge) <= vp.y <= mm(H - edge)):
                        continue
                    if any((v - vp).EuclideanNorm() < mm(0.65) for v in vias):
                        continue
                    if any(z.Outline().Collide(pcbnew.SHAPE_CIRCLE(vp, mm(0.3)), 0) for z in keepouts):
                        continue
                    via_c = pcbnew.SHAPE_CIRCLE(vp, mm(0.3))
                    stub = pcbnew.SHAPE_SEGMENT(c, vp, mm(0.4))
                    bad = False
                    for o in obst:
                        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                            if not o.IsOnLayer(layer):
                                continue
                            sh = o.GetEffectiveShape(layer)
                            if sh.Collide(via_c, mm(0.25)) or (layer == pcbnew.F_Cu and sh.Collide(stub, mm(0.2))):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        continue
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(c)
                    t.SetEnd(vp)
                    t.SetWidth(mm(0.4))
                    t.SetLayer(pcbnew.F_Cu)
                    t.SetNet(gnd)
                    b.Add(t)
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(vp)
                    v.SetWidth(mm(0.6))
                    v.SetDrill(mm(0.3))
                    v.SetNet(gnd)
                    b.Add(v)
                    vias.append(vp)
                    made += 1
                    placed = True
                    break
                if placed:
                    break
            if not placed:
                failed.append(f"{f.GetReference()}.{p.GetNumber()}")
    print(f"GND fanout: {made} vias" + (f", no room at {', '.join(failed)}" if failed else ""))


def strip_net(dsn, name):
    """Leave a net out of the Specctra file: Freerouting does not route it (the pours do)."""
    import re
    t = dsn.read_text()
    t = re.sub(r"\n\s*\(net " + name + r"\n\s*\(pins[^)]*\)\n\s*\)", "", t)
    t = re.sub(r"(\(class \S+[^(]*?)\s" + name + r"(?=\s)", r"\1", t)
    t = "\n".join(l.replace("(type route)", "(type protect)") if f"(net {name})" in l else l
                  for l in t.split("\n"))
    dsn.write_text(t)


def place():
    b = build()
    edge_keepout(b)
    gnd_fanout(b)
    save(b)
    b = pcbnew.LoadBoard(str(PCB))
    zones(b, layers=(pcbnew.B_Cu,))      # bottom plane in the DSN: the fanout vias already reach it
    ok = pcbnew.ExportSpecctraDSN(b, str(DSN))
    print("placed", len(b.GetFootprints()), "footprints; DSN", ok)


def zones(b, layers=(pcbnew.F_Cu, pcbnew.B_Cu)):
    """GND pour (thermal reliefs on the header pins, solid on SMD pads)."""
    gnd = b.FindNet("GND")
    for layer in layers:
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(gnd)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in board_poly():
            ol.Append(mm(x), mm(y))
        z.SetMinThickness(mm(0.2))
        z.SetLocalClearance(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName(f"GND {b.GetLayerName(layer)}")
        b.Add(z)
    for f in b.GetFootprints():
        if f.GetReference()[0] in "CRUD" or f.GetReference().startswith(("RN", "LED", "TP", "SW")):
            f.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def pours(b):
    return [z for z in b.Zones() if not z.GetIsRuleArea()]


def fill(b):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


def _via_ok(b, pt, others, vias, clear=0.25):
    if not (mm(1.35) <= pt.x <= mm(W - 1.35) and mm(1.05) <= pt.y <= mm(H - 1.05)):
        return False                        # edge keepout
    for f in b.GetFootprints():             # hole to hole >= 0.45 mm, also for GND pins
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and \
                    (p.GetPosition() - pt).EuclideanNorm() < p.GetDrillSize().x / 2 + mm(0.15 + 0.6):
                return False
    if any((v - pt).EuclideanNorm() < mm(0.65) for v in vias):
        return False
    c = pcbnew.SHAPE_CIRCLE(pt, mm(0.3))
    if any(z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Collide(c, 0) for z in b.Zones()):
        return False                        # keyring hole, logos
    for it in others:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if it.IsOnLayer(layer) and it.GetEffectiveShape(layer).Collide(c, mm(clear)):
                return False
    return True


def _add_via(b, pt, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt)
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetNet(net)
    b.Add(v)


def _pieces(b):
    """Filled GND pieces of both pours as (zone, SHAPE_POLY_SET)."""
    out = []
    for z in pours(b):
        polys = z.GetFilledPolysList(z.GetLayer())
        for k in range(polys.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET()
            one.AddOutline(polys.Outline(k))
            for h in range(polys.HoleCount(k)):
                one.AddHole(polys.Hole(k, h))
            out.append((z, one))
    return out


def _clusters(b, pieces):
    """Union-find over the pour pieces: two pieces are joined by a GND via or PTH pad inside both, or by a
    GND SMD pad / GND track touching both (same layer: a track crossing between two pieces)."""
    gc = b.FindNet("GND").GetNetCode()
    parent = list(range(len(pieces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    anchors = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == gc]
    anchors += [p.GetPosition() for f in b.GetFootprints() for p in f.Pads()
                if p.GetNetCode() == gc and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for a in anchors:
        hit = [k for k, (_, poly) in enumerate(pieces) if poly.Contains(a)]
        for k in hit[1:]:
            parent[find(k)] = find(hit[0])
    # tracks and SMD pads of GND: every piece they touch is joined (they are copper of the same net)
    items = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == gc]
    items += [p for f in b.GetFootprints() for p in f.Pads()
              if p.GetNetCode() == gc and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    trk = {}
    for it in items:
        layer = it.GetLayer() if it.Type() == pcbnew.PCB_TRACE_T else pcbnew.F_Cu
        sh = it.GetEffectiveShape(layer)
        hit = [k for k, (z, poly) in enumerate(pieces) if z.GetLayer() == layer and poly.Collide(sh, 0)]
        for k in hit[1:]:
            parent[find(k)] = find(hit[0])
        trk[id(it)] = hit
    # tracks chained together (a GND track network spanning pieces) are joined through the anchors above in
    # practice (every fanout ends on a via); good enough for a pour check, DRC has the final word.
    return [find(k) for k in range(len(pieces))]


def stitch_islands(b):
    """Make every GND pour piece part of one connected ground: a piece (or group of pieces) that is not
    connected to the largest group gets a via where it overlaps a piece of that group on the other layer."""
    gnd = b.FindNet("GND")
    for z in pours(b):
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    fill(b)
    others = [t for t in b.GetTracks() if t.GetNetCode() != gnd.GetNetCode()]
    others += [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() != gnd.GetNetCode()]
    vias = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    added = 0
    for _ in range(20):
        pieces = _pieces(b)
        roots = _clusters(b, pieces)
        size = {}
        for k, r in enumerate(roots):
            size[r] = size.get(r, 0) + pieces[k][1].Area()
        main = max(size, key=size.get)
        lost = [k for k, r in enumerate(roots) if r != main]
        if not lost:
            break
        progress = False
        for k in lost:
            z, poly = pieces[k]
            if poly.Area() < mm(1.2) * mm(1.2):
                continue                    # too small for a via: island removal drops it
            mains = [pp for kk, (zz, pp) in enumerate(pieces) if roots[kk] == main and zz.GetLayer() != z.GetLayer()]
            bb = poly.BBox()
            y = bb.GetTop()
            found = None
            while y <= bb.GetBottom() and not found:
                x = bb.GetLeft()
                while x <= bb.GetRight():
                    pt = pcbnew.VECTOR2I(x, y)
                    ring = [pcbnew.VECTOR2I(pt.x + dx, pt.y + dy)
                            for dx in (-mm(0.35), 0, mm(0.35)) for dy in (-mm(0.35), 0, mm(0.35))]
                    if all(poly.Contains(q) for q in ring) and any(all(m.Contains(q) for q in ring) for m in mains) \
                            and _via_ok(b, pt, others, vias):
                        found = pt
                        break
                    x += mm(0.2)
                y += mm(0.2)
            if found:
                _add_via(b, found, gnd)
                vias.append(found)
                added += 1
                progress = True
                break                       # refill and recompute the groups
        if not progress:
            break
        fill(b)
    for z in pours(b):
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    return added


def stitch(b, pitch=2.5, margin=1.5, clear=0.25):
    """GND vias on a grid wherever both pours have room: ties the planes together, short return paths.
    A candidate is kept only if it lies inside the GND fill of both layers, keeps `clear` from copper of every
    other net and 0.6 mm (centre to centre) from any via."""
    gnd = b.FindNet("GND")
    fill(b)
    zs = pours(b)
    others = [t for t in b.GetTracks() if t.GetNetCode() != gnd.GetNetCode()]
    others += [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() != gnd.GetNetCode()]
    vias = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    rad = mm(0.3)
    n = 0
    y = margin
    while y <= H - margin:
        x = margin
        while x <= W - margin:
            pt = pcbnew.VECTOR2I(mm(x), mm(y))
            ok = all(z.GetFilledPolysList(z.GetLayer()).Contains(pt, -1, 0) for z in zs)
            ok = ok and all((v - pt).EuclideanNorm() >= mm(0.6) for v in vias) and _via_ok(b, pt, [], [])
            if ok:
                c = pcbnew.SHAPE_CIRCLE(pt, rad)
                for it in others:
                    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                        if it.IsOnLayer(layer) and it.GetEffectiveShape(layer).Collide(c, mm(clear)):
                            ok = False
                            break
                    if not ok:
                        break
            if ok:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pt)
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetNet(gnd)
                b.Add(v)
                vias.append(pt)
                n += 1
            x += pitch
        y += pitch
    return n


def import_ses(ses):
    b = pcbnew.LoadBoard(str(PCB))
    assert pcbnew.ImportSpecctraSES(b, str(ses)), "SES import failed"
    zones(b)
    for f in b.GetFootprints():          # teardrops: flag set here, shapes made in KiCad (Edit > Edit Teardrops)
        for p in f.Pads():
            p.SetTeardropsEnabled(True)
            p.SetTeardropCurved(True)
    n = stitch(b)
    n += stitch_islands(b)
    fill(b)
    pcbnew.SaveBoard(str(PCB), b)
    print(f"routed: {len(b.GetTracks())} track/via items, {n} stitching vias")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "place"
    if cmd == "place":
        place()
    elif cmd == "import":
        import_ses(Path(sys.argv[2]))
    else:
        sys.exit(f"unknown command {cmd}")
