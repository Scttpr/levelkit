#!/usr/bin/env python3
"""Prépare les pages HTML du dossier complet des briques (assemblé par dossier.sh).

  dossier-debut.html : couverture + sommaire
  dossier-suite.html : scénario Pico, plan, ADR-0020/0021, plans PCB 1:1, fiches composants
Les explications (explication.html) et les datasheets officielles sont insérées par dossier.sh.
Usage : python3 dossier.py <dossier de sortie>   (pandoc dans le PATH)
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
SORTIE = Path(sys.argv[1])
RENDUS = ICI.parent / "rendus"

BRIQUES = [("host-pico", "HOST-PICO", "porte-Pico"), ("swd", "SWD", "TXU0204 + LXC1T45"), ("uart", "UART", "TXU0204"),
           ("spi", "SPI", "TXU0304"), ("jtag", "JTAG", "TXU0304 + 2 × LVC1G07"), ("i2c", "I²C", "TCA9517"),
           ("sonde", "PROBE", "TXU0104 × 2"), ("scan", "SCAN", "TXS0108E × 2"), ("power", "POWER", "TPS2553 + TLV767"),
           ("rs232", "RS232", "MAX3232E")]
FICHES = ["TXU0204", "TXU0304", "TXU0104", "SN74LXC1T45", "SN74LVC1G04", "SN74LVC1G07", "TCA9517", "TXS0108E",
          "TPS3700", "TPS2553", "TLV767", "LM66100", "MAX3232E", "TPD2E2U06"]
DATASHEETS = [("TXU0204", "txu0204.pdf", "SCES936A"), ("TXU0304", "txu0304.pdf", "SCES935A"),
              ("TXU0104", "txu0104.pdf", "SCES937B"), ("SN74LXC1T45", "sn74lxc1t45.pdf", "SCES934A"),
              ("SN74LVC1G04", "sn74lvc1g04.pdf", "SCES214AF"), ("SN74LVC1G07", "sn74lvc1g07.pdf", "SCES296AG"),
              ("TCA9517", "tca9517.pdf", "SCPS242D"), ("TXS0108E", "txs0108e.pdf", "SCES642L"),
              ("TPS3700", "tps3700.pdf", "SBVS187G"), ("TPS2553", "tps2553.pdf", "SLVS841G"), ("TLV767", "tlv767.pdf", "SLVSE84D"),
              ("LM66100", "lm66100.pdf", "SLVSEZ8A"), ("MAX3232E", "max3232e.pdf", "SLLS664E"),
              ("TPD2E2U06", "tpd2e2u06.pdf", "SLLSEG9C")]

CSS = """
@page { size: A4; margin: 14mm 14mm 13mm 14mm;
        @bottom-right { content: "Briques level shifter — dossier · " counter(page); font: 7pt "DejaVu Sans", sans-serif; color: #777; } }
body { font: 9pt/1.42 "DejaVu Sans", sans-serif; color: #1d1d1f; }
h1 { font-size: 17pt; margin: 0 0 3mm; page-break-before: always; }
h1.premier { page-break-before: auto; }
h2 { font-size: 12pt; margin: 5mm 0 1.5mm; } h3 { font-size: 10pt; margin: 3.5mm 0 1mm; }
table { border-collapse: collapse; width: 100%; font-size: 7.8pt; margin: 1.5mm 0 3mm; }
th, td { text-align: left; vertical-align: top; padding: 0.6mm 1.6mm; border-bottom: 0.3pt solid #c9c9cf; }
th { background: #f2f2f4; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 7.6pt; background: #f4f4f6; padding: 0 0.6mm; }
pre { font-size: 6.6pt; line-height: 1.25; background: #f6f6f8; padding: 2mm; white-space: pre; overflow: hidden; }
pre code { background: none; padding: 0; font-size: 6.6pt; }
blockquote { margin: 0 0 2mm; padding: 0.5mm 0 0.5mm 3mm; border-left: 3px solid #c9c9cf; color: #5c5c63; }
.couverture { text-align: center; padding-top: 40mm; }
.couverture h1 { font-size: 30pt; page-break-before: auto; }
.couverture .sous { font-size: 12pt; color: #5c5c63; }
.couverture img { width: 150mm; margin-top: 12mm; border-radius: 3mm; }
.sommaire { page-break-before: always; }
.sommaire li { margin-bottom: 1.5mm; font-size: 10pt; }
.plan11 figure { margin: 0 0 6mm; page-break-inside: avoid; }
.plan11 figcaption { font-size: 8pt; color: #5c5c63; margin-top: 1mm; }
.fiche { page-break-before: always; }
.src { color: #5c5c63; font-size: 7.5pt; }
"""


def md(chemin):
    """Markdown (GFM) -> fragment HTML, en abaissant les titres d'un niveau sous le titre de section."""
    html = subprocess.run(["pandoc", "-f", "gfm", "-t", "html", "--shift-heading-level-by=1", str(chemin)],
                          check=True, capture_output=True, text=True).stdout
    return html


def page(titre, corps):
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{titre}</title>
<style>{CSS}</style></head><body>{corps}</body></html>"""


def debut():
    presentes = [d for d in DATASHEETS if (RACINE / "datasheets" / d[1]).exists()]
    ds = "".join(f"<li>{r} — {doc}</li>" for r, _, doc in presentes) or "<li>(absentes : lancer scripts/fetch-datasheets.sh)</li>"
    corps = f"""
<div class="couverture">
  <h1>Briques level shifter pour Pico</h1>
  <p class="sous">HOST-PICO · SWD · UART · SPI · JTAG · I²C · PROBE · SCAN · POWER · RS232 — une brique par protocole<br>
  Dossier : explications, vues 3D, plan, plans PCB 1:1, fiches et datasheets des puces</p>
  <img src="{(RENDUS / 'br-spi-3d.png').as_uri()}">
  <p class="src">Maquettes générées par script (KiCad 10, Freerouting) — pas encore des schémas. {date.today().isoformat()} · ADR-0020, ADR-0021</p>
</div>
<div class="sommaire">
  <h1 class="premier">Sommaire</h1>
  <ol>
    <li><b>Explications et vues 3D</b> : galerie, principe commun, choisir sa brique, familles de translateurs, dessus / dessous de chaque brique</li>
    <li><b>Scénario Pico + briques</b> (docs/scenario-pico.md), <b>plan des briques</b> (docs/plan-briques.md), décisions ADR-0020 et ADR-0021</li>
    <li><b>Plans PCB à l'échelle 1:1</b> (cuivre dessus, sérigraphie, contour) : à imprimer à 100 % pour vérifier les empreintes</li>
    <li><b>Fiches composants</b> : faits vérifiés avec section de datasheet ({", ".join(FICHES)})</li>
    <li><b>Datasheets officielles</b> (annexe, copyright des fabricants, non versionnées) :<ul>{ds}</ul></li>
  </ol>
  <p class="src">Valeurs marquées ⚠ non vérifié : pas de source dans le repo (règle 1 d'AGENTS.md).</p>
</div>"""
    (SORTIE / "dossier-debut.html").write_text(page("Briques level shifter — dossier", corps))


def suite():
    parties = ['<h1 class="premier">Scénario Pico + briques</h1>',
               md(RACINE / "docs/scenario-pico.md"),
               "<h1>Plan des briques</h1>",
               md(RACINE / "docs/plan-briques.md"),
               "<h1>Décision — ADR-0020</h1>",
               md(RACINE / "docs/decisions/ADR-0020-v0-briques-par-protocole.md"),
               "<h1>Décision — ADR-0021</h1>",
               md(RACINE / "docs/decisions/ADR-0021-projet-pico-briques.md"),
               '<h1>Plans PCB à l\'échelle 1:1</h1><p class="src">Cuivre dessus, sérigraphie et contour. '
               'Imprimer à 100 % (sans « ajuster à la page ») : la carte doit mesurer 48 ou 52 mm de large.</p><div class="plan11">']
    for nom, titre, puce in BRIQUES:
        svg = RENDUS / f"br-{nom}-plan.svg"
        parties.append(f'<figure><img src="{svg.as_uri()}"><figcaption>{titre} — {puce}</figcaption></figure>')
    parties.append("</div>")
    for f in FICHES:
        # le titre de la fiche (h1 décalé en h2 par pandoc) redevient un titre de section
        h = md(RACINE / "components" / f"{f}.md").replace("<h2", '<h1 class="premier"', 1).replace("</h2>", "</h1>", 1)
        parties.append(f'<div class="fiche">{h}</div>')
    (SORTIE / "dossier-suite.html").write_text(page("Briques — plan et fiches", "\n".join(parties)))


def liste_datasheets():
    for _, f, _ in DATASHEETS:
        p = RACINE / "datasheets" / f
        if p.exists():
            print(p)


if __name__ == "__main__":
    debut()
    suite()
    liste_datasheets()
