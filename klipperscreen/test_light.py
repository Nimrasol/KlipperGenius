#!/usr/bin/env python3
"""Self-check of the case light logic of the touch screen (klipperscreen/genius/light.py) without
GTK or KlipperScreen: the switch is the kept choice, the timer only darkens the light, a touch
brings it back while the switch is on, and a switch set to off stays off."""
import importlib.util
import os
import sys
import types


def stub(name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    sys.modules[name] = module
    return module


timers = []
glib = types.SimpleNamespace(timeout_add_seconds=lambda s, f, *a: timers.append(f) or len(timers),
                             source_remove=lambda t: None)
gtk = types.SimpleNamespace(
    GestureMultiPress=types.SimpleNamespace(new=lambda w: types.SimpleNamespace(
        set_propagation_phase=lambda p: None, connect=lambda *a: None)),
    PropagationPhase=types.SimpleNamespace(CAPTURE=0))
stub("gi", require_version=lambda *a: None)
stub("gi.repository", GLib=glib, Gtk=gtk, Pango=None)
stub("ks_includes")
stub("ks_includes.screen_panel", ScreenPanel=object)
package = stub("genius")
package.__path__ = []
store = {"light_off_delay": 15}
stub("genius.chooser")
stub("genius.settings", get=lambda name, default: store.get(name, default))
spec = importlib.util.spec_from_file_location(
    "genius.light", os.path.join(os.path.dirname(os.path.abspath(__file__)), "genius", "light.py"))
light = importlib.util.module_from_spec(spec)
spec.loader.exec_module(light)


class Klipper:
    # what the klippergenius endpoint does: the pin, and the choice when keep=1
    def __init__(self):
        self.pin, self.choice = 0., None
        self.data = {}

    def send_method(self, method, params, callback):
        assert method == "printer.klippergenius.case_light"
        self.pin = float(params["value"])
        if params["keep"]:
            self.choice = bool(params["value"])
        callback({"result": {}}, method, params)
        return True

    # KlipperScreen's printer object
    def get_output_pins(self):
        return [light.PIN]

    def get_pin_value(self, pin):
        return self.pin

    def get_stat(self, obj, key):
        return {"klippergenius": {"case_light": self.choice},
                "print_stats": {"state": "standby"}}[obj][key]


klipper = Klipper()
screen = types.SimpleNamespace(printer=klipper, _ws=klipper, blanking_time=0)
case = light.CaseLight(screen)

case.switch(True)
assert klipper.pin == 1 and case.is_on(), "switch on"
case._timed_off()
assert klipper.pin == 0 and case.is_on(), "the timer darkens the light, the switch stays on"
case.activity()
assert klipper.pin == 1, "a touch brings the light back"
klipper.pin = 0  # a Klipper restart before klippergenius restores it
case.activity()
assert klipper.pin == 1 and klipper.choice, "after a restart a touch brings it back too"
case.switch(False)
case.activity()
assert klipper.pin == 0 and not case.is_on(), "switched off stays off"
print("light selftest ok")
