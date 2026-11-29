#!/usr/bin/env python3
"""Vibration compensation test print of the Genius: the model of the Snapmaker J1 test (a "D", round
on the left, straight walls with notches, printed as a vase at 50 mm/s and 1000 mm/s^2), here in
six bands with another input shaper frequency each. On the finished print the band with the least
ripples behind the notches gives the frequency of each axis (GENIUS_SET_VIBRATION_FREQ, touch
screen: More -> Calibrate -> Vibration).

  genius_vibration_test.py            write gcodes/genius_vibration_test.gcode
  genius_vibration_test.py --check    fail if that file is not what this script writes
"""
import math
import os
import sys

FREQS = (25, 35, 45, 55, 65, 75)  # bottom to top (Hz); the bed carries Y, so the low ones too
# One loop of the J1 model (snapmaker_vibration_test.gcode of the J1 firmware, centre 150 / 100):
# the deep notch in the front wall marks X, the one in the right wall Y
J1_LOOP = (
    (124.002, 88.377), (124.763, 87.395), (125.585, 86.463), (126.463, 85.585), (127.395, 84.763),
    (128.377, 84.002), (129.404, 83.304), (130.473, 82.671), (131.58, 82.107), (132.72, 81.614),
    (133.889, 81.193), (135.082, 80.846), (136.295, 80.575), (137.522, 80.381), (138.758, 80.264),
    (140.004, 80.225), (159.475, 80.225), (159.475, 84.905), (160.525, 84.905), (160.525, 80.225),
    (169.683, 80.225), (169.683, 80.525), (170.617, 80.525), (170.617, 80.225), (179.775, 80.225),
    (179.775, 99.475), (175.095, 99.475), (175.095, 100.525), (179.775, 100.525),
    (179.775, 109.405), (179.475, 109.405), (179.475, 110.895), (179.775, 110.895),
    (179.775, 119.775), (140.004, 119.775), (138.758, 119.736), (137.522, 119.619),
    (136.295, 119.425), (135.082, 119.154), (133.889, 118.807), (132.72, 118.386),
    (131.58, 117.893), (130.473, 117.329), (129.404, 116.696), (128.377, 115.998),
    (127.395, 115.237), (126.463, 114.415), (125.585, 113.537), (124.763, 112.605),
    (124.002, 111.623), (123.304, 110.596), (122.671, 109.527), (122.107, 108.42),
    (121.614, 107.28), (121.193, 106.111), (120.846, 104.918), (120.575, 103.705),
    (120.381, 102.478), (120.264, 101.242), (120.225, 100.0), (120.264, 98.758),
    (120.381, 97.522), (120.575, 96.295), (120.846, 95.082), (121.193, 93.889), (121.614, 92.72),
    (122.107, 91.58), (122.671, 90.473), (123.304, 89.404), (123.738, 88.765))
J1_CENTER = (150, 100)
CENTER = (118, 120)            # bed centre (measured on the plate)
BASE = 1.8                     # mm without compensation at the bottom, then the bands
BAND = 7.8                     # mm per frequency (J1: 9.8 for four)
LAYER, FIRST = 0.2, 0.28       # mm, as the J1 test
WIDTH = 0.45
SPEED, FIRST_SPEED = 50, 30    # mm/s: the J1 file runs at 100 mm/s with M220 S50
ACCEL = 1000                   # mm/s^2, as the J1 test (M204 S1000)
GROOVE = 0.97                  # scale of the first loop of a band: a fine line between the bands
FILAMENT_AREA = math.pi * 1.75 ** 2 / 4
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gcodes",
                    "genius_vibration_test.gcode")


def loop(scale=1.):
    return [(CENTER[0] + (x - J1_CENTER[0]) * scale, CENTER[1] + (y - J1_CENTER[1]) * scale)
            for x, y in J1_LOOP]


def moves(points, z0, z1, height, speed):
    # One loop from z0 to z1 (z0 == z1: flat), closing back at its first point
    pts = points + points[:1]
    lengths = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total, done, out = sum(lengths), 0., []
    for (x, y), length in zip(pts[1:], lengths):
        done += length
        out.append("G1 X%.3f Y%.3f Z%.3f E%.5f F%d" % (
            x, y, z0 + (z1 - z0) * done / total, length * WIDTH * height / FILAMENT_AREA,
            speed * 60))
    return out


def gcode():
    top = BASE + len(FREQS) * BAND
    out = [
        "; Genius vibration compensation test (scripts/genius_vibration_test.py): the model of the",
        "; Snapmaker J1 test, PLA 210/60, vase, %d mm/s, %d mm/s^2" % (SPEED, ACCEL),
        "; bands bottom to top: %s Hz, %.1f mm each above %.1f mm, separated by a fine line"
        % (", ".join(str(f) for f in FREQS), BAND, BASE),
        "; X: ripples on the front wall (deep notch), Y: on the right wall (deep notch)",
        "M140 S60", "M104 S150", "G28", "M190 S60", "M109 S210",
        "G90", "M83", "G92 E0",
        "SET_INPUT_SHAPER SHAPER_FREQ_X=0 SHAPER_FREQ_Y=0",
        "SET_VELOCITY_LIMIT ACCEL=%d" % ACCEL,
        "; purge line at the front",
        "G1 X20 Y20 Z0.3 F6000", "G1 X100 Y20 E%.4f F1200" % (80 * WIDTH * 0.3 / FILAMENT_AREA * 1.5),
        "G1 Z1 F600",
    ]
    first = loop()
    # first layer: a skirt of 3 loops (scaled outwards, as the J1 test), then the wall, flat
    for scale in (1.15, 1.1, 1.05, 1.):
        pts = loop(scale)
        out += ["G1 X%.3f Y%.3f Z%.2f F6000" % (pts[0] + (FIRST,))]
        out += moves(pts, FIRST, FIRST, FIRST, FIRST_SPEED)
    out.append("M106 S255")
    # the vase: Z rises along every loop; a band starts with a slightly smaller loop
    z, band = FIRST, -1
    while z + LAYER <= top + 1e-6:
        new_band = int((z - BASE) // BAND) if z >= BASE else -1
        scale = 1.
        if new_band != band and new_band < len(FREQS):
            band = new_band
            out += ["SET_INPUT_SHAPER SHAPER_FREQ_X=%d SHAPER_FREQ_Y=%d" % ((FREQS[band],) * 2),
                    "M117 Band %d: %d Hz" % (band + 1, FREQS[band])]
            scale = GROOVE
        out += moves(loop(scale) if scale != 1. else first, z, z + LAYER, LAYER, SPEED)
        z += LAYER
    out += ["G1 E-2 F2400", "G91", "G1 Z10 F600", "G90", "G1 X0 Y230 F3000",
            "M104 S0", "M140 S0", "M107", "M117",
            "_GENIUS_RESET_LIMITS",
            "GENIUS_APPLY_VIBRATION_FREQ  ; back to the chosen frequencies"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = gcode()
    assert data.count("SET_INPUT_SHAPER SHAPER_FREQ_X=") == len(FREQS) + 1
    assert "E-" not in data.replace("G1 E-2", "")  # extrusion only forwards
    xs = [p[0] for p in loop(1.15)]
    ys = [p[1] for p in loop(1.15)]
    assert 0 < min(xs) and max(xs) < 230 and 0 < min(ys) and max(ys) < 230
    # the touch screen offers the same bands
    panel = open(os.path.join(os.path.dirname(PATH), "..", "klipperscreen", "genius",
                              "vibration.py")).read()
    assert "FREQS = %s " % (FREQS,) in panel, "FREQS differ from klipperscreen/genius/vibration.py"
    if "--check" in sys.argv:
        with open(PATH, newline="") as f:
            if f.read() != data:
                sys.exit("gcodes/genius_vibration_test.gcode is out of date: run this script")
        print("vibration test file up to date")
    else:
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        with open(PATH, "w", newline="\n") as f:
            f.write(data)
        print("written", os.path.normpath(PATH))
