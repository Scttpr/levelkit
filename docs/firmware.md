# Firmware for the IO-4 brick

Which firmware to flash on the Pico for each use of the IO-4, how to build it, and the host commands.
Build mechanics, pinned commits, licenses and the content of each patch: [`firmware/README.md`](../firmware/README.md).
Board description: [`io4.md`](io4.md).

**Status on 2026-12-03: every firmware below compiles for `pico2` and `pico`; none has been run on an IO-4**
(the board does not exist yet). "Built" in the table means "a UF2 was produced", nothing more. The functional
checks are in [`bringup-io4.md`](bringup-io4.md).

Pins are for carrier socket A: S1 = GP2, S2 = GP3, S3 = GP4, S4 = GP5.

## Use → firmware

| Use | Switch | U1 fitted | Firmware | S1 / S2 / S3 / S4 | Build command | Status |
|---|---|---|---|---|---|---|
| UART | TXU | TXU0204 | debugprobe, stock | – / – / TX / RX | `firmware/build.sh debugprobe` | built, untested |
| SPI flash | TXU | TXU0304 | pico-serprog, pins patched | SCK / MOSI / CS / MISO | `firmware/build.sh pico-serprog` | built, untested |
| JTAG | TXU | TXU0304 | pico-dirtyJtag, board added | TCK / TMS / TDI / TDO | `firmware/build.sh pico-dirtyjtag` | built, untested |
| SWD + UART | LSF | any | debugprobe, stock | SWCLK / SWDIO / TX / RX | `firmware/build.sh debugprobe` | built, untested |
| I²C, SMBus, DDC | LSF | any | rp2040-i2c-interface (i2c-tiny-usb protocol), pins patched | SDA / SCL / – / – | `firmware/build.sh i2c-interface` | built, untested |
| 4-line logic probe | LSF | any | gusmanb logicanalyzer V2, build settings patched | ch 1 / 2 / 3 / 4 | `firmware/build.sh logicanalyzer` | built, untested |
| 4-line logic probe (sigrok) | LSF | any | sigrok-pico, baseline mode | D2 / D3 / D4 / D5 | `firmware/build.sh sigrok-pico` | built, untested |
| JTAG / SWD pin finding | LSF | any | blueTag, channels limited to GP2-5 | CH2 / CH3 / CH4 / CH5 | `firmware/build.sh bluetag` | built, untested; RP2350 experimental upstream |
| AVR ISP | TXU | TXU0304 | not selected | SCK / MOSI / RESET / MISO | – | blocked: no firmware chosen |
| 1-Wire, UPDI, SWIM | LSF | any | not selected | 1 line | – | blocked: no firmware chosen |

Flashing: hold BOOTSEL, plug the Pico, copy `firmware/out/<name>-io4-pico2.uf2` to the `RP2350` drive (or
`picotool load -f <file>.uf2`). A `pico2` UF2 does not load on a Pico 1 and the reverse.

## Rules that follow from the hardware

1. **In TXU mode every output channel drives the target as soon as VREF is present**, whatever the firmware
   does: the Pico-side line is held high by its 4k7 pull-up, so an unused output channel sends a steady high
   through 220 Ω. Connect only the lines that are used. With a TXU0204 as a UART brick, leave S1 unconnected.
2. **The firmware must match the chip fitted on U1.** A Pico pin that drives a line whose TXU channel is an
   input (target → Pico) fights the TXU output. In v0.4 a 100 Ω resistor (RN4) limits that to about 23 to 33 mA per
   line: no damage expected, but it must not be left running. An open TXU input now idles high (permanent target
   pull-ups), so a firmware that holds such a pin low draws this current continuously. Known cases:
   - pico-serprog or pico-dirtyJtag (drive GP3) on a TXU0204 board in TXU mode;
   - debugprobe on a TXU0204 or TXU0304 board in TXU mode once a debugger opens the CMSIS-DAP interface:
     the probe then drives SWDIO (GP3). The SWD pins are high-impedance until then (`PORT_OFF` /
     `probe_gpio_deinit`), so UART-only use is safe as long as no OpenOCD / probe-rs session is started.
3. SWD needs the LSF position (SWDIO is bidirectional).
4. Both sides have 4k7 pull-ups, in both modes (v0.4: the target-side ones are permanent, fed from VREF through
   a Schottky, so an idle line sits 0.2 to 0.3 V under VREF). A logic probe or blueTag is therefore not passive:
   it pulls each target line up through 4k7, and a target that holds a line low in LSF mode sinks about 1.0 mA
   (1.8 V target) to 1.7 mA (5 V target) from the brick.
5. Reset lines are not on the brick: debugprobe reset is GP1, dirtyJtag RST/TRST are GP20/GP21, all at 3.3 V
   and not level-shifted.

## Host commands

Device names are examples (`/dev/ttyACM0`); check `dmesg` after plugging.

### debugprobe: SWD (LSF) and UART (TXU0204 or LSF)

USB 2e8a:000c, CMSIS-DAP v2 plus one CDC serial port (UART1, GP4 TX / GP5 RX, any baud rate set by the host).

```sh
# UART
tio -b 115200 /dev/ttyACM0            # or: picocom -b 115200 /dev/ttyACM0

# SWD through the LSF: start slow, the rising edges are made by 4k7 pull-ups
openocd -f interface/cmsis-dap.cfg -c "adapter speed 500" -f target/rp2040.cfg
probe-rs list
probe-rs info --protocol swd --speed 500
probe-rs read --chip RP2040 --protocol swd --speed 500 b32 0x10000000 16
```

`adapter speed` / `--speed` are in kHz. The firmware starts at 1000 kHz; the highest reliable value through
the LSF is to be measured (bring-up test 11); the estimate is 1 to 2 MHz at 3.3 V with 15 cm wires. Without the GP1 reset line use software
reset (`reset_config none` in OpenOCD, the default for most targets).

### pico-serprog: SPI flash (TXU, TXU0304)

USB CDC serial, serprog protocol. Mode 0 only, CS is S3.

```sh
flashrom -p serprog:dev=/dev/ttyACM0:115200,spispeed=1M            # probe
flashrom -p serprog:dev=/dev/ttyACM0:115200,spispeed=8M -r dump.bin
flashrom -p serprog:dev=/dev/ttyACM0:115200,spispeed=8M -w image.bin
```

The firmware answers with the real clock (`clk_sys / (4 × divider)`, at most 37.5 MHz on a Pico 2, 31.25 MHz
on a Pico). Start at 1M on an unknown board, read twice and compare. MISO is sampled on the rising SCK edge
half a period after MOSI changes, so the usable speed is set by the round trip through 220 Ω, the wires and
two TXU channels (bring-up test 6). The serprog "pin state" command is not implemented upstream: SCK, MOSI and
CS stay driven; the target is released by removing VREF (or the wires). The flash chip must be powered by the
target or a bench supply: the brick does not supply VREF.

### pico-dirtyJtag: JTAG (TXU, TXU0304)

USB 1209:c0ca (DirtyJTAG protocol) plus one CDC UART bridge on GP16 TX / GP17 RX (socket C).

```sh
openFPGALoader --cable dirtyJtag --freq 1000000 --detect
openFPGALoader --cable dirtyJtag --freq 6000000 bitstream.bit
jtag                                   # UrJTAG
jtag> cable dirtyjtag
jtag> frequency 1000000
jtag> detect
```

Clock = `clk_sys / (4 × divider)`, divider ≥ 2: at most 18.75 MHz on a Pico 2. TDO has the firmware's internal
pull-down, overridden by the brick's 4k7 pull-up. TRST (GP21) is driven low after start-up: leave it
unconnected unless it is wanted.

### rp2040-i2c-interface: I²C (LSF)

USB 1c40:0534, handled by the mainline Linux `i2c-tiny-usb` driver; no host software to install besides
`i2c-tools`. SDA = S1, SCL = S2. The brick supplies the pull-ups (4k7 to VREF), in parallel with the target's.

```sh
sudo modprobe i2c-dev
sudo modprobe i2c-tiny-usb             # 100 kHz (delay=10 µs)
sudo modprobe -r i2c-tiny-usb && sudo modprobe i2c-tiny-usb delay=2   # 400 kHz (500 kHz asked, capped by the firmware)
i2cdetect -l                           # find "i2c-tiny-usb at bus ..."
i2cdetect -y 9
i2cdump -y 9 0x50
```

The firmware computes `1 000 000 / delay` Hz and caps it at 400 kHz. Upstream calls itself a proof of concept;
the last commit is from 2026-08. The alternative looked at, adafruit/u2if (I2C1 on GP2/GP3 by default, last
commit 2025-01), needs its Python library on the host and was not built.

### Logic probe (LSF)

Two firmwares are built; pick by host software.

- **gusmanb logicanalyzer**: USB CDC (1209:3020), used with the project's LogicAnalyzer application or
  `TerminalCapture` (.NET, from the upstream releases). Channels 1 to 4 are S1 to S4. Simple edge trigger
  works on any channel; complex and fast triggers need a jumper between GP0 and GP1 on the Pico (upstream
  design). The build has turbo mode off; the firmware still runs the Pico at 200 MHz.
- **sigrok-pico** (baseline): D2 to D5 are S1 to S4. Needs a libsigrok with the `raspberrypi-pico` driver;
  upstream states that PulseView 0.4.2 and sigrok-cli 0.7.2 do not have it (use nightly builds).

```sh
sigrok-cli -d raspberrypi-pico:conn=/dev/ttyACM0:serialcomm=115200/flow=0 --scan
sigrok-cli -d raspberrypi-pico:conn=/dev/ttyACM0:serialcomm=115200/flow=0 \
  --config samplerate=1000000 --channels D2,D3,D4,D5 --samples 100000 -o capture.sr
```

Lighter alternative for one or two lines: TXU mode with a TXU0204 gives two inputs (S2 and S4) that load the
target only with the 4k7 pull-up to VREF and sink nothing from the host side. S1 and S3 are then outputs driven
high: leave them unconnected (rule 1).

### blueTag: pin finding (LSF)

USB CDC serial menu. Only GP2 to GP5 are scanned.

```sh
tio /dev/ttyACM0
# press a key, then:  j = JTAG scan, s = SWD scan, p = toggle pin pulsing, h = help
# answer "4" to "number of channels" (JTAG needs 4, SWD accepts 2 to 4)
```

Results read `TCK=CH2` and so on: CHn is GPn, so CH2..CH5 = S1..S4. Limits to keep in mind:

- 4 candidates only: 24 JTAG orders or 12 SWD pairs per placement of the wires.
- blueTag's own pull-up / pull-down tricks ("pin pulsing") use the Pico's internal ~50-80 kΩ pulls, which the
  brick's 4k7 pull-ups override. Whether the scans stay reliable through the LSF is a bench question.
- blueTag has no UART scan in this version (the menu offers JTAG and SWD scans only).
- The adapter modes in the menu (`U`, `F`, `O`, `C`) use upstream's fixed pins (GP0-GP4) and do not match
  the brick. After a scan, flash debugprobe, pico-dirtyJtag or pico-serprog.
- On RP2350 upstream ships "experimental" builds only. If the Pico 2 build misbehaves, use the `pico` UF2 on
  a Pico 1.

## Other sockets

All patches target socket A. For B (GP6-9) or C (GP16-19): serprog, dirtyJtag and blueTag take any GPIO;
debugprobe needs SWDIO = SWCLK + 1 and a UART1 pin pair (GP8/GP9 fits socket B S3/S4, GP4/GP5 socket A); the
I²C firmware needs an SDA/SCL pair of one controller (GP6/7 = I2C1, GP16/17 = I2C0, GP18/19 = I2C1) and the
matching `I2C_INST`; both logic analyzers sample a contiguous range starting at a base pin.

## Reproducibility: the toolchain is not pinned yet

The upstream firmware sources are pinned by commit hash. The toolchain is not: `build.sh` uses the flake
reference `nixpkgs` from the machine's registry, so pico-sdk, picotool, pioasm, GCC and CMake follow whatever
nixpkgs the builder has. The builds of 2026-12-03 used a local nixpkgs 26.11 snapshot with no recorded revision
(pico-sdk 2.3.1, Arm GNU Toolchain 15.3.Rel1, CMake 4.4.4); the UF2 hashes in `firmware/out/SHA256SUMS` are
tied to that. `NIXPKGS=github:NixOS/nixpkgs/<rev> firmware/build.sh` already works, but nothing records the
revision. Two ways to pin it, neither implemented:

1. **`flake.nix` + `flake.lock` in `firmware/`** (preferred). The flake has one input (`nixpkgs`) and exposes a
   dev shell with cmake, ninja, gcc-arm-embedded, python3, picotool, pioasm and pico-sdk with submodules;
   `build.sh` runs inside `nix develop ./firmware` instead of `nix shell nixpkgs#…`. `flake.lock` stores the
   revision and its hash and is committed; `nix flake update` is the only way the toolchain changes, and the
   diff of the lock file shows it.
2. **A fixed nixpkgs tarball URL** as the default of `NIXPKGS` in `build.sh`, for example
   `https://github.com/NixOS/nixpkgs/archive/<40-hex-commit>.tar.gz`, with the commit written in the script.
   No extra file, but no content hash either unless the script passes one (`builtins.fetchTarball` with
   `sha256`), and it is easy to override without leaving a trace.

Either way, pick the revision by rebuilding the 14 UF2 files with it and recording the new `SHA256SUMS`. Whether
the output is bit-for-bit reproducible between two machines on the same revision has not been checked
(debugprobe embeds a git-derived version string; build paths may leak into the ELF, not necessarily the UF2).
