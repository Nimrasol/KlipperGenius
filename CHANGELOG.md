# Changelog

## v1.4.1 (2026-11-27)

- User manual: access from outside the home network with a Cloudflare Tunnel behind Cloudflare
  Access, and the nginx setting that lets only requests that passed Access control the printer.

## v1.4.0 (2026-11-27)

- Network name as on the J1: More -> Network holds WLAN and **Network Name**; the printer answers as
  `<name>.local` (default `genius`). `install.sh` lets avahi follow the host name and resolves a
  new name at once (nss myhostname).
- Manual: the network page, the web interface at `http://genius.local`.

## v1.3.0 (2026-11-27)

- Wi-Fi in KlipperScreen (More -> Network): `install.sh` adds the polkit rule that lets it scan and
  connect (it reported "not authorized").
- User manual: the web interface (Mainsail on port 8080) and who may reach it.

## v1.2.1 (2026-11-27)

- The automatic main board flash looks for the board before building: with the printer switched off
  Klipper starts at once instead of building for a minute on every boot.

## v1.2.0 (2026-11-27)

- Klipper flashes the main board itself when it starts after a Klipper or firmware update
  (`klipper.service` drop-in), so updates from the screen need no SSH.
- `genius_mcu_update.sh` refuses to flash while a print runs.
- Load / Unload on the Extrude page work: `LOAD_FILAMENT` and `UNLOAD_FILAMENT` macros.
- The touch screen firmware can be rebuilt: `tft/build.sh`; `FrameBuffer.c` lives only in `tft/`.
- The tests run on every push (GitHub Actions).

## v1.1.1 (2026-11-27)

- KlipperGenius.service is enabled, so Moonraker finds it and can restart KlipperScreen and the
  stream after an update (v1.1.0 left it unknown to Moonraker).

## v1.1.0 (2026-11-27)

- Updates of KlipperGenius restart KlipperScreen and the touch screen stream (KlipperGenius.service),
  so changes of the home page, theme and stream show at once.
- `genius_mcu_update.sh` builds the firmware for the Klipper the Pi runs and stops if it is not the
  tested one, instead of flashing a firmware Klipper would refuse.
- The touch screen update refuses files that are no firmware for this screen (they left it at
  "booting").
- The stream sends the whole picture every 30 seconds, so a damaged window command leaves no stain.
- Tests: baud divisor of the bridge (`firmware/klipper/test_divisor.sh`); the release check notices a
  new touch screen firmware without a new `FB_VERSION`.
- Removed the Marlin test mode of `fbhost.py` (the touch screen firmware talks 2.25 Mbaud only).

## v1.0.1 (2026-11-27)

- More menu: no Macros entry; the only macro, the service position, has its button on the home page
  (the 13th tile pushed the menu off the screen).
- README and user manual with screenshots of every page.

## v1.0.0 (2026-11-27)

- Klipper on the MKS SGen L V2 of the Genius, configuration from its Marlin setup, verified on the
  printer (endstops, BLTouch, directions, homing, heaters).
- KlipperScreen on the original touch screen: main board patch for a second USB serial port bridged
  to UART0, touch screen firmware that draws the streamed picture and reports touches, `fbhost.py`.
- Look of the Snapmaker J1 theme in Genius blue, home page with heaters, Home All, service position,
  Motors and Heaters off, Print, Move and Mesh.
- Own update manager entry; Klipper, Moonraker and KlipperScreen pinned to the tested versions.
