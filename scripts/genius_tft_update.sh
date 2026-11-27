#!/bin/bash
# Send tft/MKSTFT28.bin to the touch screen over the bridge when its firmware version differs
# from FB_VERSION in tft/FrameBuffer.c (--force: always). The TFT writes it to its SD card and
# reboots into the MKS bootloader, which flashes it (about a minute).
#
# This file may be distributed under the terms of the GNU GPLv3 license.
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PORT=$(ls /dev/serial/by-id/usb-Klipper_lpc1769_*-if02)
WANT=$(sed -n 's/^#define FB_VERSION *"\(.*\)"/\1/p' "$REPO_DIR/tft/FrameBuffer.c")

sudo systemctl stop klipperscreen-tft
trap 'sudo systemctl start klipperscreen-tft' EXIT
HAVE=$(python3 - "$PORT" <<'EOF'
import sys, time, serial
s = serial.Serial(sys.argv[1], 2250000, timeout=0.5)
time.sleep(0.3)
s.write(b"\n#P\n")
time.sleep(0.5)
reply = s.read(200).decode(errors="replace")
print(reply.split("PONG", 1)[1].split()[0] if "PONG" in reply else "none")
EOF
)
echo "TFT firmware: $HAVE, repository: $WANT"
if [ "$HAVE" = "none" ]; then
    echo "The TFT does not answer; flash tft/MKSTFT28.bin with its SD card"
    exit 1
fi
if [ "$HAVE" != "$WANT" ] || [ "$1" = "--force" ]; then
    python3 "$REPO_DIR/tft/fbhost.py" --port "$PORT" --baud 2250000 --update "$REPO_DIR/tft/MKSTFT28.bin"
    echo "The TFT flashes the update now (about a minute)"
fi
