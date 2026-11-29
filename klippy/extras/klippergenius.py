# KlipperGenius: SAVE_CONFIG without a Klipper restart, as on the KlipperSnapmakerJ1, the saved
# bed mesh (profile "default") active from startup, and the installed nozzle of the Hemera
# (swappable nozzles) with the check of a print file against it, as on the J1, and the input shaper
# frequencies picked from the vibration test print (gcodes/genius_vibration_test.gcode), also as
# on the J1 (no accelerometer)
#
# Probe z_offset (PROBE_CALIBRATE, Z_OFFSET_APPLY_PROBE) and bed mesh profiles are written to
# printer.cfg as usual, but applied at once instead of restarting Klipper (which drops the homing
# and the heaters). Anything else pending (PID values, ...) still takes Klipper's restart.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import logging
import os

PROBE = "bltouch"
NOZZLE_VARIABLE = "genius_nozzle"
NOZZLE_DEFAULT = 0.4
NOZZLE_TOLERANCE = 0.01
VIBRATION_VARIABLE = "genius_shaper_freq_%s"  # x / y; unset or 0: input shaping off
LIGHT_PIN = "output_pin light"
LIGHT_VARIABLE = "genius_case_light"
FILE_HEADER_LIMIT = 512 * 1024
FILE_TAIL_SIZE = 128 * 1024


def file_nozzle_diameter(header, tail):
    # Nozzle diameter a print file was sliced for, None if it does not say: Cura's header
    # (";EXTRUDER_TRAIN.0.NOZZLE.DIAMETER:0.4"), else the settings PrusaSlicer and OrcaSlicer
    # write at the end ("; nozzle_diameter = 0.4")
    for line in header:
        key, _sep, value = line[1:].partition(":")
        if key.strip() in ("EXTRUDER_TRAIN.0.NOZZLE.DIAMETER", "nozzle_diameter"):
            try:
                return float(value.strip())
            except ValueError:
                pass
    for line in tail:
        key, _sep, value = line[1:].partition("=")
        if key.strip() == "nozzle_diameter":
            try:
                return float(value.split(",")[0].strip())
            except ValueError:
                pass
    return None


def read_file_comments(path):
    # The comment lines of the file header and of the file end
    header, tail = [], []
    with open(path, "rb") as f:
        size = 0
        for line in f:
            size += len(line)
            line = line.decode("utf-8", "replace").strip()
            if line and not line.startswith(";"):
                break
            header.append(line)
            if size > FILE_HEADER_LIMIT:
                break
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - FILE_TAIL_SIZE))
        tail = [l.strip() for l in f.read().decode("utf-8", "replace").splitlines()
                if l.startswith(";")]
    return header, tail


def applies_live(pending):
    # True if every pending change can be applied without a restart
    for section, options in pending.items():
        if section.startswith("bed_mesh "):
            continue  # profiles live in memory already (BED_MESH_CALIBRATE / BED_MESH_PROFILE)
        if section == PROBE and options is not None and set(options) <= {"z_offset"}:
            continue
        return False
    return True


class KlipperGenius:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.save_config = None
        self.nozzle = NOZZLE_DEFAULT
        self.nozzle_check = {"filename": "", "mismatch": False, "file": None, "machine": None}
        self.vibration = {"x": 0., "y": 0.}
        self.case_light = None  # the choice of the touch screen switch, None until known
        self.printer.load_object(config, "save_variables")  # needs [save_variables] filename
        self.printer.register_event_handler("klippy:connect", self._connect)
        self.printer.register_event_handler("klippy:ready", self._ready)
        gcode = self.printer.lookup_object("gcode")
        gcode.register_command("GENIUS_SET_NOZZLE", self.cmd_GENIUS_SET_NOZZLE,
                               desc=self.cmd_GENIUS_SET_NOZZLE_help)
        gcode.register_command("GENIUS_CHECK_NOZZLE", self.cmd_GENIUS_CHECK_NOZZLE,
                               desc=self.cmd_GENIUS_CHECK_NOZZLE_help)
        gcode.register_command("GENIUS_SET_VIBRATION_FREQ", self.cmd_GENIUS_SET_VIBRATION_FREQ,
                               desc=self.cmd_GENIUS_SET_VIBRATION_FREQ_help)
        # Case light from the touch screen: not through the G-code queue, where SET_PIN waits
        # behind a print's heat-up (M109 / M190) or a long move; the state is kept over restarts
        self.printer.lookup_object("webhooks").register_endpoint(
            "klippergenius/case_light", self._handle_case_light)
        gcode.register_command("GENIUS_APPLY_VIBRATION_FREQ",
                               self.cmd_GENIUS_APPLY_VIBRATION_FREQ,
                               desc=self.cmd_GENIUS_APPLY_VIBRATION_FREQ_help)

    def get_status(self, eventtime):
        return {"nozzle": self.nozzle, "nozzle_check": self.nozzle_check,
                "vibration": self.vibration, "case_light": self.case_light}

    def _set_case_light(self, on):
        light = self.printer.lookup_object(LIGHT_PIN, None)
        if light is not None:
            light.gcrq.send_async_request(1. if on else 0.)

    def _handle_case_light(self, web_request):
        # value: light on / off; keep=1: the choice of the switch (kept over restarts), keep=0:
        # the off timer of the touch screen, which leaves the choice as it is
        on = bool(web_request.get_int("value"))
        self._set_case_light(on)
        if web_request.get_int("keep", 1) and on != self.case_light:
            self.case_light = on
            # SAVE_VARIABLE may wait in the G-code queue, the light does not
            self.printer.get_reactor().register_callback(
                lambda e: self.printer.lookup_object("gcode").run_script(
                    "SAVE_VARIABLE VARIABLE=%s VALUE=%d" % (LIGHT_VARIABLE, on)))
        web_request.send({"value": int(on)})

    cmd_GENIUS_SET_VIBRATION_FREQ_help = (
        "Keep the input shaper frequency picked from the vibration test: AXIS=X|Y FREQ= (0: off)")

    def cmd_GENIUS_SET_VIBRATION_FREQ(self, gcmd):
        axis = gcmd.get("AXIS").lower()
        if axis not in self.vibration:
            raise gcmd.error("AXIS must be X or Y")
        freq = gcmd.get_float("FREQ", minval=0., maxval=200.)
        self.printer.lookup_object("gcode").run_script_from_command(
            "SAVE_VARIABLE VARIABLE=%s VALUE=%.1f" % (VIBRATION_VARIABLE % axis, freq))
        self.vibration = dict(self.vibration, **{axis: freq})
        self.cmd_GENIUS_APPLY_VIBRATION_FREQ(gcmd)

    cmd_GENIUS_APPLY_VIBRATION_FREQ_help = "Input shaper back to the kept frequencies"

    def cmd_GENIUS_APPLY_VIBRATION_FREQ(self, gcmd):
        self.printer.lookup_object("gcode").run_script_from_command(
            "SET_INPUT_SHAPER SHAPER_FREQ_X=%.1f SHAPER_FREQ_Y=%.1f"
            % (self.vibration["x"], self.vibration["y"]))
        gcmd.respond_info("Vibration compensation: X %s, Y %s" % tuple(
            "%.0f Hz" % f if f else "off" for f in (self.vibration["x"], self.vibration["y"])))

    cmd_GENIUS_SET_NOZZLE_help = "Set the installed nozzle: GENIUS_SET_NOZZLE DIAMETER=0.4"

    def cmd_GENIUS_SET_NOZZLE(self, gcmd):
        diameter = gcmd.get_float("DIAMETER", minval=0.1, maxval=2.0)
        self.printer.lookup_object("gcode").run_script_from_command(
            "SAVE_VARIABLE VARIABLE=%s VALUE=%.2f" % (NOZZLE_VARIABLE, diameter))
        self.nozzle = round(diameter, 2)
        gcmd.respond_info("Installed nozzle: %.2f mm" % (self.nozzle,))

    cmd_GENIUS_CHECK_NOZZLE_help = "Compare the nozzle a print file was sliced for with the installed one"

    def cmd_GENIUS_CHECK_NOZZLE(self, gcmd):
        filename = gcmd.get("FILENAME")
        sdcard = self.printer.lookup_object("virtual_sdcard")
        path = os.path.join(sdcard.sdcard_dirname, filename.lstrip("/"))
        try:
            file_d = file_nozzle_diameter(*read_file_comments(path))
        except (IOError, OSError):
            logging.exception("klippergenius: reading %s", path)
            file_d = None  # the print start reports the missing file itself
        mismatch = file_d is not None and abs(file_d - self.nozzle) > NOZZLE_TOLERANCE
        self.nozzle_check = {"filename": filename, "mismatch": mismatch, "file": file_d,
                             "machine": self.nozzle}
        if mismatch:
            gcmd.respond_info("Nozzle diameter mismatch - file: %.2f mm, installed: %.2f mm"
                              % (file_d, self.nozzle))

    def _ready(self):
        variables = self.printer.lookup_object("save_variables").allVariables
        self.nozzle = float(variables.get(NOZZLE_VARIABLE, NOZZLE_DEFAULT))
        self.vibration = {a: float(variables.get(VIBRATION_VARIABLE % a, 0.)) for a in "xy"}
        self.case_light = bool(variables.get(LIGHT_VARIABLE, 0))
        if self.case_light:
            self._set_case_light(True)  # switched on before the restart (output_pin starts with 0)
        # the config keeps the shaper off (freq 0); the kept frequencies apply from startup
        reactor = self.printer.get_reactor()
        reactor.register_callback(lambda e: self.printer.lookup_object("gcode").run_script(
            "SET_INPUT_SHAPER SHAPER_FREQ_X=%.1f SHAPER_FREQ_Y=%.1f"
            % (self.vibration["x"], self.vibration["y"])))
        # Klipper no longer loads the saved mesh at startup; as Marlin did, it applies to every print
        # (the slicer start code need not load it)
        bed_mesh = self.printer.lookup_object("bed_mesh", None)
        if bed_mesh is not None and "default" in bed_mesh.pmgr.get_profiles():
            bed_mesh.pmgr.load_profile("default")

    def _connect(self):
        gcode = self.printer.lookup_object("gcode")
        self.save_config = gcode.register_command("SAVE_CONFIG", None)
        gcode.register_command("SAVE_CONFIG", self.cmd_SAVE_CONFIG,
                               desc=self.cmd_SAVE_CONFIG_help)

    cmd_SAVE_CONFIG_help = "Write the config file; probe offset and bed mesh without restart"

    def cmd_SAVE_CONFIG(self, gcmd):
        autosave = self.printer.lookup_object("configfile").autosave
        pending = autosave.status_save_pending
        if not applies_live(pending):
            self.save_config(gcmd)
            return
        # Klipper's own writer (conflict check, backup), only its restart request is skipped
        gcode = self.printer.lookup_object("gcode")
        request_restart = gcode.request_restart
        gcode.request_restart = lambda result: None
        try:
            self.save_config(gcmd)
        finally:
            gcode.request_restart = request_restart
        z_offset = (pending.get(PROBE) or {}).get("z_offset")
        if z_offset is not None:
            self._apply_z_offset(float(z_offset))
        autosave.status_save_pending = {}
        autosave.save_config_pending = False
        gcmd.respond_info("Saved to printer.cfg and applied, no restart needed")

    def _apply_z_offset(self, z_offset):
        # The probe offset is copied at startup into the probe, the virtual Z endstop and the Z
        # rail; all three take the new one, so the next homing uses it
        probe = self.printer.lookup_object("probe")
        old = probe.probe_offsets.z_offset
        probe.probe_offsets.z_offset = z_offset
        self.printer.lookup_object("pins").chips["probe"].position_endstop = z_offset
        toolhead = self.printer.lookup_object("toolhead")
        kin = toolhead.get_kinematics()
        kin.rails[2].position_endstop = z_offset
        # Z homed with the old offset: shift the position so it matches the new one, as if homed
        # again, and drop the G-code Z offset as Klipper's restart did. After Z_OFFSET_APPLY_PROBE
        # (Save Z of a babystep) the new offset holds that babystep: kept, it would count twice
        # on the next print. Shift and reset cancel out, so a running print keeps its height.
        if "z" in kin.get_status(0)["homed_axes"]:
            toolhead.get_last_move_time()
            pos = toolhead.get_position()
            pos[2] += z_offset - old
            toolhead.set_position(pos)
        self.printer.lookup_object("gcode").run_script_from_command("SET_GCODE_OFFSET Z=0 MOVE=0")
        logging.info("klippergenius: z_offset %.3f -> %.3f applied", old, z_offset)


def load_config(config):
    return KlipperGenius(config)


if __name__ == "__main__":
    # self-check of the live/restart decision
    assert applies_live({"bltouch": {"z_offset": "1.2"}, "bed_mesh default": {"points": "0"}})
    assert applies_live({"bed_mesh old": None})
    assert not applies_live({"bltouch": None})
    assert not applies_live({"extruder": {"pid_kp": "20"}})
    assert not applies_live({"bltouch": {"z_offset": "1", "x_offset": "2"}})
    assert file_nozzle_diameter([";FLAVOR:Marlin", ";EXTRUDER_TRAIN.0.NOZZLE.DIAMETER:0.6"], []) == 0.6
    assert file_nozzle_diameter([";generated"], ["; layer_height = 0.2", "; nozzle_diameter = 0.8,0.4"]) == 0.8
    assert file_nozzle_diameter([], ["; nozzle_diameter = x"]) is None
    print("selftest ok")
