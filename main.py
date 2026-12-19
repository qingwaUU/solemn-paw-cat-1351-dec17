#!/usr/bin/env python3
"""CAM 01: Paw Over the Lens.

A one-frame picture-book comedy rendered as a CCTV still: a bright orange
tabby sits upright on a keyboard, one giant foreshortened paw reaching for
the camera lens, the other planted on a huge ENTER key, while the monitor
behind it fills with typed gibberish.

Pure Python standard library only. The scene is drawn with a hand-written
scanline rasteriser at 2x supersampling (2048x2048), box-downsampled to
1024x1024, and encoded with a hand-written PNG encoder.
"""

import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = 1024 * S          # render canvas width
H = 1024 * S          # render canvas height
OUT = 1024            # final image size

# Palette -----------------------------------------------------------------
INK = (24, 20, 28)          # thick outline colour
BLACK = (8, 9, 12)          # CCTV border frame
ROOM_TOP = (52, 74, 78)     # dim teal-grey room, top
ROOM_BOT = (34, 50, 56)     # dim teal-grey room, bottom
WALL_LINE = (42, 62, 66)
WHITE = (245, 248, 250)
REC_RED = (232, 40, 44)
CAT = (247, 141, 36)        # bright orange tabby
CAT_DARK = (203, 96, 18)    # tabby stripes / shading
CAT_LIGHT = (255, 176, 84)
CREAM = (255, 238, 205)     # muzzle, belly, paw fronts
PINK = (255, 138, 166)      # toe beans / nose
PINK_DARK = (226, 92, 128)
EYE_WHITE = (255, 253, 246)
PUPIL = (26, 22, 30)
SWEAT = (84, 190, 255)
SWEAT_DARK = (38, 130, 220)
SCREEN = (112, 232, 240)    # cyan monitor glow
SCREEN_DEEP = (64, 196, 216)
MONITOR = (30, 36, 46)
GIBBER = (16, 52, 74)       # dark gibberish letters
SLAB = (44, 52, 66)         # keyboard slab
SLAB_EDGE = (28, 34, 46)
KEY = (216, 222, 228)
KEY_SHADE = (168, 178, 190)
KEY_LETTER = (70, 82, 98)
ENTER_COL = (247, 120, 26)  # orange ENTER key echoing the cat
ENTER_DARK = (196, 84, 14)

buf = bytearray(W * H * 3)


# Low-level rasteriser ----------------------------------------------------
def _hline(y, x0, x1, col, alpha=255):
    """Fill one horizontal run on the supersampled canvas."""
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[base:base + n * 3] = bytes(col) * n
    else:
        r, g, b = col
        inv = 255 - alpha
        for i in range(base, base + n * 3, 3):
            buf[i] = (r * alpha + buf[i] * inv) // 255
            buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
            buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255


def rect(x, y, w, h, col, alpha=255):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
    for yy in range(y0, y1 + 1):
        _hline(yy, x0, x1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry
        if t < -1.0 or t > 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _hline(yy, int(cx - dx), int(cx + dx), col, alpha)


def ellipse_out(cx, cy, rx, ry, col, outline=7, ocol=INK):
    ellipse(cx, cy, rx + outline, ry + outline, ocol)
    ellipse(cx, cy, rx, ry, col)


def rrect(x, y, w, h, r, col, alpha=255):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
    rr = r * S
    for yy in range(y0, y1 + 1):
        dy = min(yy - y0, y1 - yy)
        if dy >= rr:
            inset = 0
        else:
            inset = int(rr - math.sqrt(max(0.0, rr * rr - (rr - dy) ** 2)))
        _hline(yy, x0 + inset, x1 - inset, col, alpha)


def rrect_out(x, y, w, h, r, col, outline=6, ocol=INK):
    rrect(x - outline, y - outline, w + 2 * outline, h + 2 * outline,
          r + outline, ocol)
    rrect(x, y, w, h, r, col)


def poly(points, col, alpha=255):
    pts = [(px * S, py * S) for px, py in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= yy < by) or (by <= yy < ay):
                xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _hline(yy, int(xs[i]), int(xs[i + 1]), col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=255):
    """Thick capsule line, stamped with filled circles."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(2.0, width * 0.28)))
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=255):
    """Elliptical arc; angles in degrees, 0 = east, growing clockwise."""
    sweep = abs(a1 - a0)
    steps = max(4, int(math.radians(sweep) * max(rx, ry)
                       / max(2.0, width * 0.32)))
    r = width / 2.0
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a), r, r,
                col, alpha)


def poly_out(points, col, outline=7, ocol=INK):
    poly(points, col)
    n = len(points)
    for i in range(n):
        ax, ay = points[i]
        bx, by = points[(i + 1) % n]
        line(ax, ay, bx, by, outline, ocol)


# Hand-drawn 5x7 bitmap font ----------------------------------------------
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ";": ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    " ": ("00000",) * 7,
}


def text_width(s, scale, spacing=None):
    if spacing is None:
        spacing = max(2, scale // 2)
    return len(s) * (5 * scale + spacing) - spacing


def draw_text(x, y, s, scale, col, spacing=None, shadow=None):
    if spacing is None:
        spacing = max(2, scale // 2)
    if shadow is not None:
        draw_text(x + scale * 0.45, y + scale * 0.45, s, scale, shadow,
                  spacing)
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale,
                         scale * 0.92, scale * 0.92, col)
        cx += 5 * scale + spacing
    return cx - spacing


# Scene pieces --------------------------------------------------------------
def draw_room():
    rect(0, 0, 1024, 1024, BLACK)
    # Dim teal-grey room with a soft vertical fall-off.
    for yy in range(28, 996):
        t = (yy - 28) / 968.0
        col = tuple(int(ROOM_TOP[i] + (ROOM_BOT[i] - ROOM_TOP[i]) * t)
                    for i in range(3))
        rect(28, yy, 968, 1, col)
    # Faint wall panels so the room reads as a room, not a void.
    for x in (300, 560):
        rect(x, 28, 5, 660, WALL_LINE)
    rect(28, 640, 968, 6, WALL_LINE)
    # A dim picture frame on the left wall, mostly behind the paw arm.
    rrect_out(70, 430, 130, 170, 6, (44, 66, 70), outline=7,
              ocol=(26, 38, 42))
    ellipse(135, 500, 34, 34, (58, 86, 88))
    poly([(78, 592), (140, 522), (192, 592)], (38, 58, 62))


def draw_monitor():
    # Stand first, then the bezel and glowing cyan screen, upper-right.
    poly([(760, 398), (850, 398), (878, 470), (732, 470)], MONITOR)
    rrect(712, 462, 186, 22, 8, MONITOR)
    rrect_out(628, 118, 342, 292, 16, MONITOR, outline=8)
    rrect(648, 138, 302, 252, 10, SCREEN)
    # Screen sheen: a pale diagonal band, kept behind the letters.
    poly([(648, 390), (800, 138), (880, 138), (728, 390)],
         SCREEN_DEEP, alpha=70)
    # Two huge rows of typed gibberish -- the evidence.
    draw_text(662, 168, "ASDFGHJKL;;", 5, GIBBER, spacing=2)
    draw_text(662, 232, ";;;;ASDF", 5, GIBBER, spacing=2)
    # A blinking-block cursor and one shorter third row, kept clear of
    # the cat's ear so every letter stays readable.
    draw_text(772, 296, "JKL;", 5, GIBBER, spacing=2)
    rect(892, 296, 26, 35, GIBBER)
    # Power dot on the bezel.
    ellipse(805, 398, 6, 6, REC_RED)


def draw_key(x, y, w, h, letter=None, squashed=False):
    rrect(x, y + h - 8, w, 10, 5, KEY_SHADE)
    rrect_out(x, y, w, h - (10 if squashed else 0), 10, KEY, outline=4)
    if letter:
        scale = 4
        tx = x + (w - text_width(letter, scale)) / 2
        draw_text(tx, y + (h - 7 * scale) / 2 - 2, letter, scale,
                  KEY_LETTER)


def draw_keyboard():
    # Slab filling the whole foreground, bottom ~32% of frame.
    poly([(28, 716), (996, 716), (996, 996), (28, 996)], SLAB)
    rect(28, 700, 968, 22, SLAB_EDGE)
    line(28, 702, 996, 702, 7, INK)
    rows = [
        (730, "QWERTYUIOP"),
        (808, "ASDFGHJKL"),
        (886, "ZXCVBNM"),
    ]
    for row_y, letters in rows:
        x = 56
        for ch in letters:
            # Keys under the cat's seat are squashed flat.
            squashed = 270 < x < 610 and row_y in (730, 808)
            if not (row_y == 886 and x > 640):  # ENTER lives bottom-right
                draw_key(x, row_y, 80, 62, ch, squashed=squashed)
            x += 92
    # The GIANT orange ENTER key, sunk down under the pressing paw.
    rrect(706, 846, 262, 118, 16, ENTER_DARK)
    rrect_out(706, 830, 262, 118, 16, ENTER_COL, outline=7)
    draw_text(792, 894, "ENTER", 6, WHITE, spacing=3, shadow=ENTER_DARK)
    # Impact ticks around the sunk ENTER key.
    for (x1, y1, x2, y2) in [(692, 818, 668, 792), (726, 806, 714, 772),
                             (982, 820, 1000, 790), (700, 962, 674, 986)]:
        line(x1, y1, x2, y2, 9, WHITE)
    # Two keycaps popped loose and tilted, with motion ticks.
    for (cx, cy, ang) in [(176, 728, -24), (905, 740, 20)]:
        a = math.radians(ang)
        pts = []
        for dx, dy in [(-40, -28), (40, -28), (40, 28), (-40, 28)]:
            pts.append((cx + dx * math.cos(a) - dy * math.sin(a),
                        cy + dx * math.sin(a) + dy * math.cos(a)))
        poly_out(pts, KEY, outline=6)
        draw_text(cx - 10, cy - 14, "P" if cx < 300 else "G", 4,
                  KEY_LETTER)
        for (x1, y1, x2, y2) in [(cx - 62, cy - 44, cx - 82, cy - 70),
                                 (cx + 58, cy - 50, cx + 74, cy - 78)]:
            line(x1, y1, x2, y2, 8, WHITE)


def draw_cat_body():
    # Arm reaching for the lens: a fat diagonal from shoulder to the
    # giant paw (the paw itself is drawn last, over everything).
    line(302, 604, 168, 332, 118, INK)
    line(302, 604, 168, 332, 100, CAT)
    for t in (0.30, 0.55, 0.80):
        x = 302 + (168 - 302) * t
        y = 604 + (332 - 604) * t
        line(x - 36, y + 18, x + 34, y - 20, 15, CAT_DARK)
    # Upright body planted on the keys.
    ellipse_out(438, 652, 168, 178, CAT, outline=8)
    ellipse(438, 690, 96, 118, CREAM)
    # Tabby stripes down the flanks.
    for (cx, cy, a0, a1) in [(322, 640, 130, 215), (554, 640, -35, 50),
                             (330, 716, 140, 205), (546, 716, -25, 40)]:
        arc(cx, cy, 52, 66, a0, a1, 16, CAT_DARK)
    # Tail curling over the left-hand keys, striped, tip up.
    arc(300, 800, 168, 86, 15, 195, 62, INK)
    arc(300, 800, 168, 86, 15, 195, 46, CAT)
    for ang in (52, 92, 132, 168):
        a = math.radians(ang)
        x = 300 + 168 * math.cos(a)
        y = 800 + 86 * math.sin(a)
        line(x, y - 20, x, y + 20, 14, CAT_DARK)
    ellipse_out(136, 772, 34, 40, CAT_LIGHT, outline=6)
    # Hind paws planted flat on the keys either side of the belly.
    for cx in (296, 584):
        ellipse_out(cx, 812, 72, 42, CAT, outline=7)
        ellipse(cx, 820, 48, 26, CREAM)
        for dx in (-26, 0, 26):
            line(cx + dx, 796, cx + dx, 818, 7, CAT_DARK)
    # Other front leg reaching down-right to press ENTER.
    line(556, 612, 764, 812, 104, INK)
    line(556, 612, 764, 812, 86, CAT)
    for t in (0.35, 0.62):
        x = 556 + (764 - 556) * t
        y = 612 + (812 - 612) * t
        line(x - 26, y - 30, x + 30, y + 24, 15, CAT_DARK)
    # Pressing paw squashed onto the ENTER key's top-left corner.
    ellipse_out(766, 838, 74, 52, CAT, outline=7)
    for dx in (-38, -13, 13, 38):
        ellipse_out(766 + dx, 800, 17, 20, CAT_LIGHT, outline=5)
    ellipse(766, 850, 40, 24, CREAM)


def draw_cat_head():
    # Flat sideways ears: the classic caught-in-the-act silhouette.
    poly_out([(275, 345), (148, 408), (250, 472)], CAT, outline=8)
    poly_out([(608, 300), (736, 330), (638, 428)], CAT, outline=8)
    poly([(258, 370), (184, 404), (248, 444)], PINK)
    poly([(624, 322), (694, 338), (636, 400)], PINK)
    # Huge head, about 40% of frame width, staring into the lens.
    ellipse_out(438, 402, 204, 188, CAT, outline=9)
    # Forehead tabby stripes.
    for dx in (-72, -26, 26, 72):
        line(438 + dx, 232, 438 + dx * 0.82, 300, 17, CAT_DARK)
    arc(300, 420, 44, 58, 120, 225, 15, CAT_DARK)
    arc(576, 420, 44, 58, -45, 60, 15, CAT_DARK)
    # Enormous round eyes, pupils slid sideways and up: "wasn't me".
    for cx in (360, 516):
        ellipse_out(cx, 392, 64, 76, EYE_WHITE, outline=7)
        ellipse(cx - 26, 362, 27, 33, PUPIL)
        ellipse(cx - 36, 348, 9, 11, WHITE)
    # Raised worried brows.
    arc(360, 330, 58, 40, 205, 320, 11, CAT_DARK)
    arc(516, 330, 58, 40, 220, 335, 11, CAT_DARK)
    # Cream muzzle, pink nose, tiny "o" mouth of denial.
    ellipse(438, 500, 104, 64, CREAM)
    poly_out([(414, 472), (462, 472), (438, 498)], PINK, outline=5)
    ellipse_out(438, 532, 17, 21, (120, 52, 44), outline=6)
    ellipse(438, 532, 7, 10, (70, 30, 30))
    # Whiskers.
    for (x1, y1, x2, y2) in [(352, 486, 238, 462), (350, 508, 240, 512),
                             (356, 530, 254, 562), (524, 486, 638, 462),
                             (526, 508, 636, 512), (520, 530, 622, 562)]:
        line(x1, y1, x2, y2, 6, WHITE)
    # One fat blue sweat drop flying off the cheek, clear of the screen.
    poly_out([(672, 420), (642, 486), (702, 486)], SWEAT, outline=6,
             ocol=SWEAT_DARK)
    ellipse(672, 486, 31, 34, SWEAT)
    arc(672, 486, 31, 34, 20, 165, 7, SWEAT_DARK)
    ellipse(659, 472, 8, 13, WHITE)


def draw_giant_paw():
    # Smear arcs first: the paw is wiping at the lens.
    for (r, a0, a1) in [(196, 118, 205), (226, 128, 198), (196, -28, 52),
                        (228, -18, 44)]:
        arc(178, 196, r, r * 0.88, a0, a1, 11, WHITE, alpha=150)
    # The paw itself: biggest shape after the head, pads to camera,
    # swallowing the top-left corner bracket.
    ellipse_out(172, 190, 176, 158, CAT, outline=10)
    ellipse(172, 222, 134, 108, CAT_LIGHT)
    # Four toe beans across the top.
    for (cx, cy, rx, ry) in [(66, 108, 34, 44), (140, 76, 38, 50),
                             (222, 76, 38, 50), (298, 112, 33, 43)]:
        ellipse_out(cx, cy, rx, ry, PINK, outline=6, ocol=PINK_DARK)
        ellipse(cx - rx * 0.3, cy - ry * 0.35, rx * 0.32, ry * 0.3, WHITE,
                 alpha=170)
    # Big central pad.
    ellipse_out(182, 238, 82, 66, PINK, outline=7, ocol=PINK_DARK)
    ellipse(152, 212, 26, 18, WHITE, alpha=170)
    # Toe separation creases.
    for (x1, y1, x2, y2) in [(104, 128, 116, 176), (182, 112, 182, 164),
                             (260, 128, 248, 176)]:
        line(x1, y1, x2, y2, 8, CAT_DARK)


def draw_brackets_and_overlay():
    # White CCTV corner brackets (top-left gets covered by the paw).
    for (x, y, dx, dy) in [(52, 52, 1, 1), (972, 52, -1, 1),
                           (52, 972, 1, -1), (972, 972, -1, -1)]:
        line(x, y, x + dx * 92, y, 11, WHITE)
        line(x, y, x, y + dy * 92, 11, WHITE)
    # Top overlay, right of centre so the paw never covers it.
    draw_text(410, 54, "CAM 01", 6, WHITE, spacing=3, shadow=INK)
    draw_text(632, 54, "03:47", 6, WHITE, spacing=3, shadow=INK)
    ellipse_out(826, 75, 17, 17, REC_RED, outline=5)
    draw_text(854, 54, "REC", 6, WHITE, spacing=3, shadow=INK)


def apply_cctv_finish():
    # Subtle scanlines over everything.
    for yy in range(0, 1024, 4):
        rect(0, yy, 1024, 1, (0, 0, 0), alpha=26)
    # Gentle vignette: stacked translucent border bands.
    for i in range(9):
        inset = i * 14
        alpha = 30 - i * 3
        rect(inset, inset, 1024 - 2 * inset, 14, (0, 0, 0), alpha=alpha)
        rect(inset, 1024 - inset - 14, 1024 - 2 * inset, 14, (0, 0, 0),
             alpha=alpha)
        rect(inset, inset, 14, 1024 - 2 * inset, (0, 0, 0), alpha=alpha)
        rect(1024 - inset - 14, inset, 14, 1024 - 2 * inset, (0, 0, 0),
             alpha=alpha)
    # Re-assert the near-black frame, except the top-left corner where
    # the paw breaks over it on its way to the lens.
    rect(356, 0, 1024 - 356, 26, BLACK)
    rect(0, 998, 1024, 26, BLACK)
    rect(0, 356, 26, 1024 - 356, BLACK)
    rect(998, 0, 26, 1024, BLACK)


def render():
    draw_room()
    draw_monitor()
    draw_keyboard()
    draw_cat_body()
    draw_cat_head()
    draw_brackets_and_overlay()
    draw_giant_paw()          # over the top-left bracket, as promised
    # Overlay text again on top, in case the paw's smear reached it.
    draw_text(410, 54, "CAM 01", 6, WHITE, spacing=3, shadow=INK)
    draw_text(632, 54, "03:47", 6, WHITE, spacing=3, shadow=INK)
    ellipse_out(826, 75, 17, 17, REC_RED, outline=5)
    draw_text(854, 54, "REC", 6, WHITE, spacing=3, shadow=INK)
    apply_cctv_finish()


def downsample():
    """Box-downsample the 2048x2048 canvas to 1024x1024 RGB bytes."""
    out = bytearray(OUT * OUT * 3)
    stride = W * 3
    for y in range(OUT):
        row0 = (2 * y) * stride
        row1 = row0 + stride
        dst = y * OUT * 3
        for x in range(OUT):
            i = row0 + x * 6
            j = row1 + x * 6
            o = dst + x * 3
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1]
                          + buf[j + 4]) >> 2
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2]
                          + buf[j + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    row_len = OUT * 3
    for y in range(OUT):
        raw.append(0)  # filter type: none
        raw += rgb[y * row_len:(y + 1) * row_len]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    render()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    print(f"wrote {path} ({size} bytes, {OUT}x{OUT})")


if __name__ == "__main__":
    main()
