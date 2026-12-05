# IO-4 v0.4 : proposition complète

Une seule brique, deux translateurs montés en même temps, un switch qui choisit lequel est actif.
Connecteurs droits des deux côtés (broches vers le haut). Le carrier vient après.

La v0.4 intègre la revue indépendante [`design-review-io4.md`](design-review-io4.md) (2 bloquants, 11 corrections).
Maquette : `hardware/boards/lk-io4.kicad_pcb` (48 × 26 mm). Carte routée : `hardware/io4/`, rendus
`renders/lk-io4-*.png`, **56 × 26 mm, 47 empreintes
(40 composants + 7 pastilles de test), 33 nets**, aucun chevauchement de courtyard. Non routée : le vrai schéma et
le routage seront faits à la main ; `hardware/tools/check_netlist.py` compare alors le schéma à
`hardware/io4/nets.json`.

## Principe

```
HOST (1x6, broches haut)                                                TARGET (Dupont 1x6, broches haut)
 S1..S4 ─┬─ RN1 4x4k7 → 3V3                           RN2 4x4k7 → PU_T ─|◄─ D3 ── VREF
         ├─ RN4 4x100 Ω ─ U1 TXU0204|0304 ─ 4x220 Ω ───┤
         └─────────────── U2 LSF0204 ────── RN3 4x33 Ω ┼─ D1 TPD4E1U06 ── S1..S4
                                                       │
 3V3 ── U1 VCCA, U2 Vref_B, U3 V+           VREF_T ── 22 Ω ── VREF ── TVS 5 V, 22 k fuite, 1 µF, U1 VCCB
 18 k / 10 k → U2 Vref_A = 1.18 V                                 │
                                   U3 TLV3012B : IN+ = VREF/2, IN− = 0.478 V, 3M3 d'hystérésis ── EN_RAW ── LED
                                                                    │
                                   SW1 : EN_RAW → U1 OE (TXU)  ou  U2 EN (LSF) ; l'autre tiré à 0 par 10 k
```

Les deux puces sont en parallèle sur les mêmes lignes. Celle qui n'est pas choisie a son OE/EN à 0 :
- **TXU0x04, OE = 0** : toutes les sorties en haute impédance ; restent ses entrées (pull-down interne 5 MΩ).
- **LSF0204, EN = 0** : interrupteur ouvert, « high-impedance state exists between ports » (SLVSCP5H),
  Cio(off) 5–6 pF.

Un seul mode à la fois, une seule carte pour les deux modes. Le seul choix au montage est la variante TXU
(0204 pour l'UART, 0304 pour SPI/JTAG/ISP) : une case à cocher en sérigraphie dit laquelle est montée.

## Brochage et croisement

TXU0x04 et LSF0204 en PW ont le même brochage : 1 alim/réf A, 2–5 A1–A4, 6 NC, 7 GND, 8 OE/EN actif haut,
9 NC, 10–13 B4–B1, 14 alim/réf B. A = côté Pico, B = côté cible.

Canaux 2 et 3 croisés sur les deux puces (S2 = canal 3, S3 = canal 2) :

| Signal | GPIO socket A | TXU0204 | TXU0304 | LSF0204 |
|---|---|---|---|---|
| S1 | GP2 | sortie | sortie | ⇄ |
| S2 | GP3 | entrée | sortie | ⇄ |
| S3 | GP4 | sortie | sortie | ⇄ |
| S4 | GP5 | entrée | entrée | ⇄ |

Avec la TXU0204, TX tombe sur un GPIO pair et RX sur l'impair suivant : UART matériel du RP2350 sur
n'importe quel socket (GP4/5, GP8/9, GP16/17).

## « VREF présent » : U3 TLV3012B

Comparateur push-pull avec référence 1.242 V intégrée (SBOS300C : OUT 1, V− 2, IN+ 3, IN− 4, REF 5, V+ 6),
alimenté par le 3V3, entrées « fail-safe », hystérésis et POR intégrés.

- IN+ = VREF / 2 (100 k / 100 k) ; au plus 2.75 V pour VREF = 5.5 V, dans la plage d'entrée (V+ + 0.2 V).
- IN− = REF × 100 / 260 = 0.478 V (160 k / 100 k).
- 3M3 de OUT vers IN+ : **activation au-dessus de ~0.97 V, coupure en dessous de ~0.87 V** (calcul, à mesurer).
- Empreinte 1 nF sur IN+ (optionnelle) contre les rebonds avec des fils volants.
- EN_RAW (sortie) allume la LED VREF depuis le 3V3 : elle marche dès 1.1 V côté cible.

Pourquoi ce changement : la v0.3 utilisait un SN74LXC1T45 dont le seuil n'est pas spécifié entre 0.1 et 1.1 V.
En mode LSF, une broche du Pico à l'état haut peut maintenir une cible éteinte vers 0.6 V (déduction du relecteur) :
ou un peu plus (0.7–0.9 V, cible peu chargée) : le seuil de coupure à 0.87 V reste au-dessus.

Front sur EN du LSF0204 : la datasheet demande ≤ 10 ns/V. Le TLV3012B (version B) annonce 10 ns de temps de montée
(20–80 %) : le chiffre est tenu sur les deux fronts. À confirmer à l'oscilloscope.

## VREF fantôme : D3

En v0.3, les pull-ups cible reliaient les lignes à VREF. Fil VREF débranché et lignes cible à l'état haut, VREF
remontait à ~3.15 V à travers eux : translateur activé et LED allumée sans VREF. Correction : les pull-ups cible
(RN2) sont alimentés par VREF **à travers une Schottky D3** (anode VREF). Les lignes ne peuvent plus alimenter VREF.
Niveau haut au repos : VREF − 0.2 à 0.3 V (≥ 1.5 V pour une cible 1.8 V, au-dessus de VIH = 1.17 V). Les pull-ups sont
maintenant permanents : en mode TXU, RN2 ne relie plus les quatre lignes entre elles par un commun flottant.

## Le switch

C&K **JS202011JCQN**, DPDT CMS. Pôle A (1-2-3, commun 2) : EN_RAW vers U1 OE (position TXU) ou U2 EN
(position LSF). OE_TXU et EN_LSF ont chacun 10 k vers GND : la puce non choisie, et les deux pendant le
basculement, sont éteintes. Pôle B (4-5-6) câblé en parallèle du pôle A : la datasheet C&K confirme que 2-1 se
ferme avec 5-4 et 2-3 avec 5-6. Contacts argentés (6 V, 0.3 A), courant commuté 0.33 mA : deux contacts en
parallèle fiabilisent. La datasheet ne garantit ni charge minimale ni ordre d'ouverture/fermeture : à tester.

**Mauvaise position, rien ne casse** :
- TXU sur un bus I²C : contention limitée par 220 Ω (~15 mA à 3.3 V, ~23 mA à 5 V, au-dessus du courant de
  sortie recommandé, sous le maximum absolu). Ça ne marche pas, sans dégât attendu ; à ne pas laisser durer.
- LSF sur un UART ou du SPI lent : ça marche, fronts plus mous.
- Firmware ou variante TXU inadaptés (sortie TXU face à une sortie du Pico) : limité par RN4 (100 Ω, ~22 mA).

## Valeurs

Les repères (R1, D3…) de ce document sont fonctionnels ; ceux de la maquette sont numérotés par ordre de
placement. La BOM (`hardware/io4/bom.csv`) suit la maquette.

| Fonction | Valeur | Rôle |
|---|---|---|
| U1 | TXU0204PWR **ou** TXU0304PWR | push-pull, choix au montage |
| U2 | LSF0204PWR | drain ouvert, bidirectionnel |
| U3 | TLV3012B (SOT-23-6) | comparateur « VREF présent » |
| D1 | TPD4E1U06DBVR | ESD sur S1–S4 (VRWM 5.5 V) |
| D2 | SMF5.0A (SOD-123F) | TVS sur VREF |
| D3 | Schottky faible fuite type BAT54, SOD-123 | anti-retour des pull-ups cible |
| 4 × R | 220 Ω | série TXU côté cible |
| RN1, RN2 | 4 × 4k7 | pull-ups côté Pico (→ 3V3) et côté cible (→ PU_T) |
| RN3 | 4 × 33 Ω | série LSF côté cible |
| RN4 | 4 × 100 Ω | série TXU côté Pico |
| R | 18 k, 10 k | Vref_A = 1.18 V |
| R | 100 k, 100 k | diviseur VREF / 2 |
| R | 160 k, 100 k | seuil 0.478 V depuis REF |
| R | 3M3 | hystérésis |
| C | 1 nF (optionnel) | filtre sur IN+ |
| R | 22 Ω | limiteur d'appel sur VREF (pas un fusible) |
| R | 22 k | fuite VREF → GND (VREF < 100 mV fil débranché) |
| R | 3 × 10 k | EN_RAW, OE_TXU, EN_LSF vers GND |
| R | 1 k | LED |
| C | 6 × 100 nF, 2 × 1 µF | découplage ; 1 µF sur 3V3 à l'entrée et sur VREF |
| LED | jaune-vert 0603, Vf ≈ 2 V | VREF présent |
| SW1 | C&K JS202011JCQN | mode TXU / LSF |
| J1, J2 | barrette mâle 1×6 droite 2.54 mm | hôte, cible |
| TP | 7 pastilles 1 mm | 3V3, VREF, VA, EN_RAW, OE_TXU, EN_LSF, GND |

Tout est soudable à la main (TSSOP-14, SOT-23-6, SOD-123, 0603, réseaux 4×0603).

## Limites assumées

- **VREF max 5.5 V.** Un transitoire est absorbé par la TVS. Une surtension tenue (12 V) ou une inversion
  endommage la carte : aucune TVS 5 V ne garde les puces sous leur maximum absolu de 6.5 V. La 22 Ω ne protège pas.
- **12 V sur une ligne de signal** détruit D1 et probablement U2. Mesurer avant de brancher.
- **LSF : cibles 1.3–5.5 V** (en dessous, la ligne est tirée vers Vref_A). TXU : 1.1–5.5 V, mais à 1.1–1.2 V une
  entrée TXU non connectée a un niveau indéfini (chute de D3).
- En I²C vers une cible 1.8 V, régler les sorties du Pico sur 8–12 mA.
- Vref_A = 1.18 V place l'inflexion des fronts montants vers 1.2 V, dans la zone de seuil des cibles 1.8 V :
  risque sur les horloges (SWCLK, SCL) avec des fils volants, à mesurer.
- Brancher GND en premier. Pas de détrompage.

## Usages

| Usage | Mode | Puce | Broches (socket A) | Firmware (`firmware/build.sh`) |
|---|---|---|---|---|
| UART | TXU | 0204 | S3 = GP4 TX, S4 = GP5 RX | debugprobe, sans modification |
| SPI flash | TXU | 0304 | S1 SCK, S2 MOSI, S3 CS, S4 MISO | pico-serprog, 4 broches redéfinies |
| JTAG | TXU | 0304 | S1 TCK, S2 TMS, S3 TDI, S4 TDO | pico-dirtyJtag, bloc de carte ajouté |
| SWD + UART | LSF | — | S1 SWCLK, S2 SWDIO, S3/S4 UART | debugprobe, sans modification ; ~1 MHz, pas de nRESET |
| I²C, SMBus, DDC 5 V | LSF | — | S1 SDA, S2 SCL | rp2040-i2c-interface |
| Sonde 4 entrées | LSF | — | S1–S4 | logicanalyzer (gusmanb) ou sigrok-pico |
| Recherche de broches | LSF | — | S1–S4 | blueTag, base GP2, 4 canaux |
| 1-Wire, UPDI, SWIM, AVR ISP | — | — | — | firmware non choisi |

Détails, commits et licences : [`firmware.md`](firmware.md). Les 14 UF2 (7 firmwares × Pico 2 et Pico) compilent ;
aucun n'a tourné sur du matériel.

### Recherche de broches (blueTag)

- Mode LSF obligatoire (directions inconnues). blueTag détecte JTAG et SWD ; **il n'a pas de recherche d'UART**.
- 4 canaux seulement (blueTag en gère 16) : JTAG si les 4 points candidats sont déjà repérés (24 ordres testés),
  SWD parmi 4 points. Sur un connecteur de 10–20 points, il faut déplacer les fils.
- Le build levelkit démarre à GP2 sur 4 canaux. Ses modes adaptateur gardent des broches fixes GP0–4 : pour s'en
  servir ensuite, reflasher debugprobe. Support RP2350 « expérimental » en amont.
- Les pull-ups 4k7 sont toujours actifs : ils peuvent tirer une broche de configuration au démarrage.
- Mieux : Pico en direct pour une cible 3.3 V (16 canaux), ou la future sonde 8 lignes.

## Ce qui reste

Vérifié sur datasheets : brochages U1/U2/U3/D1, isolation VCC des TXU, EN du LSF0204, 200 k intégré sur Vref_B,
pull-ups des deux côtés au-dessus de Vref_A, plage d'entrée et brochage du TLV3012B.

Lu sur datasheet par l'équipe : correspondance des pôles du switch C&K, SMF5.0A (claquage 6.4–7.0 V, fuite ≤ 400 µA à
5 V), BAT54T1G pour D3 (fuite typique ~0.05 µA à 5 V). Non garanti par datasheet : contact non court-circuitant du
switch.

Tests sur table : [`bringup-io4.md`](bringup-io4.md). Points qui décident du dessin final :
1. Seuils réels du comparateur (montée, descente, rampe lente) et forme du front EN.
2. LSF : cibles 1.8 / 3.3 / 5 V en I²C 400 kHz, tension minimale, VA avec EN à 3.3 V (courant dans EN).
3. SWD via LSF : vitesse maximale fiable, en particulier vers une cible 1.8 V.
4. Fuite inverse de D3 : VREF < 100 mV avec les lignes à 5 V et le fil VREF débranché.
5. Accouplement avec le carrier (broches vers le haut) : à décider avant le routage.
