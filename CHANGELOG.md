# Changelog

Changes collect under **Unreleased**; a version tag is set only for a stable release.

## Unreleased

- Save Z of a babystep (Z_OFFSET_APPLY_PROBE + SAVE_CONFIG without restart) counted twice on the
  next print: the G-code Z offset stayed. It is reset now as a restart did, with the position
  shifted, so a running print keeps its height.
- A cancelled vibration test left the acceleration at 1000: CANCEL_PRINT and the end of the test
  restore the configured limits (`_GENIUS_RESET_LIMITS`).
- Service dialog without coordinates (they drifted from the macro once); vibration bands checked
  against the touch screen list; case light self-check (`klipperscreen/test_light.py`) in CI.
- Case light switches at once, also while a print heats up: the touch screen sets it through a
  klippergenius endpoint instead of SET_PIN, which waited behind M109 / M190 and long moves (the
  switch seemed not to stay). The Case Light switch is now the choice, kept over Klipper restarts
  (`klippergenius.case_light`): the off timer only darkens the light, the switch stays on and the
  next touch or print start / end brings the light back. Before, the timer and restarts turned
  the switch off, so the light never came back.
- Touch correction in the stream host (`TOUCH_CAL` in tft/fbhost.py), fitted to 54 taps on nine
  crosses: the TFT's own calibration put taps up to 28 px inside on the right and bottom, so
  buttons at the edge were hard to hit; mean error 14.8 -> 8 px.
- Vibration compensation after Klipper's guide (Resonance_Compensation, no accelerometer):
  `[input_shaper]` with MZV, off until measured; the test is Klipper's ringing tower
  (`scripts/ringing_tower.stl`) as a vase at 80 mm/s with TUNING_TOWER raising the acceleration
  from 1500 by 500 every 5 mm, compensation and pressure advance off; on the touch screen N
  ripples and their length D per axis give 80 * N / D (first tries, a square with frequency
  bands and the J1 model, are replaced) (`gcodes/genius_vibration_test.gcode`
  from `scripts/genius_vibration_test.py`, linked into the file list by install.sh), and More ->
  Calibrate -> Vibration to keep the frequency of X and Y (`GENIUS_SET_VIBRATION_FREQ`, kept in
  `klippergenius_variables.cfg`, applied at startup). Calibrate holds Z Offset too;
  KlipperScreen's accelerometer Input Shaper page is hidden. CANCEL_PRINT restores the kept
  frequencies after a cancelled test.
- `pressure_advance: 0.0` in `[extruder]`, to be measured.
- X / Y: `full_steps_per_rotation: 400` (0.9 degree motors), `rotation_distance: 39.6`; the steps
  per mm (161.6, from Marlin) and so the moves stay the same.
- Print page fits 320x240: the main view shows the remaining time (with the end time) and no
  elapsed row, so Pause / Cancel / Tuning are no longer cut off; the time view (a tap on it) keeps
  elapsed, left and total, without the slicer, file and filament estimates.
- CANCEL_PRINT lifts Z only when homed (it failed before for a print cancelled before G28).
- Installed nozzle of the Hemera (swappable nozzles): More -> Nozzle on the touch screen or
  `GENIUS_SET_NOZZLE DIAMETER=`, kept in `klippergenius_variables.cfg`, shown on the home page.
  As on the J1, a print sliced for another nozzle (Cura header, PrusaSlicer / OrcaSlicer settings)
  asks first, on the touch screen and in Mainsail (`SDCARD_PRINT_FILE` macro, `[respond]`).
  Limits moved to the print menu only, so More keeps 12 tiles. `max_extrude_cross_section: 5` for
  nozzles up to 0.8 mm. The Temperature page has a nozzle button with the installed size beside
  Cooldown (now the snowflake alone), opening the choice.
- Service dialog shows X 118 (the service position since the bed centre change).
- Main board fan on FAN2 (P1.4) as `[controller_fan board_fan]`: on while motors or heaters are
  on, off 5 minutes after them.
- `PAUSE` / `RESUME` macros (Mainsail asked for them): retract 1 mm, lift 10 mm, park at X 0 with
  the bed at the front; back to the print position on resume.
- Save Config without restarting Klipper, as on the J1 (`klippy/extras/klippergenius.py`,
  `[klippergenius]`): the probe Z offset and bed mesh profiles are written to printer.cfg and
  applied at once, homing and heaters stay; other results (PID) still restart Klipper. Existing
  installs: run install.sh again before restarting Klipper (it links the module).
- The saved bed mesh (profile `default`) is active after every start of Klipper, so every print
  uses it; Klipper itself no longer loads it.
- Probe z_offset only in the SAVE_CONFIG block of printer.cfg (install.sh starts it with Marlin's 1.02):
  with it in genius.cfg Klipper refused SAVE_CONFIG after PROBE_CALIBRATE. Existing installs: add
  `#*# [bltouch]` / `#*# z_offset = ...` to the SAVE_CONFIG block of printer.cfg before updating.
- Bed centre measured on the plate: 118/120 (was 115/115); home point, service position and bed mesh
  centred on it, probe X 40..196, Y 59..181 (was 49..220, 10..182).
- Z Offset page: Raise / Lower Nozzle with up / down arrows, as on the move page.
- Touch screen backlight (PD14, the one free pin the bootloader sets as an output): off with KlipperScreen's screen
  saver, on with the next touch; touch screen firmware 4.

- Case light on P1.19 (`[output_pin light]`, the switch is active low): `SET_PIN PIN=light VALUE=1` / `VALUE=0`.
- Light page as on the J1 (More and the print menu): case light on/off, off after a time without
  touch with its own time while printing, back on with the next touch; the display's screen saver
  times below. Bed Mesh leaves More (it is on the home page).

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
