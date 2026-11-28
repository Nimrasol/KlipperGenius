# Changelog

Changes collect under **Unreleased**; a version tag is set only for a stable release.

## Unreleased

- Case light on P1.19 (`[output_pin light]`, the switch is active low): `SET_PIN PIN=light VALUE=1` / `VALUE=0`.

## v1.0.0 (2026-11-27)

First stable release.

- Klipper on the MKS SGen L V2 of the Genius, configuration from its Marlin setup, verified on the
  printer (endstops, BLTouch, directions, homing, heaters); filament macros for Load / Unload and a
  service position.
- KlipperScreen on the original touch screen: main board patch for a second USB serial port bridged
  to UART0, touch screen firmware that draws the streamed picture and reports touches, `fbhost.py`.
- Look of the Snapmaker J1 theme in Genius blue, J1-style home page (heaters, Home All, Service,
  Motors and Heaters off, Print, Move, Mesh), More menu in the order of the J1, Network with WLAN and
  Network Name (`genius.local`).
- Own update manager entry; Klipper, Moonraker and KlipperScreen pinned to the tested versions.
  Updates restart KlipperScreen and the stream; after a Klipper update Klipper flashes the main board
  itself (not while printing).
- Touch screen firmware rebuilt with `tft/build.sh` and updated over the cable; refuses files that are
  no firmware for this screen.
- Tests on every push (GitHub Actions). README and user manual with screenshots, including the web
  interface and access from outside with a Cloudflare Tunnel behind Cloudflare Access.
