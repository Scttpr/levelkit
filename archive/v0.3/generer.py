#!/usr/bin/env python3
"""Maquettes PCB des cartes level shifter v0.3 (ADR-0020 à ADR-0037) — API pcbnew de KiCad 10.

Usage : modele/briques/generer.sh  (fixe PYTHONPATH vers pcbnew et les bibliothèques KiCad)
        BRIQUES="swd spi" modele/briques/generer.sh  pour n'en générer que certaines

Fidèle au plan `docs/plan-briques.md` (scénario : `docs/scenario-pico.md`) :
  - LS-bus au format Pmod 12 broches des deux côtés (ADR-0023) : S1-S4 = broches 1-4, GND 5/11, VREF 6/12, S5-S8 = 7-10 ;
    HOST = barrette coudée (VH = 3,3 V de l'hôte), TARGET = embase 2 × 6 à détrompeur coudée (VT = alimentation de la cible,
    ADR-0031, détrompage à trancher) ;
  - chaîne de ligne : LS-bus -> 180 Ω -> translateur -> 220 Ω -> ESD optionnelle TPD2E2U06 -> LS-bus / connecteur du protocole
    (220 Ω côté cible : conflit ≤ 25 mA à 5,5 V même avec des pilotes idéaux, ADR-0031, calc/briques.py) ;
  - toute entrée de commande et toute ligne active-bas a un tirage explicite vers son état inactif (ADR-0031) ;
  - inverseur ARM (EG1224 traversant, bord avant) sur OE / EN, 47 Ω en série dans la source, 100 kΩ au repos, LED « ARMED »
    rouge 3 mm ; ancrage 2 × 2 (ADR-0030) ; PROBE sans ARM ni LED (ADR-0034) ;
  - carte porte-Pico HOST-PICO : ports A (GP0-7), B (GP8-15, 22,86 mm sous A), C (GP16-22, GP26).
Nets : H_Sn (pastille HOST), H_Sn_R (après 180 Ω), T_Sn_R / T_Sn (côté cible, de part et d'autre du 220 Ω), VH, VT, OE.
Maquette : placement et nets fidèles, routage automatique = aperçu, pas un routage de production.
"""
import os
import re
import sys
from pathlib import Path

import pcbnew

FP_DIR = Path(os.environ["KICAD_FOOTPRINT_DIR"])
ICI = Path(__file__).resolve().parent
P = 2.54

R0805 = "Resistor_SMD:R_0805_2012Metric"      # plan §4 : passifs 0805 (montage au fer)
C0805 = "Capacitor_SMD:C_0805_2012Metric"
TSSOP14 = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
SC70 = "Package_TO_SOT_SMD:SOT-323_SC-70"     # TPD2E2U06DCK : IO1 1, IO2 2, GND 3 (SLLSEG9C, Pin Functions)
SPDT = "Button_Switch_SMD:SW_SPDT_PCM12"      # ⚠ non vérifié : position du commun selon le curseur (pas de datasheet)
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x{:02d}_P2.54mm_Vertical"
TROU = "MountingHole:MountingHole_2.2mm_M2_Pad_Via"


def mm(v):
    return pcbnew.FromMM(v)


class Carte:
    """Une brique = une carte KiCad, avec ses outils de placement."""

    def __init__(self, nom, w, h):
        self.nom, self.w, self.h = nom, w, h
        self.board = pcbnew.BOARD()
        self.nets: dict[str, pcbnew.NETINFO_ITEM] = {}
        self.compteurs: dict[str, int] = {}
        self.manquants: set[str] = set()

    # -------------------------------------------------------------- primitives
    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def add(self, prefix, fp, x, y, rot=0, value="", pads=None, sans=()):
        """sans : numéros de pastilles à retirer de l'empreinte avant de la poser (ex. clé d'un connecteur)."""
        lib, name = fp.split(":")
        f = pcbnew.FootprintLoad(str(FP_DIR / f"{lib}.pretty"), name)
        if f is None:
            self.manquants.add(fp)
            return None
        for p in list(f.Pads()):
            if p.GetNumber() in sans:
                f.Remove(p)
        self.compteurs[prefix] = self.compteurs.get(prefix, 0) + 1
        f.SetReference(f"{prefix}{self.compteurs[prefix]}")
        f.SetValue(value or name)
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        f.SetOrientationDegrees(rot)
        self.board.Add(f)
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        for p in f.Pads():
            if pads and p.GetNumber() in pads and pads[p.GetNumber()]:
                p.SetNet(self.net(pads[p.GetNumber()]))
        return f

    def boite(self, prefix, fp, x1, y1, rot=0, value="", pads=None):
        """Place une empreinte pour que le coin haut-gauche de son courtyard tombe en (x1, y1) : gros connecteurs."""
        f = self.add(prefix, fp, 0, 0, rot, value, pads)
        if f is None:
            return None
        bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
        f.Move(pcbnew.VECTOR2I(mm(x1) - bb.GetX(), mm(y1) - bb.GetY()))
        return f

    def res(self, x, y, a, b, value, rot=0):
        return self.add("R", R0805, x, y, rot, value, {"1": a, "2": b})

    def cap(self, x, y, a, value="100n", rot=0):
        return self.add("C", C0805, x, y, rot, value, {"1": a, "2": "GND"})

    def texte(self, t, x, y, size=0.8, dos=False, just="c", gras=False):
        size = max(size, 0.8)                          # lisibilité en sérigraphie (⚠ non vérifié : minimum du fabricant)
        s = pcbnew.PCB_TEXT(self.board)
        s.SetText(t)
        s.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        s.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        s.SetTextThickness(mm(max(size * (0.22 if gras else 0.15), 0.15)))
        s.SetLayer(pcbnew.B_SilkS if dos else pcbnew.F_SilkS)
        if dos:
            s.SetMirrored(True)
        if just != "c":
            gauche = (just == "g") != dos
            s.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if gauche else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        self.board.Add(s)

    def trait(self, x1, y1, x2, y2, couche=pcbnew.F_SilkS, largeur=0.15):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        s.SetLayer(couche)
        s.SetWidth(mm(largeur))
        self.board.Add(s)

    def arc(self, cx, cy, sx, sy, angle, couche=pcbnew.Edge_Cuts, largeur=0.1):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        s.SetStart(pcbnew.VECTOR2I(mm(sx), mm(sy)))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
        s.SetLayer(couche)
        s.SetWidth(mm(largeur))
        self.board.Add(s)

    def cadre(self, x1, y1, x2, y2, r=0.8, couche=pcbnew.F_SilkS, largeur=0.15):
        """Rectangle à coins arrondis (contour de carte ou encadré de sérigraphie)."""
        self.trait(x1 + r, y1, x2 - r, y1, couche, largeur)
        self.trait(x2, y1 + r, x2, y2 - r, couche, largeur)
        self.trait(x2 - r, y2, x1 + r, y2, couche, largeur)
        self.trait(x1, y2 - r, x1, y1 + r, couche, largeur)
        self.arc(x2 - r, y1 + r, x2 - r, y1, 90, couche, largeur)
        self.arc(x2 - r, y2 - r, x2, y2 - r, 90, couche, largeur)
        self.arc(x1 + r, y2 - r, x1 + r, y2, 90, couche, largeur)
        self.arc(x1 + r, y1 + r, x1, y1 + r, 90, couche, largeur)

    def cadre_zone(self, x1, y1, x2, y2, legende=None):
        """Cadre de zone en pointillés (sérigraphie) avec légende centrée dessous."""
        for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1])))
            s.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
            s.SetLayer(pcbnew.F_SilkS)
            s.SetWidth(mm(0.12))
            try:
                s.SetLineStyle(1)                      # LINE_STYLE::DASH
            except Exception:
                pass
            self.board.Add(s)
        if legende:
            self.texte(legende, (x1 + x2) / 2, y2 + 1.1, 0.8)

    def fleche(self, x1, x2, y, couche=pcbnew.F_SilkS):
        """Flèche horizontale de x1 vers x2 (sérigraphie)."""
        self.trait(x1, y, x2, y, couche, 0.2)
        d = 0.6 if x2 > x1 else -0.6
        self.trait(x2, y, x2 - d, y - 0.45, couche, 0.2)
        self.trait(x2, y, x2 - d, y + 0.45, couche, 0.2)

    # -------------------------------------------------------------- finition
    def contour(self):
        self.cadre(0, 0, self.w, self.h, 3.0, pcbnew.Edge_Cuts, 0.1)
        for x, y in ((3.0, 3.0), (self.w - 3.0, 3.0), (3.0, self.h - 3.0), (self.w - 3.0, self.h - 3.0)):
            self.add("H", TROU, x, y, pads={"1": "GND"})

    def plans_masse(self):
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            z = pcbnew.ZONE(self.board)
            z.SetLayer(layer)
            z.SetNet(self.net("GND"))
            ol = z.Outline()
            ol.NewOutline()
            for x, y in ((0.4, 0.4), (self.w - 0.4, 0.4), (self.w - 0.4, self.h - 0.4), (0.4, self.h - 0.4)):
                ol.Append(mm(x), mm(y))
            z.SetMinThickness(mm(0.2))
            z.SetLocalClearance(mm(0.3))
            self.board.Add(z)

    def via_libre(self, c, f_source):
        """Une via de 0,6 mm en c ne touche aucune pastille d'un autre net ni aucune autre via (garde 0,25 mm)."""
        marge = mm(0.3 + 0.25)
        for f in self.board.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == "GND" and f is not f_source:
                    continue
                if f is f_source and p.GetNetname() == "GND":
                    continue
                bb = p.GetBoundingBox()
                if (bb.GetLeft() - marge < c.x < bb.GetRight() + marge and
                        bb.GetTop() - marge < c.y < bb.GetBottom() + marge):
                    return False
        for t in self.board.GetTracks():
            if t.GetClass() == "PCB_VIA" and (t.GetPosition() - c).EuclideanNorm() < mm(0.6 + 0.25):
                return False
        if not (mm(1.0) < c.x < mm(self.w - 1.0) and mm(1.0) < c.y < mm(self.h - 1.0)):
            return False
        return True

    def coutures(self):
        """Via de masse à côté de chaque pastille GND de CMS (dans l'axe centre de l'empreinte -> pastille) :
        relie les deux plans et évite les îlots que le routage automatique laisse sur la face du dessus."""
        n = 0
        for f in self.board.GetFootprints():
            if f.GetReference().startswith("H"):
                continue
            c = f.GetPosition()
            for p in f.Pads():
                if p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                q = p.GetPosition()
                dx, dy = q.x - c.x, q.y - c.y
                if abs(dx) < mm(0.1) and abs(dy) < mm(0.1):       # pastille centrale (thermique) : vias déjà dans l'empreinte
                    continue
                if f.GetReference()[:1] == "C":              # découplage : sur le côté, vers l'extérieur
                    ux, uy = (1 if q.x > mm(self.w / 2) else -1), 0
                    d = p.GetBoundingBox().GetWidth() / 2
                elif f.GetReference()[:1] in ("D", "S"):     # SC70 et inverseur : place libre au-dessus seulement
                    ux, uy = 0, -1
                    d = p.GetBoundingBox().GetHeight() / 2
                elif abs(dx) >= abs(dy):
                    ux, uy = (1 if dx >= 0 else -1), 0
                    d = p.GetBoundingBox().GetWidth() / 2
                else:
                    ux, uy = 0, (1 if dy >= 0 else -1)
                    d = p.GetBoundingBox().GetHeight() / 2
                d += mm(0.75)
                pos = None
                dirs = [(ux, uy)] if f.GetReference()[:1] == "U" else [(ux, uy), (uy, ux), (-uy, -ux), (-ux, -uy)]
                for vx, vy in dirs:    # broche de CI : vers l'extérieur seulement (sinon la piste traverse les broches voisines)
                    cand = pcbnew.VECTOR2I(int(q.x + vx * d), int(q.y + vy * d))
                    if self.via_libre(cand, f):
                        pos = cand
                        break
                if pos is None:                                # aucune place sûre : pas de via (la zone reliera)
                    continue
                v = pcbnew.PCB_VIA(self.board)
                v.SetPosition(pos)
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetNet(self.net("GND"))
                self.board.Add(v)
                t = pcbnew.PCB_TRACK(self.board)
                t.SetStart(q)
                t.SetEnd(v.GetPosition())
                t.SetWidth(mm(0.3))
                t.SetLayer(pcbnew.F_Cu)
                t.SetNet(self.net("GND"))
                self.board.Add(t)
                n += 1
        return n

    def sauver(self, couleur, puissance=()):
        """puissance : nets d'alimentation à tracer en 0,5 mm (classe « PWR », audit E-HP-19), repris par Freerouting."""
        self.board.SetCopperLayerCount(2)
        ds = self.board.GetDesignSettings()
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetTrackWidth(mm(0.25))
        nc.SetClearance(mm(0.2))
        if puissance:
            pwr = pcbnew.NETCLASS("PWR")
            pwr.SetTrackWidth(mm(0.5))
            pwr.SetClearance(mm(0.2))
            pwr.SetViaDiameter(mm(0.8))
            pwr.SetViaDrill(mm(0.4))
            ds.m_NetSettings.SetNetclass("PWR", pwr)
            for n in puissance:
                ds.m_NetSettings.SetNetclassPatternAssignment(n, "PWR")
            ds.m_NetSettings.RecomputeEffectiveNetclasses()
        self.coutures()
        self.plans_masse()
        pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())
        sortie = ICI / f"{self.nom}.kicad_pcb"
        self.board.Save(str(sortie))
        ajouter_empilage(sortie, couleur, SERIGRAPHIE.get(couleur, "White"))
        if puissance:
            classe_pwr(sortie, puissance)
        print(f"{sortie.name} : {len(self.board.GetFootprints())} empreintes, {len(self.nets)} nets, "
              f"{self.w:g} × {self.h:g} mm, vernis {couleur}")
        if self.manquants:
            print("  empreintes introuvables :", ", ".join(sorted(self.manquants)), file=sys.stderr)


SERIGRAPHIE = {"White": "Black"}          # sérigraphie noire sur vernis blanc


def classe_pwr(pcb, nets, largeur=0.5):
    """Les classes de nets vivent dans le .kicad_pro (KiCad ≥ 7) : ajoute la classe « PWR » (pistes de 0,5 mm) et ses
    nets, relue par LoadBoard dans router.py puis exportée vers Freerouting (audit E-HP-19)."""
    import json
    pro = pcb.with_suffix(".kicad_pro")
    d = json.loads(pro.read_text()) if pro.exists() else {}
    ns = d.setdefault("net_settings", {})
    classes = [k for k in ns.get("classes", []) if k.get("name") != "PWR"]
    base = dict(classes[0]) if classes else {}
    base.update({"name": "PWR", "track_width": largeur, "clearance": 0.2, "via_diameter": 0.8, "via_drill": 0.4,
                 "priority": 0})
    ns["classes"] = classes + [base]
    ns["netclass_patterns"] = [p for p in ns.get("netclass_patterns", []) if p.get("netclass") != "PWR"] + \
        [{"netclass": "PWR", "pattern": n} for n in nets]
    pro.write_text(json.dumps(d, indent=2) + "\n")


def ajouter_empilage(chemin, couleur, serigraphie="White"):
    """Empilage 2 couches avec couleur de vernis (rendu --use-board-stackup-colors), finition ENIG."""
    pile = f"""		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "{serigraphie}"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "{couleur}") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (color "FR4 natural") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "{couleur}") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "{serigraphie}"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
"""
    txt = chemin.read_text()
    txt = re.sub(r"\t\t\(stackup\n.*?\n\t\t\)\n", "", txt, flags=re.S)
    txt = txt.replace("\t(setup\n", "\t(setup\n" + pile, 1)
    chemin.write_text(txt)




# ------------------------------------------------------------------ LS-bus (ADR-0023)
TSSOP16 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"
TSSOP20 = "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"           # SN74LVC1G04 / 1G07 DBV : NC 1, A 2, GND 3, Y 4, VCC 5
SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"           # SN74LXC1T45 DBV, TPS2553 DBV, TPS3700 DDC
SC70_6 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"     # LM66100 DCK
HVSSOP8 = "Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_ThermalVias"   # TLV767 DGN
LED = "LED_SMD:LED_0805_2012Metric"
BUS_COUDE = "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Horizontal"
BUS_DROIT = "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical"
# TARGET : embase 2 × 6 à détrompeur (box header) + IDC à ergot : une nappe retournée ne met plus VREF sur S1/S5
# (audit E-HP-01, ADR-0031, statut à trancher : un module Pmod mâle ne s'enfiche plus directement)
BUS_CIBLE_COUDE = "Connector_IDC:IDC-Header_2x06_P2.54mm_Horizontal"
BUS_CIBLE_DROIT = "Connector_IDC:IDC-Header_2x06_P2.54mm_Vertical"
SOD323 = "Diode_SMD:D_SOD-323"                     # diodes : 1 = cathode, 2 = anode (convention des empreintes KiCad)
PRISE_PMOD = "Connector_PinSocket_2.54mm:PinSocket_2x06_P2.54mm_Vertical"   # prise DROITE : briques debout (ADR-0030 §1)
ANCRAGE = "Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Horizontal"     # ancrage 2 × 2 coudé, masse (ADR-0030 §2)
PRISE_ANCRAGE = "Connector_PinSocket_2.54mm:PinSocket_2x02_P2.54mm_Vertical"
ANCRAGE_DY = 20.32                                 # pastille 1 de l'ancrage : 8 pas au-delà de la broche 1 du LS-bus HOST
SW_ARM = "Button_Switch_THT:SW_E-Switch_EG1224_SPDT_Angled"   # coudé, traversant, 4 pattes (ADR-0030 §3, ⚠ datasheet)
LED_THT = "LED_THT:LED_D3.0mm_Horizontal_O1.27mm_Z2.0mm_Clear"  # LED 3 mm coudée, visible de face (1 = K, 2 = A)
HDR_H = "Connector_PinHeader_2.54mm:PinHeader_1x{:02d}_P2.54mm_Horizontal"   # connecteurs cible coudés (ADR-0030 §4)
HDR2_H = "Connector_PinHeader_2.54mm:PinHeader_2x{:02d}_P2.54mm_Horizontal"
CORTEX_H = "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Horizontal"
# ⚠ pas d'embase 2 × 5 au pas de 1,27 mm blindée et coudée dans la bibliothèque KiCad : barrette gardée, pastille 7 (KEY)
# supprimée de l'empreinte (audit E-SWD-07, ADR-0031) ; embase détrompée (ex. Samtec FTSH-105-…-K, ⚠ non vérifiée) à l'étape 1
BUS_DROIT_DESSOUS = BUS_DROIT                      # SCAN : barrette droite posée sous la carte (ADR-0030 §5)
ENTRAXE_AB = 22.86                                 # ports A et B de la porte-Pico (ADR-0023 §2, choix du projet)


def pad_pmod(k):
    """Broche Pmod k (1-12) -> pastille KiCad d'une barrette 2 × 6 (numérotation en zigzag : 1-6 = impaires, 7-12 = paires)."""
    return str(2 * k - 1) if k <= 6 else str(2 * (k - 6))


def pmod_de_s(n):
    """Signal Sn du LS-bus (1-8) -> broche Pmod : S1-S4 = 1-4, S5-S8 = 7-10 (ADR-0023 §1)."""
    return n if n <= 4 else n + 2


def bus_pads(vref, sig):
    """sig : {n: net} pour les Sn câblés. GND sur 5 et 11, VREF sur 6 et 12."""
    pads = {pad_pmod(5): "GND", pad_pmod(11): "GND", pad_pmod(6): vref, pad_pmod(12): vref}
    for n, net in sig.items():
        if net:
            pads[pad_pmod(pmod_de_s(n))] = net
    return pads


def ls_bus(c, x, y, cote, sig, titre, coude=None, valeur=None):
    """Place un LS-bus. cote 'H' (HOST, VREF = VH, barrette coudée vers la gauche) ou 'T' (TARGET, VREF = VT, droite).
    Retourne {n: (x, y)} position de la pastille de chaque Sn, pour aligner les 180 Ω."""
    vref = "VH" if cote == "H" else "VT"
    coude = True if coude is None else coude       # ADR-0030 : HOST coudé vers le bas, TARGET coudé vers le haut
    if cote == "H":
        fp = BUS_COUDE if coude else BUS_DROIT
    else:
        fp = BUS_CIBLE_COUDE if coude else BUS_CIBLE_DROIT
    f = c.add("J", fp, x, y, 180 if (coude and cote == "H") else 0, valeur or f"LS-BUS {titre}", bus_pads(vref, sig))
    if cote == "H" and coude:
        p1 = [p for p in f.Pads() if p.GetNumber() == "1"][0]
        c.host_pin1 = (p1.GetPosition().x / 1e6, p1.GetPosition().y / 1e6)
    pos = {}
    for p in f.Pads():
        for n in range(1, 9):
            if p.GetNumber() == pad_pmod(pmod_de_s(n)):
                pos[n] = (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
    yr = [pp.GetPosition().y / 1e6 for pp in f.Pads()]
    # embase à détrompeur côté TARGET : sa coque déborde de 5,6 mm au-delà des broches 1 et 12 -> légende à gauche
    # (coudée) ou au-dessus (droite)
    if cote == "T" and coude:
        c.texte(titre, x - 2.0, min(yr) - 2.5, 0.8, gras=True, just="d")
    else:
        c.texte(titre, x + (-1.3 if coude else 1.3), min(yr) - (6.4 if cote == "T" else 2.2), 0.8, gras=True)
    return pos


R_HOTE, R_CIBLE = "180", "220"   # ADR-0031 : 220 Ω côté cible (≤ 25 mA à 5,5 V, pilotes idéaux), 180 Ω côté hôte


def serie(c, x, y, a, b, rot=0, valeur=R_HOTE):
    """Résistance série 0805 : 180 Ω côté hôte par défaut."""
    return c.res(x, y, a, b, valeur, rot)


def serie_t(c, x, y, a, b, rot=0):
    """Résistance série côté cible : 220 Ω (briques à TXU, ADR-0031)."""
    return c.res(x, y, a, b, R_CIBLE, rot)


def x_esd(c, n):
    """Colonne des TPD2E2U06 côté cible : S1-S4 et S5-S8 sur la même rangée de pastilles -> deux colonnes."""
    return c.w - 20.0 if n <= 4 else c.w - 23.5


def esd(c, x, y, n1, n2, rot=0):
    """TPD2E2U06 SC70-3 (IO1 1, IO2 2, GND 3 ; SLLSEG9C), optionnelle."""
    return c.add("D", SC70, x, y, rot, "TPD2E2U06 (opt.)", {"1": n1, "2": n2, "3": "GND"})


LED_ARMED = "ARMED red"    # rouge, Vf ≈ 1,8-2 V (⚠ non vérifié) : ≈ 1,5 mA sous 3,3 V par 1 kΩ (audit E-HP-06, ADR-0031)


def armement(c, x=None, y=None, net_arme="OE", source="VH", led=True, pulldown=True, r_src="47"):
    """Inverseur ARM EG1224 coudé au bord avant (y = h), manette hors du bord ; commun 2 = net armé, 1 = source (ARMED),
    3 = masse (OFF). 100 kΩ au repos ; LED 3 mm coudée « ARMED » rouge, 1 kΩ, sur le net armé (ADR-0030 §3).
    r_src en série entre la source et la patte 1 : si l'EG1224 ferme avant d'ouvrir (⚠ « break-before-make » non confirmé,
    datasheet non lue), la manœuvre ne court-circuite pas le 3,3 V de l'hôte (47 Ω -> ≤ 70 mA ; audit E-HP-05, ADR-0031).
    x : pastille 1 de l'inverseur ; par défaut c.w - 27 (bloc de x - 3,3 à x + 17,3, à gauche des connecteurs du bord haut)."""
    x0 = c.w - 27.0 if x is None else x
    ys = c.h - 8.5
    c.add("SW", SW_ARM, x0, ys, 0, "ARM", {"1": "ARM_SRC", "2": net_arme, "3": "GND"})
    c.res(x0 + 8.4, c.h - 13.5, source, "ARM_SRC", r_src)
    if pulldown:
        c.res(x0 + 4.0, c.h - 13.5, net_arme, "GND", "100k")
    if led:
        c.res(x0 + 14.8, c.h - 8.5, net_arme, f"LED_{net_arme}", "1k")
        c.add("LED", LED_THT, x0 + 13.5, c.h - 4.0, 0, LED_ARMED, {"2": f"LED_{net_arme}", "1": "GND"})
    c.texte("ARMED <", x0 - 4.0, c.h - 1.6, 0.8, gras=True, just="d")
    c.texte("OFF", x0 + 18.0, c.h - 1.6, 0.8, gras=True, just="g")


def ancrage(c):
    """Ancrage 2 × 2 coudé (masse) sur le bord HOST, ANCRAGE_DY au-delà de la broche 1 du LS-bus (ADR-0030 §2)."""
    x, y = c.host_pin1
    c.add("J", ANCRAGE, x, y + ANCRAGE_DY, 180, "ANCRAGE", {"1": "GND", "2": "GND", "3": "GND", "4": "GND"})
    c.texte("GND", x - 1.3, y + ANCRAGE_DY + 3.4, 0.8)


def txu(c, ref, x, y, vcca, vccb, oe, a, b, rot=0):
    """TXU0204 / TXU0304 / TXU0104 PW (TSSOP-14) : VCCA 1, A1-A4 2-5, GND 7, OE 8, B4-B1 10-13, VCCB 14.
    a, b : {voie k: net} côté A (broche 1+k) et côté B (broche 14-k) — SCES936A / SCES935A / SCES937B pin functions."""
    pads = {"1": vcca, "14": vccb, "7": "GND", "8": oe}
    for k, net in a.items():
        pads[str(1 + k)] = net
    for k, net in b.items():
        pads[str(14 - k)] = net
    c.add("U", TSSOP14, x, y, rot, ref, pads)
    c.cap(x - 2.4, y - 5.0, vcca, rot=90)
    c.cap(x + 2.4, y - 5.0, vccb, rot=90)
    c.texte(ref, x, y + 4.4, 0.7, gras=True)


def logique_1g(c, ref, x, y, a, yout, vcc, rot=0):
    """SN74LVC1G04 / SN74LVC1G07 DBV : NC 1, A 2, GND 3, Y 4, VCC 5 (SCES214AF, SCES296AG pin functions)."""
    c.add("U", SOT23_5, x, y, rot, ref, {"2": a, "3": "GND", "4": yout, "5": vcc})


def cortex10(c, x, y, pads):
    """Cortex Debug 10 broches coudé au pas de 1,27 mm, pastille 7 (KEY) supprimée : un câble à trou 7 bouché ne
    s'enfiche que dans le bon sens (audit E-SWD-07, ADR-0031 ; ⚠ embase blindée à choisir à l'étape 1)."""
    return c.add("J", CORTEX_H, x, y, 0, "CORTEX 10", pads, sans=("7",))


def pull_up_cavalier(c, x, y, net, vref, valeur, nom):
    """Pull-up sur cavalier : net -> R -> PU_nom -- cavalier -- vref."""
    c.res(x, y, net, f"PU_{nom}", valeur, rot=90)
    c.add("JP", HDR.format(2), x + 3.8, y - P / 2, 0, f"PU {nom}", {"1": f"PU_{nom}", "2": vref})
    c.texte(f"PU {nom}", x + 3.9, y + 3.0, 0.6)


def titre(c, nom, sous_titre, version="v0.3"):
    c.texte(nom, c.w / 2, 2.8, 1.7, gras=True)
    c.texte(sous_titre, c.w / 2, 5.0, 0.6)
    c.version = f"LS-{nom.replace('²', '2')} {version}"


def dos(c, lignes, regles):
    x = 6.2
    c.texte(f"LS BRICK · {lignes[0]}", c.w / 2, 4.6, 1.2, dos=True, gras=True)
    for i, l in enumerate(lignes[1:]):
        c.texte(l, x, 10.6 + i * 1.6, 0.75, dos=True, just="g")
    y = 10.6 + len(lignes[1:]) * 1.6 + 1.0
    for i, r in enumerate(regles):
        c.texte(r, x, y + i * 1.5, 0.7, dos=True, just="g")
    c.texte(f"{getattr(c, 'version', '')} · docs/plan-briques.md", c.w / 2, 6.6, 0.8, dos=True)


PROCEDURE = ["1 Measure target · 2 ARM OFF",
             "3 Plug HOST, then TARGET · 4 ARMED"]
REGLES_TXU = ["Target 1.1-5.5 V, any order", "Lines: 0-5.5 V only"]


def contour(c, trous):
    c.cadre(0, 0, c.w, c.h, 3.0, pcbnew.Edge_Cuts, 0.1)
    for x, y in trous:
        c.add("H", TROU, x, y, pads={"1": "GND"})


def trous_cible(c):
    """Un trou M2 au coin haut-arrière (bord TARGET, côté titre) : entretoise optionnelle entre briques voisines."""
    return [(c.w - 3.0, 3.0)]


def etiquettes(c, pos, noms, cote):
    """Légende sous le LS-bus : une ligne par rangée, « S1 nom · S5 nom » (les pastilles sont trop serrées pour écrire à côté)."""
    if not pos:
        return
    xs = [x for x, _ in pos.values()]
    ys = [y for _, y in pos.values()]
    x0 = (min(xs) - 3.6) if cote == "H" else (min(xs) - 17.0)   # côté TARGET : à gauche de la coque de l'embase
    y0 = max(ys) + (2.6 if cote == "H" else 4.6)
    for r in range(4):
        morceaux = [f"S{n} {noms[n]}" for n in (r + 1, r + 5) if n in noms]
        if morceaux:
            c.texte(" · ".join(morceaux), x0, y0 + 1.25 * r, 0.8, just="g")


Y_CIBLE = 11.5    # broche 1 du LS-bus TARGET des briques debout : la coque de l'embase (5,6 mm) libère le trou M2 du coin


# ------------------------------------------------------------------ cartes
def brique_swd():
    """SWD + UART (ADR-0024, ADR-0031). Port A : S1 SWDIOEN, S2 SWCLK, S3 SWDIO, S4 SWDI, S5 TX, S6 RX, S7 nRESET, S8 SWO."""
    c = Carte("br-swd", 64.0, 50.0)
    contour(c, trous_cible(c))
    titre(c, "SWD", "SWD + UART · direction from debugprobe PROBE_IO_OEN · target 1.1-5.5 V")
    yb = 22.0
    ph = ls_bus(c, 7.0, yb, "H", {n: f"H_S{n}" for n in range(1, 9)}, "HOST port A")
    pt = ls_bus(c, c.w - 7.5, Y_CIBLE, "T", {2: "T_S2", 3: "T_S3", 5: "T_S5", 6: "T_S6", 7: "T_S7", 8: "T_S8"},
                "TARGET")
    etiquettes(c, ph, {1: "OEn", 2: "CLK", 3: "DIO", 4: "DI", 5: "TX", 6: "RX", 7: "RST", 8: "SWO"}, "H")
    etiquettes(c, pt, {2: "SWCLK", 3: "SWDIO", 5: "TX", 6: "RX", 7: "nRST", 8: "SWO"}, "T")
    # côté HOST : 180 Ω sur toutes les lignes ; S3 et S4 aboutissent au même nœud A du LXC1T45
    for n in range(1, 9):
        x = 12.5 if n <= 4 else 16.0
        dest = "DIO_A" if n in (3, 4) else f"H_S{n}_R"
        serie(c, x, ph[n][1], f"H_S{n}", dest)
    # Tirages par défaut (ADR-0031) : le RP2040 sort du reset avec un pull-down de 50-80 kΩ (RP2040 §5.5.3) ;
    # 10 kΩ -> ≥ 2,75 V > VIH 2 V du 1G04 (SCES214AF §5.3) : DIR = cible -> outil tant que debugprobe n'a pas démarré
    c.res(12.5, ph[1][1] + 2.6, "H_S1_R", "VH", "10k")
    # 10 kΩ sur l'entrée du 1G07 : nRESET relâché tant que debugprobe ne le pilote pas (audit E-SWD-01, SCES296AG §5.3)
    c.res(16.0, ph[1][1] + 2.6, "H_S7_R", "VH", "10k")
    # côté TARGET : 220 Ω (ADR-0031)
    for n in (2, 3, 5, 6, 7, 8):
        x = c.w - 13.0 if n <= 4 else c.w - 16.5
        serie_t(c, x, pt[n][1], f"T_S{n}_R", f"T_S{n}")
    # RX (cible -> outil) tiré à VT : pas de BREAK permanent si la TX de la cible est en Hi-Z (SCES936A §9.3.1.1, ≤ 1 MΩ)
    c.res(c.w - 16.5, pt[8][1] + 2.6, "T_S6", "VT", "100k")
    esd(c, x_esd(c, 2), (pt[2][1] + pt[3][1]) / 2, "T_S2", "T_S3", 180)
    esd(c, x_esd(c, 5), (pt[5][1] + pt[6][1]) / 2, "T_S5", "T_S6", 180)
    esd(c, x_esd(c, 7), (pt[7][1] + pt[8][1]) / 2, "T_S7", "T_S8", 180)
    # TXU0204 : voies 1-2 A -> B (SWCLK, TX), voies 3-4 B -> A (RX, SWO) — SCES936A tab. 6-1
    txu(c, "TXU0204", 31.0, 21.0, "VH", "VT", "OE",
        {1: "H_S2_R", 2: "H_S5_R", 3: "H_S6_R", 4: "H_S8_R"},
        {1: "T_S2_R", 2: "T_S5_R", 3: "T_S6_R", 4: "T_S8_R"})
    # SN74LXC1T45 DBV : VCCA 1, GND 2, A 3, B 4, DIR 5, VCCB 6 (SCES934A tab. 5-1)
    c.add("U", SOT23_6, 31.0, 33.0, 0, "SN74LXC1T45", {"1": "VH", "2": "GND", "3": "DIO_A", "4": "T_S3_R",
                                                       "5": "DIR", "6": "VT"})
    c.cap(27.4, 33.0, "VH", rot=90)
    c.cap(34.6, 33.0, "VT", rot=90)
    c.texte("LXC1T45 SWDIO", 31.0, 36.6, 0.6, gras=True)
    # inverseur SWDIOEN -> DIR et nRESET à drain ouvert, alimentés par le net armé (ADR-0024 §3)
    logique_1g(c, "SN74LVC1G04", 22.0, 33.0, "H_S1_R", "DIR", "OE")
    logique_1g(c, "SN74LVC1G07", 40.0, 33.0, "H_S7_R", "T_S7_R", "OE")
    c.cap(22.0, 36.6, "OE")
    c.cap(44.0, 33.0, "OE", rot=90)                              # 100 nF au pied du 1G07 (audit E-SWD-11)
    # DIR tiré à la masse : sur ARM OFF (1G04 hors tension, Ioff ±10 µA, SCES214AF), DIR = cible -> outil garanti par
    # conception et non par le pull-down typique de 5 MΩ du LXC1T45 (SCES934A §8.3.1.2 ; audit E-SWD-03)
    c.res(26.0, 36.6, "DIR", "GND", "100k", rot=90)
    c.texte("1G04 DIR", 22.0, 30.0, 0.55)
    c.texte("1G07 nRST", 40.0, 30.0, 0.55)
    pull_up_cavalier(c, 47.0, 31.0, "T_S7", "VT", "10k", "RST")
    armement(c)
    ancrage(c)
    # bord haut, coudés traversants (ADR-0030 §4). Cortex 10 (VTref 1, SWDIO 2, GND 3, SWCLK 4, GND 5, SWO 6, clé 7,
    # nc 8, GND 9, nRESET 10 — ⚠ A-17)
    cortex10(c, c.w - 3.0, 31.4,
             {"1": "VT", "2": "T_S3", "3": "GND", "4": "T_S2", "5": "GND", "6": "T_S8", "9": "GND", "10": "T_S7"})
    c.texte("CORTEX 10", c.w - 4.0, 29.6, 0.55, gras=True, just="d")
    # UART cible : VREF, TX, RX, GND
    c.add("J", HDR_H.format(4), c.w - 4.46, 39.5, 0, "UART", {"1": "VT", "2": "T_S5", "3": "T_S6", "4": "GND"})
    c.texte("UART VREF TX RX GND", c.w - 9.0, 40.5, 0.5, just="d")
    dos(c, ["SWD + UART · TXU0204 + LXC1T45", "Host: debugprobe LS-SWD build (firmware/)", "S1 OEn S2 SWCLK S3 SWDIO S4 SWDI",
            "S5 TX  S6 RX  S7 nRESET  S8 SWO", "OFF: DIR = target->host, nRESET Hi-Z",
            "SWCLK ≤4 MHz @1.2V · ≤10 MHz @1.8V"], REGLES_TXU + PROCEDURE)
    c.sauver(COULEURS["swd"])


def brique_txu_simple(nom, ref, titre_txt, sous, port, sig_h, a, b, lignes_t, noms_h, noms_t, extra, dos_l, w=60.0, h=48.0):
    """Brique à un TXU0204 / TXU0304 : sig_h = Sn utilisés ; a/b = voies du TXU ; lignes_t = Sn côté cible."""
    c = Carte(f"br-{nom}", w, h)
    contour(c, trous_cible(c))
    titre(c, titre_txt, sous)
    yb = 22.0
    ph = ls_bus(c, 7.0, yb, "H", {n: f"H_S{n}" for n in sig_h}, f"HOST port {port}")
    pt = ls_bus(c, c.w - 7.5, Y_CIBLE, "T", {n: f"T_S{n}" for n in lignes_t}, "TARGET")
    c.pt = pt
    etiquettes(c, ph, noms_h, "H")
    etiquettes(c, pt, noms_t, "T")
    for n in sig_h:
        serie(c, 12.5 if n <= 4 else 16.0, ph[n][1], f"H_S{n}", f"H_S{n}_R")
    for n in lignes_t:
        serie_t(c, c.w - 13.0 if n <= 4 else c.w - 16.5, pt[n][1], f"T_S{n}_R", f"T_S{n}")
    for col in ([n for n in lignes_t if n <= 4], [n for n in lignes_t if n > 4]):
        for i in range(0, len(col), 2):
            pr = col[i:i + 2]
            n1, n2 = pr[0], pr[-1]
            esd(c, x_esd(c, n1), (pt[n1][1] + pt[n2][1]) / 2, f"T_S{n1}", f"T_S{n2}" if n2 != n1 else None, 180)
    txu(c, ref, 31.0, 21.0, "VH", "VT", "OE", a, b)
    armement(c)
    ancrage(c)
    extra(c)
    dos(c, dos_l, REGLES_TXU + PROCEDURE)
    c.sauver(COULEURS[nom])
    return c


def extra_uart(c):
    """Barrette 6 broches au brochage des câbles USB-série (GND CTS VCC TXD RXD RTS, ⚠ A-17) : la brique joue le câble."""
    c.add("J", HDR_H.format(6), c.w - 4.46, 31.8, 0, "FTDI",
          {"1": "GND", "2": "T_S7", "3": "VT", "4": "T_S5", "5": "T_S6", "6": "T_S8"})
    c.texte("FTDI GND CTS VCC TXD RXD RTS", c.w - 9.0, 34.0, 0.5, just="d")
    c.texte("VCC = ref. only", c.w - 9.0, 36.0, 0.5, just="d")
    # RX (cible -> outil) tirée à VT par 100 kΩ : pas de BREAK permanent si la TX de la cible est en Hi-Z
    # (TXU0204 SCES936A §9.3.1.1 : pull-up externe ≤ 1 MΩ ; audit E-UART-01, ADR-0031). CTS laissé à son pull-down
    # interne (5 MΩ) = « prêt » : un pull-up voudrait dire « non prêt » et bloquerait un firmware en HWFC.
    c.res(c.w - 16.5, c.pt[8][1] + 2.6, "T_S6", "VT", "100k")


def extra_spi(c):
    """Pince SOIC-8 (flash 25xx, ⚠ A-17) : 1 CS, 2 VCC, 3 DO, 4 HOLD, 5 WP, 6 CLK, 7 GND, 8 DI ; /WP, /HOLD à VCC par 10 kΩ."""
    c.add("J", HDR2_H.format(4), c.w - 7.0, 31.8, 0, "SOIC-8",
          {"1": "T_S2", "2": "VT", "3": "T_S5", "4": "HOLD", "5": "WP", "6": "T_S3", "7": "GND", "8": "T_S4"})
    c.texte("SOIC-8 CLIP", c.w - 4.0, 29.6, 0.55, gras=True, just="d")
    c.res(c.w - 13.0, 31.5, "WP", "VT", "10k")
    c.res(c.w - 13.0, 34.0, "HOLD", "VT", "10k")
    # /CS tiré à VT : flash désélectionnée pendant le reset ou le BOOTSEL du Pico (pull-down GP1, RP2040 §5.5.3) et
    # sur ARM OFF (B3 en Hi-Z) — audit E-SPI-02, ADR-0031
    c.res(c.w - 13.0, 36.5, "T_S2", "VT", "10k")
    c.texte("flash alone: POWER brick", 20.0, 30.0, 0.5)
    c.texte("in-circuit: hold SoC in reset", 20.0, 31.4, 0.5)


def extra_jtag(c, ph):
    """nRESET (S5) et nTRST (S6) en drain ouvert par un SN74LVC2G07 alimenté par OE (ADR-0025, ADR-0037).
    SN74LVC2G07 DBV (SOT-23-6) : 1A 1, GND 2, 2A 3, 2Y 4, VCC 5, 1Y 6 (SCES308M tab. 4-1). Cortex 10 (⚠ A-17)."""
    c.add("U", SOT23_6, 26.0, 32.0, 0, "SN74LVC2G07",
          {"1": "H_S5_R", "2": "GND", "3": "H_S6_R", "4": "NTRST_OD", "5": "OE", "6": "T_S5_R"})
    c.cap(22.4, 32.0, "OE", rot=90)                              # 100 nF au ras du 2G07 (audit E-JTAG-05)
    c.texte("2G07 nRST nTRST", 26.0, 35.6, 0.55)
    # Tirages par défaut des entrées (ADR-0031) : le RP2040 sort du reset avec un pull-down (RP2040 §5.5.3) ; 10 kΩ
    # -> ≥ 2,75 V > VIH 2 V (SCES308M §5.3) : la cible n'est plus remise à zéro à chaque redémarrage du Pico (E-JTAG-02)
    for n in (5, 6):
        c.res(16.0 if n == 5 else 12.5, ph[1][1] + 2.6, f"H_S{n}_R", "VH", "10k")
    # nTRST EN : cavalier ouvert par défaut entre 2Y et la ligne nTRST ; pico-dirtyJtag met TRST à 0 au démarrage
    # (pio_jtag.c init_pins) : sans cavalier, le TAP n'est pas tenu en reset (audit E-JTAG-01, ADR-0037)
    c.add("JP", HDR.format(2), 31.0, 30.5, 0, "nTRST EN", {"1": "NTRST_OD", "2": "T_S6_R"})
    c.texte("nTRST EN", 32.3, 35.6, 0.55)
    for i, (n, nom) in enumerate(((5, "RST"), (6, "TRST"))):
        pull_up_cavalier(c, 40.0 + 7.0 * i, 30.0, f"T_S{n}", "VT", "10k", nom)
    cortex10(c, c.w - 3.0, 31.4,
             {"1": "VT", "2": "T_S4", "3": "GND", "4": "T_S3", "5": "GND", "6": "T_S2", "8": "T_S1", "9": "GND",
              "10": "T_S5"})
    c.texte("CORTEX 10 · nTRST: LS-bus S6", c.w - 4.0, 29.6, 0.5, just="d")


def brique_jtag():
    c = Carte("br-jtag", 64.0, 50.0)
    contour(c, trous_cible(c))
    titre(c, "JTAG", "4-wire + nRESET + nTRST · pico-dirtyJtag pinout · target 1.1-5.5 V")
    yb = 22.0
    sig = [1, 2, 3, 4, 5, 6]
    ph = ls_bus(c, 7.0, yb, "H", {n: f"H_S{n}" for n in sig}, "HOST port C")
    pt = ls_bus(c, c.w - 7.5, Y_CIBLE, "T", {n: f"T_S{n}" for n in sig}, "TARGET")
    etiquettes(c, ph, {1: "TDI", 2: "TDO", 3: "TCK", 4: "TMS", 5: "RST", 6: "TRST", 7: "nc", 8: "nc"}, "H")
    etiquettes(c, pt, {1: "TDI", 2: "TDO", 3: "TCK", 4: "TMS", 5: "nRST", 6: "nTRST"}, "T")
    for n in sig:
        serie(c, 12.5 if n <= 4 else 16.0, ph[n][1], f"H_S{n}", f"H_S{n}_R")
        serie_t(c, c.w - 13.0 if n <= 4 else c.w - 16.5, pt[n][1], f"T_S{n}_R", f"T_S{n}")
    for i, (n1, n2) in enumerate(((1, 2), (3, 4), (5, 6))):
        esd(c, x_esd(c, n1), (pt[n1][1] + pt[n2][1]) / 2, f"T_S{n1}", f"T_S{n2}", 180)
    # TXU0304 : voies 1-3 A -> B (TDI, TCK, TMS), voie 4 B -> A (TDO) — SCES935A tab. 6-1
    txu(c, "TXU0304", 31.0, 19.0, "VH", "VT", "OE",
        {1: "H_S1_R", 2: "H_S3_R", 3: "H_S4_R", 4: "H_S2_R"},
        {1: "T_S1_R", 2: "T_S3_R", 3: "T_S4_R", 4: "T_S2_R"})
    extra_jtag(c, ph)
    armement(c)
    ancrage(c)
    dos(c, ["JTAG · TXU0304 + LVC2G07", "Host: pico-dirtyJtag (stock), port C", "S1 TDI S2 TDO S3 TCK S4 TMS",
            "S5 nRESET S6 nTRST (open drain)", "nTRST EN: fit only if the tool drives TRST",
            "TCK ≤4 MHz @1.2V · ≤10 MHz @1.8V", "Target nRST pull-up ≥ 2.2 kΩ"], REGLES_TXU + PROCEDURE)
    c.sauver(COULEURS["jtag"])


def brique_i2c():
    """TCA9517 D (SOIC-8) : VCCA 1, SCLA 2, SDAA 3, GND 4, EN 5, SDAB 6, SCLB 7, VCCB 8 (SCPS242D tab. 6-1).
    A = cible (0,9-5,5 V), B = outil ; S3 SDA, S4 SCL (ADR-0028, ADR-0035).
    Côté cible sans résistance série (0 Ω, piste directe) : le courant des pull-ups de la cible traverserait le 180 Ω et
    remonterait le niveau bas (0,64 V à 1,8 V / 470 Ω contre VIL 0,54 V ; audit E-I2C-01) ; un bus à drain ouvert n'a
    pas de conflit poussé-tiré à limiter. Côté hôte : 180 Ω gardés (firmware qui pilote GP2/GP3 en poussé-tiré)."""
    c = Carte("br-i2c", 56.0, 46.0)
    contour(c, trous_cible(c))
    titre(c, "I²C", "TCA9517 repeater · target 0.9-5.5 V any order · 400 kHz")
    yb = 22.0
    ph = ls_bus(c, 7.0, yb, "H", {3: "H_S3", 4: "H_S4"}, "HOST port A")
    pt = ls_bus(c, c.w - 7.5, Y_CIBLE, "T", {3: "T_S3", 4: "T_S4"}, "TARGET")
    etiquettes(c, ph, {3: "SDA", 4: "SCL"}, "H")
    etiquettes(c, pt, {3: "SDA", 4: "SCL"}, "T")
    for n in (3, 4):
        serie(c, 12.5, ph[n][1], f"H_S{n}", f"H_S{n}_R")
        # pull-ups côté hôte 4,7 kΩ (tr à 400 kHz derrière une nappe ; VOL Pico + 0,7 mA × 180 Ω ≈ 0,15 V < VILc 0,4 V,
        # SCPS242D §6.5 ; audit E-I2C-03)
        c.res(17.0, ph[n][1], f"H_S{n}_R", "VH", "4k7")
    esd(c, c.w - 20.0, (pt[3][1] + pt[4][1]) / 2, "T_S3", "T_S4", 180)
    c.add("U", SOIC8, c.w / 2, 18.0, 0, "TCA9517", {"1": "VT", "2": "T_S4", "3": "T_S3", "4": "GND", "5": "OE",
                                                    "6": "H_S3_R", "7": "H_S4_R", "8": "VH"})
    c.cap(c.w / 2 - 4.5, 12.0, "VT", rot=90)
    c.cap(c.w / 2 + 4.5, 12.0, "VH", rot=90)
    c.texte("TCA9517", c.w / 2, 22.6, 0.7, gras=True)
    for i, n in enumerate((3, 4)):
        c.res(c.w / 2 + 6.0 + 2.6 * i, 25.0, f"T_S{n}", "PU_T", "4k7", rot=90)
    c.add("JP", HDR.format(2), c.w / 2 + 6.0, 29.4, 90, "PU TARGET", {"1": "PU_T", "2": "VT"})
    c.texte("PU 4k7 TARGET", c.w / 2 + 3.0, 32.0, 0.6)
    # QWIIC 3V3 : cavalier ouvert par défaut, VH -> BAT54 -> VT ; alimente un module Qwiic seul (convention 3,3 V) ;
    # l'anti-retour empêche une cible alimentée de remonter dans le 3,3 V de l'hôte (audit E-I2C-02, ADR-0035).
    # ⚠ BAT54WS (SOD-323) : datasheet non relevée dans le repo (Vf ≈ 0,3-0,4 V : VT ≈ 2,9-3 V)
    c.add("JP", HDR.format(2), 41.0, 24.0, 0, "QWIIC 3V3", {"1": "VH", "2": "QW_3V3"})
    c.add("D", SOD323, 44.5, 30.0, 90, "BAT54WS", {"2": "QW_3V3", "1": "VT"})
    c.texte("QWIIC 3V3:", 40.0, 32.6, 0.55, gras=True)
    c.texte("only if target unpowered", 40.0, 33.8, 0.55)
    # Qwiic au bord haut, ouverture vers le haut (rot 90, ⚠ sens d'ouverture de l'empreinte à confirmer) ; seul connecteur
    # CMS, pattes de fixation soudées (ADR-0030 §4)
    c.add("J", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", c.w - 3.5, 34.0, 90, "QWIIC",
          {"1": "GND", "2": "VT", "3": "T_S3", "4": "T_S4"})
    c.texte("QWIIC V = VREF", c.w - 8.0, 34.0, 0.55, just="d")
    armement(c)
    ancrage(c)
    dos(c, ["I²C · TCA9517", "Host: i2c-tiny-usb (stock), port A", "S3 SDA  S4 SCL", "A side = target 0.9-5.5 V",
            "ARM with the bus idle", "Qwiic modules: 3.3 V only"],
        ["Target 0.9-5.5 V, any order", "Target PU: remove if target has its own"] + PROCEDURE)
    c.sauver(COULEURS["i2c"])


def brique_sonde():
    """PROBE : 2 × TXU0104 montés A = cible -> B = outil (SCES937B : VCCA 1, A1-A4 2-5, GND 7, OE 8, B4-B1 10-13, VCCB 14).
    HOST : 1 LS-bus ; TARGET : IN et THRU en parallèle (ADR-0023 §3).
    Sans ARM ni LED (ADR-0034) : les entrées côté cible sont en Ioff ±2,5 µA armées ou non (SCES937B §5.5), ARM ne
    mettait en Hi-Z que les sorties vers l'hôte. OE relié à VH en permanence : OE est référencé à VCC(MIN), donc à VCCA
    ou VCCB (SCES937B §1, §7.4) ; 3,3 V est un « 1 » valide quel que soit VT, et OE tolère 6,5 V (§5.1).
    180 Ω côté cible gardés : pointe de sonde (découple les 3-3,5 pF d'entrée, §5.5) ; aucune sortie vers la cible."""
    c = Carte("br-sonde", 64.0, 56.0)
    contour(c, trous_cible(c))
    titre(c, "PROBE", "logic analyzer · 8 lines TARGET → HOST · 1.1-5.5 V any order · listen only")
    yb = 24.0
    ph = ls_bus(c, 7.0, yb, "H", {n: f"H_S{n}" for n in range(1, 9)}, "HOST port B/C")
    pin = ls_bus(c, c.w - 7.5, Y_CIBLE, "T", {n: f"T_S{n}" for n in range(1, 9)}, "TARGET IN")
    ls_bus(c, c.w - 7.5, Y_CIBLE + 24.0, "T", {n: f"T_S{n}" for n in range(1, 9)}, "TARGET THRU")
    etiquettes(c, ph, {n: f"L{n} ←" for n in range(1, 9)}, "H")
    for n in range(1, 9):
        serie(c, 12.5 if n <= 4 else 16.0, ph[n][1], f"H_S{n}", f"H_S{n}_R")
        serie(c, c.w - 13.0 if n <= 4 else c.w - 16.5, pin[n][1], f"T_S{n}_R", f"T_S{n}")
    for i, (n1, n2) in enumerate(((1, 2), (3, 4), (5, 6), (7, 8))):
        esd(c, x_esd(c, n1), (pin[n1][1] + pin[n2][1]) / 2, f"T_S{n1}", f"T_S{n2}", 180)
    for g in (0, 1):
        yc = 16.0 + 13.0 * g
        a = {k: f"T_S{4 * g + k}_R" for k in range(1, 5)}
        b = {k: f"H_S{4 * g + k}_R" for k in range(1, 5)}
        txu(c, "TXU0104", 31.0, yc, "VT", "VH", "VH", a, b)
    ancrage(c)
    c.texte("listen only · no ARM · VREF REQUIRED", 32.0, c.h - 4.0, 0.8, gras=True)
    c.texte("nothing is driven into the target", 32.0, c.h - 2.0, 0.55)
    dos(c, ["PROBE · TXU0104 × 2 (8 lines)", "S1-S8: TARGET → HOST only", "Port B: logicanalyzer ch 7-14 (stock)",
            "TARGET IN / THRU: insert in a chain to sniff", "1.2V: 30 Mbps, skew 42 ns · 1.8V: 100 Mbps",
            "5 V: CMOS levels only"],
        REGLES_TXU + ["Listen only: no ARM, always on", "Plug HOST, then TARGET IN / THRU",
                      "VREF required (no VREF = floating)"])
    c.sauver(COULEURS["sonde"])


TXS_A = [1, 3, 4, 5, 6, 7, 8, 9]          # TXS0108E PW : A1-A8 (SCES642L tab. 4-1)
TXS_B = [20, 18, 17, 16, 15, 14, 13, 12]  # B1-B8


SCAN_HA = (14.0, 30.0)   # pastille 1 de la barrette HOST A sous la SCAN ; B à +22,86 mm en x (= prises A et B, ADR-0030 §5)


def sous_la_carte(c, valeur):
    """Retourne une barrette droite sur la face du dessous (elle s'enfiche dans une prise droite de la porte-Pico).
    Vue de dessus, pastille 2 à -2,54 mm en x, comme la prise : contrôlé ici."""
    f = [g for g in c.board.GetFootprints() if g.GetValue() == valeur][0]
    f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    p = {q.GetNumber(): (q.GetPosition().x / 1e6, q.GetPosition().y / 1e6) for q in f.Pads()}
    assert abs(p["2"][0] - (p["1"][0] - 2.54)) < 0.01 and abs(p["3"][1] - (p["1"][1] + 2.54)) < 0.01, p


def brique_scan():
    """SCAN (ADR-0026, ADR-0030 §5, ADR-0033) : carte à plat posée sur les ports A et B par deux barrettes droites sous
    la carte. 2 × TXS0108E, A = cible (VCCA 2 = VT, 1,4-3,3 V : VCCA ≤ VCCB = 3,3 V, SCES642L §5.3 note 3), B = outil
    (VCCB 19 = VH), OE 10, GND 11.
    TPS3700 (DDC : OUTA 1, GND 2, INA+ 3, INB- 4, VDD 5, OUTB 6 ; SBVS187G pin functions), sorties drain ouvert en OU
    câblé sur OE : OUTB tire OE si VREF > 3,40 V (750 k / 100 k), OUTA si VREF < 1,29 V (226 k / 100 k, VREF absent)
    — VIT+ 400 mV, VIT− 394,5 mV (SBVS187G §6.5), calc/briques.py.
    Avant (ARM) en y = 0, comme les briques debout."""
    c = Carte("br-scan", 49.0, 70.0)
    contour(c, [])
    titre(c, "SCAN", "pin finder · 16 lines · TARGET 1.4-3.3 V ONLY")
    xa, ya = SCAN_HA
    ls_bus(c, xa, ya, "H", {n: f"HA_S{n}" for n in range(1, 9)}, "HOST port A", coude=False)
    ls_bus(c, xa + ENTRAXE_AB, ya, "H", {n: f"HB_S{n}" for n in range(1, 9)}, "HOST port B", coude=False)
    sous_la_carte(c, "LS-BUS HOST port A")
    sous_la_carte(c, "LS-BUS HOST port B")
    c.texte("A ↓", xa + 3.4, ya - 3.0, 0.8, gras=True)
    c.texte("B ↓", xa + ENTRAXE_AB + 3.4, ya - 3.0, 0.8, gras=True)
    # embases TARGET à détrompeur droites (coque de 10 mm de large : entraxe 10,5 mm), derrière les barrettes HOST
    ls_bus(c, 4.5, 50.4, "T", {n: f"TA_S{n}" for n in range(1, 9)}, "TARGET 1-8", coude=False)
    ls_bus(c, 15.0, 50.4, "T", {n: f"TB_S{n}" for n in range(1, 9)}, "TARGET 9-16", coude=False)
    # 2 × TXS0108E côte à côte ; 180 Ω côté cible seulement (ADR-0026 ; pass-gate 300-500 Ω -> conflit ≤ 7 mA)
    for g, (hp, tp) in enumerate((("HA", "TA"), ("HB", "TB"))):
        xc = 18.0 + 12.0 * g
        pads = {"2": "VT", "19": "VH", "10": "OE", "11": "GND"}
        for k in range(8):
            pads[str(TXS_A[k])] = f"{tp}_S{k + 1}_R"
            pads[str(TXS_B[k])] = f"{hp}_S{k + 1}"          # pas de 180 Ω côté outil (ADR-0026)
        c.add("U", TSSOP20, xc, 20.0, 0, "TXS0108E", pads)
        c.cap(xc - 2.0, 13.0, "VT", rot=90)
        c.cap(xc + 2.0, 13.0, "VH", rot=90)
        # 180 Ω et ESD à l'arrière, près des LS-bus TARGET : le milieu reste libre pour TXS -> barrettes HOST
        for k in range(8):
            c.res(23.0 + 3.6 * (k // 4) + 7.2 * g, 47.0 + 2.54 * (k % 4), f"{tp}_S{k + 1}_R", f"{tp}_S{k + 1}", "180")
        for i in range(4):
            esd(c, 24.0 + 4.0 * i, 60.0 + 3.6 * g, f"{tp}_S{2 * i + 1}", f"{tp}_S{2 * i + 2}", 180)
    # barrette de sondes 2 × 10 : 16 voies + 2 VREF + 2 GND, au bord droit
    pads = {"1": "VT", "2": "GND", "19": "VT", "20": "GND"}
    for v in range(16):
        pads[str(3 + v)] = f"{'TA' if v < 8 else 'TB'}_S{v % 8 + 1}"
    c.add("J", "Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical", 42.0, 34.0, 0, "PROBES 16", pads)
    c.texte("PROBES 1-16", 43.3, 61.0, 0.55)
    c.texte("leads ≤ 20 cm", 43.3, 62.6, 0.55)
    # avant : ARM EG1224 (manette hors du bord y = 0) + 47 Ω de source (ADR-0031), LED ARMED rouge, OE, TPS3700, LED
    c.add("SW", SW_ARM, 11.5, 8.5, 180, "ARM", {"1": "ARM_SRC", "2": "ARM", "3": "GND"})
    c.res(24.0, 12.5, "VH", "ARM_SRC", "47")
    c.add("LED", LED_THT, 20.0, 4.0, 180, LED_ARMED, {"2": "LED_ARM", "1": "GND"})
    c.res(20.0, 9.0, "ARM", "LED_ARM", "1k")
    c.res(24.0, 9.0, "OE", "GND", "100k")
    c.res(28.0, 9.0, "ARM", "OE", "10k")
    c.texte("< OFF | ARMED >", 6.0, 13.5, 0.8, gras=True)
    c.add("U", SOT23_6, 36.0, 6.0, 0, "TPS3700", {"1": "OE", "2": "GND", "3": "SENSE_UV", "4": "SENSE", "5": "VH",
                                                  "6": "OE"})
    c.cap(32.0, 6.0, "VH", rot=90)
    c.res(40.0, 4.5, "VT", "SENSE", "750k")                       # 0,400 V × (1 + 750/100) = 3,40 V (surtension)
    c.res(40.0, 7.5, "SENSE", "GND", "100k")
    c.res(36.0, 10.0, "VT", "SENSE_UV", "226k")                   # 0,3945 V × (1 + 226/100) = 1,29 V (sous-tension)
    c.res(40.0, 10.5, "SENSE_UV", "GND", "100k")
    c.res(44.5, 4.5, "ARM", "LED_OV", "1k")                       # LED alimentée par ARM, pas par VH (audit A-35)
    c.add("LED", LED, 44.5, 7.5, 0, "VREF out of range", {"2": "LED_OV", "1": "OE"})
    c.texte("RED = VREF out of 1.4-3.3 V", 40.0, 14.6, 0.55)
    dos(c, ["SCAN · TXS0108E × 2 (16 lines)", "Host: blueTag (stock), sits flat on ports A + B",
            "A side = target 1.4-3.3 V, VCCA ≤ VCCB", "VREF > 3.4 V or < 1.3 V: OE low, red LED",
            "TXS VCCA abs max 4.6 V: 5 V kills it", "blueTag: keep pin pulsing OFF",
            "Target pull-down ≥ 20 kΩ, pull-up ≥ 4.7 kΩ"],
        ["TARGET 1.4-3.3 V ONLY", "ARM after target boot"] + PROCEDURE)
    c.sauver(COULEURS["scan"])


def brique_power():
    """POWER (ADR-0027, ADR-0032) : USB-C puits 5 V -> TPS2553DBVR (DBV : IN 1, GND 2, EN 3, FAULT 4, ILIM 5, OUT 6) ->
    TLV767 DGN (OUT 1, FB 2, GND 4/6, EN 5, IN 8, pastille 9) ou 5V direct -> LM66100 (DCK : VIN 1, GND 2, CE 3, ST 5,
    VOUT 6) -> VT.
    Nomenclature : TPS2553DBVR exactement (pas la -1 ni le TPS25530-1, décharge de sortie 33 Ω ; SLVS841G §8.3.7).
    LM66100 (CE = VOUT) : ne bloque un retour qu'au-delà de IRCB = 0,5 A typ / 1 A max (SLVSEZ8A §6.5) — pas de promesse
    « no backfeed » pour une cible alimentée après la POWER ou OUT sur OFF (audit E-HP-15)."""
    c = Carte("br-power", 66.0, 54.0)
    contour(c, trous_cible(c) + [(3.0, 3.0)])
    titre(c, "POWER", "target supply · 1.8 / 2.5 / 3.3 / 5 V · 130 / 300 mA")
    # USB-C 6 broches « power only » (VBUS, GND, CC1, CC2) : soudable au fer (audit E-HP-23 ; ⚠ GCT USB4125, datasheet
    # non relevée dans le repo)
    usb = {"A9": "VBUS", "B9": "VBUS", "A12": "GND", "B12": "GND", "A5": "CC1", "B5": "CC2", "SH": "GND"}
    c.boite("J", "Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal", 0.5, 16.0, 270, "USB-C 5V", usb)
    c.texte("USB-C 5V IN", 6.0, 13.6, 0.7, gras=True)
    c.res(13.0, 15.0, "CC1", "GND", "5k1", rot=90)
    c.res(15.6, 15.0, "CC2", "GND", "5k1", rot=90)
    # VBUS : 4,7 µF en vrac (appel de courant USB, et oscillation d'un câble long sous l'abs. max 7 V du TPS2553,
    # SLVS841G §6.1, §9.2.3.1.1) + TVS 5 V unidirectionnel (⚠ référence à choisir : VRWM 5 V, VBR ≥ 6 V, écrêtage < 7 V)
    c.cap(13.5, 30.0, "VBUS", "4µ7", rot=90)
    c.add("D", SOD323, 13.5, 25.5, 90, "TVS 5V uni (SOD-323)", {"1": "VBUS", "2": "GND"})
    # TPS2553 + limite de courant (SLVS841G §8.5.1 éq. 1-3 ; calc/briques.py) : 210 kΩ -> 110/129/151 mA ;
    # cavalier 300mA : 210 k ∥ 154 k = 88,8 kΩ -> 264/299/339 mA (thermique du TLV767 en LDO, audit E-HP-14)
    c.add("U", SOT23_6, 21.0, 22.0, 0, "TPS2553DBVR", {"1": "VBUS", "2": "GND", "3": "EN", "4": "FLT", "5": "ILIM",
                                                      "6": "V5L"})
    c.cap(17.5, 22.0, "VBUS", "1µ", rot=90)
    c.res(21.0, 27.0, "ILIM", "GND", "210k")
    c.res(21.0, 29.6, "ILIM", "I300", "154k")
    c.add("JP", HDR.format(2), 19.5, 33.5, 90, "300mA", {"1": "I300", "2": "GND"})
    c.texte("jumper = 300 mA · open = 130 mA", 21.0, 37.0, 0.5)
    c.res(21.0, 16.0, "VBUS", "LED_F", "1k")
    c.add("LED", LED, 25.5, 16.0, 0, "FAULT", {"2": "LED_F", "1": "FLT"})
    c.texte("FAULT", 25.5, 13.8, 0.55)
    c.cap(26.0, 22.0, "V5L", "1µ", rot=90)
    # TLV767 réglable : VOUT = 0,8 × (1 + R1/R2) (SLVSE84D éq. 2). Défaut sûr (audit E-HP-13) : R1 = 124 kΩ et
    # R2 = 100 kΩ fixes -> 1,79 V sans cavalier ; le cavalier VSEL ajoute 140 kΩ (2,50 V) ou 66,5 kΩ (3,28 V) en parallèle
    # de R2. Barrette 1 × 3 à point commun (GND) au milieu : un seul cavalier possible. Diviseur ≥ 8 µA > 5 µA, sans CFF
    # (SLVSE84D §6.3 note 2).
    c.add("U", HVSSOP8, 33.0, 22.0, 0, "TLV767 adj", {"1": "VLDO", "2": "FB", "4": "GND", "5": "V5L", "6": "GND",
                                                      "8": "V5L", "9": "GND"})
    c.cap(37.5, 22.0, "VLDO", "2µ2", rot=90)                      # COUT 2,2 µF nominal (SLVSE84D §6.3, audit E-HP-16)
    c.res(33.0, 16.0, "FB", "GND", "100k")                        # R2 fixe
    c.res(30.5, 28.0, "FB", "VLDO", "124k", rot=90)               # R1 fixe
    c.res(33.1, 28.0, "FB", "VS_2.5", "140k", rot=90)
    c.res(35.7, 28.0, "FB", "VS_3.3", "66k5", rot=90)
    c.add("J", HDR.format(3), 33.1, 35.0, 90, "VSEL", {"1": "VS_2.5", "2": "GND", "3": "VS_3.3"})
    c.texte("VSEL open = 1.8 · 2.5 | 3.3", 33.0, 41.0, 0.55, gras=True)
    c.add("J", HDR.format(3), 42.0, 27.0, 0, "SRC", {"1": "VLDO", "2": "VIN66", "3": "V5L"})
    c.texte("SRC", 42.0, 24.6, 0.55, gras=True)
    c.texte("LDO", 44.0, 27.0, 0.5, just="g")
    c.texte("5V", 44.0, 32.1, 0.5, just="g")
    # LM66100 : CE relié à VOUT (SLVSEZ8A) : bloque une cible déjà alimentée à la mise en route seulement (voir docstring)
    c.add("U", SC70_6, 42.5, 20.0, 0, "LM66100", {"1": "VIN66", "2": "GND", "3": "VT", "5": "GND", "6": "VT"})
    c.cap(42.5, 16.5, "VT", "1µ")
    # interrupteur OUT : EG1224 coudé traversant au bord, comme ARM (ADR-0030 §6, manipulé souvent)
    c.add("SW", SW_ARM, 6.0, c.h - 8.5, 0, "OUT", {"1": "VBUS", "2": "EN", "3": "GND"})
    c.res(10.0, c.h - 13.5, "EN", "GND", "100k")
    c.res(21.0, c.h - 8.5, "V5L", "LED_O", "1k")
    c.add("LED", LED, 21.0, c.h - 5.0, 0, "OUT", {"2": "LED_O", "1": "GND"})
    c.texte("< OUT ON | OFF >", 10.0, c.h - 16.0, 0.8, gras=True)
    # TARGET IN et THRU : signaux traversants, VREF fourni
    ls_bus(c, c.w - 7.5, Y_CIBLE, "T", {n: f"T_S{n}" for n in range(1, 9)}, "TARGET IN")
    ls_bus(c, c.w - 7.5, Y_CIBLE + 24.0, "T", {n: f"T_S{n}" for n in range(1, 9)}, "TARGET THRU")
    c.add("J", HDR.format(2), c.w - 22.0, c.h - 5.0, 90, "VOUT", {"1": "VT", "2": "GND"})
    c.texte("VOUT GND", c.w - 20.7, c.h - 7.6, 0.5)
    dos(c, ["POWER · TPS2553DBVR + TLV767 + LM66100", "USB-C 5 V in · target VREF out on LS-bus 6/12",
            "VSEL open = 1.8 V · SRC 5V = bypass", "Limit 130 mA (300 mA with jumper)",
            "Reverse block only above ~0.5 A"],
        ["Target unpowered only (no backfeed guarantee)", "OUT OFF before plugging", "Target caps ≤ 200 µF"])
    c.sauver(COULEURS["power"], puissance=("VBUS", "V5L", "VLDO", "VIN66", "VT"))


def brique_rs232():
    """RS232 (ADR-0029, ADR-0036) : MAX3232E PW (C1+ 1, V+ 2, C1- 3, C2+ 4, C2- 5, V- 6, DOUT2 7, RIN2 8, ROUT2 9, DIN2 10,
    DIN1 11, ROUT1 12, RIN1 13, DOUT1 14, GND 15, VCC 16 — SLLS664E tab. 5-1). VCC = VREF HOST par ARM.
    Pompe pour VCC 3-5,5 V (hôte quelconque) : C1 = 100 nF, C2-C4 = 470 nF (SLLS664E tab. 9-1 ; C3 entre V+ et VCC) ;
    1 µF + 100 nF VCC-GND : ≥ 1 µF exigé en PW pour la tenue IEC 61000-4-2 (SLLS664E §6.3 note 1 ; audit E-RS-01).
    Barrette 1 × 5 aux niveaux RS-232 supprimée (piège pour un câble TTL, audit E-RS-02) : le DE-9 suffit."""
    c = Carte("br-rs232", 64.0, 58.0)
    contour(c, trous_cible(c))
    titre(c, "RS232", "±RS-232 console · MAX3232E · 250 kbit/s · host 3.3 V")
    ph = ls_bus(c, 7.0, 22.0, "H", {n: f"H_S{n}" for n in (5, 6, 7, 8)}, "HOST port A")
    etiquettes(c, ph, {5: "TX", 6: "RX", 7: "CTS", 8: "RTS"}, "H")
    for n in (5, 6, 7, 8):
        serie(c, 16.0, ph[n][1], f"H_S{n}", f"H_S{n}_R")
    c.add("U", TSSOP16, 30.0, 18.0, 0, "MAX3232E", {"1": "C1P", "2": "VP", "3": "C1N", "4": "C2P", "5": "C2N", "6": "VN",
                                                     "7": "RTS_O", "8": "CTS_I", "9": "H_S7_R", "10": "H_S8_R",
                                                     "11": "H_S5_R", "12": "H_S6_R", "13": "RX_I", "14": "TX_O",
                                                     "15": "GND", "16": "VA"})
    for i, (a, b, v) in enumerate((("C1P", "C1N", "100n"), ("C2P", "C2N", "470n"), ("VP", "VA", "470n"),
                                   ("VN", "GND", "470n"), ("VA", "GND", "100n"), ("VA", "GND", "1µ"))):
        c.add("C", C0805, 22.5 + 3.0 * i, 26.0, 90, v, {"1": a, "2": b})
    c.texte("pump C1 0.1 µF · C2-C4 0.47 µF · VCC 1 µF", 30.0, 30.0, 0.5)
    # ARM coupe VCC (≈ 8 mA, ⚠ estimé) : 10 Ω de source au lieu de 47 Ω pour garder VCC ≥ 3,0 V (SLLS664E §6.3,
    # audit E-RS-09) tout en limitant un éventuel court de l'inverseur
    armement(c, net_arme="VA", r_src="10")
    ancrage(c)
    # bord haut : DE-9 coudé, face vers le haut (ADR-0030 §4) ; DTE : 1 DCD, 2 RX, 3 TX, 4 DTR, 5 GND, 6 DSR, 7 RTS, 8 CTS
    c.boite("J", "Connector_Dsub:DSUB-9_Pins_Horizontal_P2.77x2.84mm_EdgePinOffset4.94mm_Housed_MountingHolesOffset4.94mm",
          c.w - 17.6, 7.5, 90, "DE-9 DTE", {"1": "DCD", "2": "RX_I", "3": "TX_O", "4": "DTR", "5": "GND", "6": "DSR",
                                             "7": "RTS_O", "8": "CTS_I", "SH": "GND"})
    # bouclages locaux, ouverts par défaut (audit E-RS-06) : RTS -> CTS, DTR -> DSR et DCD
    c.add("JP", HDR.format(2), 56.5, 41.6, 90, "LB RTS-CTS", {"1": "RTS_O", "2": "CTS_I"})
    c.add("JP", "Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Vertical", 56.5, 45.6, 0, "LB DTR-DSR-DCD",
          {"1": "DTR", "2": "DSR", "3": "DTR", "4": "DCD"})
    c.texte("LOOP RTS-CTS", 54.4, 41.6, 0.5, just="d")
    c.texte("LOOP DTR-DSR", 54.4, 45.6, 0.5, just="d")
    c.texte("LOOP DTR-DCD", 54.4, 48.1, 0.5, just="d")
    dos(c, ["RS232 · MAX3232E", "Host: same as UART brick, port A", "S5 TX  S6 RX  S7 CTS  S8 RTS",
            "No LS-bus on target side", "RS-232 out ±5.4 V, in ±25 V", "DTE · null-modem cable for DTE devices"],
        ["RS-232 pins: ±8 kV contact / ±15 kV air", "ARM OFF = chip unpowered",
         "1 ARM OFF · 2 Plug HOST", "3 Plug DE-9 · 4 ARMED"])
    c.sauver(COULEURS["rs232"])


PICO_GPIO = {  # broche physique du Pico -> GPIO (⚠ brochage relevé dans P0-11, datasheet du Pico absente)
    1: 0, 2: 1, 4: 2, 5: 3, 6: 4, 7: 5, 9: 6, 10: 7, 11: 8, 12: 9, 14: 10, 15: 11, 16: 12, 17: 13, 19: 14, 20: 15,
    21: 16, 22: 17, 24: 18, 25: 19, 26: 20, 27: 21, 29: 22, 31: 26, 32: 27, 34: 28}
PICO_GND = (3, 8, 13, 18, 23, 28, 33, 38)
PORTS = {"A": [0, 1, 2, 3, 4, 5, 6, 7], "B": [8, 9, 10, 11, 12, 13, 14, 15], "C": [16, 17, 18, 19, 20, 21, 22, 26]}


PORT_X0, PORT_Y1 = 14.0, 40.0          # pastille 1 de la prise du port A ; B et C à +22,86 et +45,72 mm (ADR-0030 §1)


def porte_pico():
    """HOST-PICO (ADR-0023 §2, ADR-0030 §1-2) : trois prises Pmod DROITES parallèles (A, B, C) à 22,86 mm, une prise
    d'ancrage 2 × 2 par port (masse, ANCRAGE_DY avant la broche 1), Pico sur supports à côté ; VREF = 3V3(OUT) 36.
    Les briques s'y tiennent debout, composants vers +X, bord ARM vers -Y (avant)."""
    c = Carte("br-host-pico", 96.0, 76.0)
    contour(c, [(3.0, 3.0), (c.w - 3.0, 3.0), (3.0, c.h - 3.0), (c.w - 3.0, c.h - 3.0)])
    titre(c, "HOST-PICO", "Pico carrier · standing bricks · A GP0-7 · B GP8-15 · C GP16-22,26")
    pads = {str(p): f"GP{g}" for p, g in PICO_GPIO.items()}
    for p in PICO_GND:
        pads[str(p)] = "GND"
    pads["36"] = "VH"
    pads["30"] = "RUN"
    c.add("U", "Module:RaspberryPi_Pico_Common_THT", 72.0, 9.0, 0, "Raspberry Pi Pico (sockets)", pads)
    for k, port in enumerate("ABC"):
        x = PORT_X0 + ENTRAXE_AB * k
        sig = {i + 1: f"GP{g}" for i, g in enumerate(PORTS[port])}
        c.add("J", PRISE_PMOD, x, PORT_Y1, 0, f"PORT {port}", bus_pads("VH", sig))
        c.add("J", PRISE_ANCRAGE, x, PORT_Y1 - ANCRAGE_DY, 0, f"ANCRAGE {port}",
              {"1": "GND", "2": "GND", "3": "GND", "4": "GND"})
        c.texte(f"PORT {port}", x - 1.3, PORT_Y1 + 16.4, 0.9, gras=True)
        c.texte("GP" + "-".join(str(g) for g in (PORTS[port][0], PORTS[port][-1])) if port != "C" else "GP16-22, 26",
                x - 1.3, PORT_Y1 + 18.4, 0.55)
        c.texte("pin 1", x + 3.2, PORT_Y1, 0.55)
        # 100 nF + 1 µF au ras des broches 6/12 (VREF) de chaque port : enfichage à chaud (audit E-HP-10, ADR-0031)
        c.cap(x + 3.5, PORT_Y1 + 11.4, "VH", "100n", rot=90)
        c.cap(x + 6.1, PORT_Y1 + 11.4, "VH", "1µ", rot=90)
    c.texte("bricks stand here · ARM side ↑", PORT_X0 + 21.0, 8.0, 0.6)
    # cavaliers blueTag : 1 kΩ en série, un firmware qui pilote GP26-28 à 1 n'est plus en court franc (3,3 mA ;
    # pull-up interne 50-80 kΩ -> < 0,07 V, un « 0 » franc ; audit E-HP-09, ADR-0031)
    for i, g in enumerate((26, 27, 28)):
        c.res(66.0 + 4.2 * i, c.h - 14.0, f"GP{g}", f"BT{g}_R", "1k", rot=90)
        c.add("JP", HDR.format(2), 66.0 + 4.2 * i, c.h - 9.0, 0, f"BT{g}", {"1": f"BT{g}_R", "2": "GND"})
    c.texte("blueTag: GP26 27 28 → 1k → GND", 70.2, c.h - 2.0, 0.5)
    c.add("SW", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", 85.0, c.h - 8.0, 0, "RESET", {"1": "RUN", "2": "GND"})
    c.texte("RESET", 85.0, c.h - 2.0, 0.7, gras=True)
    c.cap(62.0, c.h - 14.0, "VH", "10µ")
    dos(c, ["HOST-PICO · Raspberry Pi Pico / Pico 2 carrier", "Port A: GP0-GP7 · Port B: GP8-GP15", "Port C: GP16-GP22, GP26",
            "Pins 6/12 = 3V3(OUT) · 5/11 = GND", "Ports 22.86 mm apart · 2×2 GND anchor per port"],
        ["Bricks stand up · the anchor keys them", "Host side is all 3.3 V"])
    c.sauver(COULEURS["host-pico"])


def chevauchements(nom):
    """Contrôle de placement : paires d'empreintes dont les courtyards se recouvrent (aide au réglage des coordonnées)."""
    b = pcbnew.LoadBoard(str(ICI / f"br-{nom}.kicad_pcb"))
    boites = []
    for f in b.GetFootprints():
        try:
            bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
            if bb.GetWidth() == 0:
                bb = f.GetCourtyard(pcbnew.B_CrtYd).BBox()
        except Exception:
            continue
        if bb.GetWidth() > 0:
            boites.append((f.GetReference(), f.GetValue(), bb))
    n = 0
    for i in range(len(boites)):
        for j in range(i + 1, len(boites)):
            if boites[i][2].Intersects(boites[j][2]):
                n += 1
                print(f"  ⚠ chevauchement {boites[i][0]} ({boites[i][1]}) / {boites[j][0]} ({boites[j][1]})")
    bord = b.GetBoardEdgesBoundingBox()
    return n


COULEURS = {"host-pico": "Matte Black", "swd": "Green", "uart": "Blue", "spi": "Purple", "jtag": "Red", "i2c": "Black",
            "sonde": "White", "scan": "Yellow", "power": "Red/Orange", "rs232": "Light Blue"}
SERIGRAPHIE.update({"Yellow": "Black"})

BRIQUES = {
    "host-pico": porte_pico,
    "swd": brique_swd,
    "uart": lambda: brique_txu_simple(
        "uart", "TXU0204", "UART", "crossed serial · port A (uart1) or B (uart0) · target 1.1-5.5 V any order", "A/B",
        [5, 6, 7, 8],
        {1: "H_S5_R", 2: "H_S8_R", 3: "H_S6_R", 4: "H_S7_R"},      # voies 1-2 A -> B (TX, RTS), 3-4 B -> A (RX, CTS)
        {1: "T_S5_R", 2: "T_S8_R", 3: "T_S6_R", 4: "T_S7_R"},
        [5, 6, 7, 8], {5: "TX", 6: "RX", 7: "CTS", 8: "RTS"}, {5: "TX", 6: "RX", 7: "CTS", 8: "RTS"}, extra_uart,
        ["UART · TXU0204 (2 + 2)", "Port A: debugprobe / uart-bridge (uart1)", "Port B: dirtyJtag UART0 (GP12/13)",
         "S5 TX → S6 RX ← S7 CTS ← S8 RTS →"]),
    "spi": lambda: brique_txu_simple(
        "spi", "TXU0304", "SPI", "SPI flash · pico-serprog pinout · target 1.1-5.5 V any order", "A",
        [2, 3, 4, 5],
        {1: "H_S3_R", 2: "H_S4_R", 3: "H_S2_R", 4: "H_S5_R"},      # voies 1-3 A -> B (SCK, MOSI, CS), 4 B -> A (MISO)
        {1: "T_S3_R", 2: "T_S4_R", 3: "T_S2_R", 4: "T_S5_R"},
        [2, 3, 4, 5], {2: "CS", 3: "SCK", 4: "MOSI", 5: "MISO"}, {2: "CS", 3: "SCK", 4: "MOSI", 5: "MISO"}, extra_spi,
        ["SPI · TXU0304 (3 + 1)", "Host: pico-serprog (stock), port A", "S2 CS  S3 SCK  S4 MOSI → · S5 MISO ←",
         "Flash alone: POWER brick on TARGET LS-bus", "spispeed ≤4M @1.2V · 8M @1.8V · 12M @3.3V"]),
    "jtag": brique_jtag,
    "i2c": brique_i2c,
    "sonde": brique_sonde,
    "scan": brique_scan,
    "power": brique_power,
    "rs232": brique_rs232,
}


def main():
    choix = os.environ.get("BRIQUES", " ".join(BRIQUES)).split()
    total = 0
    for nom in choix:
        BRIQUES[nom]()
        total += chevauchements(nom)
    print(f"placement : {total} chevauchement(s) de courtyard")


if __name__ == "__main__":
    main()
