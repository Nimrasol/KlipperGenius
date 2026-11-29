# Artillery Genius with Klipper: User Manual

This manual shows what the Artillery Genius looks like and how it is operated once it runs
Klipper with KlipperGenius. All screenshots are taken from the touch screen picture (320 x 240,
shown twice the size).

The Genius keeps its own touch screen. A Raspberry Pi runs Klipper, Moonraker and KlipperScreen
and streams the screen to the printer over the USB cable of the main board; the touches come back
the same way. The look follows the Snapmaker J1 theme of
[KlipperSnapmakerJ1](https://github.com/Nimrasol/KlipperSnapmakerJ1), with solid Genius blue
buttons and larger text for the small screen.

## Contents

- [First start: check and calibrate](#first-start-check-and-calibrate)
- [The screen at a glance](#the-screen-at-a-glance)
- [Home page](#home-page)
  - [Heaters](#heaters)
  - [Home All, Service, Motors, Heaters](#home-all-service-motors-heaters)
- [Printing](#printing)
- [Temperature](#temperature)
- [Move](#move)
- [Extrude](#extrude)
- [Bed Mesh](#bed-mesh)
- [Z Offset](#z-offset)
- [Nozzle](#nozzle)
- [Vibration compensation](#vibration-compensation)
- [Pressure advance](#pressure-advance)
- [More](#more)
  - [Tuning](#tuning)
  - [Limits](#limits)
  - [Fan](#fan)
  - [Screen](#screen)
  - [Console](#console)
  - [Update](#update)
  - [Light](#light)
  - [Network](#network)
  - [System](#system)
- [Saving calibrations](#saving-calibrations)
- [Updates](#updates)
- [Web interface](#web-interface)
  - [Access from outside the home network](#access-from-outside-the-home-network)
- [Troubleshooting](#troubleshooting)

## First start: check and calibrate

Klipper starts with the values taken over from the Marlin configuration of this printer. Before
the first print, run these steps once, standing at the printer with a hand on the power switch:

1. **Endstops:** in the [console](#console) send `QUERY_ENDSTOPS` with X and Y away from their
   switches (all `open`), then with the axes pushed against them by hand (X and Y `TRIGGERED`).
2. **Probe:** `BLTOUCH_DEBUG COMMAND=pin_down`, then `QUERY_PROBE` (`open`); push the pin up with
   a finger, `QUERY_PROBE` again (`TRIGGERED`); `BLTOUCH_DEBUG COMMAND=pin_up`.
3. **Directions:** on [Move](#move) with 10 mm: X+ moves the head to the right, Y+ brings the bed
   to the front, Z+ lifts the head.
4. **Home All** on the [home page](#home-page): X and Y go to their switches, then the probe
   measures in the middle of the bed.
5. **[Z Offset](#z-offset)** with a sheet of paper, then **[Bed Mesh](#bed-mesh)**, both at
   printing temperature.

## The screen at a glance

<p align="center"><img src="manual/home.png" width="480" alt="Home page"></p>

- **Title bar** (top): nozzle and bed temperature on the left, the page or the printer state
  (Ready, Heating, Printing) in the middle, the time on the right.
- **Action bar** (left), from the top:
  - **Back** — one page back (inactive on the home page).
  - **Home** — back to the home page (inactive on the home page).
  - **More** (gear) — the [More](#more) menu; shown on the home page only.
  - **Notifications** (bell) — messages of Klipper and KlipperScreen.
- The printer has no power button on the screen: the Pi also serves other things. Shut the Pi
  down under **More → System** if needed.

## Home page

### Heaters

Each heater has a tile with its colored stripe (orange nozzle, blue bed):

- the current temperature, and below it the **target**: while the heater is on the temperature
  it heats to, while it is off the one **ON** would set (nozzle 200 °C, bed 60 °C);
- **ON / OFF** beside it switches the heater; a heater that is on gets a blue frame;
- a tap on the tile opens [Temperature](#temperature) for other targets and the material presets.

### Home All, Service, Motors, Heaters

| Button | Does |
|---|---|
| **Home All** | homes X, Y and Z (asks first) |
| **Service** | moves the nozzle to the **service position**: X 118 (middle), Y 0 (bed to the back), Z 100 — for cleaning the nozzle or changing it. Homes first if needed; lifts Z before moving over the bed (asks first) |
| **Motors** | switches the motors off, the axes can be moved by hand (asks first) |
| **Heaters** | switches nozzle and bed off at once |

<table>
<tr>
<td><img src="manual/home-all.png" width="320" alt="Home All"></td>
<td><img src="manual/service.png" width="320" alt="Service position"></td>
<td><img src="manual/motors-off.png" width="320" alt="Motors off"></td>
</tr>
</table>

Below them: **Print** (the files), **Move** and **Mesh** ([Bed Mesh](#bed-mesh)).

The service position is the Klipper macro `SERVICE_POSITION` in `config/genius.cfg`; it can be
started from the console or the web interface too.

## Printing

<p align="center"><img src="manual/print-files.png" width="480" alt="Print files"></p>

**Print** lists the G-code files on the Pi, sortable by name, date and size. A tap on a file
shows its details and starts it. Files come from the slicer: set up a printer host of the type
**Moonraker** (OrcaSlicer, PrusaSlicer, Cura with the Moonraker plugin) with the address of the
Pi, port 7125; the slicer uploads and starts the print.

While a print runs, KlipperScreen shows the print page with progress, temperatures, **Pause**,
**Cancel** and **Tuning** (speed, flow, Z offset during the print). **Pause** retracts 1 mm,
lifts the nozzle 10 mm and parks the head on the left with the bed at the front; **Resume** goes
back to where the print stopped.

## Temperature

<table>
<tr>
<td><img src="manual/temperature.png" width="400" alt="Temperature"></td>
<td><img src="manual/temperature-keypad.png" width="400" alt="Temperature keypad"></td>
</tr>
</table>

- **Extruder / Heater Bed:** a tap selects the heater, a tap on its temperature opens the keypad.
- **PLA, ABS, PETG, FLEX:** material presets for the selected heaters; the snowflake
  (**Cooldown**) switches off.
- **Nozzle** (beside it, with the installed size): opens the [nozzle choice](#nozzle). The
  sliders switch the presets to + / − steps.
- **Keypad:** type the target and confirm with the tick; **PID** starts a PID calibration of the
  heater at the typed temperature (not while printing).
- The graph shows the last minutes of all heaters.

## Move

<table>
<tr>
<td><img src="manual/move.png" width="400" alt="Move"></td>
<td><img src="manual/move-settings.png" width="400" alt="Move settings"></td>
</tr>
</table>

- The arrows point the way the printer moves: **Y−** at the top moves the bed to the back,
  **Y+** brings it to the front, **Z+** lifts the head, **Z−** lowers it.
- **Move Distance:** 0.1 to 50 mm per tap.
- **Home** homes all axes, **Disable Motors** switches them off.
- The fields **X / Y / Z** show the position (`?` until homed); a tap opens the advanced move page.
- The gear opens the settings of the page (move speeds; the invert options are not needed on the
  Genius).

## Extrude

<p align="center"><img src="manual/extrude.png" width="480" alt="Extrude"></p>

Under **More → Extrude**: **Extrude** / **Retract** feed or pull the filament by the chosen
distance and speed. **Load** feeds new filament through the Hemera to the nozzle until it flows
(65 mm), **Unload** softens the tip and pulls the filament out (60 mm). The nozzle has to be at
least 170 °C; heat it to the temperature of the filament first. **Pressure Advance** sets the value
for the current filament.

## Bed Mesh

<p align="center"><img src="manual/mesh.png" width="480" alt="Bed mesh"></p>

**Mesh** on the home page. **Calibrate** probes 6 x 6 points with the BLTouch (home first, the bed
at printing temperature) and shows the mesh; it is the profile **default**, active right away and
after every start of Klipper, so every print uses it (the slicer start code need not load it).
KlipperScreen asks to [save](#saving-calibrations). **Add profile** stores another one under a name,
loaded with a tap on it.

## Z Offset

<p align="center"><img src="manual/z-offset.png" width="480" alt="Z offset"></p>

Under **More → Calibrate → Z Offset**, with the nozzle at printing temperature and the axes homed:

1. **Start**: the probe measures the middle of the bed, then the nozzle moves above that point.
2. Slide a sheet of paper under the nozzle. **Lower Nozzle** / **Raise Nozzle** with the distance
   below until the paper moves with a slight scratch.
3. **Accept**; KlipperScreen asks to [save](#saving-calibrations).

The value from Marlin (1.02 mm) is the start value; this printer measured 1.283 mm. During a
print, fine adjustments go through **Tuning → Z+ / Z−**.

## Nozzle

<p align="center"><img src="manual/nozzle.png" width="480" alt="Nozzle"></p>

The Hemera takes swappable (Revo) nozzles. After changing one (**Service** on the home page moves
the nozzle to the front), tap the installed size under **More → Nozzle** or on the nozzle button of the
[Temperature](#temperature) page (a tap on the nozzle on the home page); the home page shows it
below **Nozzle**. Klipper keeps it over restarts (`GENIUS_SET_NOZZLE DIAMETER=0.6` in the console
or Mainsail does the same).

As on the J1, a print sliced for another nozzle asks first: **Cancel** does not start it,
**Continue Anyway** prints. The dialog appears on the touch screen and in Mainsail, whether the
print was started there or from the slicer. The diameter comes from the file: Cura writes it in
the header, PrusaSlicer and OrcaSlicer in their settings at the end; a file without it prints
without asking.

## Vibration compensation

<p align="center"><img src="manual/vibration.png" width="480" alt="Vibration compensation"></p>

Input shaping against the ripples (ringing) behind corners and edges, measured as in Klipper's
guide [Resonance Compensation](https://www.klipper3d.org/Resonance_Compensation.html), without an
accelerometer. Under **More → Calibrate → Vibration**:

1. **Print test** (PLA, 210 / 60 °C, about 35 minutes): Klipper's ringing tower, 120 x 120 mm,
   60 mm high, as a vase with the outer wall at 80 mm/s, compensation and pressure advance off.
   Every 5 mm the acceleration rises by 500 mm/s², from 1500 at the bottom. **Cancel** when the
   printer rattles or skips steps: the lower bands are enough to measure.
2. On the X side and on the Y side (marked on the back of the model), in the lower bands: count
   N ripples behind a notch (skip the first one or two) and measure their length D in mm, for
   example with a caliper.
3. For each axis tap **N** until it shows your count, **D** to type the length; the button on
   the right shows the frequency 80 · N / D, a tap on it keeps it (blue: the kept value).

The shaper is MZV, as the guide recommends. The frequencies apply at once and are kept
(`GENIUS_SET_VIBRATION_FREQ AXIS=X FREQ=45` does the same; `FREQ=0` switches an axis off). Until
then the compensation is off. The test file is `genius_vibration_test.gcode` in the file list.
After changing the compensation, measure pressure advance again.

## Pressure advance

On, with 0 until measured: OrcaSlicer, **Calibration → Pressure Advance**, prints a test with
the Klipper commands built in. Put the best value into the filament profile of the slicer, or as
`pressure_advance:` in the `[extruder]` section; a Hemera usually lands between 0.02 and 0.06.

## More

<p align="center"><img src="manual/more.png" width="480" alt="More menu"></p>

The gear in the action bar of the home page. The entries, in the order of the J1:

| Entry | Content |
|---|---|
| **Temp** | [Temperature](#temperature) |
| **Extrude** | [Extrude](#extrude) |
| **Nozzle** | [installed nozzle](#nozzle) |
| **Tuning** | [speed, flow and Z offset while printing](#tuning) |
| **Fan** | [part cooling fan, hotend fan](#fan) |
| **Light** | [case light and display timers](#light) (also in the print menu) |
| **Network** | [Wi-Fi and the network name](#network) (`genius.local`) |
| **Screen** | [settings of KlipperScreen](#screen) |
| **Console** | [G-code console](#console) |
| **Update** | [updates](#update) |
| **System** | [Pi load, restart and shutdown](#system) |
| **Calibrate** | [Z Offset](#z-offset) and [Vibration](#vibration-compensation) |

The bed mesh is on the home page (**Mesh**).

### Tuning

<p align="center"><img src="manual/fine-tuning.png" width="480" alt="Tuning"></p>

Z offset (babystepping), speed and extrusion factor, with their step sizes below. Mostly used
during a print; a changed Z offset can be stored afterwards (KlipperScreen asks).

### Limits

<p align="center"><img src="manual/limits.png" width="480" alt="Limits"></p>

In the print menu (More has no room left for it). Maximum acceleration, velocity, cruise ratio
and square corner velocity for the current session; the reset buttons return to the values of
the configuration.

### Fan

<p align="center"><img src="manual/fan.png" width="480" alt="Fan"></p>

The part cooling fan (0–100 %, **Max**, off); the hotend fan runs by itself above 50 °C and is
only shown. The main board fan (FAN2) runs by itself while the motors are powered or a heater is
on, and 5 minutes after that.

### Light

<p align="center"><img src="manual/light.png" width="480" alt="Light"></p>

As on the J1, for the switch on P1.19 (the light of the Genius is not dimmable):

- **Case Light** is your choice and stays where you set it, also over restarts of Klipper. The
  timers only darken the light for a while; with the switch off it stays off.
- **Off after** — time without touch before the light goes off; **Never** keeps it on.
- **Off after (Printing)** — the same during a print, eg longer or **Never** to watch the print;
  **As without print** uses the time above.
- The next touch, and a print that starts or ends, bring the light back while the switch is on.
- **Display** — the screen saver times of KlipperScreen without and during a print: the screen
  goes dark, backlight off; a touch wakes it. With the same time for light and display both go
  dark at the same moment.


### Screen

<p align="center"><img src="manual/screen-settings.png" width="480" alt="Screen settings"></p>

Settings of KlipperScreen (appearance, behaviour, display). Keep the theme **genius-j1** and the
font size **medium**: the pages are laid out for them.

### Console

<p align="center"><img src="manual/console.png" width="480" alt="Console"></p>

Klipper's answers and any G-code command, eg `QUERY_ENDSTOPS`, `SERVICE_POSITION`, `SAVE_CONFIG`.

### Update

<p align="center"><img src="manual/update.png" width="480" alt="Update"></p>

KlipperGenius, KlipperScreen, Klipper, Moonraker and the system packages of the Pi. See
[Updates](#updates) for the order.

### Network

As on the J1, two pages:

- **WLAN** — the Wi-Fi networks around; connect, forget, the IP address of the Pi.
- **Network Name** — the name of the printer in the network, `genius` by default: the printer is
  reachable as `<name>.local`, also the address of the [web interface](#web-interface). Letters
  a–z, digits and `-`; **Save** takes it over at once, without a restart. Give each printer its
  own name when you have several.

### System

<p align="center"><img src="manual/system.png" width="480" alt="System"></p>

Load, memory and disk of the Pi; at the end restart and shutdown of the Pi, and restarts of
Klipper and KlipperScreen.

## Saving calibrations

KlipperScreen asks **Save configuration?** whenever a calibration (Z offset, PID, bed mesh
profile) has a result to store; **Accept** writes it to `printer.cfg`. As on the J1, the Z offset
and the bed mesh apply at once, without restarting Klipper: the axes stay homed and the heaters
on (KlipperScreen's question still mentions a restart, Klipper's own wording). Other results, such
as PID values, still restart Klipper. There is no separate save entry in the menu.

## Updates

The update panel (**More → Update**, or the web interface) lists:

| Entry | Offered |
|---|---|
| **KlipperGenius** | its releases (vX.Y.Z) |
| **Klipper, Moonraker, KlipperScreen** | only up to the versions KlipperGenius is tested with |
| **System packages** | Debian updates of the Pi |

**Update KlipperGenius first**, then the others. After a Klipper update the main board needs the
matching firmware: Klipper builds it with the touch screen patch and flashes it through the SD card
of the main board by itself when it starts (about a minute longer than usual; the touch screen is
dark meanwhile). By hand, eg after an error, on the Pi:

    ~/KlipperGenius/scripts/genius_mcu_update.sh

(not while printing). A new touch screen firmware is sent with

    ~/KlipperGenius/scripts/genius_tft_update.sh

the screen flashes it from its SD card and comes back after about a minute.

## Web interface

[Mainsail](https://docs.mainsail.xyz) runs on the Pi at **`http://genius.local`** (the
[network name](#network); the IP address works as well, and the old port 8080 too): dashboard,
file upload, the configuration files, the console, updates
(Mainsail itself updates in the update panel too). Set up on this printer by hand, not by
`install.sh`: files in `/var/www/mainsail`, nginx site `/etc/nginx/sites-available/mainsail`.

Only the devices listed there have access, the same as `trusted_clients` in `moonraker.conf`:
nginx forwards every request as coming from the Pi itself, so its `allow` lines are the lock. To
add a device (eg a phone), add its address to both and run
`sudo systemctl reload nginx && sudo systemctl restart moonraker`.

### Access from outside the home network

As on the J1, with a **Cloudflare Tunnel**, set up by hand; KlipperGenius and its updates do not
touch it. The tunnel is an outgoing connection of the Pi, no port is opened on the router.

**Mainsail has no login.** Requests through the tunnel reach nginx from the Pi itself, so the
`allow` list above lets them all in; **Cloudflare Access is the lock.** Never add the route before
the Access application exists.

nginx tells Moonraker who asks: a request that passed Access (Cloudflare adds the header
`Cf-Access-Jwt-Assertion`) counts as the Pi itself and is trusted; a tunnel request without it is
passed on with the real address of the client (`Cf-Connecting-Ip`), which Moonraker refuses. So a
route without Access shows the Mainsail page but cannot control the printer. In
`/etc/nginx/sites-available/mainsail`:

```
map $http_cf_connecting_ip $genius_client { "" $remote_addr; default $http_cf_connecting_ip; }
map $http_cf_access_jwt_assertion $genius_real_ip { "" $genius_client; default "127.0.0.1"; }
# in the /websocket and API locations:
proxy_set_header X-Real-IP $genius_real_ip;
proxy_set_header X-Forwarded-For $genius_real_ip;
```

Without this, Mainsail behind the tunnel shows **Connection failed** (Moonraker: *Unauthorized*).

1. **Login method and Access application** in the Zero Trust dashboard
   (`one.dash.cloudflare.com`), exactly as in the
   [J1 manual](https://github.com/Nimrasol/KlipperSnapmakerJ1/blob/main/docs/Manual.md#access-from-outside-the-home-network)
   steps 1 and 2: a self-hosted application for eg `genius.example.com`, policy **Allow** with
   **Include → Emails** = your address (not *Everyone*).
2. **Tunnel:** **Networks → Tunnels → Create a tunnel → Cloudflared**; keep the token secret.
3. **On the Pi** (`ssh da@genius.local`), cloudflared for the 64-bit Pi (`arm64`) and the tunnel
   as a service that starts with the Pi:

   ```
   curl -fsSL -o /tmp/cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64.deb
   sudo dpkg -i /tmp/cloudflared.deb
   sudo cloudflared service install <token>
   ```

   The tunnel shows as **Healthy** in the dashboard.
4. **Route:** in the tunnel **Public Hostname** (newer: **Published application routes**) **→ Add**:
   subdomain `genius`, your domain, service **`http://localhost:80`** (`http`: Cloudflare encrypts
   the connection to the browser). Do not leave the subdomain empty.

**Check it** in a private browser window or on a phone with mobile data: `https://genius.example.com`
must show the Cloudflare login and nothing of Mainsail before it. To remove the tunnel:
`sudo cloudflared service uninstall`, `sudo apt remove cloudflared`, delete it in the dashboard.

## Troubleshooting

| What you see | Cause and fix |
|---|---|
| The touch screen shows **KlipperScreen: waiting for host...** | The stream is not running or the main board has no Klipper with the bridge. Check `sudo systemctl status klipperscreen-tft`; right after a Klipper update wait a minute, Klipper flashes the main board first. |
| The screen stays at **booting** | The bootloader of the screen cannot use its SD card. Put a card with only `MKSTFT28.bin` on it (no old `MKSTFT28.CUR`) into the screen and switch the printer off and on. |
| **Klipper: shutdown / lost communication** after switching the printer off and on | Normal: the main board restarted. **Restart** on the screen (or `FIRMWARE_RESTART`). |
| Klipper reports a **firmware version mismatch** | The automatic flash at the start of Klipper failed (eg printer switched off): switch the printer on and run `genius_mcu_update.sh`. |
| Taps land beside the buttons | The touch calibration of the screen is off: put an empty file `reset.txt` on its SD card and switch it off and on, then tap the crosses. |
| **Network** reports *not authorized* | The polkit rule of `install.sh` is missing: run `install.sh` again. |
| The slicer or Mainsail gets *401 / 403* | The device is not in `trusted_clients` / the nginx `allow` list (see [Web interface](#web-interface)), eg after the router gave the PC a new address. |
