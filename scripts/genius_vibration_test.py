#!/usr/bin/env python3
"""Vibration compensation test print of the Genius, after the procedure of the Snapmaker J1:
a hollow square printed in bands, each band with another input shaper frequency on X and Y;
on the finished print the band with the least ripples behind the corners gives the frequency
of each axis (GENIUS_SET_VIBRATION_FREQ, touch screen: More -> Calibrate -> Vibration).

  genius_vibration_test.py            write gcodes/genius_vibration_test.gcode
  genius_vibration_test.py --check    fail if that file is not what this script writes
"""
import math
import os
import sys

FREQS = (25, 35, 45, 55, 65, 75)  # bottom to top (Hz); the bed carries Y, so the low ones too
CENTER = (118, 120)               # bed centre (measured on the plate)
SIZE = 60                         # mm, square: long straight walls, full speed before the corners
BAND = 5.0                        # mm per frequency
LAYER, FIRST = 0.25, 0.3          # mm
WIDTH = 0.5                       # line width (0.4 nozzle and up)
SPEED, FIRST_SPEED = 100, 30      # mm/s, walls / first layer
GROOVE = 0.4                      # the first layer of each band is set in: a line between bands
FILAMENT_AREA = math.pi * 1.75 ** 2 / 4
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gcodes",
                    "genius_vibration_test.gcode")


def e_per_mm(height):
    return WIDTH * height / FILAMENT_AREA


def square(half, z, height, speed):
    # One loop, always from the front left corner (the seam stays in one corner)
    x0, y0 = CENTER[0] - half, CENTER[1] - half
    x1, y1 = CENTER[0] + half, CENTER[1] + half
    e = 2 * half * e_per_mm(height)
    out = ["G1 X%.2f Y%.2f Z%.2f F9000" % (x0, y0, z)]
    for x, y in ((x1, y0), (x1, y1), (x0, y1), (x0, y0)):
        out.append("G1 X%.2f Y%.2f E%.4f F%d" % (x, y, e, speed * 60))
    return out


def gcode():
    out = [
        "; Genius vibration compensation test (scripts/genius_vibration_test.py), PLA 210/60",
        "; bands bottom to top: %s Hz, %.0f mm each, separated by a groove"
        % (", ".join(str(f) for f in FREQS), BAND),
        "; X: ripples on the left and right walls, Y: on the front and back walls",
        "M140 S60", "M104 S150", "G28", "M190 S60", "M109 S210",
        "G90", "M83", "G92 E0",
        # full acceleration into and out of every corner, as when printing
        "SET_VELOCITY_LIMIT ACCEL=2000 MINIMUM_CRUISE_RATIO=0 SQUARE_CORNER_VELOCITY=5",
        "; purge line at the front",
        "G1 X20 Y20 Z0.3 F9000", "G1 X100 Y20 E%.4f F1200" % (80 * e_per_mm(0.3) * 1.5),
        "G1 Z1 F600",
    ]
    half = SIZE / 2
    # first layer: brim of 4 loops outside the wall
    for loop in range(4, -1, -1):
        out += square(half + loop * WIDTH, FIRST, FIRST, FIRST_SPEED)
    out.append("M106 S255")
    z = FIRST
    for band, freq in enumerate(FREQS):
        out += ["SET_INPUT_SHAPER SHAPER_FREQ_X=%d SHAPER_FREQ_Y=%d" % (freq, freq),
                "M117 Band %d: %d Hz" % (band + 1, freq)]
        top = FIRST + (band + 1) * BAND
        first_of_band = band > 0
        while z + LAYER <= top + 1e-6:
            z += LAYER
            out += square(half - (GROOVE if first_of_band else 0), z, LAYER, SPEED)
            first_of_band = False
    out += ["G1 E-2 F2400", "G91", "G1 Z10 F600", "G90", "G1 X0 Y%d F6000" % 230,
            "M104 S0", "M140 S0", "M107", "M117",
            "SET_VELOCITY_LIMIT ACCEL=2000 MINIMUM_CRUISE_RATIO=0.5",
            "GENIUS_APPLY_VIBRATION_FREQ  ; back to the chosen frequencies"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = gcode()
    assert data.count("SET_INPUT_SHAPER") == len(FREQS)
    assert "E-" not in data.replace("G1 E-2", "")  # extrusion only forwards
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
