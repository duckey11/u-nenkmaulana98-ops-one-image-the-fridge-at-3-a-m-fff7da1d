#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A milk-carton bouncer guards a fridge that has turned into an exclusive
nightclub, and turns away a pajama-clad human on their 14th visit.
Pure Python standard library: the PNG is written by hand (zlib + struct).
Deterministic: no randomness, no clock, identical bytes on every run.
"""

import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


# ---------------------------------------------------------------- primitives
def px(x, y, color, alpha=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 255:
            buf[i], buf[i + 1], buf[i + 2] = color
        else:
            a = alpha / 255.0
            buf[i] = int(buf[i] * (1 - a) + color[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def rect(x0, y0, x1, y1, color, alpha=255):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W - 1, int(x1)), min(H - 1, int(y1))
    if alpha >= 255:
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * W + x0) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px(x, y, color, alpha)


def vgrad(x0, y0, x1, y1, top, bottom):
    span = max(1, y1 - y0)
    for y in range(y0, y1 + 1):
        t = (y - y0) / span
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y, x1, y, c)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                px(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def ring(cx, cy, r, thick, color, alpha=255):
    for y in range(int(cy - r - thick), int(cy + r + thick) + 1):
        for x in range(int(cx - r - thick), int(cx + r + thick) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - thick / 2 <= d <= r + thick / 2:
                px(x, y, color, alpha)


def polygon(points, color, alpha=255):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                px(x, y, color, alpha)


def line(x0, y0, x1, y1, thick, color, alpha=255):
    pad = thick / 2 + 1
    minx, maxx = int(min(x0, x1) - pad), int(max(x0, x1) + pad)
    miny, maxy = int(min(y0, y1) - pad), int(max(y0, y1) + pad)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= thick / 2:
                px(x, y, color, alpha)


def polyline(points, thick, color, alpha=255):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], thick, color, alpha)
    for p in points:
        circle(p[0], p[1], thick / 2, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def rrect_outline(x0, y0, x1, y1, r, thick, color, alpha=255):
    line(x0 + r, y0, x1 - r, y0, thick, color, alpha)
    line(x0 + r, y1, x1 - r, y1, thick, color, alpha)
    line(x0, y0 + r, x0, y1 - r, thick, color, alpha)
    line(x1, y0 + r, x1, y1 - r, thick, color, alpha)
    for cx, cy, a0 in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270),
                       (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)):
        pts = []
        for a in range(a0, a0 + 91, 6):
            rad = math.radians(a)
            pts.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
        polyline(pts, thick, color, alpha)


def arc(cx, cy, r, a0, a1, thick, color, alpha=255):
    pts = []
    steps = max(8, int(abs(a1 - a0) / 4))
    for i in range(steps + 1):
        rad = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
    polyline(pts, thick, color, alpha)


# ---------------------------------------------------------------- bitmap font
FONT = {
    "N": ["10001", "11001", "11101", "10111", "10011", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    " ": ["00000"] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, x, y, scale, color):
    cx = x
    for ch in s:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale,
                         cx + (col_i + 1) * scale - 1,
                         y + (row_i + 1) * scale - 1, color)
        cx += 6 * scale


def draw_text_outlined(s, cx, y, scale, color, outline):
    x = cx - text_width(s, scale) // 2
    o = max(2, scale // 3)
    for dx in (-o, 0, o):
        for dy in (-o, 0, o):
            if dx or dy:
                draw_text(s, x + dx, y + dy, scale, outline)
    draw_text(s, x, y, scale, color)


# ---------------------------------------------------------------- palette
INK = (16, 18, 34)
NAVY_TOP = (13, 22, 52)
NAVY_BOT = (30, 44, 84)
FLOOR = (24, 30, 58)
WARM_TOP = (255, 226, 140)
WARM_BOT = (255, 176, 84)
CREAM = (255, 246, 220)
YELLOW = (255, 210, 63)
RED = (200, 30, 52)
DARKRED = (140, 18, 40)
GOLD = (232, 178, 60)
TEAL = (38, 166, 170)
PINK = (244, 120, 160)
WHITE = (252, 252, 248)
GRAY = (150, 162, 178)
SKIN = (246, 196, 154)
PJ = (110, 168, 224)
PJ_STRIPE = (240, 246, 255)


def draw_scene():
    # ---- dark kitchen
    vgrad(0, 0, W - 1, 899, NAVY_TOP, NAVY_BOT)
    rect(0, 900, W - 1, H - 1, FLOOR)
    for tx in range(0, W, 128):                     # faint wall tiles
        line(tx, 150, tx, 900, 2, (255, 255, 255), 14)
    for ty in range(190, 900, 128):
        line(0, ty, W, ty, 2, (255, 255, 255), 12)
    line(0, 900, W, 900, 4, (8, 12, 30))
    for fx in range(-200, W + 200, 170):            # floor boards
        line(fx, 900, fx - 90, H, 3, (255, 255, 255), 16)

    # ---- headline, readable at thumbnail size
    draw_text_outlined("NOT TONIGHT.", 512, 34, 13, YELLOW, (6, 8, 22))

    # ---- wall clock, about 3:07
    cx, cy, r = 838, 268, 74
    circle(cx + 6, cy + 8, r, (0, 0, 0), 90)
    circle(cx, cy, r, (240, 238, 228))
    ring(cx, cy, r - 4, 10, (52, 60, 92))
    for k in range(12):
        a = math.radians(k * 30)
        big = k % 3 == 0
        line(cx + (r - 26) * math.sin(a), cy - (r - 26) * math.cos(a),
             cx + (r - 14) * math.sin(a), cy - (r - 14) * math.cos(a),
             6 if big else 3, INK)
    ha = math.radians((3 + 7 / 60) * 30)           # hour hand just past 3
    ma = math.radians(7 * 6)                        # minute hand on 7 minutes
    line(cx, cy, cx + 38 * math.sin(ha), cy - 38 * math.cos(ha), 9, INK)
    line(cx, cy, cx + 56 * math.sin(ma), cy - 56 * math.cos(ma), 6, RED)
    circle(cx, cy, 7, INK)

    # ---- warm light spilling out of the fridge onto the floor
    polygon([(120, 880), (660, 880), (940, 1010), (300, 1010)],
            (255, 196, 96), 46)
    ellipse(390, 560, 360, 390, (255, 205, 110), 34)   # halo

    # ---- fridge body (open, glowing interior)
    rrect(96, 186, 664, 918, 26, (10, 14, 32))          # shadow edge
    rrect(84, 172, 652, 906, 26, (176, 196, 208))       # outer shell
    vgrad(112, 200, 624, 878, WARM_TOP, WARM_BOT)       # interior glow
    rect(112, 200, 624, 878, (255, 240, 200), 60)
    rrect_outline(112, 200, 624, 878, 14, 6, (120, 140, 156))
    # open door, swung to the left, seen edge-on with jars
    polygon([(84, 196), (30, 246), (30, 880), (84, 906)], (148, 172, 190))
    polygon([(74, 226), (42, 262), (42, 850), (74, 872)], (255, 214, 140))
    for jy, jc in ((330, RED), (500, TEAL), (670, PINK)):
        rrect(46, jy, 70, jy + 64, 6, jc)
        rect(46, jy + 18, 70, jy + 30, WHITE, 170)

    # shelves
    for sy in (452, 618, 878):
        rect(112, sy, 624, sy + 12, (255, 252, 240))
        rect(112, sy + 12, 624, sy + 17, (214, 150, 80))

    # string lights across the top of the club
    bulb_colors = [RED, TEAL, PINK, YELLOW, (140, 220, 120)]
    for i in range(13):
        t = i / 12
        bx = 140 + t * 456
        by = 232 + 46 * math.sin(math.pi * t)
        if i:
            pt = (i - 1) / 12
            line(140 + pt * 456, 232 + 46 * math.sin(math.pi * pt),
                 bx, by, 3, (90, 60, 40))
        circle(bx, by + 12, 15, bulb_colors[i % 5], 70)
        circle(bx, by + 12, 8, bulb_colors[i % 5])

    # disco ball
    line(368, 200, 368, 252, 4, (90, 60, 40))
    circle(368, 292, 42, (196, 214, 232))
    for off in (-26, -9, 9, 26):
        arc(368, 292, 42, 90 + off * 2, 270 - off * 2, 3, (120, 150, 190))
        line(368 - 40, 292 + off, 368 + 40, 292 + off, 3, (120, 150, 190))
    for sx, sy in ((344, 272), (388, 306), (362, 322), (396, 268)):
        circle(sx, sy, 5, WHITE)
    for sx, sy in ((300, 250), (446, 238), (478, 300), (272, 318)):
        polyline([(sx - 12, sy), (sx + 12, sy)], 4, WHITE, 200)
        polyline([(sx, sy - 12), (sx, sy + 12)], 4, WHITE, 200)

    # ---- party food on the top shelf
    # dancing sauce bottle, arms up
    line(196, 372, 158, 322, 11, (150, 30, 34))
    line(238, 372, 276, 322, 11, (150, 30, 34))
    circle(156, 318, 10, (150, 30, 34))
    circle(278, 318, 10, (150, 30, 34))
    rrect(190, 356, 244, 452, 14, (214, 44, 44))
    polygon([(196, 360), (238, 360), (228, 326), (206, 326)], (214, 44, 44))
    rrect(204, 308, 230, 330, 5, YELLOW)
    rrect(198, 386, 236, 428, 6, CREAM)
    circle(217, 407, 11, RED)
    circle(206, 376, 5, INK)
    circle(228, 376, 5, INK)
    arc(217, 384, 9, 15, 165, 4, INK)
    polygon([(196, 330), (217, 292), (238, 330)], TEAL)   # party hat
    circle(217, 290, 7, YELLOW)

    # cake with candles
    rrect(468, 398, 604, 452, 8, (255, 240, 246))
    rect(468, 398, 604, 418, PINK)
    for dx in range(482, 600, 24):
        circle(dx, 420, 8, PINK)
    rrect(492, 356, 580, 402, 8, (255, 240, 246))
    rect(492, 356, 580, 374, PINK)
    for cxx in (512, 536, 560):
        rect(cxx - 4, 322, cxx + 4, 358, TEAL)
        ellipse(cxx, 310, 7, 12, (255, 170, 40))
        ellipse(cxx, 314, 3, 6, (255, 240, 170))
    for cxx in (486, 536, 586):
        circle(cxx, 392, 9, RED)
        circle(cxx - 3, 388, 3, WHITE)

    # cheese wedge with a party hat, middle shelf right
    polygon([(500, 618), (612, 618), (612, 540)], (255, 196, 64))
    for hx, hy, hr in ((575, 592, 13), (598, 566, 9), (545, 606, 8)):
        circle(hx, hy, hr, (232, 160, 40))
    circle(588, 580, 5, INK)
    arc(588, 588, 8, 15, 165, 4, INK)
    polygon([(574, 552), (596, 514), (612, 552)], RED)
    circle(596, 512, 7, YELLOW)
    line(560, 600, 528, 566, 10, (232, 160, 40))          # waving arm
    circle(524, 562, 9, (232, 160, 40))

    # cupcake + jar silhouettes, middle shelf left
    polygon([(140, 618), (158, 566), (206, 566), (224, 618)], (240, 170, 90))
    for lx in (162, 182, 202):
        line(lx, 572, lx - 4, 614, 4, (200, 130, 60))
    circle(182, 552, 30, PINK)
    circle(160, 566, 20, PINK)
    circle(204, 566, 20, PINK)
    circle(182, 520, 10, RED)
    circle(170, 550, 5, INK)
    circle(194, 550, 5, INK)
    arc(182, 556, 9, 15, 165, 4, INK)
    rrect(240, 540, 292, 618, 10, (120, 200, 120))
    rect(240, 540, 292, 560, (70, 150, 90))
    circle(258, 584, 5, INK)
    circle(276, 584, 5, INK)
    arc(267, 590, 8, 15, 165, 4, INK)
    line(292, 576, 322, 540, 10, (70, 150, 90))
    circle(324, 536, 9, (70, 150, 90))

    # little dancers on the bottom shelf, behind the rope
    for dx, dc in ((176, TEAL), (556, PINK)):
        circle(dx, 742, 26, dc)
        circle(dx - 9, 736, 4, INK)
        circle(dx + 9, 736, 4, INK)
        arc(dx, 742, 10, 15, 165, 4, INK)
        polygon([(dx - 16, 722), (dx, 688), (dx + 16, 722)], YELLOW)
        line(dx - 22, 756, dx - 48, 724, 10, dc)
        line(dx + 22, 756, dx + 48, 724, 10, dc)
        rrect(dx - 24, 764, dx + 24, 830, 12, dc)

    # ================================================================ bouncer
    # milk carton, big, in the mouth of the fridge
    ellipse(372, 902, 150, 20, (0, 0, 0), 70)
    # raised arm (viewer right): stop gesture toward the human
    line(462, 600, 566, 540, 42, (150, 168, 184))
    line(462, 600, 566, 540, 34, WHITE)
    # clipboard arm (viewer left)
    line(282, 620, 216, 700, 42, (150, 168, 184))
    line(282, 620, 216, 700, 34, WHITE)

    # carton body
    rrect(272, 452, 474, 876, 18, WHITE)
    rect(272, 452, 306, 876, (222, 232, 240))            # shaded side
    rect(440, 452, 474, 876, (232, 240, 246))
    # gable top
    polygon([(272, 458), (373, 366), (474, 458)], (244, 248, 250))
    polygon([(272, 458), (373, 366), (373, 458)], (214, 228, 238))
    rect(330, 352, 416, 384, (214, 228, 238))            # sealed ridge
    rect(330, 352, 416, 362, (190, 208, 222))
    line(272, 458, 474, 458, 6, (170, 188, 204))
    line(373, 366, 373, 458, 5, (170, 188, 204))
    # label band
    rect(272, 700, 474, 792, TEAL)
    rect(272, 700, 474, 714, (28, 132, 138))
    circle(373, 746, 34, WHITE)
    polygon([(352, 762), (373, 722), (394, 762)], TEAL)  # droplet-ish mark
    circle(373, 752, 13, TEAL)
    # shoes
    ellipse(322, 890, 44, 16, INK)
    ellipse(428, 890, 44, 16, INK)

    # sunglasses
    rrect(298, 512, 364, 566, 14, (10, 10, 16))
    rrect(382, 512, 448, 566, 14, (10, 10, 16))
    rect(360, 528, 386, 540, (10, 10, 16))
    line(298, 526, 276, 516, 8, (10, 10, 16))
    line(448, 526, 470, 516, 8, (10, 10, 16))
    polyline([(310, 556), (336, 520)], 7, (120, 190, 220))
    polyline([(394, 556), (420, 520)], 7, (120, 190, 220))
    # stern flat mouth + chin line
    line(338, 622, 408, 622, 9, INK)
    # bow tie
    polygon([(373, 664), (318, 640), (318, 688)], (10, 10, 16))
    polygon([(373, 664), (428, 640), (428, 688)], (10, 10, 16))
    rrect(360, 650, 386, 678, 6, (10, 10, 16))
    # security earpiece with a coiled cord, listening for trouble inside
    polyline([(284, 560), (300, 578), (286, 596), (304, 614), (322, 632)],
             5, (10, 10, 16))
    circle(284, 548, 13, (10, 10, 16))
    circle(284, 548, 5, GOLD)

    # ---- velvet rope on gold posts, across the mouth of the club
    rope_pts = []
    for i in range(41):
        t = i / 40
        rope_pts.append((72 + t * 566, 716 + 88 * math.sin(math.pi * t)))
    polyline(rope_pts, 20, DARKRED)
    polyline([(x, y - 5) for x, y in rope_pts], 7, RED)
    for post_x in (72, 638):
        ellipse(post_x, 892, 34, 10, (120, 84, 24))
        rect(post_x - 7, 712, post_x + 7, 890, GOLD)
        rect(post_x - 7, 712, post_x - 2, 890, (255, 224, 140))
        circle(post_x, 700, 17, GOLD)
        circle(post_x - 5, 694, 5, (255, 240, 190))

    # raised palm (stop), drawn over the arm end
    circle(584, 532, 34, WHITE)
    ring(584, 532, 34, 5, (170, 188, 204))
    for fx, fy in ((562, 492), (584, 484), (606, 492)):
        line(584 + (fx - 584) // 2, 512, fx, fy, 15, WHITE)
        circle(fx, fy, 8, WHITE)
    line(612, 540, 632, 522, 14, WHITE)                  # thumb
    circle(634, 520, 8, WHITE)

    # clipboard in the other hand, with the only small text
    rrect(118, 648, 292, 872, 12, (128, 84, 44))
    rrect(132, 662, 278, 858, 8, CREAM)
    rrect(178, 636, 232, 670, 8, GRAY)
    circle(205, 653, 7, (90, 100, 116))
    draw_text("14TH", 205 - text_width("14TH", 6) // 2, 692, 6, INK)
    draw_text("VISIT", 205 - text_width("VISIT", 5) // 2, 756, 5, RED)
    line(152, 812, 258, 812, 4, (196, 188, 168))
    draw_text("3:07", 205 - text_width("3:07", 6) // 2, 824, 5, INK)
    circle(286, 706, 17, WHITE)                          # hand gripping it
    ring(286, 706, 17, 4, (170, 188, 204))

    # ================================================================ human
    ellipse(826, 902, 118, 18, (0, 0, 0), 80)
    # legs in striped pajama pants, slumped
    rrect(768, 736, 824, 872, 16, PJ)
    rrect(836, 736, 892, 872, 16, PJ)
    for lx in (784, 804, 852, 872):
        line(lx, 744, lx, 864, 9, PJ_STRIPE)
    # slippers
    ellipse(786, 888, 42, 15, (236, 150, 170))
    ellipse(876, 888, 42, 15, (236, 150, 170))
    circle(752, 880, 13, (236, 150, 170))
    circle(842, 880, 13, (236, 150, 170))
    # torso, hunched
    polygon([(762, 566), (886, 540), (906, 756), (748, 756)], PJ)
    for sy in (596, 636, 676, 716):
        line(756, sy, 900, sy - 14, 12, PJ_STRIPE)
    polyline([(762, 566), (886, 540), (906, 756), (748, 756), (762, 566)],
             5, (70, 118, 176))
    for by in (612, 656, 700):
        circle(832, by, 6, (52, 92, 140))
    # arm reaching out with the empty plate
    line(772, 596, 694, 648, 32, PJ)
    line(742, 624, 694, 648, 13, PJ_STRIPE)
    circle(690, 652, 16, SKIN)
    ellipse(664, 634, 62, 17, (226, 232, 240))
    ellipse(664, 630, 46, 12, WHITE)
    ellipse(664, 630, 30, 8, (206, 216, 228))
    # pleading hand up near the chest
    line(884, 584, 922, 664, 32, PJ)
    line(902, 624, 922, 664, 13, PJ_STRIPE)
    circle(926, 676, 17, SKIN)
    for fx, fy in ((906, 652), (920, 644), (934, 646), (944, 658)):
        line(926, 668, fx, fy, 11, SKIN)
        circle(fx, fy, 6, SKIN)
    # head, bowed and rejected
    circle(816, 478, 62, SKIN)
    arc(816, 452, 62, 180, 360, 34, (92, 58, 38))        # messy hair cap
    for hx, hy in ((762, 442), (796, 420), (838, 418), (872, 440)):
        circle(hx, hy, 17, (92, 58, 38))
    # sad eyes looking at the bouncer, raised brows
    circle(788, 486, 6, INK)
    circle(832, 486, 6, INK)
    line(774, 466, 798, 458, 6, (92, 58, 38))
    line(820, 458, 844, 466, 6, (92, 58, 38))
    arc(810, 540, 20, 200, 340, 6, (150, 84, 64))        # downturned mouth
    circle(766, 514, 11, (244, 160, 140), 150)           # tired cheek



def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                                    # filter: none
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    draw_scene()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png")


if __name__ == "__main__":
    main()
