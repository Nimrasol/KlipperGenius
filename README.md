# Klipper for the Artillery Genius

<p align="center">
<img src="docs/manual/home.png" width="640" alt="Home page on the original Genius touch screen">
</p>

<p align="center">
<a href="docs/Manual.md"><img src="https://img.shields.io/badge/User_manual-every_screen,_step_by_step-1e88e5?style=for-the-badge&logo=bookstack&logoColor=white" alt="User manual: every screen, step by step"></a>
</p>

## What it is

**Your Artillery Genius with Klipper — and KlipperScreen on its original touch screen.**

KlipperGenius runs [Klipper](https://github.com/Klipper3d/klipper) on a modified Artillery
Genius and keeps the touch screen of the printer: it shows
[KlipperScreen](https://github.com/KlipperScreen/KlipperScreen) in the look of the Snapmaker J1
display of [KlipperSnapmakerJ1](https://github.com/Nimrasol/KlipperSnapmakerJ1), in Genius blue,
with a home page made for the small 2.8" screen.

No new screen, no new cable: the Raspberry Pi stays outside the printer and is connected with
the one USB cable it already used for the main board.

## How it works

```
Raspberry Pi ── USB ──> MKS SGen L V2 ─┬─ USB serial port 0: Klipper
  KlipperScreen on a                    └─ USB serial port 2: bytes 1:1 to UART0 (2.25 Mbaud)
  virtual 320x240 screen                                     │
  fbhost.py: streams the changed                             ▼
  parts, feeds the touches back        original touch screen (own firmware: draws the picture,
                                                              reports the touches)
```

- **Main board:** Klipper with a small patch: the board offers a second USB serial port, whose
  bytes go unchanged to the touch screen connector (UART0). The Klipper protocol on the first
  port is not touched, so printing is not slowed down by the screen.
- **Touch screen:** its own firmware, built on the
  [BIGTREETECH TouchScreenFirmware](https://github.com/bigtreetech/BIGTREETECH-TouchScreenFirmware):
  it only draws compressed picture parts and reports touches. Later versions arrive over the
  cable, the SD card of the screen is needed only once.
- **Raspberry Pi:** KlipperScreen draws on a virtual screen; `fbhost.py` sends what changed and
  turns the touches into taps. A page change takes well under a second.

## Features

- **KlipperScreen on the screen you know.** Temperatures, move, extrude, fans, fine tuning,
  bed mesh, Z offset, console, updates — in the dark J1 look with solid Genius blue buttons and
  larger text for the small screen.
- **A home page for the daily work.** Nozzle and bed with temperature, target and ON/OFF,
  Home All, a **service position** (nozzle to the front, 100 mm up, for cleaning and nozzle
  changes), motors and heaters off, and Print, Move and Mesh below.
- **All of Klipper.** Bed mesh with the BLTouch, input shaping (found with a test print as on
  the J1, no accelerometer), pressure advance, macros, the configuration in plain text, and
  Moonraker for the slicer and web interfaces.
- **Swappable nozzles.** The installed size is set on the screen; a print sliced for another one
  asks first, as on the J1.
- **Found by name.** The printer answers as `genius.local`, with Mainsail at
  `http://genius.local`; the name can be changed on the screen (More → Network → Network Name),
  as on the J1.
- **Updates in one place.** KlipperGenius is its own entry in the update manager; Klipper,
  Moonraker and KlipperScreen are offered only up to the versions it is tested with.
- **Firmware updates without opening the printer.** The main board is flashed through its SD
  card, the touch screen over the cable.
- **The way back stays open.** The Marlin firmware of the printer can be flashed again.

## A closer look

<table>
<tr>
<td><img src="docs/manual/move.png" width="400" alt="Move"></td>
<td><img src="docs/manual/temperature-keypad.png" width="400" alt="Temperature with keypad"></td>
</tr>
<tr>
<td>Move: arrows as the printer moves (Y+ brings the bed to the front)</td>
<td>Temperature: presets, graph, a keypad that fits the screen</td>
</tr>
<tr>
<td><img src="docs/manual/more.png" width="400" alt="More menu"></td>
<td><img src="docs/manual/update.png" width="400" alt="Update"></td>
</tr>
<tr>
<td>More: every function on one page, short names</td>
<td>Updates: KlipperGenius first, the others up to its tested versions</td>
</tr>
</table>

**See every screen in the [user manual](docs/Manual.md).**

## Hardware

This project is made for one modified Genius; check yours against the table before using
`config/genius.cfg`.

| Part | This printer | Stock Genius |
|---|---|---|
| Main board | **MKS SGen L V2** (LPC1769), 5x TMC2209 (UART) | MKS Gen L clone |
| Touch screen | original Artillery **TFT Controller V1.2** (STM32F107, 320x240) | same |
| Probe | BLTouch (clone), offset X+39 Y-48 | none |
| Hotend / extruder | E3D Hemera Revo | Titan clone |
| Bed | 230 x 230 mm | 220 x 220 mm |
| Z | two motors on the Z driver (parallel connectors) | same |
| Host | Raspberry Pi 4, outside the printer, USB to the main board | — |

## Installation

Needs a Raspberry Pi with Klipper, Moonraker and KlipperScreen at the versions of
[`versions.conf`](versions.conf), Xvfb, and the Pi connected to the main board by USB.

1. **Install the package** on the Pi:

       git clone https://github.com/Nimrasol/KlipperGenius.git ~/KlipperGenius
       ~/KlipperGenius/install.sh

   It links the printer configuration, the KlipperScreen add-on and theme, the update manager
   entry and the services; Klipper and KlipperScreen stay unmodified.
2. **Main board firmware:** put a FAT32 micro SD card into the SGen L V2. From Marlin: build the
   firmware with `~/KlipperGenius/firmware/build.sh`, copy `out/klipper.bin` as `firmware.bin` to
   the card (Marlin offers it as a USB disk) and switch the printer off and on. Later updates flash
   Klipper itself when it starts, through the same card.
3. **Touch screen firmware, once:** copy to a FAT32 micro SD card (8 GB or less) `tft/MKSTFT28.bin`,
   and the folder `TFT28` and `config.ini` from the
   [BIGTREETECH TouchScreenFirmware](https://github.com/bigtreetech/BIGTREETECH-TouchScreenFirmware/tree/master/Copy%20to%20SD%20Card%20root%20directory%20to%20update)
   (theme *Unified Menu Material*). Insert the card into the slot on the front, switch on and wait
   about a minute. Leave the card in the screen: later updates are stored on it.
4. **Restart** the services; the home page appears on the touch screen:

       sudo systemctl restart moonraker klipper KlipperScreen klipperscreen-tft

5. **Check and calibrate** before the first print, as in the
   [user manual](docs/Manual.md#first-start-check-and-calibrate): endstops, probe, directions,
   Z offset, bed mesh.

> [!CAUTION]
> Do not put files named `mks_pic` / `mks_font` (folders of the stock MKS firmware) on the card of
> the touch screen while the stock firmware is on it: the stock firmware erases its icons when it
> finds them.

## Updates

| What changed | What to do |
|---|---|
| KlipperGenius | **Update** in the update panel (KlipperScreen or the web interface) |
| Klipper (after a KlipperGenius update freed a newer one) | **Update** in the update panel; at its next start Klipper builds and flashes the matching main board firmware itself (about a minute) |
| touch screen firmware (`tft/`) | `scripts/genius_tft_update.sh` (rebuild it with `tft/build.sh`) |
| Moonraker, KlipperScreen, system packages | **Update** in the update panel |

Klipper, Moonraker and KlipperScreen are pinned to the versions of `versions.conf`: the update
panel offers them only up to there. **Update KlipperGenius first**, then the others.

## Back to Marlin

The Marlin firmware of this printer is in
[MarlinForArtilleryGenius](https://github.com/Nimrasol/MarlinForArtilleryGenius) (environment
`LPC1769`). Copy its `firmware.bin` to the SD card of the main board and switch the printer off
and on. The touch screen needs a firmware that talks to Marlin again (stock Artillery or
BIGTREETECH), flashed from its SD card.

## Documentation

| Document | Content |
| --- | --- |
| [User manual](docs/Manual.md) | every screen, first start and calibration, updates, troubleshooting |
| [`config/genius.cfg`](config/genius.cfg) | printer configuration, with where each value comes from |
| [`firmware/`](firmware) | main board patch (second USB serial port bridged to UART0) and build |
| [`tft/`](tft) | touch screen firmware patch, prebuilt firmware, the stream (`fbhost.py`) |
| [CHANGELOG](CHANGELOG.md) | changes per release |

## License

GNU GPLv3, see [LICENSE](LICENSE), like Klipper, KlipperScreen and the BIGTREETECH
TouchScreenFirmware this project builds on.
