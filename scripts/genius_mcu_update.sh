#!/bin/bash
# Build and flash the main board firmware (MKS SGen L V2) through the SD card of the board.
#
#   genius_mcu_update.sh               by hand: stops Klipper while flashing; refuses while printing
#   genius_mcu_update.sh --if-needed   from klipper.service (ExecStartPre, Klipper not running yet):
#                                      flashes only when Klipper or the bridge patch changed since
#                                      the last flash, so an update from the screen needs no SSH
#
# This file may be distributed under the terms of the GNU GPLv3 license.
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
KLIPPER_DIR="${KLIPPER_DIR:-$HOME/klipper}"
STAMP="$HOME/.klippergenius-mcu"
PATCH=$(cat "$REPO_DIR"/firmware/klipper/{apply_patch.py,kconfig,usb_uart_bridge.c,usb_uart_bridge.h} | sha1sum | cut -c1-12)
WANT="$(git -C "$KLIPPER_DIR" rev-parse HEAD) $PATCH"

if [ "$1" = "--if-needed" ]; then
    [ "$(cat "$STAMP" 2>/dev/null)" = "$WANT" ] && exit 0
    echo "Main board firmware differs from Klipper $WANT: rebuilding and flashing"
else
    STATE=$(curl -s -m 5 "http://127.0.0.1:7125/printer/objects/query?print_stats=state" \
        | grep -o '"state": *"[a-z]*"' | cut -d'"' -f4)
    case "$STATE" in
        printing|paused) echo "A print is running ($STATE): not flashing"; exit 1 ;;
    esac
fi

# the board first: with the printer switched off there is nothing to flash, so no build
PORT=$(ls /dev/serial/by-id/usb-Klipper_lpc1769_*-if00)
BIN=$("$REPO_DIR/firmware/build.sh")
if [ "$1" != "--if-needed" ]; then
    sudo systemctl stop klipper
    trap 'sudo systemctl start klipper' EXIT
fi
"$KLIPPER_DIR/scripts/flash-sdcard.sh" -f "$BIN" -d "${BIN%.bin}.dict" "$PORT" mks-sgenl-v2
echo "$WANT" > "$STAMP"
