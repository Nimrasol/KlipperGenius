#!/bin/bash
# Build tft/MKSTFT28.bin: the BIGTREETECH TouchScreenFirmware at BASE, plus
# btt-touchscreen-firmware.patch (build setup, framebuffer mode hook) and tft/FrameBuffer.[ch].
# Needs PlatformIO (eg python3 -m venv ~/pio-env && ~/pio-env/bin/pip install platformio
# "setuptools<81"). Raise FB_VERSION in FrameBuffer.c when the firmware changes.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BTT_DIR="${BTT_DIR:-$HOME/btt-tft-build}"
PIO="${PIO:-$HOME/pio-env/bin/pio}"
BASE=3c46b699ca7c265e3ce5c6bf5964f956a6bdb36a
ENV=MKS_TFT28_NEW_GENIUS

if [ ! -d "$BTT_DIR/.git" ]; then
    git init -q "$BTT_DIR"
    git -C "$BTT_DIR" remote add origin https://github.com/bigtreetech/BIGTREETECH-TouchScreenFirmware.git
fi
git -C "$BTT_DIR" cat-file -e "$BASE^{commit}" 2>/dev/null \
    || git -C "$BTT_DIR" fetch -q --depth 1 origin "$BASE"
git -C "$BTT_DIR" checkout -q --force --detach "$BASE"
git -C "$BTT_DIR" clean -qfd   # keeps .pio (ignored): no full rebuild of the libraries
git -C "$BTT_DIR" apply "$REPO_DIR/tft/btt-touchscreen-firmware.patch"
cp "$REPO_DIR"/tft/FrameBuffer.[ch] "$BTT_DIR/TFT/src/User/API/"
(cd "$BTT_DIR" && "$PIO" run -e "$ENV" >&2)
cp "$BTT_DIR"/.pio/build/$ENV/$ENV.*.bin "$REPO_DIR/tft/MKSTFT28.bin"
echo "$REPO_DIR/tft/MKSTFT28.bin"
