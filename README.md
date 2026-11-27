# KlipperGenius

Klipper for a modified Artillery Genius (MKS SGen L V2, BLTouch, E3D Hemera Revo) with
**KlipperScreen on the original touch screen**: the Pi renders KlipperScreen on a virtual
320x240 screen and streams it over the one USB cable to the printer; the main board passes the
picture on to the touch screen and its touches back.

```
Pi ── USB ──> SGen L V2 ── CDC 0: Klipper
                        └─ CDC 2: bytes 1:1 to UART0 (2.25 Mbaud) ──> TFT (own firmware: draws, reports touches)
```

## Contents

| Path | What |
|---|---|
| `config/genius.cfg` | printer configuration (from the Marlin config of the printer, verified on it) |
| `firmware/` | Klipper patch for the main board: second USB serial port bridged to UART0; `build.sh` |
| `tft/` | touch screen firmware (patch for the BIGTREETECH TouchScreenFirmware, prebuilt `MKSTFT28.bin`) and `fbhost.py`, the stream |
| `klipperscreen/` | add-on (home page in the style of the Snapmaker J1, Genius buttons) and theme |
| `moonraker/` | update manager entry and the pinned versions of Klipper, Moonraker, KlipperScreen |
| `systemd/` | virtual screen, KlipperScreen on it, TFT stream |
| `scripts/` | firmware updates of main board and touch screen, version pins |

## Updates

KlipperGenius is its own entry in the update manager. Klipper, Moonraker and KlipperScreen stay
unmodified checkouts and are offered **only up to the versions in `versions.conf`**: a release of
KlipperGenius that is tested with newer versions moves the pins. Update KlipperGenius first, then
the others.

After a Klipper update or a change of `firmware/`: `scripts/genius_mcu_update.sh` (builds the
patched firmware and flashes it through the SD card of the main board).
After a change of `tft/`: `scripts/genius_tft_update.sh` (sends the new touch screen firmware over
the bridge when its version differs).

Release: bump `FB_VERSION` (tft) when the touch screen firmware changes, run
`scripts/genius_versions.py` after editing `versions.conf`, tag `vX.Y.Z`.

## Install

On a Pi with Klipper, Moonraker and KlipperScreen at the versions of `versions.conf`:

    git clone https://github.com/Nimrasol/KlipperGenius.git ~/KlipperGenius
    ~/KlipperGenius/install.sh
    ~/KlipperGenius/scripts/genius_mcu_update.sh   # needs a FAT32 SD card in the main board

The touch screen gets its firmware once from its SD card: `tft/MKSTFT28.bin` plus the `TFT28`
fonts/icons and `config.ini` of the BIGTREETECH TouchScreenFirmware; later updates go over the bridge.

## License

GNU GPLv3, as Klipper, KlipperScreen and the BIGTREETECH TouchScreenFirmware it builds on.
