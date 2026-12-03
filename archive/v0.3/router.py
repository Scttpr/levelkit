#!/usr/bin/env python3
"""Routage automatique des briques avec Freerouting (aperçu visuel, pas un routage de production).

Le routage définitif se fera à la main (ESD au ras du connecteur, retours de masse courts) : ce routage
montre seulement la faisabilité en 2 couches. Variable BRIQUES : liste des briques à router.
"""
import os
import subprocess
from pathlib import Path

import pcbnew

ICI = Path(__file__).resolve().parent
PASSES = os.environ.get("PASSES", "20")

for nom in os.environ.get("BRIQUES", "host-pico swd uart spi jtag i2c sonde scan power rs232").split():
    pcb = ICI / f"br-{nom}.kicad_pcb"
    dsn, ses = pcb.with_suffix(".dsn"), pcb.with_suffix(".ses")
    board = pcbnew.LoadBoard(str(pcb))
    board.GetDesignSettings().SetCustomTrackWidth(pcbnew.FromMM(0.25))
    assert pcbnew.ExportSpecctraDSN(board, str(dsn)), "export DSN impossible"
    subprocess.run(["nix", "run", "nixpkgs#freerouting", "--", "-de", str(dsn), "-do", str(ses),
                    "-mp", PASSES, "--gui.enabled=false"], check=True, timeout=1800,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert pcbnew.ImportSpecctraSES(board, str(ses)), "import SES impossible"
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(pcb))
    # Save() réécrit l'en-tête : on remet l'empilage coloré produit par generer.py
    import generer
    couleur = generer.COULEURS[nom]
    generer.ajouter_empilage(pcb, couleur, generer.SERIGRAPHIE.get(couleur, "White"))
    pistes = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    print(f"br-{nom} routée : {len(pistes)} segments, {len(vias)} vias")
    dsn.unlink(missing_ok=True)
