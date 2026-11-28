# Home page of the Genius touch screen in the look of the Snapmaker J1 home page
# (KlipperSnapmakerJ1/klipperscreen/snapmaker_j1/service.py), cut down to 320x240:
# heaters left, service buttons right, Print / Move / Mesh below.
# The temperature rings of the J1 are left out, there is no room for them.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from ks_includes.screen_panel import ScreenPanel

from . import nozzle

# heater, name, icon, target for ON (PLA)
HEATERS = (("extruder", "Nozzle", "extruder", 200),
           ("heater_bed", "Bed", "bed", 60))
DEFAULT_TARGET = {heater: target for heater, _name, _icon, target in HEATERS}
COLUMNS = (11, 9)  # width shares: heaters, buttons
READY_MARGIN = 5
NAV_ICON_SCALE = 2.2  # Print / Move / Mesh


class Panel(ScreenPanel):
    def __init__(self, screen, title, items=None):
        super().__init__(screen, title or _("Home"))
        self.rows = {}
        gap = self._gtk.font_size // 3
        width = self._gtk.content_width - 2 * gap
        self.widths = [int(width * c / sum(COLUMNS)) for c in COLUMNS]

        heaters = Gtk.Grid(row_homogeneous=True, vexpand=True,
                           row_spacing=gap, margin=gap // 2)
        for row, (heater, name, icon, _target) in enumerate(HEATERS):
            heaters.attach(self._heater_row(heater, _(name), icon), 0, row, 1, 1)

        buttons = Gtk.Grid(column_homogeneous=True, row_homogeneous=True,
                           vexpand=True, row_spacing=gap // 2,
                           column_spacing=gap // 2, margin=gap // 2)
        home = self._gtk.Button("home", _("Home All"), "color2", lines=1)
        home.connect("clicked", self._screen._confirm_send_action,
                     _("Home all axes?"), "printer.gcode.script", {"script": "G28"})
        # Service position: nozzle up and to the front for cleaning / nozzle change (macro in printer.cfg)
        service = self._gtk.Button("extruder", _("Service"), "color4", lines=1)
        service.connect("clicked", self._screen._confirm_send_action,
                        _("Move the nozzle to the service position?") + "\n\nX 118  Y 0  Z 100",
                        "printer.gcode.script", {"script": "SERVICE_POSITION"})
        motors = self._gtk.Button("motor-off", _("Motors"), "color2", lines=1)
        motors.connect("clicked", self._screen._confirm_send_action,
                       _("Are you sure you wish to disable motors?"),
                       "printer.gcode.script", {"script": "M18"})
        heat_off = self._gtk.Button("cool-down", _("Heaters"), "color1", lines=1)
        heat_off.connect("clicked", lambda w: self._screen._ws.api.gcode_script("TURN_OFF_HEATERS"))
        for i, button in enumerate((home, service, motors, heat_off)):
            buttons.attach(button, i % 2, i // 2, 1, 1)
        for button in (motors, heat_off):  # switches that turn something off: red frame
            button.get_style_context().add_class("snap-switch-off")

        top = Gtk.Box(spacing=gap, vexpand=True)
        for part, part_width in zip((heaters, buttons), self.widths):
            top.pack_start(self._container(part, part_width), False, False, 0)

        nav = Gtk.Box(spacing=gap, homogeneous=True)
        for icon, label, panel in (("resume", _("Print"), "gcodes"),
                                   ("move", _("Move"), "move"),
                                   ("bed-mesh", _("Mesh"), "bed_mesh")):
            # icons beside the text are shrunk by KlipperScreen (bsidescale), so scale them up
            button = self._gtk.Button(icon, label, None, self.bts * NAV_ICON_SCALE,
                                      Gtk.PositionType.LEFT, 1)
            button.set_vexpand(False)
            button.set_size_request(-1, int(self._gtk.font_size * 2.8))
            button.get_style_context().add_class("snap-home-nav")
            button.connect("clicked", lambda w, p=panel, t=label: self._screen.show_panel(p, t))
            if icon == "resume":
                button.get_style_context().add_class("active")  # orange primary gradient
            nav.pack_start(button, True, True, 0)

        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=gap,
                       margin_bottom=gap // 2)
        page.pack_start(top, True, True, 0)
        page.pack_start(nav, False, False, 0)
        self.content.add(page)

    @staticmethod
    def _container(child, width):
        box = Gtk.EventBox()
        box.get_style_context().add_class("snap-home-part")
        box.set_size_request(width, -1)
        box.add(child)
        return box

    def _heater_row(self, heater, name, icon):
        size = self._gtk.img_scale * self.bts * 1.2
        box = Gtk.Box(spacing=self._gtk.font_size // 3)
        box.pack_start(self._gtk.Image(icon, size, size), False, False, 0)
        label = Gtk.Label(label=name, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        box.pack_start(label, True, True, 0)
        temps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        temp = Gtk.Label(label="-", xalign=1)
        target = Gtk.Label(xalign=1)
        temps.add(temp)
        temps.add(target)
        temps.set_margin_end(self._gtk.font_size)  # keep the temperatures off the ON/OFF divider
        box.pack_end(temps, False, False, 0)
        tile = Gtk.Button(hexpand=True, vexpand=True)
        tile.add(box)
        # graph_label_<heater>: the colored strip of the heater (orange nozzle, blue bed)
        for css in ("graph_label_" + heater, "graph_label", "snap-heater-tile"):
            tile.get_style_context().add_class(css)
        tile.connect("clicked", lambda w: self._screen.show_panel("temperature", _("Temperature")))
        power = self._gtk.Button(None, _("ON"), "color1")
        power.get_style_context().add_class("snap-heater-power")
        power.set_size_request(self.widths[0] // 4, -1)
        power.set_hexpand(False)
        power.connect("clicked", self._power, heater)
        unit = Gtk.Box(hexpand=True)
        unit.pack_start(tile, True, True, 0)
        unit.pack_start(power, False, False, 0)
        self.rows[heater] = {"temp": temp, "target": target, "tile": tile, "power": power,
                             "name": label}
        return unit

    def _stat(self, heater, name):
        return self._printer.get_stat(heater, name) or 0

    def _power(self, widget, heater):
        target = 0 if self._stat(heater, "target") > 0 else DEFAULT_TARGET[heater]
        self._screen._ws.api.gcode_script(
            "SET_HEATER_TEMPERATURE HEATER=%s TARGET=%d" % (heater, target))

    def activate(self):
        self._refresh()

    def process_update(self, action, data):
        if action == "notify_status_update":
            self._refresh()

    def _refresh(self):
        if self._printer is None:
            return
        heating = False
        size = nozzle.installed(self._printer)  # the swappable nozzle below its name
        if size is not None:
            name = self.rows["extruder"]["name"]
            name.set_ellipsize(Pango.EllipsizeMode.NONE)  # two lines, ellipsizing would join them
            name.set_markup("%s\n<small>%g mm</small>" % (_("Nozzle"), size))
        for heater, w in self.rows.items():
            temp, target = self._stat(heater, "temperature"), self._stat(heater, "target")
            w["temp"].set_markup("<big>%.0f°C</big>" % temp)
            # as on the J1: the temperature the heater goes to, while off the one ON would set
            goal = target or DEFAULT_TARGET[heater]
            w["target"].set_markup("<small>→ %d°C</small>" % goal)
            w["power"].set_label(_("OFF") if target > 0 else _("ON"))
            for key in ("tile", "power"):
                ctx = w[key].get_style_context()
                (ctx.add_class if target > 0 else ctx.remove_class)("snap-heater-on")
            heating |= target > 0 and temp < target - READY_MARGIN
        state = self._printer.get_stat("print_stats", "state")
        self._screen.base_panel.titlelbl.set_label(
            _("Printing") if state == "printing" else _("Heating") if heating else _("Ready"))
