# IO-4 v0.3 : proposition complète

Une seule brique, deux translateurs montés en même temps, un switch qui choisit lequel est actif.
Remplace TXU-4, OD-4 et SWD-4. Connecteurs droits des deux côtés (broches vers le haut). Le carrier vient après.

Maquette : `hardware/boards/lk-io4.kicad_pcb`, rendus `renders/lk-io4-*.png`. **44 × 24 mm, 30 composants,
22 nets**, aucun chevauchement de courtyard. Non routée : le vrai schéma et le routage seront faits à la main.

## Principe

```
HOST (Pmod 1x6, broches haut)                                         TARGET (Dupont 1x6, broches haut)
 S1..S4 ──┬── 4x4k7 → 3V3 (toujours)                    ┌── 4x4k7 → PU_T ──(SW pôle B, LSF)── VREF
          ├── U1 TXU0204|0304  A→B / B→A ── 220 Ω ──────┤
          └── U2 LSF0204       A⇄B ─────────────────────┼── TPD4E1U06 ── S1..S4
                                                        │
 3V3 ── U1 VCCA, U2 Vref_B, U3 VCCB          VREF_T ── 22 Ω ── VREF ── TVS 5 V, 100 k fuite, U1 VCCB
 18 k / 10 k → U2 Vref_A = 1.18 V                                      │
                                          U3 SN74LXC1T45 (VCCA = A = DIR = VREF) ── EN_RAW ── LED
                                                                         │
                                          SW pôle A : EN_RAW → U1 OE (TXU)  ou  U2 EN (LSF)
                                                      l'autre tiré à 0 par 100 k
```

Les deux puces sont en parallèle sur les mêmes lignes. Celle qui n'est pas choisie a son OE/EN à 0 :
- **TXU0x04, OE = 0** : toutes les sorties en haute impédance ; restent ses entrées (pull-down interne 5 MΩ).
- **LSF0204, EN = 0** : interrupteur ouvert, « high-impedance state exists between ports » (SLVSCP5H, Feature Description),
  Cio(off) 5–6 pF.

Chaque puce garde ses propres alimentations : pas de conflit.

## Brochage et croisement

TXU0x04 et LSF0204 en PW ont le même brochage : 1 alim/réf A, 2–5 A1–A4, 6 NC, 7 GND, 8 OE/EN actif haut,
9 NC, 10–13 B4–B1, 14 alim/réf B. A = côté Pico, B = côté cible.

Canaux 2 et 3 croisés sur les deux puces (S2 = canal 3, S3 = canal 2). Résultat par variante TXU :

| Pmod | GPIO socket A | TXU0204 | TXU0304 | LSF0204 |
|---|---|---|---|---|
| S1 | GP2 | sortie | sortie | ⇄ |
| S2 | GP3 | entrée | sortie | ⇄ |
| S3 | GP4 | sortie | sortie | ⇄ |
| S4 | GP5 | entrée | entrée | ⇄ |

Avec la TXU0204, TX tombe sur un GPIO pair et RX sur l'impair suivant : UART matériel du RP2350 sur
n'importe quel socket (GP4/5, GP8/9, GP16/17).

## Le switch

C&K **JS202011JCQN**, DPDT CMS (empreinte KiCad `SW_DPDT_CK_JS202011JCQN`), pôles 1-2-3 et 4-5-6, communs 2 et 5.

| Pôle | Commun | Position TXU | Position LSF |
|---|---|---|---|
| A | EN_RAW (2) | → U1 OE (1) | → U2 EN (3) |
| B | PU_T (5) | non connecté (4) | → VREF (6) : pull-ups cible actifs |

OE_TXU et EN_LSF ont chacun 100 k vers GND : la puce non choisie, et les deux pendant le basculement, sont éteintes.
Basculer avec la cible débranchée (sinon glitch possible sur les lignes).

**Mauvaise position, rien ne casse** :
- TXU sur un bus I²C : la TXU force un 1 pendant qu'un esclave tire à 0. 220 Ω limite à ~15 mA (3.3 V) ou
  ~23 mA (5 V), sous les limites de sortie. Ça ne marche pas, sans dégât.
- LSF sur un UART ou du SPI lent : ça marche, fronts plus mous (montée par les pull-ups 4k7).

## « VREF présent » : U3

SN74LXC1T45 utilisé comme détecteur : VCCA = A = DIR = VREF, VCCB = 3V3, B = EN_RAW, 100 k vers GND.
- VREF présent (≥ 1.1 V) : A = 1 traduit en B = 3V3, piloté par l'étage de sortie de B, donc front franc.
  C'est ce que demande l'EN du LSF0204 (∆t/∆v ≤ 10 ns/V) ; un simple RC sur VREF ne le respecterait pas.
- VREF < 100 mV ou flottant : « both I/O ports are weakly pulled-down and then set to the high-impedance state »
  (SCES934A, VCC Isolation), la 100 k met EN_RAW à 0. Les deux translateurs sont coupés.
- EN_RAW allume aussi la LED VREF (1 k vers LED verte) : elle marche pour une cible à 1.8 V, contrairement à une LED
  alimentée par VREF.
- Aucun transistor discret à choisir : toutes les puces de la carte ont leur datasheet vérifiée.

## Valeurs

| Réf | Valeur | Rôle |
|---|---|---|
| U1 | TXU0204PWR **ou** TXU0304PWR | push-pull, choix au montage (en faire une de chaque) |
| U2 | LSF0204PWR | drain ouvert, bidirectionnel |
| U3 | SN74LXC1T45DBVR | détection VREF → EN_RAW |
| D1 | TPD4E1U06DBVR | ESD sur S1–S4 (VRWM 5.5 V) |
| D2 | TVS 5 V unidirectionnelle, SOD-123F (type SMF5.0A) | VREF |
| R3–R6 | 220 Ω | série, branche TXU seulement |
| RN1 | 4 × 4k7, réseau 4×0603 | pull-ups côté Pico (toujours) |
| RN2 | 4 × 4k7, réseau 4×0603 | pull-ups côté cible (via switch) |
| R1, R2 | 18 k, 10 k | Vref_A = 3.3 × 10 / 28 = 1.18 V |
| R7 | 22 Ω 0603 | « fusible » sur VREF (grille si VREF touche du 12 V, au lieu de la TVS ou de l'alim cible) |
| R8 | 100 k | fuite VREF → GND (VREF < 100 mV fil débranché) |
| R9, R11, R12 | 100 k | EN_RAW, OE_TXU, EN_LSF vers GND |
| R10 | 1 k | LED |
| C1–C7 | 100 nF | 3V3 hôte, U1 VCCA/VCCB, U2 Vref_A/Vref_B, U3 VCCA/VCCB |
| SW1 | C&K JS202011JCQN | mode TXU / LSF |
| J1, J2 | barrette mâle 1×6 droite 2.54 mm | hôte, cible |

Tout est soudable à la main (TSSOP-14, SOT-23-6, SOD-123F, 0603, réseau 4×0603).

Pull-ups hôte en 4k7 (et non 10 k) : en mode LSF le côté Pico est le côté haut ; 4k7 × ~20 pF donne une montée
d'environ 0.2 µs, compatible I²C 400 kHz et SWD ~1 MHz. Sans effet gênant en mode TXU (les sorties TXU tiennent
±12 mA).

## Usages

| Usage | Mode | Puce | Socket / broches | Firmware |
|---|---|---|---|---|
| UART | TXU | 0204 | A : S3 = GP4 TX, S4 = GP5 RX | debugprobe **stock** (UART GP4/5), pico-uart-bridge |
| SPI flash | TXU | 0304 | S1 SCK, S2 MOSI, S3 CS, S4 MISO | pico-serprog recompilé (PIO, broches libres) |
| JTAG | TXU | 0304 | S1 TCK, S2 TMS, S3 TDI, S4 TDO | dirtyJtag recompilé (PIO) |
| AVR ISP | TXU | 0304 | S1 SCK, S2 MOSI, S3 RESET, S4 MISO | à choisir |
| SWD + UART | LSF | — | A : S1 = GP2 SWCLK, S2 = GP3 SWDIO, S3/S4 = UART | debugprobe **stock** (`PROBE_IO_RAW`), SWD bridé ~1 MHz, pas de nRESET (GP1) |
| I²C, SMBus, DDC 5 V | LSF | — | 2 lignes | i2c-tiny-usb recompilé |
| 1-Wire, UPDI, SWIM | LSF | — | 1 ligne | selon outil |
| Sonde 4 entrées | LSF | — | S1–S4 | logicanalyzer |
| Recherche de broches | LSF | — | S1–S4 | blueTag (voir ci-dessous) |

Plages : TXU 1.1–5.5 V côté cible ; LSF ~1.5–5 V (les deux côtés tirés au-dessus de Vref_A = 1.18 V,
SLVA675B §5.7).

### Un mode à la fois, une seule carte

Les deux puces sont sur la même carte et partagent les 4 lignes : **un seul mode actif à la fois**, choisi par le
switch. Pas de montage différent selon le mode : une carte fait TXU et LSF. Le seul choix au montage est la variante
TXU (0204 pour l'UART, 0304 pour SPI/JTAG/ISP) : sur les 5 PCB d'une commande, en monter avec l'une et avec l'autre.
Les deux modes en même temps sur des lignes différentes demanderaient un switch par ligne : non retenu. Pour deux
usages simultanés, deux briques sur le carrier ; et le mode LSF fait déjà SWD + UART en même temps.

### Recherche de broches (blueTag)

- Mode LSF obligatoire (directions inconnues). blueTag détecte JTAG et SWD et sait ensuite servir d'adaptateur.
- 4 canaux seulement (blueTag en gère 16, GPIO0–15) : JTAG si les 4 points candidats sont déjà repérés
  (24 ordres testés), SWD parmi 4 points, TX d'UART en écoutant les lignes. Sur un connecteur de 10–20 points, il
  faut déplacer les fils ; 8 candidats = 1 680 placements JTAG.
- blueTag balaie à partir de GPIO0, le socket A commence à GP2 : GP0/GP1 en l'air peuvent fausser le résultat.
  Recompiler pour démarrer à GP2, ou régler ce point avec le carrier.
- Les pull-ups 4k7 sont actifs en mode LSF (nécessaires) : ils peuvent tirer une broche de configuration au démarrage.
- Pas de 220 Ω sur la branche LSF : repérer GND/VCC et mesurer chaque point au multimètre avant de brancher.
- Mieux : Pico en direct pour une cible 3.3 V (16 canaux), ou la sonde 8 lignes (seconde commande, B + A = GP2–9).

## Ce qui est vérifié, ce qui reste

Vérifié sur datasheets : brochages U1/U2/U3/D1, isolation VCC TXU et LXC, EN LSF0204 (actif haut, référencé à
Vref_A, VIH 0.8 × Vref_A, front ≤ 10 ns/V), 200 k intégré sur Vref_B, pull-ups des deux côtés au-dessus de Vref_A,
debugprobe stock sur GP2/3 + UART GP4/5, serprog et dirtyJtag en PIO.

À tester sur table avant le dessin final :
1. LSF : cibles 1.8 / 3.3 / 5 V en I²C 400 kHz et 1-Wire ; tension cible minimale avec Vref_A = 1.18 V.
2. SWD via LSF avec debugprobe stock : vitesse maximale fiable.
3. U3 en détecteur : comportement pendant la rampe de VREF (entre 0.1 et 1.1 V, zone non spécifiée) à l'oscilloscope.
4. Charge ajoutée par la puce éteinte (≈ 5–13 pF par ligne) : sans effet attendu à ces vitesses, à confirmer en SPI
   flash à 10–20 MHz.
5. Référence exacte de la TVS et vérification de l'empreinte du switch contre la datasheet C&K.
6. blueTag sur Pico 2 (RP2350) : le README ne parle que du RP2040 ; et décalage des canaux pour démarrer à GP2.
