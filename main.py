#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One paw raised in solemn denial, the other paw (and the tail tip)
still planted on the keyboard, gibberish glowing on the screen behind.

Pure Python standard library only. The scene is rasterised with
hand-written primitives at 2x supersampling, box-downsampled for
anti-aliasing, and encoded as PNG with a hand-written encoder
(zlib + struct). No Pillow, no third-party imports.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
SW, SH = W * SS, H * SS     # internal raster size

# ---------------------------------------------------------------- palette
WALL_TOP = (24, 42, 66)
WALL_BOT = (13, 24, 42)
GLOW = (86, 178, 205)
BEZEL = (26, 30, 40)
BEZEL_EDGE = (58, 68, 88)
SCREEN = (214, 242, 240)
SCREEN_SHADE = (178, 222, 224)
INK = (43, 64, 84)
INK_SOFT = (104, 140, 160)
SEND_ORANGE = (245, 124, 32)
SEND_DARK = (204, 88, 16)
DESK = (74, 52, 44)
DESK_DARK = (52, 36, 31)
KB_BODY = (38, 42, 56)
KB_EDGE = (92, 104, 132)
KEY = (226, 232, 242)
KEY_SHADE = (176, 188, 208)
KEY_DARK = (64, 74, 96)
OUTLINE = (74, 40, 24)
FUR = (238, 150, 62)
FUR_DARK = (205, 108, 38)
FUR_DEEP = (168, 78, 28)
FUR_LIGHT = (252, 214, 160)
CREAM = (255, 240, 216)
PINK = (246, 150, 158)
PINK_DEEP = (226, 104, 122)
NOSE = (214, 92, 104)
EYE_WHITE = (255, 252, 244)
IRIS = (64, 140, 92)
PUPIL = (22, 20, 24)
WHITE = (255, 255, 255)


class Canvas:
    """RGB raster with scanline-filled primitives (coords in 1024 space)."""

    def __init__(self):
        self.buf = bytearray(SW * SH * 3)

    # -- low level -----------------------------------------------------
    def _span(self, y, x0, x1, color):
        if y < 0 or y >= SH:
            return
        x0 = max(0, x0)
        x1 = min(SW - 1, x1)
        if x1 < x0:
            return
        i = (y * SW + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    def _blend_span(self, y, x0, x1, color, alpha):
        if y < 0 or y >= SH:
            return
        x0 = max(0, x0)
        x1 = min(SW - 1, x1)
        if x1 < x0:
            return
        r, g, b = color
        ia = 1.0 - alpha
        base = y * SW * 3
        buf = self.buf
        for x in range(x0, x1 + 1):
            i = base + x * 3
            buf[i] = int(buf[i] * ia + r * alpha)
            buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
            buf[i + 2] = int(buf[i + 2] * ia + b * alpha)

    # -- primitives (all inputs in final-image coordinates) ------------
    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._span(y, int(x0 * SS), int(x1 * SS), color)

    def gradient(self, y0, y1, top, bottom):
        rows = max(1, int((y1 - y0) * SS))
        for k in range(rows + 1):
            t = k / rows
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t)
                          for c in range(3))
            self._span(int(y0 * SS) + k, 0, SW - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        y_lo = int((cy - ry) * SS)
        y_hi = int((cy + ry) * SS)
        for y in range(y_lo, y_hi + 1):
            dy = (y / SS - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            if alpha >= 1.0:
                self._span(y, int((cx - dx) * SS), int((cx + dx) * SS), color)
            else:
                self._blend_span(y, int((cx - dx) * SS),
                                 int((cx + dx) * SS), color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys) * SS), int(max(ys) * SS)
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            fy = y / SS
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= fy < yy1) or (yy1 <= fy < yy0):
                    xs.append(x0 + (fy - yy0) * (x1 - x0) / (yy1 - yy0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha >= 1.0:
                    self._span(y, int(xs[i] * SS), int(xs[i + 1] * SS), color)
                else:
                    self._blend_span(y, int(xs[i] * SS),
                                     int(xs[i + 1] * SS), color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Capsule: polygon body plus round caps."""
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        self.circle(x0, y0, width / 2.0, color, alpha)
        self.circle(x1, y1, width / 2.0, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.thick_line(x0, y0, x1, y1, width, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) / 0.12))
        pts = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color, alpha)


# ------------------------------------------------------------------- scene
def draw_room(c):
    c.gradient(0, H, WALL_TOP, WALL_BOT)
    # soft screen glow halo
    for r, a in ((560, 0.10), (470, 0.12), (390, 0.14)):
        c.ellipse(512, 320, r, r * 0.72, GLOW, alpha=a)
    # desk
    c.polygon([(0, 806), (1024, 806), (1024, 1024), (0, 1024)], DESK)
    c.rect(0, 806, 1024, 818, DESK_DARK)


def draw_monitor(c):
    # stand (mostly hidden behind the cat, edges peek out)
    c.polygon([(462, 566), (562, 566), (592, 700), (432, 700)], BEZEL)
    c.ellipse(512, 712, 190, 26, BEZEL)
    # bezel + screen
    c.rounded_rect(96, 58, 928, 578, 34, BEZEL_EDGE)
    c.rounded_rect(104, 66, 920, 570, 30, BEZEL)
    c.rounded_rect(130, 92, 894, 532, 18, SCREEN)
    c.polygon([(130, 400), (894, 300), (894, 532), (130, 532)],
              SCREEN_SHADE, alpha=0.45)
    # window dots
    for i, col in enumerate(((238, 108, 96), (246, 190, 84), (110, 200, 130))):
        c.circle(162 + i * 34, 120, 10, col)
    c.rounded_rect(300, 110, 560, 130, 10, INK_SOFT)

    # gibberish rows: squiggly "typed" lines, denser at the edges where
    # the cat's head does not cover them
    rows = [
        (162, [(150, 210), (368, 150), (540, 190), (748, 120)]),
        (196, [(150, 130), (300, 220), (700, 170)]),
        (230, [(150, 250), (650, 110), (782, 90)]),
        (264, [(150, 90), (260, 160), (640, 230)]),
        (298, [(150, 190), (700, 150)]),
        (332, [(150, 120), (290, 90), (660, 200)]),
        (366, [(150, 220), (690, 180)]),
        (400, [(150, 150), (320, 110), (640, 130), (790, 80)]),
        (434, [(150, 200), (680, 190)]),
        (468, [(150, 110), (280, 170), (700, 160)]),
    ]
    for ri, (y, segs) in enumerate(rows):
        for si, (x, length) in enumerate(segs):
            col = INK if (ri + si) % 3 else INK_SOFT
            # wavy line made of short strokes, like frantic paw-typing
            pts = []
            steps = max(4, length // 14)
            for i in range(steps + 1):
                pts.append((x + length * i / steps,
                            y + 5 * math.sin(i * 1.7 + ri * 2.3 + si)))
            c.polyline(pts, 9, col)
    # blinking cursor block after the last gibberish
    c.rect(858, 452, 878, 486, SEND_ORANGE)

    # big send button, top right: orange disc + white paper plane
    c.circle(812, 168, 62, SEND_DARK)
    c.circle(812, 160, 62, SEND_ORANGE)
    c.polygon([(778, 160), (852, 128), (820, 196), (806, 172)], WHITE)
    c.polygon([(806, 172), (820, 196), (812, 164)], (255, 226, 200))
    # little "sent" motion ticks
    for dx, dy in ((-84, -34), (-92, 4), (-80, 40)):
        c.thick_line(812 + dx, 160 + dy, 812 + dx + 26, 160 + dy, 9,
                     SEND_ORANGE)


def draw_keyboard(c):
    # trapezoid slab in the foreground
    c.polygon([(120, 772), (904, 772), (1006, 1024), (18, 1024)], KB_EDGE)
    c.polygon([(128, 764), (896, 764), (992, 1012), (32, 1012)], KB_BODY)
    # key grid with perspective: rows widen and grow toward the viewer
    row_specs = [
        (788, 820, 13),
        (832, 870, 13),
        (884, 928, 12),
        (942, 992, 11),
    ]
    for ri, (yt, yb, count) in enumerate(row_specs):
        # horizontal extent of the slab at this row (trapezoid edges)
        def edge_x(y, left):
            t = (y - 764) / 248.0
            return (128 - 96 * t) if left else (896 + 96 * t)
        lx = edge_x((yt + yb) / 2, True) + 26
        rx = edge_x((yt + yb) / 2, False) - 26
        slot = (rx - lx) / count
        for ki in range(count):
            kx0 = lx + ki * slot + 4
            kx1 = lx + (ki + 1) * slot - 4
            # the space bar row: merge the middle keys
            if ri == 3 and 3 <= ki <= 7:
                if ki > 3:
                    continue
                kx1 = lx + 8 * slot - 4
            c.rounded_rect(kx0, yt + 5, kx1, yb, 7, KEY_SHADE)
            c.rounded_rect(kx0, yt, kx1, yb - 5, 7, KEY)
            # letter-ish mark (a dash, no readable text)
            mx = (kx0 + kx1) / 2
            if not (ri == 3 and ki == 3):
                c.thick_line(mx - 8, (yt + yb) / 2, mx + 8, (yt + yb) / 2,
                             6, KEY_DARK)


def draw_cat_body(c):
    # tail curling in from the left, tip landing on the keys (drawn later
    # over the keyboard); here just the part behind the body
    c.polyline([(300, 760), (180, 800), (120, 872)], 64, OUTLINE)
    c.polyline([(300, 760), (180, 800), (120, 872)], 50, FUR)
    # body: big rounded mass behind the keyboard
    c.ellipse(512, 800, 318, 300, OUTLINE)
    c.ellipse(512, 792, 306, 292, FUR)
    # chest bib
    c.ellipse(512, 800, 168, 210, CREAM)
    c.ellipse(512, 760, 120, 150, FUR_LIGHT, alpha=0.55)
    # body side stripes
    for sx, flip in ((268, 1), (756, -1)):
        for i in range(3):
            y = 690 + i * 62
            c.arc(sx, y, 66, 30, -0.5 if flip > 0 else math.pi - 0.6,
                  0.6 if flip > 0 else math.pi + 0.5, 17, FUR_DARK)


def draw_head(c):
    # flattened ears, swept sideways in guilty alarm
    for flip in (1, -1):
        cx = 512 + flip * 252
        ear = [(512 + flip * 150, 268), (512 + flip * 392, 196),
               (512 + flip * 402, 300), (512 + flip * 268, 392)]
        c.polygon([(x + flip * 8, y + 6) for x, y in ear], OUTLINE)
        c.polygon(ear, FUR)
        inner = [(512 + flip * 205, 282), (512 + flip * 352, 232),
                 (512 + flip * 356, 296), (512 + flip * 262, 352)]
        c.polygon(inner, PINK)
        c.polygon([(512 + flip * 352, 232), (512 + flip * 392, 196),
                   (512 + flip * 402, 300), (512 + flip * 356, 296)],
                   FUR_DARK)
    # head
    c.ellipse(512, 452, 316, 272, OUTLINE)
    c.ellipse(512, 444, 304, 262, FUR)
    # cheek fluff tufts
    for flip in (1, -1):
        for i, dy in enumerate((-30, 36, 100)):
            base_x = 512 + flip * 282
            c.polygon([(base_x, 470 + dy),
                       (base_x + flip * 66, 500 + dy),
                       (base_x - flip * 6, 536 + dy)], FUR)
    # forehead stripes
    for dx, tilt in ((-118, -0.35), (-42, -0.12), (42, 0.12), (118, 0.35)):
        c.thick_line(512 + dx, 206, 512 + dx + tilt * 60, 292, 24, FUR_DARK)
    for flip in (1, -1):
        c.arc(512 + flip * 238, 380, 58, 92,
              -1.2 if flip > 0 else math.pi - 0.5,
              0.5 if flip > 0 else math.pi + 1.2, 18, FUR_DARK)
    # muzzle
    c.ellipse(512, 588, 168, 104, CREAM)
    c.ellipse(512, 566, 120, 74, FUR_LIGHT, alpha=0.6)

    # wide innocent eyes, staring straight at the viewer
    for flip in (1, -1):
        ex = 512 + flip * 128
        c.ellipse(ex, 438, 76, 92, OUTLINE)
        c.ellipse(ex, 434, 68, 84, EYE_WHITE)
        c.ellipse(ex, 442, 46, 62, IRIS)
        c.ellipse(ex, 446, 27, 44, PUPIL)
        c.circle(ex - 16, 414, 15, WHITE)
        c.circle(ex + 18, 472, 8, WHITE)
        # raised, pleading brow arc
        c.arc(ex, 396, 78, 66, math.pi * 1.18, math.pi * 1.82, 15, FUR_DEEP)

    # nose + tiny denying "o" mouth (the pout of innocence)
    c.polygon([(484, 548), (540, 548), (512, 580)], NOSE)
    c.thick_line(492, 554, 512, 572, 7, PINK_DEEP)
    c.ellipse(512, 618, 30, 36, OUTLINE)
    c.ellipse(512, 618, 21, 27, (122, 52, 52))
    c.ellipse(512, 632, 13, 12, PINK_DEEP)
    # chin tremble ticks
    for dx in (-58, 58):
        c.thick_line(512 + dx, 636, 512 + dx * 1.18, 660, 8, FUR_DEEP)

    # whiskers
    for flip in (1, -1):
        for i, (dy, droop) in enumerate(((-26, -34), (2, 2), (30, 40))):
            x0 = 512 + flip * 120
            x1 = 512 + flip * 368
            mid = (512 + flip * 250, 566 + dy + droop * 0.4)
            c.polyline([(x0, 566 + dy), mid, (x1, 566 + dy + droop)],
                       7, WHITE, alpha=0.92)


def draw_raised_paw(c):
    """Right paw held high, pad to the viewer: swearing innocence."""
    # arm from shoulder up beside the head
    c.polyline([(760, 760), (838, 596), (852, 452)], 118, OUTLINE)
    c.polyline([(760, 760), (838, 596), (852, 452)], 100, FUR)
    c.arc(824, 600, 52, 40, -0.4, 1.8, 16, FUR_DARK)
    c.arc(842, 520, 50, 38, -0.4, 1.8, 16, FUR_DARK)
    # paw: big oval pad facing us, toes on top
    c.ellipse(856, 372, 96, 112, OUTLINE)
    c.ellipse(856, 366, 86, 102, FUR)
    for i, dx in enumerate((-58, -20, 20, 58)):
        ty = 282 - (14 if i in (1, 2) else 0)
        c.circle(856 + dx, ty, 30, OUTLINE)
        c.circle(856 + dx, ty - 3, 24, FUR)
        c.ellipse(856 + dx, ty - 2, 13, 16, PINK)       # toe beans
    c.ellipse(856, 392, 46, 40, PINK)                    # main pad
    c.ellipse(856, 384, 30, 24, PINK_DEEP, alpha=0.55)
    # solemn sparkle ticks around the oath paw (kept clear of the eyes)
    for (x, y, dx, dy) in ((716, 240, -28, -20), (972, 300, 28, -12),
                           (978, 430, 30, 14)):
        c.thick_line(x, y, x + dx, y + dy, 11, (255, 214, 110))


def draw_planted_paws(c):
    """Left paw pressing a key down; tail tip resting on the keys too."""
    # tail tip curling onto the right end of the keyboard, striped,
    # with a rounded dark-ringed tip so it reads as tail, not timber
    c.polyline([(1024, 946), (952, 916), (884, 900), (838, 910)], 60, OUTLINE)
    c.polyline([(1024, 946), (952, 916), (884, 900), (838, 910)], 46, FUR)
    for x, y in ((972, 928), (922, 908), (876, 900)):
        c.thick_line(x, y - 21, x - 8, y + 21, 15, FUR_DARK)
    c.circle(834, 912, 26, OUTLINE)
    c.circle(834, 912, 20, FUR_DARK)
    c.circle(828, 906, 8, FUR_LIGHT)

    # left foreleg reaching down onto the keyboard
    c.polyline([(316, 716), (262, 820), (252, 884)], 112, OUTLINE)
    c.polyline([(316, 716), (262, 820), (252, 884)], 94, FUR)
    # the key being pressed: sunk and glowing, wider than the paw so
    # its orange rim stays visible around the toes, impact ticks outside
    c.rounded_rect(158, 892, 346, 952, 12, SEND_DARK)
    c.rounded_rect(158, 900, 346, 952, 12, SEND_ORANGE)
    for (x, y, dx, dy) in ((140, 864, -26, -22), (364, 864, 26, -22),
                           (132, 918, -30, 6), (372, 918, 30, 6)):
        c.thick_line(x, y, x + dx, y + dy, 10, (255, 214, 110))
    # paw flattened over the key, toes splayed
    c.ellipse(252, 884, 88, 58, OUTLINE)
    c.ellipse(252, 878, 78, 50, FUR)
    for dx in (-52, -18, 18, 52):
        c.ellipse(252 + dx, 912, 20, 24, FUR)
        c.thick_line(252 + dx, 892, 252 + dx, 908, 6, FUR_DEEP)
    c.ellipse(252, 862, 44, 26, FUR_LIGHT, alpha=0.7)


def render():
    c = Canvas()
    draw_room(c)
    draw_monitor(c)
    draw_cat_body(c)
    draw_head(c)
    draw_raised_paw(c)
    draw_keyboard(c)        # keyboard in front of the body
    draw_planted_paws(c)    # ...but the guilty paws stay on top of it
    return c


# -------------------------------------------------------------- PNG output
def downsample(buf):
    """2x2 box downsample of the supersampled raster."""
    out = bytearray(W * H * 3)
    stride = SW * 3
    for y in range(H):
        src0 = (2 * y) * stride
        src1 = src0 + stride
        dst = y * W * 3
        for x in range(W):
            i0 = src0 + 6 * x
            i1 = src1 + 6 * x
            j = dst + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                       # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)   # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    canvas = render()
    png = encode_png(downsample(canvas.buf))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(png)
    print("wrote /output/entry.png (%d bytes, %dx%d)" % (len(png), W, H))


if __name__ == "__main__":
    main()
