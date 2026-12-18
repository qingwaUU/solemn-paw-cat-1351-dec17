#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard — att2.

The cat is sprawled in a loaf ON TOP of the keyboard, belly
squashing the keys, one paw shrugging palm-up in denial while the
other paw is still pressing the giant orange ENTER key. The screen
above is fully visible and gives it away: a row of typed gibberish,
a tuna can, "x999", and a fat green confirmation check. It just
ordered 999 cans of tuna, and it is denying everything.

Pure Python standard library only. Hand-written rasteriser at 2x
supersampling, box-downsampled, hand-written PNG encoder. The few
letters (gibberish, x999, ENTER) are a hand-drawn 5x7 bitmap font,
drawn huge so they read at thumbnail size.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS

# ---------------------------------------------------------------- palette
WALL_TOP = (255, 238, 205)
WALL_BOT = (250, 214, 165)
BEZEL = (31, 58, 74)
BEZEL_EDGE = (58, 98, 116)
SCREEN = (225, 248, 246)
SCREEN_SHADE = (190, 232, 230)
INK = (38, 64, 84)
INK_SOFT = (110, 150, 166)
GREEN = (46, 178, 96)
GREEN_DARK = (30, 140, 72)
ORANGE = (245, 124, 32)
ORANGE_DARK = (204, 88, 16)
CAN_BLUE = (66, 150, 200)
CAN_DARK = (42, 108, 152)
CAN_LABEL = (255, 246, 220)
DESK = (196, 138, 92)
KB_BODY = (44, 56, 76)
KB_EDGE = (96, 116, 144)
KEY = (240, 244, 250)
KEY_SHADE = (186, 198, 218)
KEY_DARK = (84, 98, 122)
OUTLINE = (84, 48, 28)
FUR = (242, 156, 66)
FUR_DARK = (208, 112, 40)
FUR_DEEP = (172, 82, 30)
FUR_LIGHT = (253, 218, 166)
CREAM = (255, 244, 222)
PINK = (247, 156, 164)
PINK_DEEP = (228, 108, 126)
NOSE = (216, 96, 108)
EYE_WHITE = (255, 253, 246)
IRIS = (52, 138, 92)
PUPIL = (24, 22, 26)
WHITE = (255, 255, 255)
SWEAT = (96, 190, 235)

# ------------------------------------------------------------- bitmap font
# 5x7 glyphs, rows top to bottom, '#' = filled cell.
GLYPHS = {
    "a": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "s": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "d": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "f": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "g": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "h": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "j": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "k": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "l": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    ";": [".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."],
    "q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "w": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "e": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "r": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "t": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "u": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "i": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "o": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "p": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "x": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    " ": ["....."] * 7,
}


class Canvas:
    """RGB raster with scanline-filled primitives (coords in 1024 space)."""

    def __init__(self):
        self.buf = bytearray(SW * SH * 3)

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

    def text(self, s, x, y, cell, color):
        """Bitmap text; (x, y) is the top-left, cell = pixel size."""
        cx = x
        for ch in s:
            glyph = GLYPHS[ch]
            for row_i, row in enumerate(glyph):
                for col_i, mark in enumerate(row):
                    if mark == "#":
                        self.rect(cx + col_i * cell, y + row_i * cell,
                                  cx + (col_i + 1) * cell - 1,
                                  y + (row_i + 1) * cell - 1, color)
            cx += 6 * cell
        return cx - cell


# ------------------------------------------------------------------- scene
def draw_room(c):
    c.gradient(0, H, WALL_TOP, WALL_BOT)
    # warm desk band at the very bottom, behind the keyboard slab
    c.rect(0, 952, 1024, 1024, DESK)


def draw_tuna_can(c, cx, cy):
    """Big tuna can: silver-blue body, cream label, fish silhouette."""
    # body
    c.rounded_rect(cx - 92, cy - 78, cx + 92, cy + 92, 26, CAN_DARK)
    c.rounded_rect(cx - 92, cy - 88, cx + 92, cy + 82, 26, CAN_BLUE)
    # lid: pale ellipse with a pull ring
    c.ellipse(cx, cy - 84, 92, 26, (214, 228, 238))
    c.ellipse(cx, cy - 84, 70, 17, (178, 198, 214))
    c.arc(cx + 34, cy - 92, 20, 13, 0, math.pi * 2, 7, (140, 160, 178))
    # label band
    c.rect(cx - 92, cy - 34, cx + 92, cy + 52, CAN_LABEL)
    c.rect(cx - 92, cy - 34, cx + 92, cy - 24, ORANGE)
    c.rect(cx - 92, cy + 42, cx + 92, cy + 52, ORANGE)
    # fish silhouette on the label: body + tail + eye
    c.ellipse(cx - 8, cy + 9, 52, 24, CAN_DARK)
    c.polygon([(cx + 36, cy + 9), (cx + 74, cy - 16), (cx + 74, cy + 34)],
              CAN_DARK)
    c.circle(cx - 38, cy + 2, 6, WHITE)
    # shine
    c.ellipse(cx - 66, cy, 9, 68, WHITE, alpha=0.35)


def draw_monitor(c):
    # stand peeking out behind the cat
    c.polygon([(462, 452), (562, 452), (596, 580), (428, 580)], BEZEL)
    c.ellipse(512, 592, 200, 26, BEZEL)
    # bezel + screen, fully visible above the cat
    c.rounded_rect(56, 32, 968, 462, 36, BEZEL_EDGE)
    c.rounded_rect(64, 40, 960, 454, 32, BEZEL)
    c.rounded_rect(90, 66, 934, 428, 20, SCREEN)
    c.polygon([(90, 330), (934, 240), (934, 428), (90, 428)],
              SCREEN_SHADE, alpha=0.5)
    # window dots + address bar
    for i, col in enumerate(((238, 108, 96), (246, 190, 84), (110, 200, 130))):
        c.circle(122 + i * 36, 94, 11, col)
    c.rounded_rect(268, 82, 640, 106, 12, INK_SOFT)
    # the gibberish it typed, huge and readable
    c.text("asdfghjkl;;;;", 110, 128, 10, INK)
    c.rect(898, 128, 918, 192, ORANGE)          # cursor block
    # the damning order: tuna can, x999, green confirmation check
    draw_tuna_can(c, 238, 310)
    c.text("x999", 372, 224, 17, INK)
    c.circle(876, 316, 62, GREEN_DARK)
    c.circle(876, 309, 62, GREEN)
    c.polyline([(842, 312), (868, 340), (914, 276)], 23, WHITE)


def draw_keyboard(c):
    # huge slab filling the foreground; the cat lies ON it
    c.polygon([(56, 636), (968, 636), (1024, 1024), (0, 1024)], KB_EDGE)
    c.polygon([(64, 628), (960, 628), (1012, 1012), (12, 1012)], KB_BODY)
    rows = [(648, 722, 12), (734, 816, 12), (828, 918, 11), (930, 1002, 10)]
    for ri, (yt, yb, count) in enumerate(rows):
        def edge_x(y, left):
            t = (y - 628) / 384.0
            return (64 - 52 * t) if left else (960 + 52 * t)
        lx = edge_x((yt + yb) / 2, True) + 24
        rx = edge_x((yt + yb) / 2, False) - 24
        slot = (rx - lx) / count
        for ki in range(count):
            kx0 = lx + ki * slot + 5
            kx1 = lx + (ki + 1) * slot - 5
            if ri == 3 and 3 <= ki <= 6:        # space bar
                if ki > 3:
                    continue
                kx1 = lx + 7 * slot - 5
            c.rounded_rect(kx0, yt + 6, kx1, yb, 9, KEY_SHADE)
            c.rounded_rect(kx0, yt, kx1, yb - 6, 9, KEY)
            if not (ri == 3 and ki == 3):
                mx = (kx0 + kx1) / 2
                c.thick_line(mx - 10, (yt + yb) / 2 - 6,
                             mx + 10, (yt + yb) / 2 - 6, 7, KEY_DARK)
    # two keys popped loose and tilted beside where the belly lands
    for (cx, cy, ang) in ((150, 700, -0.5), (884, 692, 0.55)):
        pts = []
        for (dx, dy) in ((-38, -26), (38, -26), (38, 26), (-38, 26)):
            pts.append((cx + dx * math.cos(ang) - dy * math.sin(ang),
                        cy + dx * math.sin(ang) + dy * math.cos(ang)))
        c.polygon([(x, y + 7) for x, y in pts], KEY_SHADE)
        c.polygon(pts, KEY)
        c.thick_line(cx - 12, cy, cx + 12, cy, 7, KEY_DARK)


def draw_cat_body(c):
    # tail curling over the right-hand keys, striped, tip on the keys
    c.polyline([(820, 700), (936, 760), (952, 856), (896, 916)],
               62, OUTLINE)
    c.polyline([(820, 700), (936, 760), (952, 856), (896, 916)],
               48, FUR)
    for x, y in ((930, 796), (948, 852), (928, 896)):
        c.thick_line(x - 20, y - 10, x + 16, y + 14, 15, FUR_DARK)
    # loaf body sprawled across the keyboard, belly squashing keys
    c.ellipse(548, 726, 372, 196, OUTLINE)
    c.ellipse(548, 716, 360, 186, FUR)
    # squashed-key shadows under the belly edge
    c.ellipse(548, 884, 330, 40, KB_BODY, alpha=0.45)
    # cream chest/belly front
    c.ellipse(500, 790, 216, 118, CREAM)
    c.ellipse(500, 756, 150, 84, FUR_LIGHT, alpha=0.55)
    # back stripes
    for dx in (-210, -110, 0, 110, 210):
        c.arc(548 + dx, 612, 44, 62, math.pi * 1.15, math.pi * 1.85,
              19, FUR_DARK)
    # haunch curve on the right
    c.arc(790, 736, 96, 118, -1.1, 1.2, 17, FUR_DARK)


def draw_head(c):
    # ears flattened sideways in guilty alarm
    for flip in (1, -1):
        ear = [(330 + flip * 118, 392), (330 + flip * 306, 330),
               (330 + flip * 312, 436), (330 + flip * 196, 512)]
        c.polygon([(x + flip * 7, y + 6) for x, y in ear], OUTLINE)
        c.polygon(ear, FUR)
        inner = [(330 + flip * 162, 406), (330 + flip * 268, 362),
                 (330 + flip * 272, 428), (330 + flip * 198, 482)]
        c.polygon(inner, PINK)
    # head, big and turned to the viewer
    c.ellipse(330, 548, 218, 188, OUTLINE)
    c.ellipse(330, 540, 207, 178, FUR)
    for flip in (1, -1):                        # cheek tufts
        for dy in (-16, 44, 100):
            bx = 330 + flip * 192
            c.polygon([(bx, 560 + dy), (bx + flip * 52, 586 + dy),
                       (bx - flip * 4, 618 + dy)], FUR)
    for dx, tilt in ((-84, -0.3), (-28, -0.1), (28, 0.1), (84, 0.3)):
        c.thick_line(330 + dx, 382, 330 + dx + tilt * 44, 452, 20, FUR_DARK)
    # muzzle
    c.ellipse(330, 648, 122, 76, CREAM)
    # huge innocent eyes, pupils slid up-and-away: caught, not looking
    for flip in (1, -1):
        ex = 330 + flip * 92
        c.ellipse(ex, 532, 58, 70, OUTLINE)
        c.ellipse(ex, 528, 51, 63, EYE_WHITE)
        c.ellipse(ex + 16, 512, 34, 46, IRIS)
        c.ellipse(ex + 19, 510, 19, 33, PUPIL)
        c.circle(ex + 6, 492, 11, WHITE)
        c.circle(ex + 30, 536, 6, WHITE)
        c.arc(ex, 492, 60, 50, math.pi * 1.18, math.pi * 1.82, 13, FUR_DEEP)
    # nose + tiny denying "o" mouth
    c.polygon([(310, 618), (350, 618), (330, 642)], NOSE)
    c.ellipse(330, 676, 23, 27, OUTLINE)
    c.ellipse(330, 676, 15, 20, (122, 52, 52))
    c.ellipse(330, 686, 9, 9, PINK_DEEP)
    # whiskers
    for flip in (1, -1):
        for dy, droop in ((-18, -26), (4, 2), (26, 32)):
            x0 = 330 + flip * 88
            x1 = 330 + flip * 272
            mid = (330 + flip * 184, 632 + dy + droop * 0.4)
            c.polyline([(x0, 632 + dy), mid, (x1, 632 + dy + droop)],
                       6, WHITE, alpha=0.95)
    # one fat sweat drop: the reaction beat
    c.polygon([(566, 420), (596, 492), (536, 492)], SWEAT)
    c.circle(566, 496, 31, SWEAT)
    c.circle(554, 488, 9, WHITE, alpha=0.85)


def draw_paws(c):
    # shrugging paw, palm up beside the head: "who, me?"
    c.polyline([(196, 700), (128, 600), (118, 512)], 96, OUTLINE)
    c.polyline([(196, 700), (128, 600), (118, 512)], 80, FUR)
    c.ellipse(118, 470, 66, 76, OUTLINE)
    c.ellipse(118, 464, 57, 67, FUR)
    for dx in (-40, -14, 14, 40):
        c.circle(118 + dx, 404, 21, OUTLINE)
        c.circle(118 + dx, 401, 16, FUR)
        c.ellipse(118 + dx, 402, 9, 11, PINK)
    c.ellipse(118, 484, 32, 28, PINK)
    c.ellipse(118, 478, 20, 17, PINK_DEEP, alpha=0.55)
    # giant orange ENTER key, bottom right, sunk under the other paw
    c.rounded_rect(676, 884, 976, 1000, 20, ORANGE_DARK)
    c.rounded_rect(676, 876, 976, 992, 20, ORANGE)
    c.text("ENTER", 712, 934, 7, WHITE)
    for (x, y, dx, dy) in ((656, 852, -26, -24), (992, 852, 26, -24),
                           (648, 936, -30, 4)):
        c.thick_line(x, y, x + dx, y + dy, 11, (255, 196, 64))
    # foreleg reaching down, paw flattened on ENTER, toes splayed
    c.polyline([(700, 790), (770, 844), (820, 880)], 104, OUTLINE)
    c.polyline([(700, 790), (770, 844), (820, 880)], 88, FUR)
    c.ellipse(838, 886, 84, 50, OUTLINE)
    c.ellipse(838, 880, 75, 43, FUR)
    for dx in (-50, -17, 17, 50):
        c.ellipse(838 + dx, 908, 19, 20, FUR)
        c.thick_line(838 + dx, 890, 838 + dx, 904, 6, FUR_DEEP)
    c.ellipse(838, 866, 42, 22, FUR_LIGHT, alpha=0.7)
    # front paw tucked at the chest, innocent as you like
    c.ellipse(430, 872, 72, 44, OUTLINE)
    c.ellipse(430, 866, 63, 37, FUR)
    for dx in (-36, 0, 36):
        c.thick_line(430 + dx, 848, 430 + dx, 872, 6, FUR_DEEP)


def render():
    c = Canvas()
    draw_room(c)
    draw_monitor(c)         # screen fully visible, order confirmed
    draw_keyboard(c)        # keyboard fills the foreground
    draw_cat_body(c)        # cat loaf sprawled ON the keys
    draw_head(c)            # denying face turned to the viewer
    draw_paws(c)            # shrug paw + paw still on ENTER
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
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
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
