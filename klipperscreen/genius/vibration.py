# Vibration compensation after Klipper's guide (klipper3d.org/Resonance_Compensation.html), no
# accelerometer: print the ringing tower, then per axis count N ripples behind the notches and
# measure their length D; the frequency SPEED * N / D is kept by Klipper
# (GENIUS_SET_VIBRATION_FREQ, klippy/extras/klippergenius.py).
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from ks_includes.screen_panel import ScreenPanel
from ks_includes.widgets.keypad import Keypad

FILE = "genius_vibration_test.gcode"
SPEED = 80  # mm/s outer wall of the test, as scripts/genius_vibration_test.py
N_CHOICES = range(2, 11)


def kept(printer):
    return (printer.get_stat("klippergenius", "vibration") if printer else None) or {}


def frequency(n, d):
    return SPEED * n / d


class Panel(ScreenPanel):
    def __init__(self, screen, title):
        super().__init__(screen, title or _("Vibration"))
        self.n = {"x": 6, "y": 6}
        self.d = {"x": None, "y": None}
        self.axis = None
        text = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0)
        text.set_markup("<small>" + _(
            "Print the test, cancel when it rattles. On the X and Y side: count N ripples behind "
            "a notch and measure their length D (mm).") + "</small>")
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
            for col, (key, cb) in enumerate((("n", self._next_n), ("d", self._ask_d),
                                             ("save", self._save))):
                button = self._gtk.Button(None, "", None if key != "save" else "color3")
                button.connect("clicked", cb, axis)
                grid.attach(button, 1 + 2 * col, row, 2, 1)
                self.buttons[axis, key] = button
        self.main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.main.pack_start(text, False, False, 0)
        self.main.pack_start(start, False, False, 0)
        self.main.pack_start(grid, True, True, 0)
        self.keypad = Keypad(screen, self._d_entered, self._close_keypad,
                             error_msg=_("Invalid Number"))
        self.content.add(self.main)

    def _next_n(self, widget, axis):
        n = self.n[axis] + 1
        self.n[axis] = n if n in N_CHOICES else N_CHOICES[0]
        self._show()

    def _ask_d(self, widget, axis):
        self.axis = axis
        self.content.remove(self.main)
        self.content.add(self.keypad)
        self.keypad.show_all()

    def _d_entered(self, value):
        if value > 0:
            self.d[self.axis] = value
        self._close_keypad()

    def _close_keypad(self, *args):
        self.content.remove(self.keypad)
        self.content.add(self.main)
        self._show()

    def _save(self, widget, axis):
        if self.d[axis]:
            self._screen._ws.api.gcode_script("GENIUS_SET_VIBRATION_FREQ AXIS=%s FREQ=%.1f" % (
                axis.upper(), frequency(self.n[axis], self.d[axis])))

    def _show(self):
        current = kept(self._printer)
        for axis in "xy":
            d = self.d[axis]
            self.buttons[axis, "n"].set_label("N %d" % self.n[axis])
            self.buttons[axis, "d"].set_label("D %g" % d if d else "D ...")
            freq = frequency(self.n[axis], d) if d else None
            kept_freq = float(current.get(axis) or 0)
            self.buttons[axis, "save"].set_label(
                "%.1f Hz" % freq if freq else ("%.0f Hz" % kept_freq if kept_freq else _("off")))
            ctx = self.buttons[axis, "save"].get_style_context()
            on = kept_freq and (freq is None or abs(kept_freq - freq) < .05)
            (ctx.add_class if on else ctx.remove_class)("active")

    def activate(self):
        self._show()

    def process_update(self, action, data):
        if action == "notify_status_update" and "klippergenius" in data:
            self._show()
