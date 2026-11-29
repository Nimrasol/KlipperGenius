# Vibration compensation as on the Snapmaker J1 (no accelerometer): print the test, then tap for
# X and for Y the band with the least ripples. Klipper keeps the frequencies
# (GENIUS_SET_VIBRATION_FREQ, klippy/extras/klippergenius.py).
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from ks_includes.screen_panel import ScreenPanel

FILE = "genius_vibration_test.gcode"
FREQS = (25, 35, 45, 55, 65, 75)  # bands bottom to top, as scripts/genius_vibration_test.py


def kept(printer):
    return (printer.get_stat("klippergenius", "vibration") if printer else None) or {}


class Panel(ScreenPanel):
    def __init__(self, screen, title):
        super().__init__(screen, title or _("Vibration"))
        text = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0)
        text.set_markup("<small>" + _(
            "Print the test (PLA). Bands from the bottom: 1 = 25 Hz ... 6 = 75 Hz. "
            "Tap the band with the least ripples behind the corners: X on the left and right "
            "walls, Y on the front and back walls.") + "</small>")
        start = self._gtk.Button("resume", _("Print test"), "color3", self.bts,
                                 Gtk.PositionType.LEFT, 1)
        start.set_vexpand(False)
        start.connect("clicked", self._screen._confirm_send_action,
                      _("Print the vibration test?") + "\n\nPLA 210 / 60 °C",
                      "printer.print.start", {"filename": FILE})
        grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=True, vexpand=True,
                        row_spacing=4, column_spacing=4)
        self.buttons = {}
        for row, axis in enumerate("xy"):
            grid.attach(Gtk.Label(label=axis.upper()), 0, row, 1, 1)
            for i, freq in enumerate(FREQS):
                button = self._gtk.Button(None, "%d" % (i + 1))
                button.connect("clicked", self._choose, axis, freq)
                grid.attach(button, i + 1, row, 1, 1)
                self.buttons[axis, freq] = button
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.pack_start(text, False, False, 0)
        box.pack_start(start, False, False, 0)
        box.pack_start(grid, True, True, 0)
        self.content.add(box)

    def _choose(self, widget, axis, freq):
        self._screen._ws.api.gcode_script(
            "GENIUS_SET_VIBRATION_FREQ AXIS=%s FREQ=%d" % (axis.upper(), freq))

    def _show(self):
        current = kept(self._printer)
        for (axis, freq), button in self.buttons.items():
            ctx = button.get_style_context()
            on = abs(float(current.get(axis) or 0) - freq) < .5
            (ctx.add_class if on else ctx.remove_class)("active")

    def activate(self):
        self._show()

    def process_update(self, action, data):
        if action == "notify_status_update" and "klippergenius" in data:
            self._show()
