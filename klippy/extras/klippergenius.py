# KlipperGenius: SAVE_CONFIG without a Klipper restart, as on the KlipperSnapmakerJ1, and the saved
# bed mesh (profile "default") active from startup
#
# Probe z_offset (PROBE_CALIBRATE, Z_OFFSET_APPLY_PROBE) and bed mesh profiles are written to
# printer.cfg as usual, but applied at once instead of restarting Klipper (which drops the homing
# and the heaters). Anything else pending (PID values, ...) still takes Klipper's restart.
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import logging

PROBE = "bltouch"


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
        self.printer.register_event_handler("klippy:connect", self._connect)
        self.printer.register_event_handler("klippy:ready", self._ready)

    def _ready(self):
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
        # again; during a print the print keeps its Z until the next homing
        printing = self.printer.lookup_object("print_stats").get_status(0)["state"] in (
            "printing", "paused")
        if "z" in kin.get_status(0)["homed_axes"] and not printing:
            toolhead.get_last_move_time()
            pos = toolhead.get_position()
            pos[2] += z_offset - old
            toolhead.set_position(pos)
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
    print("selftest ok")
