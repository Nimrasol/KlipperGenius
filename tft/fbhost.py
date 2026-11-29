#!/usr/bin/env python3
"""KlipperGenius host side: stream the Xvfb screen KlipperScreen draws on to the printer TFT and
feed its touches back as mouse input. Speaks the line protocol documented in FrameBuffer.c.

  fbhost.py --port <...-if02> --baud 2250000     stream over the Klipper USB->UART0 bridge
  fbhost.py ... --update MKSTFT28.bin            push new TFT firmware, TFT reboots into it
"""
import argparse, base64, binascii, struct, sys, time
import numpy as np
import serial
from Xlib import X, display as xdisplay
from Xlib.ext import xtest

W, H, BAND = 320, 240, 16
RUNS_PER_LINE = 250   # RLE runs per #D line (1000 base64 chars, below FB_LINE_MAX)
REPAINT_S = 30        # full picture this often: a #W line has no checksum, a damaged one leaves a stain
# Touch correction (x, y) -> (ax + by + c, dx + ey + f), fitted to 54 taps on 9 crosses of this
# Genius TFT (2026-11-29): the TFT's own calibration put taps up to 28 px inside on the right and
# bottom, so buttons at the edge were hard to hit; mean error 14.8 -> 8 px (the rest is the
# scatter of the taps themselves).
# shortcut: one display's values, measure again for another display
TOUCH_CAL = ((1.0109, 0.0737, -3.0844), (0.0507, 1.1052, -17.3868))


def rle(px):
    """px: 1-D uint16 array -> bytes of [count(0=256)][hi][lo] runs."""
    edges = np.flatnonzero(np.diff(px)) + 1
    starts = np.concatenate(([0], edges))
    lens = np.diff(np.concatenate((starts, [len(px)])))
    out = bytearray()
    for s, n in zip(starts.tolist(), lens.tolist()):
        c = int(px[s])
        while n:
            k = min(n, 256)
            out += bytes((k & 0xFF, c >> 8, c & 0xFF))
            n -= k
    return bytes(out)


def checked_b64(data):
    return base64.b64encode(data).decode() + ".%02X" % (sum(data) & 0xFF)


def dirty_rects(cur, prev):
    """Changed areas as (x, y, w, h), one per 16-row band; full screen if no previous frame."""
    if prev is None:
        return [(0, 0, W, H)]
    rects = []
    for y in range(0, H, BAND):
        diff = cur[y:y + BAND] != prev[y:y + BAND]
        cols = np.flatnonzero(diff.any(axis=0))
        if len(cols):
            rows = np.flatnonzero(diff.any(axis=1))
            rects.append((int(cols[0]), y + int(rows[0]), int(cols[-1] - cols[0] + 1), int(rows[-1] - rows[0] + 1)))
    return rects


def touch_xy(x, y):
    """TFT sends calibrated coords as uint16: taps just past the edge wrap to ~65535; unwrap,
    correct (TOUCH_CAL) and clamp them onto the screen."""
    x, y = (v - 65536 if v > 32767 else v for v in (x, y))
    (a, b, c), (d, e, f) = TOUCH_CAL
    return (min(max(round(a * x + b * y + c), 0), W - 1),
            min(max(round(d * x + e * y + f), 0), H - 1))


class Link:
    def __init__(self, port, baud):
        self.ser = serial.Serial(port, baud, timeout=0.05)
        self.buf = b""
        self.pending = []  # TFT messages that arrived while waiting for something else

    def send(self, line):
        self.ser.write((line + "\n").encode())

    def lines(self):
        self.buf += self.ser.read(self.ser.in_waiting or 1)
        *done, self.buf = self.buf.split(b"\n")
        for raw in done:
            s = raw.decode(errors="replace").strip()
            i = s.find("FB:")
            if i >= 0:
                yield s[i + 3:]  # the TFT prefixes "M118 P1 " (left from testing through Marlin)

    def wait(self, want, timeout):
        end = time.time() + timeout
        while time.time() < end:
            for s in self.lines():
                if s.startswith(want):
                    return s
                if s.startswith("UERR"):
                    raise RuntimeError(s)
                self.pending.append(s)
        raise TimeoutError("no '%s' from the TFT" % (want,))


def send_rect(link, frame, x, y, w, h):
    link.send("#W %d %d %d %d" % (x, y, w, h))
    data = rle(frame[y:y + h, x:x + w].ravel())
    step = RUNS_PER_LINE * 3
    for i in range(0, len(data), step):
        link.send("#D" + checked_b64(data[i:i + step]))


def check_firmware(fw):
    """The TFT flashes whatever it gets and then hangs at "booting": accept only an STM32F107 image
    linked behind the 28 KiB MKS bootloader (stack in its 64 KiB RAM, reset vector in the app)."""
    if len(fw) < 1024:
        raise SystemExit("not a TFT firmware: %d bytes" % len(fw))
    sp, reset = struct.unpack_from("<II", fw)
    if not (0x20000000 < sp <= 0x20010000 and 0x08007000 <= (reset & ~1) < 0x08040000):
        raise SystemExit("not a firmware for this TFT (stack 0x%08X, reset 0x%08X)" % (sp, reset))


def update(link, path):
    fw = open(path, "rb").read()
    check_firmware(fw)
    link.send("#UB %d" % len(fw))
    link.wait("A", 10)
    step = 600
    for i in range(0, len(fw), step):
        link.send("#UD" + checked_b64(fw[i:i + step]))
        link.wait("A", 10)
        print("\r%d/%d" % (i + step, len(fw)), end="", flush=True)
    link.send("#UE %08X" % (binascii.crc32(fw) & 0xFFFFFFFF))
    print("\n" + link.wait("UOK", 20))


def stream(link, disp_name, fps):
    d = xdisplay.Display(disp_name)
    root = d.screen().root
    grab = lambda: np.frombuffer(root.get_image(0, 0, W, H, X.ZPixmap, 0xFFFFFFFF).data,
                                 dtype="<u2").reshape(H, W).copy()  # Xvfb depth 16 = RGB565
    prev, down, painted, light = None, False, time.time(), None
    while True:
        t0 = time.time()
        if t0 - painted > REPAINT_S:
            prev, painted = None, t0
        frame = grab()
        rects = dirty_rects(frame, prev)
        if len(rects) > 3:
            # page change: wait until KlipperScreen finished drawing, don't ship half-built frames
            for _ in range(10):
                time.sleep(0.05)
                again = grab()
                if np.array_equal(again, frame):
                    break
                frame = again
            rects = dirty_rects(frame, prev)
        for r in rects:
            send_rect(link, frame, *r)
        prev = frame.copy()
        # KlipperScreen's screen saver is the only all-black picture: backlight off with it
        if frame.any() != light:
            light = bool(frame.any())
            link.send("#L %d" % light)

        for s in link.pending + list(link.lines()):
            if s.startswith("T "):
                x, y, p = map(int, s.split()[1:4])
                x, y = touch_xy(x, y)
                xtest.fake_input(d, X.MotionNotify, x=x, y=y)
                if p != down:
                    xtest.fake_input(d, X.ButtonPress if p else X.ButtonRelease, 1)
                    down = bool(p)
                d.sync()
            elif s.startswith("ERR"):
                prev = None  # corrupted line on the wire: repaint everything
            elif s.startswith("PONG"):
                prev, light = None, None  # TFT (re)booted: it lost the picture and the backlight state
        link.pending = []
        time.sleep(max(0, 1.0 / fps - (time.time() - t0)))


def selftest():
    px = np.array([5] * 300 + [7, 8, 8], dtype=np.uint16)
    data = rle(px)
    assert data == bytes((0, 0, 5, 44, 0, 5, 1, 0, 7, 2, 0, 8)), data
    a = np.zeros((H, W), np.uint16)
    b = a.copy()
    b[20, 30:40] = 1
    assert dirty_rects(b, a) == [(30, 20, 10, 1)]
    assert dirty_rects(a, None) == [(0, 0, W, H)]
    assert checked_b64(b"\x01\x02\x03") == "AQID.06"
    assert touch_xy(65533, 400) == (23, H - 1) and touch_xy(100, 50) == (102, 43)
    assert touch_xy(65000, 65000) == (0, 0)
    check_firmware(struct.pack("<II", 0x2000F000, 0x08007131) + bytes(2048))
    for bad in (b"x", struct.pack("<II", 0x20018000, 0x08007131) + bytes(2048),   # GD32 RAM size
                struct.pack("<II", 0x2000F000, 0x08000131) + bytes(2048)):         # over the bootloader
        try:
            check_firmware(bad)
        except SystemExit:
            continue
        raise AssertionError("accepted a bad firmware")
    print("selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--baud", type=int, default=250000)
    ap.add_argument("--display", default=":99")
    ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--update")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        sys.exit()
    link = Link(a.port, a.baud)
    time.sleep(0.3)  # the bridge switches its UART baud a moment after the port opens
    for attempt in range(5):
        link.send("")  # newline flushes any half line the TFT still holds
        link.send("#P")
        try:
            print("TFT:", link.wait("PONG", 2))
            break
        except TimeoutError:
            if attempt == 4:
                raise
    update(link, a.update) if a.update else stream(link, a.display, a.fps)
