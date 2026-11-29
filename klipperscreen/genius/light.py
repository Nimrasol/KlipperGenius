# Case light and display of the Genius for KlipperScreen, after the light page of the
# KlipperSnapmakerJ1 add-on (light.py)
#
# This file may be distributed under the terms of the GNU GPLv3 license.
#
# The case light of the Genius only switches (output_pin light, not dimmable): it goes off after
# a time without touch, with an own time during a print, and comes back with the next touch or
# when a print starts or ends. Below it the display settings of KlipperScreen (screen saver time
# without and during a print); with the same time the light goes off together with the display.
import logging

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, Pango

from ks_includes.screen_panel import ScreenPanel

from . import chooser, settings

CASE_LIGHT = "light"
PIN = "output_pin " + CASE_LIGHT
# Minutes without touch before the light goes off, 0 for never
OFF_DELAYS = (0, 1, 2, 5, 15, 30, 60, 120)
OFF_DELAY_DEFAULT = 0
# During a print another time may apply; this value means the same as without a print
SAME = -1
PRINTING_STATES = ("printing", "paused")
# Seconds between checks whether a print started or ended
PRINT_CHECK_DELAY = 5
# Options of KlipperScreen for the display, shown here
DISPLAY_OPTIONS = ("screen_blanking", "screen_blanking_printing", "screensaver_wake_delay")
# Seconds between attempts while Klipper does not take the command
RETRY_DELAY = 2


class CaseLight:
    # The switch is the choice and stays where it was set (Klipper keeps it over restarts); the
    # timer only darkens the light for a while: the next touch, or a print that starts or ends,
    # brings it back as long as the switch is on. Commands are repeated until Klipper takes them.
    def __init__(self, screen):
        self.screen = screen
        self.queue = []  # (on, keep): keep = the choice of the switch, else the timer
        self.sending = False
        self.off_timer = None
        self.listener = None
        self.printing = False
        GLib.timeout_add_seconds(PRINT_CHECK_DELAY, self._check_printing)
        # Every touch, also the one that ends the screen saver
        self.gesture = Gtk.GestureMultiPress.new(screen)
        self.gesture.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.gesture.connect("pressed", lambda *args: self.activity())
        self.activity()

    def available(self):
        printer = self.screen.printer
        return printer is not None and PIN in printer.get_output_pins()

    def is_on(self):
        # The choice (shown by the switch), the latest one not yet taken by Klipper first
        for on, keep in reversed(self.queue):
            if keep:
                return on
        wanted = self.screen.printer.get_stat("klippergenius", "case_light")
        return self._lit() if wanted is None else bool(wanted)  # without klippergenius: the pin

    def _lit(self):
        if self.queue:
            return self.queue[-1][0]
        return float(self.screen.printer.get_pin_value(PIN)) > .5

    def busy(self):
        return bool(self.queue)

    def switch(self, on):
        self._set(on, keep=True)
        self.activity()

    def _set(self, on, keep=False):
        self.queue.append((on, keep))
        self._notify()
        if not self.sending:
            self._send()

    def _send(self):
        if not self.queue:
            self.sending = False
            return False
        self.sending = True
        on, keep = self.queue[0]

        def done(result, method, params, *args):
            if not isinstance(result, dict) or "error" in result:
                logging.info("Case light not set yet: %s", result)
                GLib.timeout_add_seconds(RETRY_DELAY, self._send)
                return
            self.queue.pop(0)
            self._send()
            self._notify()

        # klippergenius endpoint, not SET_PIN: that waits behind a print's heat-up or long moves
        if not self.screen._ws.send_method("printer.klippergenius.case_light",
                                           {"value": int(on), "keep": int(keep)}, done):
            GLib.timeout_add_seconds(RETRY_DELAY, self._send)
        return False

    def _notify(self):
        if self.listener is not None:
            self.listener()

    def _off_delay(self):
        # The time during a print, unless it is the same as without
        if self.printing:
            value = settings.get("light_off_delay_printing", SAME)
            if value != SAME:
                return value
        return settings.get("light_off_delay", OFF_DELAY_DEFAULT)

    def _check_printing(self):
        # A print that starts or ends counts as a touch: the light comes back and the time of the
        # new state starts
        printer = self.screen.printer
        printing = (printer is not None
                    and printer.get_stat("print_stats", "state") in PRINTING_STATES)
        if printing != self.printing:
            self.printing = printing
            self.activity()
        return True

    def activity(self):
        # Light on again if the switch is on (dark after the timer or a restart), time anew
        if self.off_timer is not None:
            GLib.source_remove(self.off_timer)
            self.off_timer = None
        if self.available() and self.is_on() and not self._lit():
            self._set(True)
        delay = self._off_delay()
        if delay and not self._synced(delay):
            self.off_timer = GLib.timeout_add_seconds(delay * 60, self._timed_off)

    def _synced(self, delay):
        # The same time as the display: the screen saver switches the light (screen_blanked),
        # so both go dark at the same moment
        return delay > 0 and self.screen.blanking_time == delay * 60

    def screen_blanked(self):
        if self._synced(self._off_delay()):
            self._timed_off()

    def _timed_off(self):
        # Only the light goes dark, the switch stays on
        self.off_timer = None
        if self.available() and self._lit():
            self._set(False)
        return False


def delay_items(same=False):
    items = [(_("As without print"), SAME)] if same else []
    return items + [(_("Never") if m == 0 else "%d min" % m, m) for m in OFF_DELAYS]


class Panel(ScreenPanel):
    def __init__(self, screen, title):
        super().__init__(screen, title or _("Light"))
        self.light = screen.genius_case_light
        self.display = {}
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        if self.light.available():
            box.add(self._light_row())
            box.add(self._dropdown(
                _("Off after"), _("Time without touch before the light goes off"),
                delay_items(), settings.get("light_off_delay", OFF_DELAY_DEFAULT),
                "light_off_delay"))
            box.add(self._dropdown(
                _("Off after") + " (" + _("Printing") + ")",
                _("For example longer or never, to watch the print"),
                delay_items(same=True), settings.get("light_off_delay_printing", SAME),
                "light_off_delay_printing"))
        box.add(self._heading(_("Display")))
        self.labels["display"] = Gtk.Grid()
        box.add(self.labels["display"])
        for option in self._config.get_configurable_options():
            name = list(option)[0]
            if name in DISPLAY_OPTIONS:
                self.add_option("display", self.display, name, option[name])
        scroll = self._gtk.ScrolledWindow()
        scroll.add(box)
        self.content.add(scroll)

    def _heading(self, text):
        label = Gtk.Label(xalign=0, margin_top=self._gtk.font_size / 2)
        label.set_markup("<b>%s</b>" % text)
        return label

    def _row(self, name, tooltip=None):
        label = Gtk.Label(hexpand=True, halign=Gtk.Align.START, xalign=0, wrap=True,
                          wrap_mode=Pango.WrapMode.WORD_CHAR)
        label.set_markup("<b>%s</b>" % name)
        labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        labels.add(label)
        if tooltip:
            labels.add(Gtk.Label(label=tooltip, halign=Gtk.Align.START, xalign=0, wrap=True,
                                 wrap_mode=Pango.WrapMode.WORD_CHAR))
        row = Gtk.Box(spacing=5, hexpand=True, valign=Gtk.Align.CENTER)
        row.get_style_context().add_class("frame-item")
        row.add(labels)
        return row

    def _light_row(self):
        row = self._row(_("Case Light"))
        self.toggle = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.toggle.set_active(self.light.is_on())
        self.toggle_handler = self.toggle.connect("notify::active", self._toggled)
        row.add(self.toggle)
        return row

    def _dropdown(self, name, tooltip, items, active, setting):
        row = self._row(name, tooltip)
        dropdown = Gtk.ComboBoxText(valign=Gtk.Align.CENTER)
        for i, (text, value) in enumerate(items):
            dropdown.append(str(value), text)
            if value == active:
                dropdown.set_active(i)
        dropdown.connect("changed", self._delay_changed, setting)
        chooser.attach(self._screen, dropdown, name)
        row.add(dropdown)
        return row

    def _delay_changed(self, dropdown, setting):
        settings.save(setting, int(dropdown.get_active_id()))
        self.light.activity()

    def _toggled(self, switch, *args):
        if switch.get_active() != self.light.is_on():
            self.light.switch(switch.get_active())

    def _show(self):
        if not self.light.available():
            return
        self.toggle.handler_block(self.toggle_handler)
        self.toggle.set_active(self.light.is_on())
        self.toggle.handler_unblock(self.toggle_handler)

    def activate(self):
        self.light.listener = self._show
        self._show()

    def deactivate(self):
        self.light.listener = None

    def process_update(self, action, data):
        if action == "notify_status_update" and (PIN in data or "klippergenius" in data):
            self._show()
