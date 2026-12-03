#!/usr/bin/env python3
"""Vérifie que les PCB générés respectent le plan v0.3 (docs/plan-briques.md §2-3, ADR-0031 à ADR-0037), broche par
broche, et la géométrie des briques debout (ADR-0030).

Usage : appelé par generer.sh. Lit br-*.kicad_pcb avec pcbnew. Les attentes ci-dessous sont recopiées du plan et des
tableaux « Pin Functions » des datasheets, indépendamment de generer.py :
  TXU0204 SCES936A tab. 6-1 : A1,A2 (2,3) entrées · A3,A4 (4,5) sorties · B4,B3 (10,11) entrées · B2,B1 (12,13) sorties
  TXU0304 SCES935A tab. 6-1 : A1-A3 (2-4) entrées · A4 (5) sortie · B4 (10) entrée · B3-B1 (11-13) sorties
  TXU0104 SCES937B          : A1-A4 (2-5) entrées · B4-B1 (10-13) sorties
  voie k : A = broche 1+k, B = broche 14-k ; VCCA 1, GND 7, OE 8, VCCB 14
  TXS0108E SCES642L tab. 4-1 : A1-A8 = 1,3,4,5,6,7,8,9 · B1-B8 = 20,18,17,16,15,14,13,12 · VCCA 2, OE 10, GND 11, VCCB 19
  SN74LXC1T45 SCES934A tab. 5-1 : VCCA 1, GND 2, A 3, B 4, DIR 5, VCCB 6
  SN74LVC1G04 / 1G07 : A 2, GND 3, Y 4, VCC 5
  SN74LVC2G07 SCES308M tab. 4-1 (DBV/DCK) : 1A 1, GND 2, 2A 3, 2Y 4, VCC 5, 1Y 6
  TPS3700 SBVS187G (DDC) : OUTA 1, GND 2, INA+ 3, INB- 4, VDD 5, OUTB 6
  TPS2553 SLVS841G (DBV) : IN 1, GND 2, EN 3, FAULT 4, ILIM 5, OUT 6
  TCA9517 SCPS242D tab. 6-1 : VCCA 1, SCLA 2, SDAA 3, GND 4, EN 5, SDAB 6, SCLB 7, VCCB 8
  MAX3232E SLLS664E tab. 5-1 : DOUT2 7, RIN2 8, ROUT2 9, DIN2 10, DIN1 11, ROUT1 12, RIN1 13, DOUT1 14, GND 15, VCC 16
LS-bus (ADR-0023) : Pmod 1-4 = S1-S4, 5/11 = GND, 6/12 = VREF, 7-10 = S5-S8 ; pastille KiCad = 2k-1 (k ≤ 6) ou 2(k-6).
Règles v0.3 (ADR-0031) : 180 Ω côté hôte, 220 Ω côté cible (briques à TXU) ; tirage explicite de toute entrée de
commande et de toute ligne active-bas vers son état inactif ; LS-bus TARGET à détrompeur ; Cortex 10 sans pastille 7 ;
47 Ω de source sur l'inverseur ARM ; PROBE sans ARM ni LED (ADR-0034).
Sortie : une ligne par contrôle, code de retour 1 si un contrôle échoue.
"""
import os
import sys
from pathlib import Path

import pcbnew

ICI = Path(__file__).resolve().parent
echecs = 0


def ok(cond, msg):
    global echecs
    if not cond:
        echecs += 1
    print(f"  {'✅' if cond else '❌'} {msg}")


def pad_de_s(n):
    k = n if n <= 4 else n + 2
    return str(2 * k - 1) if k <= 6 else str(2 * (k - 6))


class Pcb:
    def __init__(self, nom):
        self.b = pcbnew.LoadBoard(str(ICI / f"br-{nom}.kicad_pcb"))
        self.fp = []
        for f in self.b.GetFootprints():
            self.fp.append((f.GetReference(), f.GetValue(),
                            {p.GetNumber(): p.GetNetname() for p in f.Pads() if p.GetNumber()}))

    def par_valeur(self, v):
        return [d for _, val, d in self.fp if val == v]

    def un(self, v):
        l = self.par_valeur(v)
        return l[0] if len(l) == 1 else None

    def autre_bout(self, net, valeur="180"):
        """Net à l'autre bout d'une résistance de cette valeur reliée à net (None si 0 ou plusieurs)."""
        r = [d for _, val, d in self.fp if val == valeur and net in d.values() and len(set(d.values())) == 2]
        if len(r) != 1:
            return None
        return [n for n in r[0].values() if n != net][0]

    def resistance(self, a, b, valeur):
        return any(val == valeur and set(d.values()) == {a, b} for _, val, d in self.fp)

    def bus(self, titre):
        return self.un(titre)

    def nets(self):
        return {n for _, _, d in self.fp for n in d.values()}


def verif_bus(p, titre, vref, attendus):
    """attendus : {n: net de la pastille Sn} ; les Sn absents doivent être libres."""
    d = p.bus(titre)
    if d is None:
        ok(False, f"{titre} : introuvable ou en double")
        return {}
    alim = d.get("9") == d.get("10") == "GND" and d.get("11") == d.get("12") == vref
    # Pmod 5 -> pastille 9, Pmod 11 -> 10, Pmod 6 -> 11, Pmod 12 -> 12
    sig = {n: d.get(pad_de_s(n), "") for n in range(1, 9)}
    faux = {n: (sig[n], attendus.get(n, "")) for n in range(1, 9) if (sig[n] or "") != (attendus.get(n, "") or "")}
    ok(alim and not faux, f"{titre} : GND 5/11, VREF 6/12 = {vref}, S1-S8 conformes" + (f" — écarts {faux}" if faux else ""))
    return sig


def broche(puce, net):
    return [int(k) for k, v in puce.items() if v == net]


R_H, R_T = "180", "220"     # ADR-0031 : 180 Ω côté hôte, 220 Ω côté cible (briques à TXU)
LED_ARMED = "ARMED red"     # ADR-0031 : LED rouge spécifiée


def verif_voie_txu(p, puce, nom_puce, n, sens, hote_a=True, h_net=None, t_net=None, r_t=R_T):
    """Sn : pastille HOST -> 180 Ω -> broche du TXU ; broche opposée de la même voie -> r_t -> pastille TARGET."""
    h = h_net or p.autre_bout(f"H_S{n}", R_H)
    t = t_net or p.autre_bout(f"T_S{n}", r_t)
    bh, bt = broche(puce, h) if h else [], broche(puce, t) if t else []
    if len(bh) != 1 or len(bt) != 1:
        ok(False, f"S{n} {sens} : chaîne {R_H} Ω -> {nom_puce} -> {r_t} Ω introuvable (H {h} {bh}, T {t} {bt})")
        return
    a, b = (bh[0], bt[0]) if hote_a else (bt[0], bh[0])
    entrees_a = {"TXU0204": {2, 3}, "TXU0304": {2, 3, 4}, "TXU0104": {2, 3, 4, 5}}[nom_puce]
    entrees_b = {"TXU0204": {10, 11}, "TXU0304": {10}, "TXU0104": set()}[nom_puce]
    if (sens == "->") == hote_a:      # source côté A
        bon = a in entrees_a and b not in entrees_b and 10 <= b <= 13
    else:                              # source côté B
        bon = b in entrees_b and a not in entrees_a and 2 <= a <= 5
    ok(bon and a + b == 15, f"S{n} {sens} : {nom_puce} A{a - 1} (broche {a}) / B (broche {b}), même voie, sens correct,"
       f" {R_H} Ω hôte / {r_t} Ω cible")


def verif_alim_txu(p, puce, nom, vcca, vccb, oe="OE"):
    ok(puce["1"] == vcca and puce["14"] == vccb and puce["7"] == "GND" and puce["8"] == oe,
       f"{nom} : VCCA = {vcca}, VCCB = {vccb}, OE = {oe}")


def verif_arm(p, net="OE", source="VH", r_src="47"):
    """ARM : commun 2 = net armé, 1 = ARM_SRC (source par r_src : protège l'hôte si l'EG1224 ferme avant d'ouvrir),
    3 = masse ; 100 kΩ au repos ; LED ARMED rouge (ADR-0031)."""
    sw = p.un("ARM")
    ok(sw is not None and sw.get("2") == net and sw.get("1") == "ARM_SRC" and sw.get("3") == "GND"
       and p.resistance(source, "ARM_SRC", r_src),
       f"ARM : commun = {net}, ARMED = {source} par {r_src} Ω, OFF = masse")
    ok(p.resistance(net, "GND", "100k") or net == "ARM", f"{net} : 100 kΩ à la masse")
    led = p.un(LED_ARMED)
    ok(led is not None, "LED ARMED rouge présente")


def verif_cortex(p, attendu):
    d = p.un("CORTEX 10") or {}
    faux = {k: (d.get(k), v) for k, v in attendu.items() if d.get(k) != v}
    ok(not faux, "Cortex 10 conforme au plan" + (f" — écarts {faux}" if faux else ""))
    ok(d and "7" not in d, "Cortex 10 : pastille 7 (KEY) supprimée (détrompage, ADR-0031)")


def tirage(p, net, vers, valeur, pourquoi):
    ok(net is not None and p.resistance(net, vers, valeur), f"tirage par défaut : {net} -> {valeur} -> {vers} ({pourquoi})")


def v_swd():
    p = Pcb("swd")
    verif_bus(p, "LS-BUS HOST port A", "VH", {n: f"H_S{n}" for n in range(1, 9)})
    verif_bus(p, "LS-BUS TARGET", "VT", {2: "T_S2", 3: "T_S3", 5: "T_S5", 6: "T_S6", 7: "T_S7", 8: "T_S8"})
    u = p.un("TXU0204")
    verif_alim_txu(p, u, "TXU0204", "VH", "VT")
    for n, s in ((2, "->"), (5, "->"), (6, "<-"), (8, "<-")):
        verif_voie_txu(p, u, "TXU0204", n, s)
    lxc = p.un("SN74LXC1T45")
    noeud = p.autre_bout("H_S3", R_H)
    ok(noeud is not None and noeud == p.autre_bout("H_S4", R_H) and lxc["3"] == noeud,
       "S3 SWDIO et S4 SWDI : chacun par 180 Ω sur le côté A du LXC1T45")
    ok(lxc["1"] == "VH" and lxc["6"] == "VT" and lxc["2"] == "GND" and p.autre_bout(lxc["4"], R_T) == "T_S3",
       "LXC1T45 : VCCA = VH, VCCB = VT, B -> 220 Ω -> TARGET S3")
    inv = p.un("SN74LVC1G04")
    ok(inv["2"] == p.autre_bout("H_S1", R_H) and inv["4"] == lxc["5"] and inv["5"] == "OE",
       "SWDIOEN (S1) -> 180 Ω -> 1G04 -> DIR ; 1G04 alimenté par OE")
    tirage(p, p.autre_bout("H_S1", R_H), "VH", "10k", "SWDIOEN, ≥ 2,75 V contre le pull-down du RP2040, E-SWD-02")
    tirage(p, lxc["5"], "GND", "100k", "DIR = cible -> outil sur ARM OFF, E-SWD-03")
    od = p.un("SN74LVC1G07")
    ok(od["2"] == p.autre_bout("H_S7", R_H) and p.autre_bout(od["4"], R_T) == "T_S7" and od["5"] == "OE",
       "nRESET (S7) -> 1G07 drain ouvert -> 220 Ω -> TARGET S7 ; 1G07 alimenté par OE")
    tirage(p, od["2"], "VH", "10k", "entrée du 1G07 : nRESET relâché sans debugprobe, E-SWD-01")
    tirage(p, "T_S6", "VT", "100k", "RX : pas de BREAK si la TX cible est en Hi-Z, E-UART-01")
    ok(len([1 for _, v, d in p.fp if v == "100n" and "OE" in d.values()]) >= 2, "OE : un 100 nF au 1G04 et un au 1G07")
    verif_arm(p)
    verif_cortex(p, {"1": "VT", "2": "T_S3", "4": "T_S2", "6": "T_S8", "10": "T_S7", "3": "GND", "5": "GND", "9": "GND"})
    ua = p.un("UART") or {}
    ok(ua == {"1": "VT", "2": "T_S5", "3": "T_S6", "4": "GND"}, "UART cible : VREF, TX, RX, GND")


def v_txu_simple(nom, puce_nom, port, voies, connecteur):
    p = Pcb(nom)
    hs = [n for n, _ in voies]
    verif_bus(p, f"LS-BUS HOST port {port}", "VH", {n: f"H_S{n}" for n in hs})
    verif_bus(p, "LS-BUS TARGET", "VT", {n: f"T_S{n}" for n in hs})
    u = p.un(puce_nom)
    verif_alim_txu(p, u, puce_nom, "VH", "VT")
    for n, s in voies:
        verif_voie_txu(p, u, puce_nom, n, s)
    verif_arm(p)
    titre, attendu = connecteur
    d = p.un(titre) or {}
    faux = {k: (d.get(k), v) for k, v in attendu.items() if d.get(k) != v}
    ok(not faux, f"connecteur {titre} conforme au plan" + (f" — écarts {faux}" if faux else ""))
    return p


def v_uart():
    p = v_txu_simple("uart", "TXU0204", "A/B", [(5, "->"), (6, "<-"), (7, "<-"), (8, "->")],
                     ("FTDI", {"1": "GND", "2": "T_S7", "3": "VT", "4": "T_S5", "5": "T_S6", "6": "T_S8"}))
    tirage(p, "T_S6", "VT", "100k", "RX : pas de BREAK si la TX cible est en Hi-Z, E-UART-01")
    ok(not any(v == "100k" and set(d.values()) == {"T_S7", "VT"} for _, v, d in p.fp),
       "CTS sans pull-up (pull-down interne = « prêt », compatible HWFC)")


def v_spi():
    p = v_txu_simple("spi", "TXU0304", "A", [(2, "->"), (3, "->"), (4, "->"), (5, "<-")],
                     ("SOIC-8", {"1": "T_S2", "2": "VT", "3": "T_S5", "4": "HOLD", "5": "WP", "6": "T_S3", "7": "GND",
                                 "8": "T_S4"}))
    ok(p.resistance("WP", "VT", "10k") and p.resistance("HOLD", "VT", "10k"), "/WP et /HOLD tirés à VCC par 10 kΩ")
    tirage(p, "T_S2", "VT", "10k", "/CS : flash désélectionnée pendant le reset du Pico et sur ARM OFF, E-SPI-02")


def v_jtag():
    p = Pcb("jtag")
    verif_bus(p, "LS-BUS HOST port C", "VH", {n: f"H_S{n}" for n in range(1, 7)})
    verif_bus(p, "LS-BUS TARGET", "VT", {n: f"T_S{n}" for n in range(1, 7)})
    u = p.un("TXU0304")
    verif_alim_txu(p, u, "TXU0304", "VH", "VT")
    for n, s in ((1, "->"), (3, "->"), (4, "->"), (2, "<-")):
        verif_voie_txu(p, u, "TXU0304", n, s)
    ok(not p.par_valeur("SN74LVC1G07"), "plus de SN74LVC1G07 (remplacés par un SN74LVC2G07, ADR-0037)")
    od = p.un("SN74LVC2G07") or {}
    ok(od.get("2") == "GND" and od.get("5") == "OE", "SN74LVC2G07 : GND 2, VCC 5 = OE (SCES308M tab. 4-1)")
    ok(od.get("1") == p.autre_bout("H_S5", R_H) and p.autre_bout(od.get("6"), R_T) == "T_S5",
       "S5 nRESET : 180 Ω -> 1A (1) -> 1Y (6) drain ouvert -> 220 Ω -> TARGET S5")
    jp = p.un("nTRST EN") or {}
    t6 = p.autre_bout("T_S6", R_T)
    ok(od.get("3") == p.autre_bout("H_S6", R_H) and set(jp.values()) == {od.get("4"), t6} and od.get("4") != t6,
       "S6 nTRST : 180 Ω -> 2A (3) -> 2Y (4) -> cavalier « nTRST EN » -> 220 Ω -> TARGET S6 (E-JTAG-01)")
    ok(any(v == "100n" and set(d.values()) == {"OE", "GND"} for _, v, d in p.fp), "100 nF sur OE (2G07)")
    tirage(p, od.get("1"), "VH", "10k", "nRESET relâché pendant le reset du Pico, E-JTAG-02")
    tirage(p, od.get("3"), "VH", "10k", "nTRST relâché pendant le reset du Pico")
    verif_arm(p)
    verif_cortex(p, {"1": "VT", "2": "T_S4", "4": "T_S3", "6": "T_S2", "8": "T_S1", "10": "T_S5", "3": "GND", "5": "GND",
                     "9": "GND"})


def v_i2c():
    p = Pcb("i2c")
    verif_bus(p, "LS-BUS HOST port A", "VH", {3: "H_S3", 4: "H_S4"})
    verif_bus(p, "LS-BUS TARGET", "VT", {3: "T_S3", 4: "T_S4"})
    u = p.un("TCA9517")
    ok(u["1"] == "VT" and u["8"] == "VH" and u["4"] == "GND" and u["5"] == "OE", "TCA9517 : VCCA = cible, VCCB = outil, EN = OE")
    ok(u["6"] == p.autre_bout("H_S3", R_H) and u["7"] == p.autre_bout("H_S4", R_H), "côté B : SDAB = S3, SCLB = S4 (HOST, 180 Ω)")
    ok(u["3"] == "T_S3" and u["2"] == "T_S4", "côté A : SDAA = S3, SCLA = S4 en direct, 0 Ω côté cible (ADR-0035, E-I2C-01)")
    ok(not any(v in (R_H, R_T) and ("T_S3" in d.values() or "T_S4" in d.values()) for _, v, d in p.fp),
       "aucune résistance série côté cible")
    ok(p.resistance(u["6"], "VH", "4k7") and p.resistance(u["7"], "VH", "4k7"), "pull-ups 4,7 kΩ côté outil (E-I2C-03)")
    jp = p.un("PU TARGET") or {}
    ok(p.resistance("T_S3", "PU_T", "4k7") and p.resistance("T_S4", "PU_T", "4k7") and set(jp.values()) == {"PU_T", "VT"},
       "pull-ups 4,7 kΩ côté cible sur cavalier vers VT")
    qj, d = p.un("QWIIC 3V3") or {}, p.un("BAT54WS") or {}
    ok(set(qj.values()) == {"VH", "QW_3V3"} and d.get("2") == "QW_3V3" and d.get("1") == "VT",
       "QWIIC 3V3 : VH -> cavalier -> BAT54 (anode) -> VT (cathode), ouvert par défaut (E-I2C-02)")
    verif_arm(p)
    q = p.un("QWIIC") or {}
    ok(q.get("1") == "GND" and q.get("2") == "VT" and q.get("3") == "T_S3" and q.get("4") == "T_S4", "Qwiic : GND, V, SDA, SCL")


def v_sonde():
    p = Pcb("sonde")
    verif_bus(p, "LS-BUS HOST port B/C", "VH", {n: f"H_S{n}" for n in range(1, 9)})
    for t in ("LS-BUS TARGET IN", "LS-BUS TARGET THRU"):
        verif_bus(p, t, "VT", {n: f"T_S{n}" for n in range(1, 9)})
    puces = p.par_valeur("TXU0104")
    ok(len(puces) == 2 and all(u["1"] == "VT" and u["14"] == "VH" and u["8"] == "VH" for u in puces),
       "2 × TXU0104 : VCCA = cible, VCCB = outil, OE = VH en permanence (ADR-0034)")
    for n in range(1, 9):
        h, t = p.autre_bout(f"H_S{n}", R_H), p.autre_bout(f"T_S{n}", "180")
        bons = [u for u in puces if broche(u, t) and broche(u, h) and 2 <= broche(u, t)[0] <= 5
                and broche(u, t)[0] + broche(u, h)[0] == 15]
        ok(len(bons) == 1, f"S{n} <- : entrée A côté cible (180 Ω, pointe de sonde), sortie B côté outil, même voie")
    ok(p.un("ARM") is None and not [1 for _, v, _ in p.fp if v.startswith("ARMED")] and "OE" not in p.nets(),
       "PROBE sans ARM ni LED ni net OE (ADR-0034)")


TXS_A = [1, 3, 4, 5, 6, 7, 8, 9]
TXS_B = [20, 18, 17, 16, 15, 14, 13, 12]


def v_scan():
    p = Pcb("scan")
    puces = p.par_valeur("TXS0108E")
    ok(len(puces) == 2 and all(u["2"] == "VT" and u["19"] == "VH" and u["10"] == "OE" and u["11"] == "GND" for u in puces),
       "2 × TXS0108E : VCCA = cible, VCCB = outil, OE, GND")
    for port, pre_h, pre_t, titre_t in (("A", "HA", "TA", "LS-BUS TARGET 1-8"), ("B", "HB", "TB", "LS-BUS TARGET 9-16")):
        verif_bus(p, f"LS-BUS HOST port {port}", "VH", {n: f"{pre_h}_S{n}" for n in range(1, 9)})
        verif_bus(p, titre_t, "VT", {n: f"{pre_t}_S{n}" for n in range(1, 9)})
        for n in range(1, 9):
            t = p.autre_bout(f"{pre_t}_S{n}")
            bons = [u for u in puces if u.get(str(TXS_B[n - 1])) == f"{pre_h}_S{n}" and u.get(str(TXS_A[n - 1])) == t]
            ok(len(bons) == 1, f"port {port} S{n} : HOST direct sur B{n}, A{n} -> 180 Ω -> TARGET")
    tps = p.un("TPS3700") or {}
    vit_p, vit_n = 0.400, 0.3945       # SBVS187G §6.5
    ok(tps.get("5") == "VH" and tps.get("6") == "OE" and tps.get("4") == "SENSE" and p.resistance("VT", "SENSE", "750k")
       and p.resistance("SENSE", "GND", "100k"), f"TPS3700 OUTB : VREF > {vit_p * 8.5:.2f} V (750 k / 100 k) -> OE bas (ADR-0033)")
    ok(tps.get("1") == "OE" and tps.get("3") == "SENSE_UV" and p.resistance("VT", "SENSE_UV", "226k")
       and p.resistance("SENSE_UV", "GND", "100k"),
       f"TPS3700 OUTA : VREF < {vit_n * 3.26:.2f} V (226 k / 100 k, VREF absent) -> OE bas (E-SCAN-06)")
    sw = p.un("ARM")
    ok(sw and sw["1"] == "ARM_SRC" and sw["2"] == "ARM" and p.resistance("VH", "ARM_SRC", "47")
       and p.resistance("ARM", "OE", "10k") and p.resistance("OE", "GND", "100k"),
       "ARM (47 Ω de source) -> 10 kΩ -> OE (le TPS3700 peut le tirer bas), 100 kΩ à la masse")
    ok(p.un(LED_ARMED) is not None, "LED ARMED rouge présente")
    led = p.un("VREF out of range")
    ok(led and led["1"] == "OE" and p.resistance("ARM", led["2"], "1k") and not p.resistance("VH", led["2"], "1k"),
       "LED VREF hors plage : ARM -> 1 kΩ -> LED -> OE (sur OFF, pas de courant qui relève OE ; audit A-35)")


def par(a, b):
    return a * b / (a + b)


def v_power():
    p = Pcb("power")
    tps, ldo, lm = p.un("TPS2553DBVR"), p.un("TLV767 adj"), p.un("LM66100")
    ok(tps is not None and tps["1"] == "VBUS" and tps["6"] == "V5L" and tps["3"] == "EN" and tps["5"] == "ILIM",
       "TPS2553DBVR : IN = VBUS USB, OUT = 5 V limité, EN = OUT, ILIM")
    ok(p.resistance("ILIM", "GND", "210k"), "RILIM 210 kΩ -> 110/129/151 mA (SLVS841G §8.5.1)")
    jp = p.un("300mA") or {}
    ok(p.resistance("ILIM", "I300", "154k") and set(jp.values()) == {"I300", "GND"},
       "cavalier 300mA : 210 k ∥ 154 k = 88,8 kΩ -> 264/299/339 mA (E-HP-14)")
    ok(ldo["8"] == "V5L" and ldo["5"] == "V5L" and ldo["1"] == "VLDO" and ldo["2"] == "FB", "TLV767 : IN, EN = 5 V limité ; OUT, FB")
    # VSEL à défaut sûr (E-HP-13) : R1 fixe FB -> VLDO, R2 fixe FB -> GND, cavalier = résistance en parallèle de R2
    r_fb_vldo = [v for _, v, d in p.fp if set(d.values()) == {"FB", "VLDO"}]
    ok(r_fb_vldo == ["124k"] and p.resistance("FB", "GND", "100k"),
       "VSEL : R1 = 124 kΩ fixe (FB -> VLDO), R2 = 100 kΩ fixe : sans cavalier, 1,8 V (défaut sûr)")
    vs = p.un("VSEL") or {}
    ok(vs.get("2") == "GND" and vs.get("1") == "VS_2.5" and vs.get("3") == "VS_3.3"
       and p.resistance("FB", "VS_2.5", "140k") and p.resistance("FB", "VS_3.3", "66k5"),
       "VSEL : barrette 1 × 3, GND au milieu (un seul cavalier), 140 kΩ (2.5) et 66,5 kΩ (3.3) en parallèle de R2")
    for nom, r2, cible in (("ouvert", 100.0, 1.8), ("2.5", par(100.0, 140.0), 2.5), ("3.3", par(100.0, 66.5), 3.3)):
        v = 0.8 * (1 + 124.0 / r2)
        ok(abs(v - cible) / cible < 0.02, f"VSEL {nom} : {v:.3f} V (±2 % de {cible} V, SLVSE84D éq. 2)")
    ok(any(v == "2µ2" and set(d.values()) == {"VLDO", "GND"} for _, v, d in p.fp), "COUT TLV767 = 2,2 µF (E-HP-16)")
    ok(any(v == "4µ7" and set(d.values()) == {"VBUS", "GND"} for _, v, d in p.fp)
       and any(v.startswith("TVS") and d.get("1") == "VBUS" and d.get("2") == "GND" for _, v, d in p.fp),
       "VBUS : 4,7 µF + TVS 5 V unidirectionnel (cathode sur VBUS) (E-HP-17)")
    sw = ([d for d in p.par_valeur("OUT") if "EN" in d.values()] or [{}])[0]
    ok(sw.get("1") == "VBUS" and sw.get("2") == "EN" and sw.get("3") == "GND", "interrupteur OUT : EN du TPS2553")
    src = p.un("SRC") or {}
    ok(src == {"1": "VLDO", "2": "VIN66", "3": "V5L"}, "SRC : LDO / LM66100 / 5 V")
    ok(lm["1"] == "VIN66" and lm["6"] == "VT" and lm["3"] == "VT", "LM66100 : CE relié à VOUT = VREF cible")
    for t in ("LS-BUS TARGET IN", "LS-BUS TARGET THRU"):
        verif_bus(p, t, "VT", {n: f"T_S{n}" for n in range(1, 9)})
    u = p.un("USB-C 5V") or {}
    ok(u.get("A9") == "VBUS" and u.get("B9") == "VBUS" and u.get("A5") == "CC1" and u.get("B5") == "CC2"
       and len([k for k in u if k[:1] in "AB"]) == 6 and p.resistance("CC1", "GND", "5k1") and p.resistance("CC2", "GND", "5k1"),
       "USB-C 6 broches power only : VBUS, CC1/CC2 à la masse par 5,1 kΩ (E-HP-23)")


def v_rs232():
    p = Pcb("rs232")
    verif_bus(p, "LS-BUS HOST port A", "VH", {n: f"H_S{n}" for n in (5, 6, 7, 8)})
    m = p.un("MAX3232E")
    ok(m["11"] == p.autre_bout("H_S5") and m["12"] == p.autre_bout("H_S6") and m["9"] == p.autre_bout("H_S7")
       and m["10"] == p.autre_bout("H_S8"), "S5 TX -> DIN1, S6 RX <- ROUT1, S7 CTS <- ROUT2, S8 RTS -> DIN2 (180 Ω)")
    ok(m["16"] == "VA" and m["15"] == "GND", "MAX3232E : VCC = net armé")
    caps = [(v, set(d.values())) for _, v, d in p.fp if _.startswith("C")]
    attendu = [("100n", {"C1P", "C1N"}), ("470n", {"C2P", "C2N"}), ("470n", {"VP", "VA"}), ("470n", {"VN", "GND"}),
               ("100n", {"VA", "GND"}), ("1µ", {"VA", "GND"})]
    manque = [a for a in attendu if a not in caps]
    ok(not manque, "pompe 3-5,5 V : C1 100 nF, C2-C4 470 nF ; VCC 100 nF + 1 µF (SLLS664E tab. 9-1, §6.3 note 1)"
       + (f" — manque {manque}" if manque else ""))
    verif_arm(p, net="VA", r_src="10")
    d = p.un("DE-9 DTE") or {}
    ok(d.get("2") == m["13"] and d.get("3") == m["14"] and d.get("7") == m["7"] and d.get("8") == m["8"] and d.get("5") == "GND",
       "DE-9 DTE : RX 2 = RIN1, TX 3 = DOUT1, RTS 7 = DOUT2, CTS 8 = RIN2, GND 5")
    lb1, lb2 = p.un("LB RTS-CTS") or {}, p.un("LB DTR-DSR-DCD") or {}
    ok(set(lb1.values()) == {d.get("7"), d.get("8")} and set(lb2.values()) == {d.get("4"), d.get("6"), d.get("1")}
       and None not in lb2.values(), "bouclages ouverts : RTS 7 ↔ CTS 8, DTR 4 ↔ DSR 6 / DCD 1 (E-RS-06)")
    ok(not [1 for _, v, _ in p.fp if v.startswith("LS-BUS TARGET")], "pas de LS-bus côté cible")
    ok(p.un("RS232") is None, "barrette 1 × 5 aux niveaux RS-232 supprimée (E-RS-02)")


PICO = {1: 0, 2: 1, 4: 2, 5: 3, 6: 4, 7: 5, 9: 6, 10: 7, 11: 8, 12: 9, 14: 10, 15: 11, 16: 12, 17: 13, 19: 14, 20: 15,
        21: 16, 22: 17, 24: 18, 25: 19, 26: 20, 27: 21, 29: 22, 31: 26, 32: 27, 34: 28}


def v_host_pico():
    p = Pcb("host-pico")
    pico = p.un("Raspberry Pi Pico (sockets)")
    ok(pico["36"] == "VH" and all(pico[str(k)] == "GND" for k in (3, 8, 13, 18, 23, 28, 33, 38)), "Pico : 3V3(OUT) 36 = VH, masses")
    for port, gpios in (("A", range(0, 8)), ("B", range(8, 16)), ("C", [16, 17, 18, 19, 20, 21, 22, 26])):
        d = p.un(f"PORT {port}") or {}
        sig = [d.get(pad_de_s(n)) for n in range(1, 9)]
        nets_pico = [pico[str(k)] for g in gpios for k, v in PICO.items() if v == g]
        ok(sig == nets_pico and d.get("9") == d.get("10") == "GND" and d.get("11") == d.get("12") == "VH",
           f"port {port} : S1-S8 = GP{list(gpios)} du Pico, GND 5/11, VREF 6/12")
    for g in (26, 27, 28):
        jp = p.un(f"BT{g}") or {}
        ok(p.resistance(f"GP{g}", f"BT{g}_R", "1k") and set(jp.values()) == {f"BT{g}_R", "GND"},
           f"cavalier BT{g} : GP{g} -> 1 kΩ -> cavalier -> GND (E-HP-09)")
    b = p.b
    for port in "ABC":
        f = [g for g in b.GetFootprints() if g.GetValue() == f"PORT {port}"][0]
        vref = [q.GetPosition() for q in f.Pads() if q.GetNumber() in ("11", "12")]
        proches = {g.GetValue() for g in b.GetFootprints() if g.GetReference().startswith("C")
                   and {q.GetNetname() for q in g.Pads()} == {"VH", "GND"}
                   and min((g.GetPosition() - v).EuclideanNorm() for v in vref) < pcbnew.FromMM(8.0)}
        ok({"100n", "1µ"} <= proches, f"port {port} : 100 nF + 1 µF à moins de 8 mm des broches 6/12 (E-HP-10)")


# ------------------------------------------------------------------ géométrie (ADR-0030 : briques debout)
ENTRAXE = 22.86          # ADR-0030 §1
ANCRAGE_DY = 20.32       # ADR-0030 §2
# Hauteurs au-dessus du PCB, côté composants (⚠ non vérifiées : à relever dans les datasheets, étape 1)
HAUTEUR = [("DSUB-9", 12.5), ("IDC-Header_2x06_P2.54mm_Horizontal", 9.2), ("PinHeader_2x02_P2.54mm_Vertical", 9.0),
           ("PinHeader_1x02_P2.54mm_Vertical", 9.0), ("PinHeader_2x03_P2.54mm_Vertical", 9.0),
           ("PinHeader_1x03_P2.54mm_Vertical", 9.0), ("EG1224", 6.5), ("P2.54mm_Horizontal", 5.1),
           ("P1.27mm_Horizontal", 2.6), ("LED_D3.0mm_Horizontal", 5.0), ("JST_SH", 3.0), ("", 1.6)]
PCB, DOS, JEU = 1.6, 2.5, 2.0   # épaisseur du PCB, broches traversantes au dos (⚠ coupées à 2,5 mm), jeu minimal
DEBOUT = ("swd", "uart", "spi", "jtag", "i2c", "sonde", "rs232")
SUR_C = ("jtag", "sonde")       # briques prévues sur le port C (plan §3)
SANS_ARM = ("sonde",)           # ADR-0034 : PROBE sans ARM ni LED
FACE = {}


def pads_xy(b, valeur):
    f = [g for g in b.GetFootprints() if g.GetValue() == valeur]
    if len(f) != 1:
        return None, None
    return f[0], {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in f[0].Pads() if p.GetNumber()}


def v_debout(nom):
    b = pcbnew.LoadBoard(str(ICI / f"br-{nom}.kicad_pcb"))
    bb = b.GetBoardEdgesBoundingBox()
    w, h = bb.GetWidth() / 1e6, bb.GetHeight() / 1e6
    host = [g for g in b.GetFootprints() if g.GetValue().startswith("LS-BUS HOST")][0]
    hp = {p.GetNumber(): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in host.Pads()}
    ok("Horizontal" in host.GetFPIDAsString() and max(x for x, _ in hp.values()) < 8.0,
       "LS-bus HOST coudé au bord bas (s'enfiche debout dans une prise droite)")
    anc, ap = pads_xy(b, "ANCRAGE")
    ok(anc is not None and all(p.GetNetname() == "GND" for p in anc.Pads())
       and abs(ap["1"][0] - hp["1"][0]) < 0.01 and abs(ap["1"][1] - (hp["1"][1] + ANCRAGE_DY)) < 0.01
       and abs(ap["2"][0] - hp["2"][0]) < 0.01,
       f"ancrage 2 × 2 à la masse, pastille 1 à broche 1 HOST + {ANCRAGE_DY} mm (tenue, détrompage)")
    if nom in SANS_ARM:
        ok(pads_xy(b, "ARM")[0] is None and pads_xy(b, LED_ARMED)[0] is None,
           "pas d'inverseur ARM ni de LED ARMED (brique d'écoute, ADR-0034)")
    else:
        sw, sp = pads_xy(b, "ARM")
        ok(sw is not None and "EG1224" in sw.GetFPIDAsString() and min(y for _, y in sp.values()) > h - 11.0,
           "ARM : EG1224 traversant au bord avant, manette hors du bord")
        led, lp = pads_xy(b, LED_ARMED)
        ok(led is not None and "LED_D3.0mm_Horizontal" in led.GetFPIDAsString() and min(y for _, y in lp.values()) > h - 6.0,
           "LED ARMED 3 mm coudée au bord avant")
    tgt = [g for g in b.GetFootprints() if g.GetValue().startswith("LS-BUS TARGET")]
    ok(all("IDC-Header" in g.GetFPIDAsString() for g in tgt),
       f"LS-bus TARGET : embase à détrompeur (box header) ({len(tgt)}, ADR-0031, à trancher)")
    cible = [g for g in b.GetFootprints() if g.GetValue().startswith(("LS-BUS TARGET", "CORTEX", "UART", "FTDI", "SOIC-8",
                                                                     "QWIIC", "DE-9", "RS232"))
             and g.GetValue() != "QWIIC 3V3"]
    mauvais = [g.GetValue() for g in cible
               if min(p.GetPosition().x / 1e6 for p in g.Pads()) < w - (17.0 if g.GetValue().startswith("DE-9") else 8.0)
               or not ("Horizontal" in g.GetFPIDAsString())]
    ok(cible and not mauvais, f"connecteurs cible coudés au bord haut ({len(cible)}){' : ' + ', '.join(mauvais) if mauvais else ''}")
    face = max(next(hh for k, hh in HAUTEUR if k in g.GetFPIDAsString()) for g in b.GetFootprints())
    FACE[nom] = face
    ok(face + PCB + DOS + JEU <= ENTRAXE,
       f"épaisseur : {face:.1f} + {PCB} + {DOS} mm, voisine à {ENTRAXE} mm, jeu {ENTRAXE - face - PCB - DOS:.1f} mm ≥ {JEU}")


def v_geo_porte():
    b = pcbnew.LoadBoard(str(ICI / "br-host-pico.kicad_pcb"))
    ports = {k: pads_xy(b, f"PORT {k}")[1] for k in "ABC"}
    for k in "ABC":
        _, ap = pads_xy(b, f"ANCRAGE {k}")
        p1 = ports[k]["1"]
        ok(ap and abs(ap["1"][0] - p1[0]) < 0.01 and abs(ap["1"][1] - (p1[1] - ANCRAGE_DY)) < 0.01
           and abs(ap["2"][0] - ports[k]["2"][0]) < 0.01,
           f"port {k} : prise d'ancrage 2 × 2 à broche 1 − {ANCRAGE_DY} mm (même côté que l'ancrage des briques)")
    xs = [ports[k]["1"][0] for k in "ABC"]
    ok(all(abs(ports[k]["1"][1] - ports["A"]["1"][1]) < 0.01 for k in "BC")
       and abs(xs[1] - xs[0] - ENTRAXE) < 0.01 and abs(xs[2] - xs[1] - ENTRAXE) < 0.01,
       f"prises droites A, B, C parallèles à {ENTRAXE} mm")
    pico = [g for g in b.GetFootprints() if g.GetValue().startswith("Raspberry")][0]
    x_pico = pico.GetCourtyard(pcbnew.F_CrtYd).BBox().GetX() / 1e6
    # plan d'une brique debout ≈ 3,8 mm derrière la broche 1 (rangée basse + demi-pas, ⚠) ; composants vers +X
    face_c = max([FACE.get(n, 0.0) for n in SUR_C] or [0.0])
    ok(xs[2] - 3.8 + PCB + face_c + JEU <= x_pico, f"le Pico ne gêne pas une brique debout sur C (face {face_c:.1f} mm)")
    s = pcbnew.LoadBoard(str(ICI / "br-scan.kicad_pcb"))
    _, sa = pads_xy(s, "LS-BUS HOST port A")
    _, sb = pads_xy(s, "LS-BUS HOST port B")
    ok(abs(sb["1"][0] - sa["1"][0] - ENTRAXE) < 0.01 and abs(sb["1"][1] - sa["1"][1]) < 0.01
       and abs(sa["2"][0] - (sa["1"][0] - 2.54)) < 0.01,
       "SCAN : barrettes HOST A et B sous la carte, à l'entraxe et au brochage des prises A et B")
    sbb = s.GetBoardEdgesBoundingBox()
    droite = xs[0] + (sbb.GetRight() / 1e6 - sa["1"][0])
    ok(droite <= xs[2] - 3.8 - DOS - 0.5, f"SCAN posée sur A + B : bord droit à {droite:.1f} mm, ne touche pas une brique sur C")


VERIFS = {"host-pico": v_host_pico, "swd": v_swd, "uart": v_uart, "spi": v_spi, "jtag": v_jtag, "i2c": v_i2c,
          "sonde": v_sonde, "scan": v_scan, "power": v_power, "rs232": v_rs232}

choix = os.environ.get("BRIQUES", " ".join(VERIFS)).split()
for nom in choix:
    if (ICI / f"br-{nom}.kicad_pcb").exists():
        print(f"br-{nom}")
        VERIFS[nom]()
        if nom in DEBOUT:
            v_debout(nom)
if all((ICI / f"br-{n}.kicad_pcb").exists() for n in ("host-pico", "scan")) and ("host-pico" in choix or "scan" in choix):
    for n in SUR_C:
        if n not in FACE and (ICI / f"br-{n}.kicad_pcb").exists():
            print(f"br-{n} (géométrie)")
            v_debout(n)
    print("géométrie porte-Pico / SCAN")
    v_geo_porte()
print(f"\n{'✅ aucun écart' if echecs == 0 else f'❌ {echecs} écart(s)'}")
sys.exit(1 if echecs else 0)
