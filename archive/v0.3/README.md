# Maquettes des briques

> **English note (2026-12-05):** this directory is the previous, abandoned project ("standing bricks", its own
> v0.3), kept for history only. It is in French, not maintained, and references files that are not in this
> repository (`docs/plan-briques.md`, `archive/modele/`, `modele/briques/`, `../rendus/`): its scripts do not
> run in place. The current project is levelkit — see the [top-level README](../../README.md). Note the two
> unrelated v0.3 version numbers (this archive and levelkit's mock-up v0.3 in `CHANGELOG.md`).

Maquettes PCB générées par script, à partir du plan [`docs/plan-briques.md`](../docs/plan-briques.md). Rien ici ne fixe le design : c'est un aperçu fidèle des brochages et des chaînes de ligne, pas encore un schéma ni un routage de production. Anciennes maquettes (boîtier V1.2, carte V0 unique, simulations dont celle des briques LSF v0.1, boîtier OpenSCAD) : [`archive/modele/`](../archive/modele/).

| Carte | Puces | Taille | Côté cible | Vernis |
|---|---|---|---|---|
| HOST-PICO | Pico sur supports | 96 × 76 mm | — (3 prises Pmod droites + 3 ancrages) | noir mat |
| SWD | TXU0204, SN74LXC1T45, LVC1G04, LVC1G07 | 64 × 50 mm | Cortex 10, UART 1 × 4, LS-bus | vert |
| UART | TXU0204 | 60 × 46 mm | FTDI 6 broches, LS-bus | bleu |
| SPI | TXU0304 | 60 × 46 mm | pince SOIC-8, LS-bus | violet |
| JTAG | TXU0304, 2 × LVC1G07 | 64 × 50 mm | Cortex 10, LS-bus | rouge |
| I²C | TCA9517 | 56 × 46 mm | Qwiic, LS-bus | noir |
| PROBE | 2 × TXU0104 | 64 × 56 mm | LS-bus IN + THRU | blanc, sérigraphie noire |
| SCAN | 2 × TXS0108E, TPS3700 | 49 × 64 mm, à plat sur A + B | 2 LS-bus, sondes 2 × 10 | jaune, sérigraphie noire |
| POWER | TPS2553, TLV767, LM66100 | 66 × 54 mm | LS-bus IN + THRU, VOUT | rouge-orangé |
| RS232 | MAX3232E | 64 × 58 mm | DE-9, barrette 1 × 5 | bleu clair |

Briques debout (ADR-0030) : LS-bus HOST coudé et ancrage 2 × 2 au bord bas (à gauche sur les vues), connecteurs cible coudés au bord haut (à droite), ARM EG1224 et LED au bord avant (en bas sur les vues). La SCAN se pose à plat sur A + B (barrettes droites dessous) ; la POWER reste sur la table (USB-C).

```sh
ROUTER=1 modele/briques/generer.sh      # placement + routage Freerouting + rendus + STEP (BRIQUES="uart spi" pour en choisir)
modele/briques/vues-pdf.sh             # explications + galerie 3D + vues -> rendus/briques-vues.pdf
modele/briques/dossier.sh              # dossier complet (avec datasheets, non versionné) -> rendus/briques-dossier.pdf
```

- **Vérification** : `briques/verifier.py`, lancé par `generer.sh`, contrôle broche par broche que chaque PCB respecte le plan v0.2, avec ses propres tables (plan + « Pin Functions » des datasheets) : LS-bus (GND 5/11, VREF 6/12, S1-S8), ports de la porte-Pico contre le brochage du Pico, sens de chaque voie et même canal A_k ↔ B_k, chaîne SWDIO / SWDIOEN / DIR, drains ouverts, POWER (tensions de VSEL calculées), connecteurs de protocole.
- **Contrôle de placement** : `generer.py` signale tout chevauchement de courtyards (0 en v0.2).

- **Fidèle** :
  - brochages des puces, d'après les tableaux « Pin Functions » des datasheets ;
  - chaînes ESD → 180 Ω → translateur ;
  - OE / EN et inverseur ARM avec LED, pull-ups sur cavalier ;
  - connecteurs de protocole (brochages `⚠ non vérifiés`, plan §9 étape 1).
- **Routage** : Freerouting 2 couches. Une via de couture est générée à côté de chaque pastille GND de CMS, pour limiter les connexions de masse isolées ; il reste des îlots à recoudre au routage manuel (audit A-34). Les rétrécissements de piste au ras des TSSOP, les textes fins et l'absence de règles de fabricant sont à reprendre au routage manuel.
- **Rendus** : `kicad-cli pcb render --use-board-stackup-colors`. L'empilage (couleur de vernis, sérigraphie, ENIG) est injecté par `generer.py`.
