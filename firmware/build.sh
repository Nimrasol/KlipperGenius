#!/bin/bash
# Build the main board firmware: Klipper at the commit of versions.conf plus the USB->UART0
# bridge patch, in a separate git worktree so ~/klipper stays an unmodified checkout.
# Prints the path of klipper.bin.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
KLIPPER_DIR="${KLIPPER_DIR:-$HOME/klipper}"
BUILD_DIR="${BUILD_DIR:-$HOME/klipper-genius-fw}"
COMMIT=$(awk '$1 == "klipper" {print $2}' "$REPO_DIR/versions.conf")

git -C "$KLIPPER_DIR" cat-file -e "$COMMIT^{commit}" 2>/dev/null \
    || git -C "$KLIPPER_DIR" fetch -q origin
if [ -d "$BUILD_DIR" ]; then
    git -C "$BUILD_DIR" checkout -q --force --detach "$COMMIT"
    git -C "$BUILD_DIR" clean -qfdx
else
    git -C "$KLIPPER_DIR" worktree add -q --detach "$BUILD_DIR" "$COMMIT"
fi
cd "$BUILD_DIR"
python3 "$REPO_DIR/firmware/klipper/apply_patch.py" >/dev/null
cp "$REPO_DIR/firmware/klipper/kconfig" .config
make -s olddefconfig >/dev/null
make -s -j"$(nproc)" >&2
grep -q "CONFIG_USB_UART_BRIDGE=y" .config  # the bridge must be in, else the TFT goes dark
echo "$BUILD_DIR/out/klipper.bin"
