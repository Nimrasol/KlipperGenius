# Installed nozzle of the Hemera (swappable Revo nozzles): one button per size, the installed one
# highlighted. Klipper keeps it (GENIUS_SET_NOZZLE, klippy/extras/klippergenius.py) and asks
# before printing a file sliced for another one.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from ks_includes.screen_panel import ScreenPanel

SIZES = ("0.15", "0.25", "0.4", "0.6", "0.8", "1.0")  # E3D Revo nozzles, as shown
COLUMNS = 3


def installed(printer):
    return printer.get_stat("klippergenius", "nozzle") if printer else None


class Panel(ScreenPanel):
    def __init__(self, screen, title):
        super().__init__(screen, title or _("Nozzle"))
        label = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR)
        label.set_markup(_("Installed nozzle") + " (mm)")
        grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=True, vexpand=True,
                        row_spacing=5, column_spacing=5)
        self.buttons = {}
        for i, size in enumerate(SIZES):
            button = self._gtk.Button(None, size)  # plain: the installed one stands out in blue
            button.connect("clicked", self._choose, float(size))
            grid.attach(button, i % COLUMNS, i // COLUMNS, 1, 1)
            self.buttons[float(size)] = button
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        box.pack_start(label, False, False, 0)
        box.pack_start(grid, True, True, 0)
        self.content.add(box)

    def _choose(self, widget, size):
        self._screen._ws.api.gcode_script("GENIUS_SET_NOZZLE DIAMETER=%g" % size)

    def _show(self):
        current = installed(self._printer)
        for size, button in self.buttons.items():
            ctx = button.get_style_context()
            on = current is not None and abs(current - size) < .01
            (ctx.add_class if on else ctx.remove_class)("active")

    def activate(self):
        self._show()

    def process_update(self, action, data):
        if action == "notify_status_update" and "klippergenius" in data:
            self._show()
