#!/usr/bin/env python3
"""levelkit: 3D mock-ups of the first-order boards (KiCad pcbnew API).

THIS IS A MOCK-UP for a first look, not the design (v0.3: IO-4 only; carrier next; CAN, POWER set aside). The real boards will be drawn by hand in KiCad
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
VERSION = "v0.3 mock-up"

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
BRICK_W, BRICK_H = 36.0, 19.5     # x = length (host edge at x = 0), y = along the host edge
TOP_Y = 2.6                        # top host pin (pin 6, 3V3); pin 1 (S1) is 5 pitches lower
X_HOST, X_R, X_PU, X_ESD, X_LBL = 1.0, 19.6, 22.8, 26.6, 30.6
Y_ROW = 16.9                       # row of the VREF-detect block, under the chip


def host_side(c, sig, extra=None):
    """Host edge (x = 0): plain right-angle 1x6 Pmod header (S1-S4, GND, 3V3). No ID pin (stock firmwares never
    read it). `extra` = a 1x2 after a one-pitch gap (POWER: VBUS, GND). Returns {pin: y}."""
    pads = {"5": "GND", "6": "3V3"}
    pads.update({str(n): net for n, net in sig.items()})
    f, run = c.edge_conn("J", HDR_H.format(6), X_HOST, 0.0, "left", "HOST Pmod 1x6", pads)
    y1 = TOP_Y + 5 * P if run[1] < 0 else TOP_Y        # pin 1 at the bottom when the row runs upward
    f.SetPosition(pcbnew.VECTOR2I(mm(X_HOST), mm(y1)))
    ys = {int(p.GetNumber()): p.GetPosition().y / 1e6 for p in f.Pads()}
    if extra:
        y = max(ys.values()) + 2 * P                   # one empty pitch = mechanical key
        g, r2 = c.edge_conn("J", HDR_H.format(2), X_HOST, y, "left", "HOST VBUS", extra)
        if r2[1] < 0:
            g.SetPosition(pcbnew.VECTOR2I(mm(X_HOST), mm(y + P)))
    c.c(4.6, min(ys.values()) + 1.0, "3V3", rot=90)
    c.text("HOST", 4.0, 0.9, 0.55)
    return ys


def target_side(c, sig, labels, esd=True, tvs=True):
    """Target edge: vertical 1x6 for plain Dupont, same rows as the host (S1-S4, GND, VREF).
    TPD4E1U06 ESD array (fitted). VREF: 22 R fuse resistor -> TVS, 100 k bleed to GND (keeps VREF < 100 mV when the
    wire is off, the isolation threshold of TXU/LXC). Returns {pin: y}."""
    x = c.w - 1.6
    pads = {"5": "GND", "6": "VREF_T" if tvs else "VREF"}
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
        # TPD4E1U06DBV (checked SLVSBQ9E): IO 1, 3, 4, 6; GND 2; pin 5 NC
        io = [sig.get(n) for n in (1, 2, 3, 4)]
        c.add("D", SOT23_6, X_ESD, (ys[2] + ys[3]) / 2, 90, "TPD4E1U06",
              {"1": io[0], "2": "GND", "3": io[1], "4": io[2], "6": io[3]})
    if tvs:
        c.r(25.4, 2.0, "VREF_T", "VREF", "22R fuse")
        c.add("D", SOD123, 28.6, 4.0, 90, "TVS 5V0 (VREF)", {"1": "VREF", "2": "GND"})
        c.r(25.4, 4.6, "VREF", "GND", "100k bleed")
    return ys


def series(c, ys, nets_in, nets_out, value="220"):
    for n, (a, b) in enumerate(zip(nets_in, nets_out), start=1):
        if a and b:
            c.r(X_R, ys[n], a, b, value)


def labels(c, title, back_lines):
    c.text(title, X_ESD, BRICK_H - 1.0, 1.1, bold=True)
    for i, t in enumerate([f"levelkit · {title}", *back_lines, "NO sustained 12 V on any pin", VERSION]):
        c.text(t, 14.0, 2.0 + i * 1.4, 0.7 if i == 0 else 0.55, back=True, bold=(i == 0))


# ---------------------------------------------------------------- bricks
def io4():
    """IO-4 v0.3: TXU0x04 AND LSF0204 both fitted, in parallel on the same lines, one DPDT slide switch picks the
    active chip. Vertical 1x6 headers on both edges (pins up).

    Both chips share the PW pinout (SCES935A/936A/937B, SLVSCP5H): pin 1 supply/ref A, A1-A4 2-5, NC 6, GND 7,
    OE/EN active high 8, NC 9, B4-B1 10-13, pin 14 supply/ref B. A = host, B = target. Channels 2 and 3 crossed
    (S2 = ch3, S3 = ch2): a TXU0204 gives out, in, out, in, so a hardware UART (TX even GPIO) fits any socket.
      U1 TXU0204 or TXU0304 (assembly choice): VCCA = 3V3, VCCB = VREF, B -> 220 R -> target.
      U2 LSF0204: Vref_A = 1.18 V (18 k / 10 k from 3V3), Vref_B = 3V3 (200 k inside), B -> target directly.
      U3 SN74LXC1T45 = 'VREF present' detector: VCCA = A = DIR = VREF, VCCB = 3V3, B = EN_RAW. VREF present ->
         EN_RAW driven to 3V3 with a sharp edge (LSF0204 EN wants <= 10 ns/V); VREF < 100 mV or floating -> B
         high-Z (VCC isolation, SCES934A) -> 100 k pulls EN_RAW low. EN_RAW also lights the VREF LED (works from
         1.1 V targets).
      SW1 DPDT (C&K JS202011): pole A routes EN_RAW to U1 OE (TXU) or U2 EN (LSF), the other one held low by 100 k;
         pole B connects the target pull-ups (4 x 4k7) to VREF in LSF position only.
      Host pull-ups 4 x 4k7 always fitted (harmless for the TXU, needed by the LSF; idle-high UART RX when off).
    Target side: TPD4E1U06 ESD, VREF via 22 R fuse resistor, 5 V TVS, 100 k bleed."""
    W, H, TY = 44.0, 24.0, 3.6                     # TY = y of pin 6 (top); pin 1 is 5 pitches lower
    c = Board("lk-io4", W, H)
    c.outline()
    xh, xt = 1.6, W - 1.6
    host = {"1": "H1", "2": "H2", "3": "H3", "4": "H4", "5": "GND", "6": "3V3"}
    targ = {"1": "T1", "2": "T2", "3": "T3", "4": "T4", "5": "GND", "6": "VREF_T"}
    fh = c.add("J", HDR_V.format(6), xh, TY + 5 * P, 180, "HOST Pmod 1x6 (pins up)", host)
    c.add("J", HDR_V.format(6), xt, TY + 5 * P, 180, "TARGET 1x6 Dupont (pins up)", targ)
    ys = {int(p.GetNumber()): p.GetPosition().y / 1e6 for p in fh.Pads()}
    for i, t in enumerate(["S1", "S2", "S3", "S4", "GND", "VREF"]):
        c.text(t, xt - 3.4, ys[i + 1], 0.6)
        c.text(t, xt - 3.4, ys[i + 1], 0.6, back=True)
    for i, t in enumerate(["S1", "S2", "S3", "S4", "GND", "3V3"]):
        c.text(t, xh + 3.0, ys[i + 1], 0.5, back=True)
    c.text("1", xt, ys[1] + 1.9, 0.6, bold=True)
    c.text("1", xh, ys[1] + 1.9, 0.6, bold=True)
    c.text("HOST", xh, 1.0, 0.55)
    c.text("TARGET", xt - 1.0, 1.0, 0.55)

    # host side: decoupling + 4 x 4k7 pull-ups (always fitted)
    c.c(5.4, 2.4, "3V3")
    c.add("RN", "Resistor_SMD:R_Array_Convex_4x0603", 6.0, 12.0, 90, "4x4k7 host PU",
          {"1": "H1", "2": "H2", "3": "H3", "4": "H4", "8": "3V3", "7": "3V3", "6": "3V3", "5": "3V3"})

    # U1 TXU (top) and U2 LSF (bottom), crossed channels 2/3 on both
    a_side = {"2": "H1", "3": "H3", "4": "H2", "5": "H4", "7": "GND"}
    c.add("U", TSSOP14, 12.8, 7.2, 0, "TXU0204 | TXU0304",
          {**a_side, "1": "3V3", "8": "OE_TXU", "13": "XB1", "12": "XB3", "11": "XB2", "10": "XB4", "14": "VREF"})
    c.add("U", TSSOP14, 12.8, 15.4, 0, "LSF0204",
          {**a_side, "1": "VA", "8": "EN_LSF", "13": "T1", "12": "T3", "11": "T2", "10": "T4", "14": "3V3"})
    c.text("TXU", 12.8, 3.6, 0.6, bold=True)
    c.text("LSF", 12.8, 11.3, 0.6, bold=True)
    c.c(9.0, 2.4, "3V3")                                 # U1 VCCA
    c.c(15.6, 2.4, "VREF")                               # U1 VCCB
    c.r(8.0, 19.8, "3V3", "VA", "18k")                   # U2 Vref_A = 1.18 V
    c.r(11.4, 19.8, "VA", "GND", "10k")
    c.c(14.8, 19.8, "VA")
    c.c(14.8, 22.0, "3V3")                               # U2 Vref_B
    # TXU series resistors (TXU branch only)
    for n, net in ((1, "XB1"), (2, "XB2"), (3, "XB3"), (4, "XB4")):
        c.r(20.2, ys[n], net, f"T{n}", "220")
    # target pull-ups, switched by SW1 pole B
    c.add("RN", "Resistor_SMD:R_Array_Convex_4x0603", 24.2, 12.0, 90, "4x4k7 target PU",
          {"1": "T1", "2": "T2", "3": "T3", "4": "T4", "8": "PU_T", "7": "PU_T", "6": "PU_T", "5": "PU_T"})
    # ESD array on the target lines (TPD4E1U06: IO 1, 3, 4, 6; GND 2)
    c.add("D", SOT23_6, 28.4, (ys[2] + ys[3]) / 2, 90, "TPD4E1U06",
          {"1": "T1", "2": "GND", "3": "T2", "4": "T3", "6": "T4"})
    # VREF input: 22 R fuse -> VREF, TVS, bleed
    c.r(32.8, 2.4, "VREF_T", "VREF", "22R fuse")
    c.add("D", SOD123, 35.6, 6.0, 90, "TVS 5V0", {"1": "VREF", "2": "GND"})
    c.r(32.0, 6.0, "VREF", "GND", "100k bleed", rot=90)
    # U3 VREF-present detector + LED
    c.add("U", SOT23_6, 33.0, 16.6, 0, "SN74LXC1T45 (VREF detect)",
          {"1": "VREF", "2": "GND", "3": "VREF", "4": "EN_RAW", "5": "VREF", "6": "3V3"})
    c.c(29.8, 19.8, "VREF")
    c.c(33.0, 19.8, "3V3")
    c.r(36.2, 19.8, "EN_RAW", "GND", "100k")
    c.r(31.6, 22.2, "EN_RAW", "LED_A", "1k")
    c.add("LED", LED0603, 35.0, 22.2, 0, "VREF green", {"2": "LED_A", "1": "GND"})
    c.text("VREF", 38.0, 22.2, 0.55, bold=True)
    # SW1 mode switch: pole A 1-2-3 (common 2), pole B 4-5-6 (common 5)
    c.add("SW", "Button_Switch_SMD:SW_DPDT_CK_JS202011JCQN", 23.2, 20.6, 0, "MODE TXU | LSF",
          {"1": "OE_TXU", "2": "EN_RAW", "3": "EN_LSF", "5": "PU_T", "6": "VREF"})
    c.text("TXU", 19.0, 23.2, 0.65, bold=True)
    c.text("LSF", 27.4, 23.2, 0.65, bold=True)
    c.r(17.6, 7.2, "OE_TXU", "GND", "100k", rot=90)
    c.r(17.6, 15.4, "EN_LSF", "GND", "100k", rot=90)
    for i, t in enumerate(["levelkit · IO-4 " + VERSION, "MODE TXU: UART (0204) / SPI JTAG ISP (0304)",
                           "MODE LSF: I2C SMBus 1-Wire UPDI SWIM, probe,", "  SWD (debugprobe stock, socket A)",
                           "S2/S3 crossed · switch with target unplugged", "TXU 1.1-5.5 V · LSF ~1.5-5 V",
                           "NO sustained 12 V on any pin"]):
        c.text(t, 23.0, 2.6 + i * 1.4, 0.7 if i == 0 else 0.55, back=True, bold=(i == 0))
    c.text("IO-4", 24.0, 1.4, 1.1, bold=True)
    c.save()


def can():
    """Set aside (later). SN65HVD230 D (VERIFY: D 1, GND 2, VCC 3, R 4, Vref 5, CANL 6, CANH 7, Rs 8)."""
    c = Board("lk-can", BRICK_W, BRICK_H)
    c.outline()
    host_side(c, {1: "TXD", 2: "RXD"})
    ty = target_side(c, {1: "CANH", 2: "CANL"}, ["CANH", "CANL", "nc", "nc"], tvs=False)
    c.add("U", SOIC8, 11.0, 9.0, 0, "SN65HVD230",
          {"1": "TXD", "2": "GND", "3": "3V3", "4": "RXD", "7": "CANH", "6": "CANL", "8": "RS"})
    c.c(9.0, 3.0, "3V3", rot=90)
    c.r(13.0, 3.0, "RS", "GND", "0R", rot=90)
    c.r(X_R, ty[1] - 1.3, "CANH", "TERM", "120", rot=90)
    c.add("JP", HDR_V.format(2), 9.5, 16.8, 90, "TERM 120R", {"1": "TERM", "2": "CANL"})
    labels(c, "CAN", ["set aside", "SN65HVD230, 3.3 V", "TERM jumper = 120 R"])
    c.save()


def power():
    """Set aside (later). VBUS -> TPS2553 (~150 mA) -> adj. LDO or 5 V bypass -> INA219 -> LM66100 -> VREF."""
    c = Board("lk-power", 34.0, 34.0)
    c.outline()
    host_side(c, {1: "SDA", 2: "SCL", 3: "FLT"}, extra={"1": "VBUS", "2": "GND"})
    target_side(c, {}, ["", "", "", ""], esd=False, tvs=False)
    c.add("U", SOT23_6, 9.0, 5.0, 0, "TPS2553", {"1": "VBUS", "2": "GND", "3": "EN", "4": "FLT", "5": "ILIM", "6": "V5L"})
    c.r(9.0, 8.6, "ILIM", "GND", "210k")
    c.add("U", SOT23_5, 15.0, 5.0, 0, "LDO adj", {"1": "V5L", "2": "GND", "3": "V5L", "4": "FB", "5": "VLDO"})
    c.add("U", SOT23_8, 22.4, 11.2, 0, "INA219",
          {"1": "VSW", "2": "VSH", "3": "GND", "4": "3V3", "5": "SCL", "6": "SDA", "7": "GND", "8": "GND"})
    c.add("U", SC70_6, 22.4, 16.0, 0, "LM66100", {"1": "VSH", "2": "GND", "3": "VREF", "5": "GND", "6": "VREF"})
    c.add("SW", "Button_Switch_SMD:SW_SP3T_PCM13", 14.0, 30.2, 0, "VSEL 1.8/3.3/5", {})
    c.add("SW", "Button_Switch_SMD:SW_SPDT_PCM12", 27.0, 30.2, 0, "OUT ON/OFF", {"1": "GND", "2": "EN", "3": "VBUS"})
    c.text("POWER (set aside)", 10.0, 21.0, 1.1, bold=True)
    c.save()


# ---------------------------------------------------------------- carrier
PICO_GPIO = {1: 0, 2: 1, 4: 2, 5: 3, 6: 4, 7: 5, 9: 6, 10: 7, 11: 8, 12: 9, 14: 10, 15: 11, 16: 12, 17: 13, 19: 14,
             20: 15, 21: 16, 22: 17, 24: 18, 25: 19, 26: 20, 27: 21, 29: 22, 31: 26, 32: 27, 34: 28}
PICO_GND = (3, 8, 13, 18, 23, 28, 33, 38)
SOCKETS = {"A": [2, 3, 4, 5], "B": [6, 7, 8, 9], "C": [16, 17, 18, 19]}


def carrier():
    """Pico 2 on sockets; 3 plain right-angle 1x6 Pmod sockets on the bottom edge (no ID).
    Left -> right: VBUS (for POWER, later), C, B, A. B and A side by side: a double-wide brick gets GP2-9."""
    c = Board("lk-carrier", 104.0, 46.0)
    c.outline(2.5)
    pads = {str(p): f"GP{g}" for p, g in PICO_GPIO.items()}
    for p in PICO_GND:
        pads[str(p)] = "GND"
    pads.update({"36": "3V3", "40": "VBUS", "30": "RUN"})
    pico = c.add("U", "Module:RaspberryPi_Pico_Common_THT", 0, 0, 90, "Raspberry Pi Pico 2 (sockets)", pads)
    c.at_bbox(pico, 48.0, 2.5)
    y_edge = c.h - 1.2
    pitch = 24.0
    for k, s in enumerate(("A", "B", "C")):
        gps = SOCKETS[s]
        x_pin1 = 98.0 - pitch * k                      # pin 1 at the right end of each socket
        sp = {"5": "GND", "6": "3V3"}
        sp.update({str(i + 1): f"GP{g}" for i, g in enumerate(gps)})
        f, run = c.edge_conn("J", SOCK_H.format(6), x_pin1, y_edge, "down", f"SOCKET {s}", sp)
        if run[0] > 0:
            f.SetPosition(pcbnew.VECTOR2I(mm(x_pin1 - 5 * P), mm(y_edge)))
        xs = sorted(p.GetPosition().x / 1e6 for p in f.Pads())
        c.c(xs[0] + 1.2, c.h - 13.0, "3V3", rot=90)
        c.c(xs[0] + 3.4, c.h - 13.0, "3V3", "1u", rot=90)
        c.text(f"{s} · GP{gps[0]}-{gps[-1]}", (xs[0] + xs[-1]) / 2, c.h - 16.0, 0.9, bold=True)
        c.text("1", xs[-1], c.h - 10.2, 0.7, bold=True)
    xv = 98.0 - 2 * pitch - 5 * P - 3 * P
    v, r3 = c.edge_conn("J", SOCK_H.format(2), xv, y_edge, "down", "VBUS", {"1": "VBUS", "2": "GND"})
    if r3[0] > 0:
        v.SetPosition(pcbnew.VECTOR2I(mm(xv - P), mm(y_edge)))
    c.text("VBUS · POWER", xv - 2.0, c.h - 10.2, 0.6)
    c.add("SW", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", 40.0, 9.0, 0, "RESET", {"1": "RUN", "2": "GND"})
    c.text("RESET", 40.0, 14.0, 0.8, bold=True)
    c.c(44.0, 20.0, "3V3", "10u")
    c.text("levelkit", 14.0, 7.0, 2.0, bold=True)
    c.text("carrier · Pico 2 · Pmod 1x6 bricks", 16.0, 10.2, 0.7)
    c.text("VREF always from the target", 16.0, 11.8, 0.7)
    for x, y in ((3.5, 3.5), (3.5, 22.0), (c.w - 3.5, 30.0)):
        c.add("H", HOLE, x, y, 0, "M2", {"1": "GND"})
    for i, t in enumerate(["levelkit carrier " + VERSION, "A GP2-5 · B GP6-9 · C GP16-19 · spare GP20/21",
                           "Sockets = plain Pmod 1x6 (S1-S4, GND, 3V3)"]):
        c.text(t, 30.0, 18.0 + i * 1.6, 0.8 if i == 0 else 0.65, back=True, bold=(i == 0))
    c.save("Black")


BOARDS = {"carrier": carrier, "io4": io4, "can": can, "power": power}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in os.environ.get("BOARDS", "io4").split():
        BOARDS[n]()
