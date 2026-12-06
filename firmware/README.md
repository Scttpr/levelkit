# levelkit firmware builds

Nothing here is original firmware. `build.sh` fetches existing upstream projects at a pinned commit, applies a
small pin patch where one is needed, and builds UF2 files for the Pico 2 (RP2350) and the Pico (RP2040).
How to use each firmware on the bench: [`docs/firmware.md`](../docs/firmware.md).

```sh
firmware/build.sh                      # all firmwares, pico2 + pico
firmware/build.sh pico-serprog bluetag # only these
BOARDS=pico2 firmware/build.sh         # one board
```

Output: `firmware/out/<name>-io4-<board>.uf2` plus `SHA256SUMS`. The script drops a `.gitignore` containing `*`
into `out/`, so the binaries cannot be committed by accident.

## Requirements

Only `nix` (flakes enabled) and network access. The script re-executes itself in
`nix shell nixpkgs#{cmake,ninja,gcc-arm-embedded,python3,git,gcc}` and takes `pico-sdk` (with submodules, for
TinyUSB), `picotool` and `pioasm` from nixpkgs, so the SDK does not download or build its own tools.

| Variable | Default | Meaning |
|---|---|---|
| `NIXPKGS` | the repository flake (pinned by `flake.lock`) | Flake reference for the toolchain. Override e.g. with `github:NixOS/nixpkgs/<rev>` for a one-off build. |
| `WORK` | `~/.cache/levelkit-fw` | Upstream checkouts and build trees. Never inside the repository. |
| `OUT` | `firmware/out` | UF2 destination. |
| `BOARDS` | `pico2 pico` | `PICO_BOARD` values to build. |

The upstream sources are pinned by commit hash. The toolchain is pinned too: by default `NIXPKGS` is the
repository flake, whose nixpkgs revision and hash are recorded in `flake.lock`, and `nix flake update` is the
only way the toolchain changes. Set `NIXPKGS=github:NixOS/nixpkgs/<rev>` to build against another nixpkgs
once.

Last full run, 2026-12-03: all 14 UF2 files built (7 firmwares × 2 boards) with pico-sdk 2.3.1, picotool 2.3.1,
Arm GNU Toolchain 15.3.Rel1, CMake 4.4.4 (nixpkgs 26.11). None has been run on hardware yet.

## Layout

```
firmware/
  build.sh
  <name>/upstream.env   REPO, COMMIT, LICENSE, SUBDIR (CMake project dir), SUBMODULES
  <name>/*.patch        applied in name order with `git apply --ignore-whitespace`
  out/                  build output, ignored
```

Patches are stored with LF line endings. blueTag and logicanalyzer use CRLF upstream, which is why the patches
are applied with `--ignore-whitespace`.

## Pinned upstreams

Pins are for a brick on carrier socket A: S1 = GP2, S2 = GP3, S3 = GP4, S4 = GP5.

| Name | Upstream | Commit inspected and built | License | Patch | S1 / S2 / S3 / S4 |
|---|---|---|---|---|---|
| `debugprobe` | raspberrypi/debugprobe | `262f9625d75a2bad8d76cc228ee5e21ca3a64d3a` (v2.3.1 + 8) | MIT | none | SWCLK / SWDIO / UART TX / UART RX |
| `pico-serprog` | stacksmashing/pico-serprog | `7f4c4b7c948ee774bdb7e5b2040d67154c8916f8` | GPL-3.0 (PIO SPI code BSD-3-Clause) | `io4-pins.patch` | SCK / MOSI / CS / MISO |
| `pico-dirtyjtag` | phdussud/pico-dirtyJtag | `52d06287f064a6d5d4ce9e51005f574f94cae527` | MIT | `io4-board.patch` | TCK / TMS / TDI / TDO |
| `bluetag` | Aodrulez/blueTag | `318101bd124735decffd87a7994ecd219f9d7d53` (v2.1.2 + 2) | MIT | `io4-channels.patch` | CH2 / CH3 / CH4 / CH5 |
| `i2c-interface` | Nicolai-Electronics/rp2040-i2c-interface | `b46ae69a74c5b985fd07bb00ddfeebca6c0d586e` | MIT | `io4-pins.patch` | SDA / SCL / – / – |
| `logicanalyzer` | gusmanb/logicanalyzer (`Firmware/LogicAnalyzer_V2`) | `4e88df784e4879c1f180456a72d71910dd15faf1` (v6.0.0.1 + 15) | GPL-3.0 | `io4-build.patch` | channel 1 / 2 / 3 / 4 |
| `sigrok-pico` | pico-coder/sigrok-pico (`pico_sdk_sigrok`) | `9b7d1442be236d38c87959eb1475ce17a6e2cdd9` | GPL-3.0 | `io4-baseline.patch` | D2 / D3 / D4 / D5 |

Submodules fetched: debugprobe `freertos` (recursively, because the RP2350 port lives in a nested submodule;
without it the pico2 configure step fails), blueTag `src/modules/cmsis-dap/CMSIS_5`.

The GPL-3.0 firmwares (pico-serprog, logicanalyzer, sigrok-pico) may be redistributed as UF2 only together with
the corresponding source: this directory (pin + patch + script) is that source offer. Keep it next to any
binary that is published.

## What each patch does, and why the mapping is valid

Pin-order constraints were read in each upstream's PIO programs and init code, not assumed.

- **debugprobe**: no patch. `include/board_pico_config.h` (used for `pico` and `pico2`) sets `PROBE_IO_RAW`,
  SWCLK = GP2, SWDIO = GP3 (`PROBE_PIN_OFFSET` 2; SWCLK is the side-set pin, SWDIO the out/in pin, and
  `pio_sm_set_consecutive_pindirs(.., PROBE_PIN_OFFSET, 2, ..)` needs SWDIO = SWCLK + 1: satisfied), UART1
  TX = GP4, RX = GP5. Reset is GP1, which the brick does not carry. Upstream documents the Pico 2 build
  (`-DPICO_BOARD=pico2`, output `debugprobe_on_pico2.uf2`).
- **pico-serprog**: four `#define`s in `main.c`. `spi_cpha0` uses one side-set pin (SCK), one out pin (MOSI),
  one in pin (MISO), each set separately; CS is a plain GPIO. No adjacency requirement. Upstream default
  (CS GP1, SCK GP2, MOSI GP3, MISO GP4) does not fit the TXU0304 because MISO would land on an output channel.
- **pico-dirtyjtag**: adds a `BOARD_LEVELKIT_IO4` block to `dirtyJtagConfig.h` and makes it the default.
  `djtag_tdo` uses one side-set pin (TCK), one out pin (TDI), one in pin (TDO); TMS, RST, TRST are plain GPIOs.
  No adjacency requirement. RST = GP20 (input with pull-up, open-drain emulation) and TRST = GP21 (driven
  push-pull, low after init) stay on the carrier spare pins at 3.3 V, not level-shifted. The second CDC UART
  of upstream (uart1 on GP4/GP5) collides with TDI/TDO, so the patch keeps one bridge on uart0 GP16/GP17
  (socket C, S1/S2: fits a second brick with a TXU0204).
- **bluetag**: upstream uses the loop index directly as the GPIO number, from GPIO0, for up to 16 channels;
  there is no base or count setting. The patch adds `chBase` (2) and sets `maxChannels` to 4 in the scan and
  init loops, so only GP2..GP5 are touched. It also changes the scan loops from `<= channelCount` to
  `< chBase + channelCount`: upstream scans one GPIO more than the number entered, which would reach GP6.
  Results are printed as `CH2`..`CH5` = GP2..GP5 = S1..S4. No PIO is used (bit-banged). The adapter modes
  of blueTag (`U`, `F`, `O`, `C` and the GP26-28 boot straps) keep their fixed upstream pins and are **not**
  remapped: flash the dedicated firmware once the pinout is found. RP2350: upstream builds it
  (`-DPICO_PLATFORM=rp2350`) and labels it experimental.
- **i2c-interface**: hardware I2C, so the pins must be an I2C pair of the same controller: GP2 = I2C1 SDA,
  GP3 = I2C1 SCL (GP4/GP5 would be I2C0). Upstream at this commit takes the pins from the board header
  (`PICO_DEFAULT_I2C_*`, GP4/GP5 on a Pico) while the code uses `i2c1`: that combination cannot work on a
  stock Pico or Pico 2. The patch hard-codes GP2/GP3 and keeps `i2c1`.
- **logicanalyzer**: the Pico 2 and Pico board types already map channels 1..24 from GP2 (`INPUT_PIN_BASE 2`,
  `pinMap[] = {2,3,4,5,..}`), so no pin change. The patch turns `TURBO_MODE` off (upstream default enables a
  400 MHz overclock with the core voltage raised to 1.30 V), lets `BOARD_TYPE` be chosen from the command
  line, and makes the VS Code helper include optional (the configure step fails without it otherwise). The
  non-turbo build still runs the system clock at 200 MHz, as upstream does.
- **sigrok-pico**: `PICO_MODE` 2 → 0 (baseline). Upstream HEAD defaults to the 32-channel mode sampling from
  GPIO0; baseline samples `in pins` from GP2 (D2..D22), GP0 is a debug UART TX.

## Not covered

AVR ISP, 1-Wire, UPDI and SWIM have no firmware selected yet (`docs/io4.md` lists them as open). Sockets B and
C need other pin sets: change the patch, not the script.
