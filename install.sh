#!/bin/bash
# Install the Artillery Genius support into Klipper, Moonraker and KlipperScreen
#
# This file may be distributed under the terms of the GNU GPLv3 license.
#
# Everything is linked, not copied, so an update of this repository (git pull, or the Moonraker
# update manager) takes effect after a restart. Klipper and KlipperScreen stay unmodified
# checkouts; the links are excluded from their git status. Run again after an update that
# changes systemd/ or this script.
set -e

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
KLIPPER_DIR="${KLIPPER_DIR:-$HOME/klipper}"
KS_DIR="${KS_DIR:-$HOME/KlipperScreen}"
DATA_DIR="${DATA_DIR:-$HOME/printer_data}"
CONFIG_DIR="$DATA_DIR/config"
KS_CONF="$CONFIG_DIR/KlipperScreen.conf"
MOONRAKER_CONF="$CONFIG_DIR/moonraker.conf"
THEME=genius-j1

for dir in "$KLIPPER_DIR" "$KS_DIR" "$CONFIG_DIR"; do
    [ -d "$dir" ] || { echo "$dir not found (set KLIPPER_DIR, KS_DIR or DATA_DIR)"; exit 1; }
done

# Keep a linked path out of the git status of Klipper or KlipperScreen, so that their update
# manager entries do not report local changes
exclude() {
    local file="$1/.git/info/exclude"
    if [ -d "$1/.git" ] && ! grep -qxF "$2" "$file" 2>/dev/null; then
        mkdir -p "$1/.git/info"
        echo "$2" >> "$file"
    fi
}

# --- Klipper: host modules (SAVE_CONFIG without restart)
for module in "$REPO_DIR"/klippy/extras/*.py; do
    name="$(basename "$module")"
    ln -sfn "$module" "$KLIPPER_DIR/klippy/extras/$name"
    exclude "$KLIPPER_DIR" "klippy/extras/$name"
done

# --- Klipper: test prints in the file list (vibration compensation test)
for file in "$REPO_DIR"/gcodes/*.gcode; do
    ln -sfn "$file" "$DATA_DIR/gcodes/$(basename "$file")"
done

# --- Klipper: printer configuration, included from printer.cfg
ln -sfn "$REPO_DIR/config" "$CONFIG_DIR/KlipperGenius"
python3 - "$CONFIG_DIR/printer.cfg" <<'PY'
# printer.cfg keeps only what belongs to this printer: the include, [mcu] (serial of the board)
# and the SAVE_CONFIG block; everything else comes from KlipperGenius/genius.cfg
import os, re, sys, time, glob
path = sys.argv[1]
include = "[include KlipperGenius/genius.cfg]"
old = open(path).read() if os.path.exists(path) else ""
if include in old:
    sys.exit()
m = re.search(r"^serial:\s*(\S+)", old, re.M)
serial = m.group(1) if m else (glob.glob("/dev/serial/by-id/usb-Klipper_lpc1769_*-if00") or ["/dev/serial/by-id/REPLACE-if00"])[0]
saved = old[old.index("#*# <"):] if "#*# <" in old else ""
if "z_offset" not in saved:  # the probe needs one before the first PROBE_CALIBRATE: Marlin M851 Z-1.02
    saved = (saved or "#*# <---------------------- SAVE_CONFIG ---------------------->\n"
             "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n#*#\n") \
        + "#*# [bltouch]\n#*# z_offset = 1.02\n"
if old:
    os.rename(path, path + time.strftime(".before-genius-%Y%m%d-%H%M%S"))
with open(path, "w") as f:
    f.write("%s\n\n[mcu]\nserial: %s   # if02 is the TFT bridge, never use it here\n" % (include, serial))
    if saved:
        f.write("\n" + saved)
print("printer.cfg now includes KlipperGenius/genius.cfg (old file kept beside it)")
PY

# --- Moonraker: update manager entries, pins and allowed services
ln -sfn "$REPO_DIR/moonraker/KlipperGenius.conf" "$CONFIG_DIR/KlipperGenius.moonraker.conf"
touch "$MOONRAKER_CONF"
if ! grep -q "^\[update_manager\]" "$MOONRAKER_CONF"; then
    printf '\n[update_manager]\nrefresh_interval: 168\nenable_system_updates: True\n' >> "$MOONRAKER_CONF"
fi
if ! grep -q "^\[update_manager KlipperScreen\]" "$MOONRAKER_CONF"; then
    cat >> "$MOONRAKER_CONF" <<EOF

[update_manager KlipperScreen]
type: git_repo
path: $KS_DIR
origin: https://github.com/KlipperScreen/KlipperScreen.git
virtualenv: $HOME/.KlipperScreen-env
requirements: scripts/KlipperScreen-requirements.txt
system_dependencies: scripts/system-dependencies.json
managed_services: KlipperScreen
EOF
fi
grep -qF "[include KlipperGenius.moonraker.conf]" "$MOONRAKER_CONF" \
    || printf '\n[include KlipperGenius.moonraker.conf]\n' >> "$MOONRAKER_CONF"
for service in KlipperScreen klipperscreen-tft KlipperGenius; do
    grep -qxF "$service" "$DATA_DIR/moonraker.asvc" 2>/dev/null || echo "$service" >> "$DATA_DIR/moonraker.asvc"
done

# --- KlipperScreen: add-on (home page, Genius buttons), theme, menu
mkdir -p "$KS_DIR/addons"
ln -sfn "$REPO_DIR/klipperscreen/genius" "$KS_DIR/addons/genius"
exclude "$KS_DIR" "addons/genius"
THEME_DIR="$KS_DIR/styles/$THEME"
mkdir -p "$THEME_DIR"
ln -sfn "$REPO_DIR/klipperscreen/theme/style.css" "$THEME_DIR/style.css"
ln -sfn "$REPO_DIR/klipperscreen/theme/style.conf" "$THEME_DIR/style.conf"
python3 "$REPO_DIR/klipperscreen/theme/make_icons.py" "$KS_DIR/styles/material-dark/images" "$THEME_DIR/images"
exclude "$KS_DIR" "styles/$THEME"
touch "$KS_CONF"
grep -q "^\[main\]" "$KS_CONF" || sed -i '1i [main]' "$KS_CONF"
grep -q "^enable_addons" "$KS_CONF" || sed -i '/^\[main\]/a enable_addons: True' "$KS_CONF"
if grep -q "^theme:" "$KS_CONF"; then
    sed -i "s/^theme:.*/theme: $THEME/" "$KS_CONF"
else
    sed -i "/^\[main\]/a theme: $THEME" "$KS_CONF"
fi
sed -i "s/^#~# theme = .*/#~# theme = $THEME/" "$KS_CONF"
# 320x240 virtual screen streamed to the TFT; the printer named "Printer" keeps its name out of titles
grep -q "^width:" "$KS_CONF" || sed -i '/^\[main\]/a width: 320\nheight: 240\nscreen_blanking: off' "$KS_CONF"
sed -i 's/^\[printer [^]]*\]/[printer Printer]/' "$KS_CONF"
grep -q "^\[printer " "$KS_CONF" || printf '\n[printer Printer]\nmoonraker_host: 127.0.0.1\nmoonraker_port: 7125\n' >> "$KS_CONF"
sed -i '\|^\[include .*genius.conf\]|d' "$KS_CONF"
python3 - "$KS_CONF" "[include $REPO_DIR/klipperscreen/genius.conf]" <<'PY'
# KlipperScreen ignores anything after the block it saves from its settings menu
import sys
path, line = sys.argv[1:]
text = open(path).read()
mark = "\n#~# --- Do not edit below this line"
i = text.find(mark)
text = (text.rstrip("\n") + "\n\n" + line + "\n") if i < 0 else (text[:i].rstrip("\n") + "\n\n" + line + "\n" + text[i:])
open(path, "w").write(text)
PY

# --- systemd: virtual 320x240 screen, KlipperScreen on it, stream to the TFT over the bridge
for unit in "$REPO_DIR"/systemd/*.service; do
    sed -e "s|@USER@|$USER|g" -e "s|@HOME@|$HOME|g" -e "s|@REPO@|$REPO_DIR|g" -e "s|@KS_DIR@|$KS_DIR|g" \
        -e "s|@KS_CONF@|$KS_CONF|g" "$unit" | sudo tee "/etc/systemd/system/$(basename "$unit")" >/dev/null
done
# polkit: KlipperScreen may scan and join Wi-Fi (More -> Network)
sed -e "s|@USER@|$USER|g" "$REPO_DIR/polkit/50-klipperscreen-networkmanager.rules"     | sudo tee /etc/polkit-1/rules.d/50-klipperscreen-networkmanager.rules >/dev/null

# network name (<name>.local, More -> Network -> Network Name): avahi follows the host name, and
# nss myhostname resolves a new name without editing /etc/hosts
sudo sed -i 's/^host-name=/#host-name=/' /etc/avahi/avahi-daemon.conf
dpkg -s libnss-myhostname >/dev/null 2>&1 || sudo apt-get install -y -qq libnss-myhostname
grep -q "myhostname" /etc/nsswitch.conf || sudo sed -i 's/^hosts:\(\s*\)files/hosts:\1files myhostname/' /etc/nsswitch.conf

# drop-in: Klipper flashes the main board itself after a Klipper or firmware/ update
sudo mkdir -p /etc/systemd/system/klipper.service.d
sed -e "s|@REPO@|$REPO_DIR|g" "$REPO_DIR/systemd/klipper.service.d/klippergenius.conf"     | sudo tee /etc/systemd/system/klipper.service.d/klippergenius.conf >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable -q klipperscreen-xvfb KlipperScreen klipperscreen-tft KlipperGenius

echo "Installed. Restart Moonraker, Klipper, KlipperScreen and the TFT stream, eg"
echo "  sudo systemctl restart moonraker klipper KlipperScreen klipperscreen-tft"
