#!/usr/bin/env python3
"""Vibration compensation test of the Genius after Klipper's guide
(https://www.klipper3d.org/Resonance_Compensation.html): Klipper's ringing tower
(scripts/ringing_tower.stl, from klipper/docs/prints, GPLv3) as a vase, 0.2 mm layers, outer wall
at SPEED, input shaping and pressure advance off, the acceleration rising by 500 mm/s^2 every
5 mm from 1500 (TUNING_TOWER). On the print: N ripples over D mm behind the notches on the X and
on the Y side give the frequency SPEED * N / D (touch screen: More -> Calibrate -> Vibration).

  genius_vibration_test.py            write gcodes/genius_vibration_test.gcode
  genius_vibration_test.py --check    fail if that file is not what this script writes
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "ringing_tower.stl")
PATH = os.path.join(HERE, "..", "gcodes", "genius_vibration_test.gcode")
CENTER = (118, 120)            # bed centre (measured on the plate); the model is 120 x 120 mm
SPEED = 80                     # mm/s outer wall (guide: about 80-100); the touch screen uses it too
LAYER, FIRST = 0.2, 0.2        # mm
WIDTH = 0.45
FIRST_SPEED = 25
TOWER = "TUNING_TOWER COMMAND=SET_VELOCITY_LIMIT PARAMETER=ACCEL START=1500 STEP_DELTA=500 STEP_HEIGHT=5"
FILAMENT_AREA = math.pi * 1.75 ** 2 / 4


def triangles():
    with open(STL) as f:
        v = [tuple(map(float, m)) for m in re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", f.read())]
    return [v[i:i + 3] for i in range(0, len(v), 3)]


def section(tris, z):
    # Outline of the model at height z (never at a vertex height: z is a layer middle), counter
    # clockwise, starting at the point nearest the front left corner
    segs = []
    for tri in tris:
        pts = []
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            if (a[2] < z) != (b[2] < z):
                s = (z - a[2]) / (b[2] - a[2])
                pts.append((round(a[0] + s * (b[0] - a[0]), 4), round(a[1] + s * (b[1] - a[1]), 4)))
        if len(pts) == 2 and pts[0] != pts[1]:
            segs.append(pts)
    nexts = {}
    for a, b in segs:
        nexts.setdefault(a, []).append(b)
        nexts.setdefault(b, []).append(a)
    start = min(nexts, key=lambda p: p[0] + p[1])
    loop, prev = [start], None
    while True:
        cur = loop[-1]
        cand = [p for p in nexts[cur] if p != prev]
        if not cand or cand[0] == start:
            break
        prev = cur
        loop.append(cand[0])
    assert len(loop) == len(segs), "outline at z=%.2f is not one closed loop" % z
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]))
    if area < 0:
        loop = loop[:1] + loop[:0:-1]
    return [(x - 60 + CENTER[0], y - 60 + CENTER[1]) for x, y in loop]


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
    tris = triangles()
    top = max(v[2] for t in tris for v in t)
    out = [
        "; Genius vibration compensation test after klipper3d.org/Resonance_Compensation.html:",
        "; ringing_tower.stl as a vase, outer wall %d mm/s, acceleration 1500 + 500 every 5 mm" % SPEED,
        "; frequency = %d * N / D (N ripples over D mm behind the notches, X / Y side)" % SPEED,
        "; cancel when the printer rattles or skips: the lower bands are enough to measure",
        "M140 S60", "M104 S150", "G28", "M190 S60", "M109 S210",
        "G90", "M83", "G92 E0",
        "SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=5 MINIMUM_CRUISE_RATIO=0",
        "SET_PRESSURE_ADVANCE ADVANCE=0",
        "SET_INPUT_SHAPER SHAPER_FREQ_X=0 SHAPER_FREQ_Y=0",
        "; purge line at the front",
        "G1 X20 Y20 Z0.3 F6000", "G1 X100 Y20 E%.4f F1200" % (80 * WIDTH * 0.3 / FILAMENT_AREA * 1.5),
        "G1 Z1 F600",
        TOWER,
    ]
    first = section(tris, FIRST / 2)
    out += ["G1 X%.3f Y%.3f F6000" % first[0], "G1 Z%.2f F600" % FIRST]
    out += moves(first, FIRST, FIRST, FIRST, FIRST_SPEED)
    out.append("M106 S255")
    z = FIRST
    while z + LAYER <= top + 1e-6:
        out += moves(section(tris, z + LAYER / 2), z, z + LAYER, LAYER, SPEED)
        z += LAYER
    out += ["G1 E-2 F2400", "G91", "G1 Z10 F600", "G90", "G1 X0 Y230 F3000",
            "M104 S0", "M140 S0", "M107",
            "_GENIUS_RESET_LIMITS           ; acceleration and pressure advance of the configuration",
            "GENIUS_APPLY_VIBRATION_FREQ    ; back to the kept frequencies"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = gcode()
    assert "E-" not in data.replace("G1 E-2", "")  # extrusion only forwards
    xy = [tuple(map(float, m)) for m in re.findall(r"G1 X([0-9.]+) Y([0-9.]+) Z", data)]
    assert all(5 < x < 225 and 5 < y < 225 for x, y in xy), "the model leaves the bed"
    # the touch screen computes the frequency with the same wall speed
    with open(os.path.join(HERE, "..", "klipperscreen", "genius", "vibration.py")) as f:
        assert "SPEED = %d " % SPEED in f.read(), "SPEED differs from klipperscreen/genius/vibration.py"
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
