# KlipperScreen add-on for the Artillery Genius: J1-style home page in place of the main menu.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from . import home, hostname, light, nozzle, vibration


def init(screen):
    load_panel = screen._load_panel

    def _load_panel(panel):
        if panel == "main_menu":
            return home
        if panel == "genius_hostname":  # More -> Network -> Network Name, as on the J1
            return hostname
        if panel == "genius_light":  # case light and display timers, as on the J1
            return light
        if panel == "genius_nozzle":  # installed nozzle (print check in klippergenius.py)
            return nozzle
        if panel == "genius_vibration":  # vibration compensation test, as on the J1
            return vibration
        module = load_panel(panel)
        if panel == "move":
            _swap_y(screen, module.Panel)
        if panel == "zcalibrate":
            _z_arrows(screen, module.Panel)
        if panel == "temperature":
            _nozzle_button(screen, module.Panel)
        if panel == "job_status":
            _compact_print_page(module.Panel)
        return module

    screen._load_panel = _load_panel

    # No power-off button in the action bar: the Pi also serves other things
    base = screen.base_panel
    base.action_bar.remove(base.control["shutdown"])

    _fit_keypad(screen)
    _subscribe_nozzle(screen)
    _order_menus(screen)
    screen.genius_case_light = light.CaseLight(screen)
    _hook_screensaver(screen)
    _more_button(screen)


def _more_button(screen):
    # As on the J1: the More menu sits in the action bar below Home, shown on the home page only
    # (the More menu belongs to the main menu; on other pages there is Back and Home)
    base = screen.base_panel
    button = screen.gtk.Button("settings", scale=base.abscale)
    button.set_no_show_all(True)
    button.connect("clicked", lambda w: screen._go_to_submenu(w, "more"))
    base.action_bar.add(button)
    base.action_bar.reorder_child(
        button, base.action_bar.get_children().index(base.control["home"]) + 1)
    add_content = base.add_content

    def _add_content(panel):
        add_content(panel)
        button.set_visible(panel is not None and panel is screen.panels.get("main_menu"))

    base.add_content = _add_content


# Order of the More menu as on the Snapmaker J1 (printing, printer settings, tools, maintenance);
# the J1-only entries are left out, entries not named here follow at the end (Z Offset, Bed Mesh)
MENU_ORDER = {
    ("__main", "more"): ("temperature", "extrude", "genius_nozzle", "fine_tune", "limits", "fan",
                         "genius_light", "genius_network", "settings", "macros", "console",
                         "updater", "system"),
}


def _subscribe_nozzle(screen):
    # KlipperScreen subscribes to a fixed list of Klipper objects: add the installed nozzle, and
    # take its value from the answer (later changes come as status updates)
    from ks_includes.MoonrakerApi import MoonrakerApi

    def object_subscription(self, updates):
        updates["objects"]["klippergenius"] = ["nozzle", "vibration", "case_light"]

        def done(result, method, params, *args):
            status = result.get("result", {}).get("status", {}) if isinstance(result, dict) else {}
            if "klippergenius" in status and screen.printer is not None:
                screen.printer.process_update({"klippergenius": status["klippergenius"]})

        return self._ws.send_method("printer.objects.subscribe", updates, done)

    MoonrakerApi.object_subscription = object_subscription


def _hook_screensaver(screen):
    # The case light goes off with the display when both have the same time (one timer, so they
    # go dark together)
    from ks_includes.widgets.screensaver import ScreenSaver
    show = ScreenSaver.show

    def _show(self, *args):
        result = show(self, *args)
        if self.is_showing:
            screen.genius_case_light.screen_blanked()
        return result

    ScreenSaver.show = _show


def _order_menus(screen):
    get_menu_items = screen._config.get_menu_items

    def _get_menu_items(menu="__main", subsection=""):
        items = get_menu_items(menu, subsection)
        order = MENU_ORDER.get((menu, subsection))
        if order is None:
            return items

        def rank(item):
            key = next(iter(item)).split()[-1]  # submenu keys start with their path ("more fan")
            return order.index(key) if key in order else len(order)

        return sorted(items, key=rank)  # stable: unnamed entries keep their order

    screen._config.get_menu_items = _get_menu_items


def _swap_y(screen, panel_class):
    # The Genius moves the bed on Y: Y+ brings it to the front (towards the user), so Y+ goes to
    # the bottom with the down arrow and Y- to the top; the moves themselves stay as they are
    if getattr(panel_class, "_genius_swap_y", False):
        return
    panel_class._genius_swap_y = True
    init = panel_class.__init__

    def __init__(self, *args, **kwargs):
        init(self, *args, **kwargs)
        yp, ym = self.buttons["y+"], self.buttons["y-"]
        grid = yp.get_parent()

        def pos(button):
            return (grid.child_get_property(button, "left-attach"),
                    grid.child_get_property(button, "top-attach"))

        p_plus, p_minus = pos(yp), pos(ym)
        grid.remove(yp)
        grid.remove(ym)
        grid.attach(yp, *p_minus, 1, 1)
        grid.attach(ym, *p_plus, 1, 1)
        scale = screen.gtk.img_scale * screen.gtk.button_image_scale
        yp.set_image(screen.gtk.Image("arrow-down", scale, scale))
        ym.set_image(screen.gtk.Image("arrow-up", scale, scale))
        # Z moves the nozzle: plain up / down arrows instead of the closer / farther symbols
        self.buttons["z+"].set_image(screen.gtk.Image("arrow-up", scale, scale))
        self.buttons["z-"].set_image(screen.gtk.Image("arrow-down", scale, scale))
        # the X / Y / Z position fields have no margin: they touch each other and the buttons
        # above. Same gaps as between the buttons (2 x .25em margin), but only sideways and on
        # top, so the distance bar below keeps its room
        margin = round(screen.gtk.font_size * .25)
        pos_grid = self.labels["pos_x"].get_parent()
        pos_grid.set_column_spacing(2 * margin)
        pos_grid.set_margin_top(margin)
        pos_grid.set_margin_start(margin)
        pos_grid.set_margin_end(margin)

    panel_class.__init__ = __init__


def _z_arrows(screen, panel_class):
    # Z offset: Raise / Lower Nozzle with plain up / down arrows, as on the move panel (the closer /
    # farther symbols read the wrong way round for a nozzle that moves)
    if getattr(panel_class, "_genius_z_arrows", False):
        return
    panel_class._genius_z_arrows = True
    init = panel_class.__init__

    def __init__(self, *args, **kwargs):
        init(self, *args, **kwargs)
        scale = screen.gtk.img_scale * screen.gtk.button_image_scale
        self.buttons["zpos"].set_image(screen.gtk.Image("arrow-up", scale, scale))
        self.buttons["zneg"].set_image(screen.gtk.Image("arrow-down", scale, scale))

    panel_class.__init__ = __init__


def _compact_print_page(panel_class):
    # Print page on 320x240: five info rows pushed Pause / Cancel / Tuning half off the screen.
    # The main view keeps the remaining time (with the end time); the elapsed time is in the time
    # view (a tap on it), which drops the slicer, file and filament estimates: all nearly the same
    if getattr(panel_class, "_genius_compact", False):
        return
    panel_class._genius_compact = True
    status, times = panel_class.create_status_grid, panel_class.create_time_grid

    def create_status_grid(self, widget=None):
        status(self, widget)
        self.status_grid.remove_row(3)  # elapsed

    def create_time_grid(self, widget=None):
        times(self, widget)
        for row in (5, 4, 3):  # filament, file, slicer
            self.time_grid.remove_row(row)

    panel_class.create_status_grid = create_status_grid
    panel_class.create_time_grid = create_time_grid


def _nozzle_button(screen, panel_class):
    # Temperature page (a tap on the nozzle on the home page): the installed nozzle beside
    # Cooldown, a tap opens the choice
    if getattr(panel_class, "_genius_nozzle", False):
        return
    panel_class._genius_nozzle = True
    create, activate, update = (panel_class.create_right_panel, panel_class.activate,
                                panel_class.process_update)

    def show(self):
        size = nozzle.installed(self._printer)
        self.genius_nozzle.set_label("-" if size is None else "%g" % size)

    def create_right_panel(self):
        right = create(self)
        # Cooldown gives up half its width and with it the word, which no longer fits: the
        # snowflake alone, as large as the adjust icon beside it
        right.remove(right.get_child_at(0, 0))
        cooldown = screen.gtk.Button("cool-down", None, "color4", self.bts * 1.4,
                                     Gtk.PositionType.LEFT, 1)
        cooldown.connect("clicked", self.set_temperature, "cooldown")
        right.attach(cooldown, 0, 0, 1, 1)
        self.genius_nozzle = screen.gtk.Button("extruder", None, "color2", self.bts,
                                               Gtk.PositionType.LEFT, 1)
        self.genius_nozzle.connect("clicked", lambda w: screen.show_panel("genius_nozzle",
                                                                          _("Nozzle")))
        right.attach(self.genius_nozzle, 1, 0, 1, 1)
        show(self)
        return right

    def _activate(self):
        activate(self)
        show(self)

    def process_update(self, action, data):
        update(self, action, data)
        if action == "notify_status_update" and "klippergenius" in data:
            show(self)

    panel_class.create_right_panel = create_right_panel
    panel_class.activate = _activate
    panel_class.process_update = process_update


def _fit_keypad(screen):
    # The number keypad (temperatures etc.) is laid out for larger screens: its entry asks for
    # ~20 characters and its OK button for 5 lines, which pushes it off the 320x240 display
    from ks_includes.widgets.keypad import Keypad

    init, add_extra = Keypad.__init__, Keypad.add_extra_button

    def __init__(self, *args, **kwargs):
        init(self, *args, **kwargs)
        self.entry.set_width_chars(4)
        self.ok_btn.set_size_request(-1, int(screen.gtk.font_size * 2.5))

    def add_extra_button(self, callback, icon=None, label=""):
        # "Calibrate PID" -> "PID": one short line beside OK
        return add_extra(self, callback, icon, label.split()[-1] if label else label)

    Keypad.__init__ = __init__
    Keypad.add_extra_button = add_extra_button
