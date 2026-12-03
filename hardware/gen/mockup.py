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
VERSION = "v0.2 mock-up"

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


def vref_block(c, x0, en=True):
    """'VREF present' detector, shared by every brick. Q1 (low-Vth N-MOSFET, Vgs(th) <= 1 V) gate = VREF:
    VREF present -> Q1 on -> NX low -> LED lit (from 3V3, so it also works at 1.8 V) and Q2 off -> EN pulled high.
    VREF absent -> Q1 off -> NX high -> Q2 on -> EN low. Two gain stages give a sharp EN edge (LSF0204 EN wants
    <= 10 ns/V)."""
    y = Y_ROW
    c.add("Q", SOT23, x0, y, 0, "Q1 low-Vth NMOS", {"1": "VREF", "2": "GND", "3": "NX"})
    c.r(x0 + 3.6, y - 1.0, "NX", "3V3", "100k")
    c.r(x0 + 3.6, y + 1.0, "LED_A", "3V3", "1k")
    c.add("LED", LED0603, x0 + 7.0, y - 1.0, 0, "VREF green", {"1": "NX", "2": "LED_A"})
    if en:
        c.add("Q", SOT23, x0 + 10.6, y, 0, "Q2 low-Vth NMOS", {"1": "NX", "2": "GND", "3": "EN"})
        c.r(x0 + 7.0, y + 1.0, "EN", "3V3", "100k")
    c.text("VREF", x0 + 7.0, y - 2.4, 0.55)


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
    """IO-4: one PCB, two populations. TXU0104/0204/0304 (SCES937B/936A/935A) and LSF0204 (SLVSCP5H) share the PW
    pinout: pin 1 supply/ref A, A1-A4 2-5, NC 6, GND 7, OE/EN (active high) 8, NC 9, B4-B1 10-13, pin 14 supply/ref B.
    A = host, B = target. Channels 2 and 3 are crossed (S2 = ch3, S3 = ch2) so a TXU0204 gives out, in, out, in:
    a hardware UART (TX even GPIO, RX odd) fits on any socket.
      TXU population: pin 1 = 3V3 (0 R), pin 14 = VREF (0 R), 220 R series, no pull-ups.
      LSF population: pin 1 = Vref_A 1.18 V (18 k / 10 k from 3V3), pin 14 = Vref_B = 3V3 (internal 200 k),
                      0 R series, host pull-ups 4 x 10 k, target pull-ups 4 x 4k7 on a jumper."""
    c = Board("lk-io4", BRICK_W, BRICK_H)
    c.outline()
    hy = host_side(c, {n: f"H{n}" for n in range(1, 5)})
    ty = target_side(c, {n: f"T{n}" for n in range(1, 5)}, ["S1", "S2", "S3", "S4"])
    c.add("U", TSSOP14, 11.4, 9.0, 0, "TXU0x04 | LSF0204",
          {"1": "PIN_A", "2": "H1", "3": "H3", "4": "H2", "5": "H4", "7": "GND", "8": "EN",
           "13": "B1", "12": "B3", "11": "B2", "10": "B4", "14": "PIN_B"})
    # pin 1 / pin 14 options (top row)
    c.r(7.8, 3.6, "3V3", "PIN_A", "0R | 18k", rot=90)
    c.r(9.5, 3.6, "PIN_A", "GND", "DNP | 10k", rot=90)
    c.c(11.2, 3.6, "PIN_A", rot=90)
    c.r(12.9, 3.6, "VREF", "PIN_B", "0R | DNP", rot=90)
    c.r(14.6, 3.6, "3V3", "PIN_B", "DNP | 0R", rot=90)
    c.c(16.3, 3.6, "PIN_B", rot=90)
    # host pull-ups (LSF only)
    c.add("RN", "Resistor_SMD:R_Array_Convex_4x0603", 5.0, 11.4, 90, "4x10k (LSF)",
          {"1": "H1", "2": "H2", "3": "H3", "4": "H4", "8": "3V3", "7": "3V3", "6": "3V3", "5": "3V3"})
    series(c, ty, ["B1", "B2", "B3", "B4"], ["T1", "T2", "T3", "T4"], "220 | 0R")
    for i in range(4):
        c.r(X_PU, ty[i + 1], f"T{i + 1}", "PU_T", "4k7 (LSF)")
    c.add("JP", HDR_V.format(2), 19.2, 3.0, 90, "PU TARGET", {"1": "PU_T", "2": "VREF"})
    vref_block(c, 5.0, en=True)
    labels(c, "IO-4", ["TXU: UART (0204) · SPI/JTAG/ISP (0304)", "TXU0104: 4 outputs (not a probe)",
                       "LSF0204: I2C · SMBus · 1-Wire · UPDI · probe", "S2/S3 crossed: 0204 = out,in,out,in",
                       "TXU 1.1-5.5 V · LSF ~1.5-5 V target"])
    c.save()


def swd4():
    """SWD-4 v2, debugprobe PROBE_IO_OEN (probe_oen.pio: OEn pin 0, SWCLK pin 1, SWDIO pin 2, SWDI pin 3).
    S1 OEn (GP2, active low: low = Pico writes), S2 SWCLK (GP3), S3 SWDIO = SWDI (GP4), S4 nRESET (GP5,
    PROBE_PIN_RESET). SN74LXC1T45 DBV (SCES934A): VCCA 1, GND 2, A 3, B 4, DIR 5 (high = A->B, ref VCCA), VCCB 6.
    SWDIO LXC mounted backwards (A = target, VCCA = VREF; B = Pico, VCCB = 3V3): DIR high = target -> Pico = read,
    which is OEn high. No inverter. SN74LVC1G07 DBV (SCES296AG): A 2, GND 3, Y 4, VCC 5. Target 1.65-5.5 V."""
    c = Board("lk-swd4", BRICK_W, BRICK_H)
    c.outline()
    host_side(c, {1: "OEN", 2: "H_CLK", 3: "H_DIO", 4: "H_RST"})
    ty = target_side(c, {2: "T2", 3: "T3", 4: "T4"}, ["nc", "SWCLK", "SWDIO", "nRST"])
    c.add("U", SOT23_6, 11.0, 4.4, 0, "SN74LXC1T45 CLK",
          {"1": "3V3", "2": "GND", "3": "H_CLK", "4": "B_CLK", "5": "3V3", "6": "VREF"})
    c.add("U", SOT23_6, 11.0, 9.4, 0, "SN74LXC1T45 DIO (reversed)",
          {"1": "VREF", "2": "GND", "3": "B_DIO", "4": "H_DIO", "5": "OEN", "6": "3V3"})
    c.add("U", SOT23_5, 11.0, 14.0, 0, "SN74LVC1G07", {"2": "H_RST", "3": "GND", "4": "B_RST", "5": "VREF"})
    c.c(14.4, 4.4, "VREF", rot=90)
    c.c(14.4, 9.4, "3V3", rot=90)
    c.c(16.1, 9.4, "VREF", rot=90)
    c.c(14.4, 14.0, "VREF", rot=90)
    c.r(7.2, 7.6, "OEN", "3V3", "100k", rot=90)            # idle = read (beats the LXC internal pull-down)
    c.r(7.2, 11.6, "H_RST", "3V3", "10k", rot=90)
    c.r(X_PU, ty[3], "T3", "VREF", "100k")                  # SWDIO idle high on the target side
    series(c, ty, [None, "B_CLK", "B_DIO", "B_RST"], [None, "T2", "T3", "T4"])
    vref_block(c, 18.6, en=False)
    labels(c, "SWD-4", ["debugprobe PROBE_IO_OEN", "S1 OEn  S2 SWCLK  S3 SWDIO  S4 nRST",
                        "SWDI = SWDIO pin (GP4)", "Target 1.65-5.5 V"])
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


BOARDS = {"carrier": carrier, "io4": io4, "swd4": swd4, "can": can, "power": power}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in os.environ.get("BOARDS", "carrier io4 swd4").split():
        BOARDS[n]()
