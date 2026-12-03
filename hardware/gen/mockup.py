#!/usr/bin/env python3
"""levelkit: 3D mock-ups of the first-order boards (KiCad pcbnew API).

THIS IS A MOCK-UP for a first look, not the design. The real boards will be drawn by hand in KiCad
(schematic + layout, see docs/plan.md). Placement, nets and sizes follow the plan; pinouts marked
"VERIFY" are not yet checked against the datasheet.

Usage: hardware/gen/build.sh   (sets PYTHONPATH to pcbnew and KICAD_FOOTPRINT_DIR)
"""
import os
import re
import sys
from pathlib import Path

import pcbnew

FP_DIR = Path(os.environ["KICAD_FOOTPRINT_DIR"])
OUT = Path(__file__).resolve().parents[1] / "boards"
P = 2.54
VERSION = "v0.1 mock-up"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
TSSOP14 = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"
SOT23_8 = "Package_TO_SOT_SMD:SOT-23-8"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SC70_6 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
SOD123 = "Diode_SMD:D_SOD-123"
HDR_H = "Connector_PinHeader_2.54mm:PinHeader_1x{:02d}_P2.54mm_Horizontal"
HDR_V = "Connector_PinHeader_2.54mm:PinHeader_1x{:02d}_P2.54mm_Vertical"
SOCK_H = "Connector_PinSocket_2.54mm:PinSocket_1x{:02d}_P2.54mm_Horizontal"
HOLE = "MountingHole:MountingHole_2.2mm_M2_DIN965_Pad"

# Brick ID resistors (to GND on the brick; 10 k pull-up to 3V3 on the carrier, read by the ADC)
ID = {"TXU-4": "10k", "SWD-4": "22k", "OD-4": "47k", "CAN": "4k7", "POWER": "100k"}


def mm(v):
    return pcbnew.FromMM(v)


class Board:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.b = pcbnew.BOARD()
        self.nets = {}
        self.count = {}
        self.missing = set()

    def net(self, n):
        if n not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, n)
            self.b.Add(ni)
            self.nets[n] = ni
        return self.nets[n]

    def add(self, pre, fp, x, y, rot=0, value="", pads=None):
        lib, name = fp.split(":")
        f = pcbnew.FootprintLoad(str(FP_DIR / f"{lib}.pretty"), name)
        if f is None:
            self.missing.add(fp)
            return None
        self.count[pre] = self.count.get(pre, 0) + 1
        f.SetReference(f"{pre}{self.count[pre]}")
        f.SetValue(value or name)
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        f.SetOrientationDegrees(rot)
        self.b.Add(f)
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        for p in f.Pads():
            n = (pads or {}).get(p.GetNumber())
            if n:
                p.SetNet(self.net(n))
        return f

    def at_bbox(self, f, x1, y1):
        """Move footprint so the top-left corner of its courtyard is at (x1, y1)."""
        bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
        f.Move(pcbnew.VECTOR2I(mm(x1) - bb.GetX(), mm(y1) - bb.GetY()))

    def r(self, x, y, a, b, v, rot=0):
        return self.add("R", R0603, x, y, rot, v, {"1": a, "2": b})

    def c(self, x, y, a, v="100n", rot=0):
        return self.add("C", C0603, x, y, rot, v, {"1": a, "2": "GND"})

    def text(self, t, x, y, size=0.8, back=False, bold=False, rot=0):
        s = pcbnew.PCB_TEXT(self.b)
        s.SetText(t)
        s.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        s.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        s.SetTextThickness(mm(max(size * (0.2 if bold else 0.14), 0.12)))
        s.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
        s.SetMirrored(back)
        s.SetTextAngleDegrees(rot)
        self.b.Add(s)

    def seg(self, x1, y1, x2, y2, layer, wd):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        s.SetLayer(layer)
        s.SetWidth(mm(wd))
        self.b.Add(s)

    def arc(self, cx, cy, sx, sy):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        s.SetStart(pcbnew.VECTOR2I(mm(sx), mm(sy)))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        self.b.Add(s)

    def outline(self, r=1.5):
        w, h, L = self.w, self.h, pcbnew.Edge_Cuts
        self.seg(r, 0, w - r, 0, L, 0.1)
        self.seg(w, r, w, h - r, L, 0.1)
        self.seg(w - r, h, r, h, L, 0.1)
        self.seg(0, h - r, 0, r, L, 0.1)
        self.arc(w - r, r, w - r, 0)
        self.arc(w - r, h - r, w, h - r)
        self.arc(r, h - r, r, h)
        self.arc(r, r, 0, r)

    def edge_conn(self, pre, fp, x, y, facing, value, pads):
        """Right-angle connector, body pointing `facing` ('left', 'down'), pad 1 at (x, y), pins running along the
        edge. Returns (footprint, (dx, dy) unit step pad 1 -> pad 2)."""
        want = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[facing]
        for rot in (0, 90, 180, 270):
            f = self.add(pre, fp, x, y, rot, value, pads)
            bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
            cx, cy = bb.GetCenter().x / 1e6 - x, bb.GetCenter().y / 1e6 - y
            pp = {p.GetNumber(): p.GetPosition() for p in f.Pads()}
            run = (round((pp["2"].x - pp["1"].x) / 1e6 / P), round((pp["2"].y - pp["1"].y) / 1e6 / P))
            along_edge = (run[1] == 0) if facing in ("up", "down") else (run[0] == 0)
            # body offset measured perpendicular to the pin row
            off = cy * want[1] if facing in ("up", "down") else cx * want[0]
            if along_edge and off > 0.5:
                return f, run
            self.b.Remove(f)
            self.count[pre] -= 1
        raise RuntimeError(f"no rotation for {fp} facing {facing}")

    def overlaps(self):
        boxes = []
        for f in self.b.GetFootprints():
            bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
            if bb.GetWidth() > 0:
                boxes.append((f.GetReference(), f.GetValue(), bb))
        bad = []
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                if boxes[i][2].Intersects(boxes[j][2]):
                    bad.append(f"{boxes[i][0]} ({boxes[i][1]}) / {boxes[j][0]} ({boxes[j][1]})")
        return bad

    def ground_planes(self):
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            z = pcbnew.ZONE(self.b)
            z.SetLayer(layer)
            z.SetNet(self.net("GND"))
            ol = z.Outline()
            ol.NewOutline()
            for x, y in ((0.3, 0.3), (self.w - 0.3, 0.3), (self.w - 0.3, self.h - 0.3), (0.3, self.h - 0.3)):
                ol.Append(mm(x), mm(y))
            z.SetMinThickness(mm(0.2))
            z.SetLocalClearance(mm(0.3))
            self.b.Add(z)

    def save(self, mask="Green"):
        self.b.SetCopperLayerCount(2)
        ds = self.b.GetDesignSettings()
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetTrackWidth(mm(0.25))
        nc.SetClearance(mm(0.15))
        self.ground_planes()
        pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())
        out = OUT / f"{self.name}.kicad_pcb"
        self.b.Save(str(out))
        stackup(out, mask)
        bad = self.overlaps()
        print(f"{out.name}: {len(self.b.GetFootprints())} footprints, {len(self.nets)} nets, "
              f"{self.w:g} x {self.h:g} mm, {len(bad)} courtyard overlap(s)")
        for o in bad:
            print("   overlap:", o)
        if self.missing:
            print("  missing footprints:", ", ".join(sorted(self.missing)), file=sys.stderr)


def stackup(path, mask):
    """2-layer FR4 1.6 mm, HASL lead-free (cheap option), mask colour for the render."""
    silk = "Black" if mask in ("White", "Yellow") else "White"
    s = f"""\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "{silk}"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "{mask}") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (color "FR4 natural") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "{mask}") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "{silk}"))
\t\t\t(copper_finish "HAL lead-free")
\t\t\t(dielectric_constraints no)
\t\t)
"""
    t = path.read_text()
    t = re.sub(r"\t\t\(stackup\n.*?\n\t\t\)\n", "", t, flags=re.S)
    path.write_text(t.replace("\t(setup\n", "\t(setup\n" + s, 1))


# ---------------------------------------------------------------- shared blocks (one per brick)
BRICK_W, BRICK_H = 28.0, 25.0     # x = length (host edge at x = 0), y = along the host edge
TOP_Y = 2.6                        # top host pin (pin 6, 3V3); pin 1 (S1) is 5 pitches lower
X_HOST, X_R, X_ESD, X_LBL = 1.0, 16.2, 19.6, 23.4


def host_side(c, name, sig, extra=None):
    """Host edge (x = 0): right-angle 1x6 Pmod header (S1-S4, GND, 3V3) + one-pitch gap (key) + 1x2 (ID, GND).
    Returns {pin: y}. `extra` = 2 more pins after ID/GND (POWER: VBUS, GND)."""
    pads = {"5": "GND", "6": "3V3"}
    pads.update({str(n): net for n, net in sig.items()})
    f, run = c.edge_conn("J", HDR_H.format(6), X_HOST, 0.0, "left", "HOST Pmod 1x6", pads)
    y1 = TOP_Y + 5 * P if run[1] < 0 else TOP_Y        # pin 1 at the bottom when the row runs upward
    f.SetPosition(pcbnew.VECTOR2I(mm(X_HOST), mm(y1)))
    ys = {int(p.GetNumber()): p.GetPosition().y / 1e6 for p in f.Pads()}
    y_low = max(ys.values())
    blocks = [("HOST ID/GND", {"1": "ID", "2": "GND"})] + ([("HOST VBUS", extra)] if extra else [])
    for k, (val, pp) in enumerate(blocks):
        y = y_low + (2 + 3 * k) * P                      # one empty pitch = mechanical key
        g, r2 = c.edge_conn("J", HDR_H.format(2), X_HOST, y, "left", val, pp)
        if r2[1] < 0:
            g.SetPosition(pcbnew.VECTOR2I(mm(X_HOST), mm(y + P)))
    c.r(5.6, y_low + 2.5 * P, "ID", "GND", ID[name], rot=90)
    c.c(5.6, min(ys.values()) + 1.2, "3V3", rot=90)
    c.text("HOST", 4.0, 0.9, 0.55)
    return ys


def target_side(c, sig, labels, esd=True, tvs=True, led=True):
    """Target edge: vertical 1x6 for plain Dupont, same rows as the host (S1-S4, GND, VREF).
    TPD4E1U06 ESD array (fitted), TVS on VREF, VREF LED. Returns {pin: y}."""
    x = c.w - 1.6
    pads = {"5": "GND", "6": "VREF"}
    pads.update({str(n): net for n, net in sig.items()})
    f = c.add("J", HDR_V.format(6), x, TOP_Y + 5 * P, 180, "TARGET 1x6 Dupont", pads)
    ys = {int(p.GetNumber()): p.GetPosition().y / 1e6 for p in f.Pads()}
    for i, t in enumerate(labels + ["GND", "VREF"]):
        if not t:
            continue
        c.text(t, X_LBL, ys[i + 1], 0.6)
        c.text(t, X_LBL, ys[i + 1], 0.6, back=True)
    c.text("1", x, ys[1] + 1.9, 0.6, bold=True)
    if esd:
        # TPD4E1U06DBV, VERIFY pinout: IO1 1, GND 2, IO2 3, IO3 4, VCC 5 (NC), IO4 6
        io = [sig.get(n) for n in (1, 2, 3, 4)]
        c.add("D", SOT23_6, X_ESD, (ys[1] + ys[4]) / 2, 90, "TPD4E1U06",
              {"1": io[0], "2": "GND", "3": io[1], "4": io[2], "6": io[3]})
    yb = TOP_Y + 7.2 * P
    if tvs:
        c.add("D", SOD123, 21.4, yb, 0, "TVS 5V5 (VREF)", {"1": "VREF", "2": "GND"})
    if led:
        c.r(17.4, yb, "VREF", "LED_VREF", "2k2")
        c.add("LED", LED0603, 14.0, yb, 0, "VREF green", {"2": "LED_VREF", "1": "GND"})
        c.text("VREF", 14.0, yb - 1.5, 0.55)
    return ys


def series(c, ys, nets_in, nets_out, value="220"):
    for n, (a, b) in enumerate(zip(nets_in, nets_out), start=1):
        if a and b:
            c.r(X_R, ys[n], a, b, value)


def labels(c, title, back_lines):
    c.text(title, 15.0, BRICK_H - 1.6, 1.3, bold=True)
    for i, t in enumerate([f"levelkit · {title}", *back_lines, "NO sustained 12 V on any pin", VERSION]):
        c.text(t, 13.0, 2.4 + i * 1.45, 0.7 if i == 0 else 0.55, back=True, bold=(i == 0))


# ---------------------------------------------------------------- bricks
def txu4():
    """TXU0104 / TXU0204 / TXU0304 (same TSSOP-14 pinout, verified in v0.3: VCCA 1, A1-A4 2-5, GND 7, OE 8,
    B4-B1 10-13, VCCB 14). A = host 3V3, B = target VREF. Outputs off without VREF (VCC isolation, VERIFY)."""
    c = Board("lk-txu4", BRICK_W, BRICK_H)
    c.outline()
    host_side(c, "TXU-4", {n: f"H{n}" for n in range(1, 5)})
    ty = target_side(c, {n: f"T{n}" for n in range(1, 5)}, ["S1", "S2", "S3", "S4"])
    c.add("U", TSSOP14, 10.6, 9.0, 0, "TXU0204 / 0304 / 0104",
          {"1": "3V3", "2": "H1", "3": "H2", "4": "H3", "5": "H4", "7": "GND", "8": "OE",
           "13": "B1", "12": "B2", "11": "B3", "10": "B4", "14": "VREF"})
    c.c(8.6, 3.4, "3V3", rot=90)
    c.c(12.6, 3.4, "VREF", rot=90)
    c.r(9.0, 14.8, "OE", "3V3", "10k")
    series(c, ty, ["B1", "B2", "B3", "B4"], ["T1", "T2", "T3", "T4"])
    labels(c, "TXU-4", ["UART · SPI · JTAG · probe", "TXU0204: UART (2 out, 2 in)", "TXU0304: SPI / JTAG (3 out, 1 in)",
                        "TXU0104: probe (4 in)", "Target 1.1-5.5 V, VREF from target"])
    c.save()


def swd4():
    """S1 SWCLK, S2 SWDIO, S3 DIR (from the Pico, debugprobe rebuilt with this pin), S4 nRESET.
    SN74LXC1T45 DBV (verified v0.3): VCCA 1, GND 2, A 3, B 4, DIR 5, VCCB 6. SN74LVC1G07: A 2, GND 3, Y 4, VCC 5."""
    c = Board("lk-swd4", BRICK_W, BRICK_H)
    c.outline()
    host_side(c, "SWD-4", {1: "H_CLK", 2: "H_DIO", 3: "DIR", 4: "H_RST"})
    ty = target_side(c, {1: "T1", 2: "T2", 4: "T4"}, ["SWCLK", "SWDIO", "nc", "nRST"])
    # SWCLK: LXC1T45 with DIR tied high (A -> B); SWDIO: DIR from the Pico, 100 k pull-down = target -> host
    c.add("U", SOT23_6, 10.5, 4.2, 0, "SN74LXC1T45 CLK",
          {"1": "3V3", "2": "GND", "3": "H_CLK", "4": "B_CLK", "5": "3V3", "6": "VREF"})
    c.add("U", SOT23_6, 10.5, 9.4, 0, "SN74LXC1T45 DIO",
          {"1": "3V3", "2": "GND", "3": "H_DIO", "4": "B_DIO", "5": "DIR", "6": "VREF"})
    # nRESET: open drain, powered from VREF; input pulled high = reset released
    c.add("U", SOT23_5, 10.5, 14.6, 0, "SN74LVC1G07", {"2": "H_RST", "3": "GND", "4": "B_RST", "5": "VREF"})
    c.c(13.4, 4.2, "VREF", rot=90)
    c.c(13.4, 9.4, "VREF", rot=90)
    c.c(13.4, 14.6, "VREF", rot=90)
    c.r(7.6, 9.4, "DIR", "GND", "100k", rot=90)
    c.r(7.6, 14.6, "H_RST", "3V3", "10k", rot=90)
    series(c, ty, ["B_CLK", "B_DIO", None, "B_RST"], ["T1", "T2", None, "T4"])
    labels(c, "SWD-4", ["S1 SWCLK  S2 SWDIO  S3 DIR  S4 nRST", "debugprobe rebuilt: DIR pin = S3",
                        "nRESET open drain", "Target 1.1-5.5 V, VREF from target"])
    c.save()


def od4():
    """LSF0104 PW (VERIFY pinout: GND 1, VREFA 2, A1-A4 3-6, B4-B1 9-12, VREFB 13, EN 14).
    A = target (lower voltage side, direct: no series R on open drain), B = host 3V3 through 200 k (LSF bias).
    Pull-ups: host 10 k, target 4k7 on a jumper. Limitation: VREFA < VREFB, target below 3.3 V (5 V: open item)."""
    c = Board("lk-od4", BRICK_W, BRICK_H)
    c.outline()
    host_side(c, "OD-4", {n: f"H{n}" for n in range(1, 5)})
    ty = target_side(c, {n: f"T{n}" for n in range(1, 5)}, ["SDA", "SCL", "IO3", "IO4"])
    c.add("U", TSSOP14, 10.6, 9.0, 0, "LSF0104",
          {"1": "GND", "2": "VREF", "3": "T1", "4": "T2", "5": "T3", "6": "T4",
           "12": "H1", "11": "H2", "10": "H3", "9": "H4", "13": "VREFB", "14": "VREFB"})
    c.r(8.4, 3.4, "3V3", "VREFB", "200k", rot=90)
    c.c(10.4, 3.4, "VREFB", rot=90)
    c.c(12.4, 3.4, "VREF", rot=90)
    # host pull-ups 10 k: one 4 x 0603 convex array (R1-R4 pads 1-4 / 8-5)
    c.add("RN", "Resistor_SMD:R_Array_Convex_4x0603", 5.0, 10.0, 0, "4x10k",
          {"1": "H1", "2": "H2", "3": "H3", "4": "H4", "8": "3V3", "7": "3V3", "6": "3V3", "5": "3V3"})
    for i in range(4):
        c.r(X_R, ty[i + 1], f"T{i + 1}", "PU_T", "4k7")
    c.add("JP", HDR_V.format(2), 8.6, 17.4, 0, "PU TARGET", {"1": "PU_T", "2": "VREF"})
    c.text("PU", 10.6, 18.6, 0.55)
    labels(c, "OD-4", ["I2C · SMBus · 1-Wire · UPDI · SWIM", "LSF0104, both directions", "Target 0.95-3.3 V (VREF < 3V3)",
                       "PU jumper: target pull-ups 4k7"])
    c.save()


def can():
    """SN65HVD230 D (VERIFY: D 1, GND 2, VCC 3, R 4, Vref 5, CANL 6, CANH 7, Rs 8). 3.3 V from the host.
    Target: S1 CANH, S2 CANL, GND; 120 R termination on a jumper. No VREF needed (differential bus)."""
    c = Board("lk-can", BRICK_W, BRICK_H)
    c.outline()
    host_side(c, "CAN", {1: "TXD", 2: "RXD"})
    ty = target_side(c, {1: "CANH", 2: "CANL"}, ["CANH", "CANL", "nc", "nc"], tvs=False, led=False)
    c.add("U", SOIC8, 11.0, 9.0, 0, "SN65HVD230",
          {"1": "TXD", "2": "GND", "3": "3V3", "4": "RXD", "7": "CANH", "6": "CANL", "8": "RS"})
    c.c(9.0, 3.4, "3V3", rot=90)
    c.r(13.0, 3.4, "RS", "GND", "0R", rot=90)            # Rs to GND = high speed; 10 k = slope control
    c.r(X_R, ty[1] - 1.3, "CANH", "TERM", "120", rot=90)
    c.add("JP", HDR_V.format(2), 9.5, 17.8, 90, "TERM 120R", {"1": "TERM", "2": "CANL"})
    c.text("TERM 120R", 10.8, 20.0, 0.55)
    labels(c, "CAN", ["CAN 2.0 · can2040 on the Pico", "SN65HVD230, 3.3 V", "S1 TXD  S2 RXD",
                      "TERM jumper = 120 R across the bus"])
    c.save()


def power():
    """POWER: VBUS from the carrier -> TPS2553 (~150 mA, verified pinout: IN 1, GND 2, EN 3, FAULT 4, ILIM 5, OUT 6)
    -> adjustable LDO (VERIFY, e.g. TLV75801P DBV: IN 1, GND 2, EN 3, FB 4, OUT 5) or 5 V P-MOSFET bypass
    -> shunt + INA219 (VERIFY: IN+ 1, IN- 2, GND 3, VS 4, SCL 5, SDA 6, A0 7, A1 8)
    -> LM66100 (VIN 1, GND 2, CE 3, ST 5, VOUT 6) -> VREF. Output off at power-up, red POWER OUT LED.
    Host: S1 SDA, S2 SCL (INA219), S3 FAULT; VBUS on the extra 1x2."""
    c = Board("lk-power", 34.0, 34.0)
    c.outline()
    host_side(c, "POWER", {1: "SDA", 2: "SCL", 3: "FLT"}, extra={"1": "VBUS", "2": "GND"})
    target_side(c, {}, ["", "", "", ""], esd=False, led=False)
    c.add("U", SOT23_6, 9.0, 4.5, 0, "TPS2553", {"1": "VBUS", "2": "GND", "3": "EN", "4": "FLT", "5": "ILIM", "6": "V5L"})
    c.r(9.0, 8.2, "ILIM", "GND", "210k")
    c.c(6.2, 8.2, "VBUS", "1u", rot=90)
    c.add("U", SOT23_5, 15.0, 4.5, 0, "LDO adj", {"1": "V5L", "2": "GND", "3": "V5L", "4": "FB", "5": "VLDO"})
    c.c(12.2, 8.2, "V5L", "1u", rot=90)
    c.c(18.0, 4.5, "VLDO", "1u", rot=90)
    c.r(15.0, 8.2, "VLDO", "FB", "124k")
    c.r(15.0, 10.0, "FB", "GND", "100k")                  # 1.8 V by default
    c.r(15.0, 11.8, "FB", "S_33", "66k5")                 # in parallel -> 3.3 V
    c.add("Q", SOT23, 9.5, 12.5, 0, "AO3401 5V bypass", {"1": "S_5", "2": "V5L", "3": "VSW"})
    c.r(6.0, 12.5, "S_5", "V5L", "100k", rot=90)
    c.r(19.0, 9.0, "VLDO", "VSW", "0R", rot=90)
    c.r(19.0, 13.5, "VSW", "VSH", "0R1", rot=90)           # shunt
    c.add("U", SOT23_8, 22.4, 11.2, 0, "INA219",
          {"1": "VSW", "2": "VSH", "3": "GND", "4": "3V3", "5": "SCL", "6": "SDA", "7": "GND", "8": "GND"})
    c.add("U", SC70_6, 22.4, 16.0, 0, "LM66100", {"1": "VSH", "2": "GND", "3": "VREF", "5": "GND", "6": "VREF"})
    c.c(25.0, 16.0, "VREF", "1u", rot=90)
    c.r(23.6, 18.8, "VREF", "LED_ON", "1k")
    c.add("LED", LED0603, 27.2, 18.8, 0, "POWER OUT red", {"2": "LED_ON", "1": "GND"})
    c.text("OUT", 29.8, 18.8, 0.55, bold=True)
    # VSEL 1.8 / 3.3 / 5 (SP3T, VERIFY pads) and OUT ON/OFF (SPDT), both slide switches at the front edge
    c.add("SW", "Button_Switch_SMD:SW_SP3T_PCM13", 14.0, 30.2, 0, "VSEL 1.8/3.3/5",
          {"1": "S_COM", "2": "S_18", "3": "S_33", "4": "S_5"})
    c.add("SW", "Button_Switch_SMD:SW_SPDT_PCM12", 27.0, 30.2, 0, "OUT ON/OFF", {"1": "GND", "2": "EN", "3": "VBUS"})
    c.r(27.0, 26.0, "EN", "GND", "100k")
    c.text("1.8  3.3  5 V", 14.0, 26.6, 0.65, bold=True)
    c.text("OFF  ON", 27.0, 23.8, 0.65, bold=True)
    c.text("POWER", 10.0, 18.2, 1.3, bold=True)
    c.text("150 mA · trip = whole board powered", 12.0, 20.4, 0.5)
    for i, t in enumerate(["levelkit · POWER", "USB 5 V from the carrier (VBUS pins)", "1.8 / 3.3 / 5 V, ~150 mA limit",
                           "Trip: you are powering the whole board", "Output OFF at power-up", VERSION]):
        c.text(t, 16.0, 3.0 + i * 1.5, 0.7 if i == 0 else 0.55, back=True, bold=(i == 0))
    c.save()


# ---------------------------------------------------------------- carrier
PICO_GPIO = {1: 0, 2: 1, 4: 2, 5: 3, 6: 4, 7: 5, 9: 6, 10: 7, 11: 8, 12: 9, 14: 10, 15: 11, 16: 12, 17: 13, 19: 14,
             20: 15, 21: 16, 22: 17, 24: 18, 25: 19, 26: 20, 27: 21, 29: 22, 31: 26, 32: 27, 34: 28}
PICO_GND = (3, 8, 13, 18, 23, 28, 33, 38)
SOCKETS = {"A": ([2, 3, 4, 5], 26), "B": ([6, 7, 8, 9], 27), "C": ([16, 17, 18, 19], 28)}


def carrier():
    """Pico 2 on sockets; 3 right-angle sockets on the bottom edge = 1x6 Pmod + key gap + 1x2 (ID, GND).
    Left -> right: VBUS, C, B, A (B and A adjacent: a double-wide brick on B + A gets GP2-9 contiguous).
    ID: 10 k pull-up to 3V3 + 100 nF, read on GP26/27/28 (ADC)."""
    c = Board("lk-carrier", 104.0, 46.0)
    c.outline(2.5)
    pads = {str(p): f"GP{g}" for p, g in PICO_GPIO.items()}
    for p in PICO_GND:
        pads[str(p)] = "GND"
    pads.update({"36": "3V3", "40": "VBUS", "30": "RUN"})
    pico = c.add("U", "Module:RaspberryPi_Pico_Common_THT", 0, 0, 90, "Raspberry Pi Pico 2 (sockets)", pads)
    c.at_bbox(pico, 48.0, 2.5)
    y_edge = c.h - 1.2
    pitch = 29.0
    for k, s in enumerate(("A", "B", "C")):
        gps, idgp = SOCKETS[s]
        x_pin1 = 98.0 - pitch * k                      # pin 1 at the right end of each socket
        sp = {"5": "GND", "6": "3V3"}
        sp.update({str(i + 1): f"GP{g}" for i, g in enumerate(gps)})
        f, run = c.edge_conn("J", SOCK_H.format(6), x_pin1, y_edge, "down", f"SOCKET {s}", sp)
        if run[0] > 0:
            f.SetPosition(pcbnew.VECTOR2I(mm(x_pin1 - 5 * P), mm(y_edge)))
        xs = sorted(p.GetPosition().x / 1e6 for p in f.Pads())
        x_id = xs[0] - 2 * P                           # key gap, then ID (nearer the 1x6), GND
        g, r2 = c.edge_conn("J", SOCK_H.format(2), x_id, y_edge, "down", f"ID {s}", {"1": f"GP{idgp}", "2": "GND"})
        if r2[0] > 0:
            g.SetPosition(pcbnew.VECTOR2I(mm(x_id - P), mm(y_edge)))
        c.r(x_id - 0.6, c.h - 13.0, f"GP{idgp}", "3V3", "10k", rot=90)
        c.c(x_id + 1.6, c.h - 13.0, f"GP{idgp}", rot=90)
        c.c(xs[-1] - 1.0, c.h - 13.0, "3V3", rot=90)
        c.c(xs[-1] - 3.4, c.h - 13.0, "3V3", "1u", rot=90)
        c.text(f"{s} · GP{gps[0]}-{gps[-1]} · ID GP{idgp}", (xs[0] + xs[-1]) / 2 - 2.5, c.h - 16.0, 0.9, bold=True)
        c.text("1", xs[-1], c.h - 10.2, 0.7, bold=True)
    xv = 98.0 - 2 * pitch - 5 * P - 2 * P - 3 * P
    v, r3 = c.edge_conn("J", SOCK_H.format(2), xv, y_edge, "down", "VBUS", {"1": "VBUS", "2": "GND"})
    if r3[0] > 0:
        v.SetPosition(pcbnew.VECTOR2I(mm(xv - P), mm(y_edge)))
    c.text("VBUS · POWER", xv - 2.0, c.h - 10.2, 0.6)
    c.add("SW", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", 40.0, 9.0, 0, "RESET", {"1": "RUN", "2": "GND"})
    c.text("RESET", 40.0, 14.0, 0.8, bold=True)
    c.c(44.0, 20.0, "3V3", "10u")
    c.text("levelkit", 14.0, 7.0, 2.0, bold=True)
    c.text("carrier · Pico 2 · bricks plug flat", 16.0, 10.2, 0.7)
    c.text("VREF always from the target", 16.0, 11.8, 0.7)
    for x, y in ((3.5, 3.5), (3.5, 22.0), (c.w - 3.5, 30.0)):
        c.add("H", HOLE, x, y, 0, "M2", {"1": "GND"})
    for i, t in enumerate(["levelkit carrier " + VERSION, "A GP2-5 · B GP6-9 · C GP16-19 · spare GP20/21",
                           "ID GP26/27/28: 10 k pull-up, brick R to GND", "Socket = Pmod 1x6 + key gap + ID/GND"]):
        c.text(t, 30.0, 18.0 + i * 1.6, 0.8 if i == 0 else 0.65, back=True, bold=(i == 0))
    c.save("Black")


BOARDS = {"carrier": carrier, "txu4": txu4, "swd4": swd4, "od4": od4, "can": can, "power": power}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in os.environ.get("BOARDS", " ".join(BOARDS)).split():
        BOARDS[n]()
