#!/bin/bash
# Build and flash the main board firmware (MKS SGen L V2) through the SD card of the board.
# Needed after a Klipper update or a change of firmware/klipper. Stops Klipper while flashing.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
KLIPPER_DIR="${KLIPPER_DIR:-$HOME/klipper}"
BIN=$("$REPO_DIR/firmware/build.sh")
PORT=$(ls /dev/serial/by-id/usb-Klipper_lpc1769_*-if00)

sudo systemctl stop klipper
trap 'sudo systemctl start klipper' EXIT
"$KLIPPER_DIR/scripts/flash-sdcard.sh" -f "$BIN" -d "${BIN%.bin}.dict" "$PORT" mks-sgenl-v2
