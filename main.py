#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A procedural courtroom scene inside a dark refrigerator: the last pizza
slice stands accused before Judge Milk and a jury of eggs.
Pure stdlib: own PNG encoder (zlib + struct), own 5x7 bitmap font.
Deterministic: same bytes on every run.
"""
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)

# ---------------------------------------------------------------- palette
INK = (16, 28, 40)          # thick dark outline
BG_TOP = (10, 34, 52)
BG_BOT = (7, 22, 38)
TEAL = (18, 64, 82)
SHELF = (26, 84, 104)
CONE = (255, 240, 190)
FROST = (210, 240, 250)
CRUST = (214, 132, 46)
CRUST_D = (168, 92, 30)
CHEESE = (255, 196, 64)
CHEESE_L = (255, 222, 110)
CHEESE_D = (240, 158, 40)
PEP = (196, 52, 44)
PEP_D = (150, 34, 32)
MILK = (246, 250, 252)
MILK_SH = (196, 222, 238)
MILK_BLUE = (52, 122, 196)
WIG = (252, 252, 248)
WIG_SH = (206, 214, 220)
EGG = (252, 244, 224)
EGG_SH = (232, 214, 182)
CARTON = (168, 138, 104)
CARTON_D = (128, 100, 72)
WOOD = (146, 94, 52)
WOOD_D = (108, 66, 36)
WOOD_L = (182, 124, 72)
CARROT = (244, 124, 32)
LEAF = (64, 168, 80)
SWEAT = (110, 210, 250)
WHITE = (255, 255, 255)
RED = (210, 48, 44)
GOLD = (255, 206, 84)


# ---------------------------------------------------------------- raster
def px(x, y, c, a=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i], buf[i + 1], buf[i + 2] = c
        elif a > 0:
            ia = 255 - a
            buf[i] = (c[0] * a + buf[i] * ia) // 255
            buf[i + 1] = (c[1] * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (c[2] * a + buf[i + 2] * ia) // 255


def rect(x0, y0, x1, y1, c, a=255):
    x0, x1 = max(0, x0), min(W - 1, x1)
    y0, y1 = max(0, y0), min(H - 1, y1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    if rx <= 0 or ry <= 0:
        return
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / ry
        if dy * dy >= 1.0:
            continue
        dx = int(rx * (1.0 - dy * dy) ** 0.5)
        for x in range(cx - dx, cx + dx + 1):
            px(x, y, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def polygon(pts, c, a=255):
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        nodes = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                px(x, y, c, a)


def line(x1, y1, x2, y2, c, wdt=4, a=255):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    r = max(1, wdt // 2)
    for i in range(steps + 1):
        x = x1 + (x2 - x1) * i // steps
        y = y1 + (y2 - y1) * i // steps
        circle(x, y, r, c, a)


def polyline(pts, c, wdt=4, a=255):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, wdt, a)


def outlined_ellipse(cx, cy, rx, ry, c, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, c)


def outlined_rect(x0, y0, x1, y1, c, ow=5):
    rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, INK)
    rect(x0, y0, x1, y1, c)


def outlined_polygon(pts, c, ow=9):
    polygon(pts, c)
    polyline(pts + [pts[0]], INK, ow)


# ---------------------------------------------------------------- font 5x7
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def text(s, cx, y, scale, c):
    x = cx - text_w(s, scale) // 2
    for ch in s:
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    rect(x + rx * scale, y + ry * scale,
                         x + rx * scale + scale - 1,
                         y + ry * scale + scale - 1, c)
        x += 6 * scale


# ---------------------------------------------------------------- helpers
class LCG:
    def __init__(self, seed):
        self.s = seed

    def next(self, n):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s % n


def eye(cx, cy, rx, ry, look_x, look_y=0):
    outlined_ellipse(cx, cy, rx, ry, WHITE, 4)
    circle(cx + look_x, cy + look_y, max(4, rx // 3), INK)
    circle(cx + look_x - 3, cy + look_y - 4, max(2, rx // 8), WHITE)


def sweat_drop(cx, cy, s):
    polygon([(cx, cy - s * 2), (cx - s, cy + s), (cx + s, cy + s)], SWEAT)
    circle(cx, cy + s, s, SWEAT)
    polyline([(cx, cy - s * 2), (cx - s, cy + s)], INK, 3)
    polyline([(cx, cy - s * 2), (cx + s, cy + s)], INK, 3)
    circle(cx - s // 3, cy + s // 2, max(2, s // 4), WHITE)


def speech_bubble(cx, cy, rx, ry, tail_x, tail_y):
    polygon([(cx - 26, cy + ry - 14), (cx + 30, cy + ry - 20),
             (tail_x, tail_y)], WHITE)
    polyline([(cx - 26, cy + ry - 14), (tail_x, tail_y)], INK, 6)
    polyline([(cx + 30, cy + ry - 20), (tail_x, tail_y)], INK, 6)
    outlined_ellipse(cx, cy, rx, ry, WHITE, 6)
    ellipse(cx - rx // 3, cy - ry // 2, rx // 3, ry // 5, (235, 245, 252))


def wood_box(x0, y0, x1, y1, top_h=26):
    outlined_rect(x0, y0, x1, y1, WOOD, 6)
    rect(x0, y0, x1, y0 + top_h, WOOD_L)                 # lit top plank
    line(x0, y0 + top_h, x1, y0 + top_h, WOOD_D, 5)
    for i in range(1, 4):                                 # vertical planks
        x = x0 + (x1 - x0) * i // 4
        line(x, y0 + top_h + 4, x, y1 - 4, WOOD_D, 4)
    rng = LCG(x0 * 7 + y0)
    for _ in range(26):                                   # grain streaks
        gx = x0 + 14 + rng.next(max(2, x1 - x0 - 90))
        gy = y0 + top_h + 14 + rng.next(max(2, y1 - y0 - top_h - 28))
        line(gx, gy, gx + 34 + rng.next(40), gy, WOOD_D, 3, 120)
    rect(x0, y1 - 16, x1, y1, WOOD_D)                     # base shadow band


# ---------------------------------------------------------------- scene
def draw():
    rng = LCG(307)
    # background: vertical gradient
    for y in range(H):
        t = y / H
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                  for i in range(3))
        rect(0, y, W - 1, y, c)
    # fridge side walls
    polygon([(0, 0), (64, 0), (64, H), (0, H)], TEAL, 90)
    polygon([(W - 64, 0), (W, 0), (W, H), (W - 64, H)], TEAL, 90)
    # faint background shelves + jar silhouettes
    for sy in (252, 486, 712):
        rect(56, sy, W - 56, sy + 12, SHELF, 150)
        rect(56, sy + 12, W - 56, sy + 17, INK, 90)
    for jx, jy, jw, jh in ((84, 168, 52, 84), (150, 190, 40, 62),
                           (812, 176, 46, 76), (742, 196, 38, 56),
                           (88, 414, 44, 72), (896, 640, 48, 72)):
        rect(jx, jy, jx + jw, jy + jh, SHELF, 80)
        rect(jx + 6, jy - 12, jx + jw - 6, jy, SHELF, 80)
        rect(jx + 8, jy + 10, jx + 16, jy + jh - 12, FROST, 60)
    # cold light fixture + cone from top centre
    polygon([(512, 58), (196, 880), (828, 880)], CONE, 34)
    polygon([(512, 58), (330, 880), (694, 880)], CONE, 30)
    outlined_rect(462, 26, 562, 58, (220, 232, 240), 5)
    ellipse(512, 62, 40, 13, (255, 246, 200))
    circle(512, 62, 10, WHITE)

    # wall clock showing 3:07, top right
    outlined_ellipse(902, 128, 56, 56, (238, 246, 250), 6)
    for ang in range(12):
        import math
        a = ang * math.pi / 6
        circle(int(902 + 44 * math.sin(a)), int(128 - 44 * math.cos(a)),
               3, INK)
    line(902, 128, 934, 136, INK, 8)          # hour hand just past 3
    line(902, 128, 920, 94, INK, 6)           # minute hand on 7 minutes
    circle(902, 128, 6, RED)
    text("3:07", 902, 204, 3, FROST)

    # floor: glossy shelf
    rect(0, 862, W - 1, H - 1, (14, 48, 66))
    rect(0, 862, W - 1, 874, SHELF)
    for i in range(9):
        x = 70 + i * 112
        line(x, 892, x + 56, 892, FROST, 4, 70)
        line(x + 24, 936, x + 84, 936, FROST, 4, 46)
    # soft shadows under the three groups
    ellipse(196, 884, 176, 30, (0, 0, 0), 110)
    ellipse(530, 924, 216, 34, (0, 0, 0), 120)
    ellipse(836, 880, 178, 30, (0, 0, 0), 110)

    # ============================================================ JUDGE MILK
    # raised arm + carrot gavel (behind carton, to its right)
    line(292, 470, 356, 392, INK, 20)
    line(292, 470, 356, 392, MILK, 12)
    polygon([(356, 392), (402, 300), (430, 322), (382, 404)], CARROT)
    polyline([(356, 392), (402, 300), (430, 322), (382, 404), (356, 392)],
             INK, 6)
    line(374, 366, 398, 376, CRUST_D, 5)
    line(390, 334, 412, 344, CRUST_D, 5)
    for dx, dy in ((-16, -34), (4, -42), (24, -30)):   # carrot greens
        line(414, 308, 414 + dx, 308 + dy, LEAF, 9)
    circle(358, 394, 15, MILK)                          # hand
    ellipse(358, 394, 15, 15, INK, 0)
    # carton body
    outlined_rect(104, 356, 296, 612, MILK, 6)
    rect(104, 356, 150, 612, MILK_SH)                   # shaded left side
    rect(104, 520, 296, 566, MILK_BLUE)                 # blue band
    rect(104, 520, 296, 532, (120, 186, 240))
    # gable top
    polygon([(104, 356), (200, 292), (296, 356)], MILK)
    polyline([(104, 356), (200, 292), (296, 356)], INK, 7)
    polygon([(200, 292), (296, 356), (200, 356)], MILK_SH)
    line(200, 292, 200, 356, INK, 5)
    # curly judge wig: cloud of circles over the gable
    for wx, wy, wr in ((116, 330, 34), (152, 302, 40), (200, 288, 44),
                       (248, 302, 40), (284, 330, 34), (132, 356, 30),
                       (268, 356, 30), (200, 322, 40)):
        circle(wx, wy, wr + 5, INK)
    for wx, wy, wr in ((116, 330, 34), (152, 302, 40), (200, 288, 44),
                       (248, 302, 40), (284, 330, 34), (132, 356, 30),
                       (268, 356, 30), (200, 322, 40)):
        circle(wx, wy, wr, WIG)
    for wx, wy in ((152, 296), (214, 282), (262, 322), (140, 348)):
        circle(wx, wy, 13, WIG_SH)
        circle(wx - 4, wy - 4, 8, WHITE)
    # stern face, glaring right at the pizza
    eye(162, 442, 24, 28, 9, 2)
    eye(238, 442, 24, 28, 9, 2)
    line(132, 404, 188, 424, INK, 10)                   # angry brows
    line(268, 404, 212, 424, INK, 10)
    polyline([(172, 506), (200, 494), (228, 506)], INK, 7)   # frown
    ellipse(128, 486, 16, 10, (250, 190, 190), 160)
    ellipse(272, 486, 16, 10, (250, 190, 190), 160)
    # judge bench
    wood_box(52, 612, 348, 872)
    outlined_rect(102, 664, 298, 716, GOLD, 5)          # name plate
    text("JUDGE MILK", 200, 678, 3, INK)
    circle(70, 632, 6, INK)
    circle(330, 632, 6, INK)

    # ============================================================ EGG JURY
    egg_pos = [(742, 508), (836, 492), (930, 508),
               (742, 618), (836, 602), (930, 618)]
    # back row eggs
    for ex, ey in egg_pos[:3]:
        outlined_ellipse(ex, ey, 52, 64, EGG, 6)
        ellipse(ex + 26, ey + 18, 24, 42, EGG_SH, 150)
    # jury box
    wood_box(676, 700, 982, 872, 22)
    # egg carton front
    polygon([(692, 640), (966, 640), (946, 724), (712, 724)], CARTON)
    polyline([(692, 640), (966, 640), (946, 724), (712, 724), (692, 640)],
             INK, 6)
    for cx in (742, 836, 930):
        ellipse(cx, 700, 44, 20, CARTON_D)
        ellipse(cx, 694, 44, 18, CARTON)
    # front row eggs (over carton rim)
    for ex, ey in egg_pos[3:]:
        outlined_ellipse(ex, ey, 54, 66, EGG, 6)
        ellipse(ex + 28, ey + 20, 24, 44, EGG_SH, 150)
        ellipse(ex - 22, ey - 34, 14, 22, WHITE, 170)
    # suspicious faces, all staring left at the pizza
    for i, (ex, ey) in enumerate(egg_pos):
        eye(ex - 18, ey - 8, 13, 16, -5, 1)
        eye(ex + 18, ey - 8, 13, 16, -5, 1)
        line(ex - 32, ey - 36, ex - 6, ey - 28, INK, 6)
        line(ex + 32, ey - 36, ex + 6, ey - 28, INK, 6)
        if i % 2 == 0:
            line(ex - 12, ey + 30, ex + 12, ey + 26, INK, 5)
        else:
            ellipse(ex, ey + 28, 9, 7, INK)
    # one juror points accusingly at the pizza
    line(706, 640, 640, 596, INK, 17)
    line(706, 640, 640, 596, EGG, 10)
    circle(638, 594, 13, EGG)
    line(638, 594, 606, 584, INK, 9)
    line(638, 594, 606, 584, EGG, 5)
    # small jury bubble
    speech_bubble(836, 372, 104, 46, 800, 446)
    text("GUILTY!", 836, 356, 4, RED)

    # ============================================================ PIZZA
    # raised surrender arms (behind slice)
    for sx, sy, hx, hy in ((472, 596, 352, 462), (588, 596, 688, 458)):
        line(sx, sy, hx, hy, INK, 30)
        line(sx, sy, hx, hy, CHEESE, 20)
        for fx, fy in ((-16, -30), (0, -36), (16, -30)):   # splayed fingers
            line(hx, hy - 14, hx + fx, hy + fy, INK, 13)
            line(hx, hy - 14, hx + fx, hy + fy, CHEESE, 8)
        outlined_ellipse(hx, hy, 23, 26, CHEESE, 5)
        ellipse(hx - 8, hy - 10, 9, 13, CHEESE_L)
    # slice body: crust shell then cheese inset
    crust_pts = [(386, 398), (440, 352), (530, 332), (620, 352),
                 (674, 398), (530, 806)]
    polygon(crust_pts, CRUST)
    polyline(crust_pts + [crust_pts[0]], INK, 10)
    cheese_pts = [(410, 420), (458, 382), (530, 366), (602, 382),
                  (650, 420), (530, 764)]
    polygon(cheese_pts, CHEESE)
    # cheese shading: darker right flank, lit left flank
    polygon([(530, 366), (602, 382), (650, 420), (530, 764)], CHEESE_D, 110)
    polygon([(410, 420), (458, 382), (500, 372), (500, 700), (530, 764)],
            CHEESE_L, 120)
    # crust shading + toasted spots
    polyline([(404, 402), (452, 362), (530, 344), (608, 362), (656, 402)],
             CRUST_D, 12)
    for tx, ty in ((452, 372), (530, 352), (606, 374), (486, 360), (574, 360)):
        ellipse(tx, ty, 17, 9, CRUST_D, 170)
    # melting cheese drips over the crust line
    for dx, dl in ((448, 44), (512, 58), (576, 40), (628, 52)):
        ellipse(dx, 408 + dl // 2, 15, dl // 2 + 12, CHEESE)
        circle(dx, 408 + dl, 13, CHEESE)
    # pepperoni
    for px_, py_, pr in ((470, 486, 34), (592, 478, 32), (508, 688, 20)):
        circle(px_, py_, pr + 5, PEP_D)
        circle(px_, py_, pr, PEP)
        circle(px_ - pr // 3, py_ - pr // 3, pr // 4, (232, 110, 96))
        circle(px_ + pr // 4, py_ + pr // 5, 4, PEP_D)
        circle(px_ - pr // 5, py_ + pr // 3, 4, PEP_D)
    # basil flecks
    for bx, by in ((530, 446), (446, 576), (616, 566), (556, 680)):
        ellipse(bx, by, 13, 7, LEAF)
        line(bx - 10, by, bx + 10, by, (40, 120, 56), 3)
    # THE BITE: scalloped tooth marks chewed into the upper right edge.
    # Circle centres sit OUTSIDE the slice so only shallow scallops cut in,
    # filled with the lit-cone background colour behind the slice.
    bite_bg = (40, 68, 82)

    def inside_slice(x, y):
        # point-in-polygon against the crust outline
        inside = False
        pts = crust_pts
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 > y) != (y2 > y):
                if x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    inside = not inside
        return inside

    for bx, by, br in ((690, 402, 36), (668, 452, 38), (640, 502, 34)):
        for y in range(by - br, by + br + 1):
            for x in range(bx - br, bx + br + 1):
                if (x - bx) ** 2 + (y - by) ** 2 <= br * br \
                        and inside_slice(x, y):
                    px(x, y, bite_bg)
    # pale torn-cheese rim tracing each scallop, clipped to the slice
    import math
    for bx, by, br in ((690, 402, 36), (668, 452, 38), (640, 502, 34)):
        for i in range(19):
            a = math.radians(112 + i * 7)
            rx = int(bx + (br - 3) * math.cos(a))
            ry = int(by + (br - 3) * math.sin(a))
            if inside_slice(rx, ry):
                circle(rx, ry, 4, CHEESE_L)
    # nervous face: eyes darting sideways toward the judge
    eye(486, 540, 27, 33, -13, -3)
    eye(574, 540, 27, 33, -13, -3)
    polyline([(452, 492), (486, 478), (518, 490)], INK, 8)   # worried brows
    polyline([(542, 490), (574, 478), (608, 492)], INK, 8)
    polyline([(492, 632), (512, 620), (530, 632), (548, 620), (568, 632)],
             INK, 8)                                          # wobbly mouth
    ellipse(448, 600, 20, 12, (250, 170, 140), 170)
    ellipse(612, 600, 20, 12, (250, 170, 140), 170)
    # flying sweat
    sweat_drop(316, 540, 11)
    sweat_drop(348, 612, 9)
    sweat_drop(392, 392, 9)
    sweat_drop(652, 352, 8)
    # defendant dock in front of the slice tip
    wood_box(356, 742, 704, 916)
    for bx in (404, 530, 656):                                # dock posts
        outlined_rect(bx - 13, 706, bx + 13, 758, WOOD_L, 5)
        circle(bx, 700, 15, WOOD_L)
        ellipse(bx, 700, 15, 15, INK, 0)
    outlined_rect(438, 800, 622, 850, (238, 226, 200), 5)
    text("EXHIBIT A", 530, 814, 3, INK)

    # big speech bubble above the pizza
    speech_bubble(516, 150, 252, 86, 500, 316)
    text("I WAS ALREADY", 516, 104, 6, INK)
    text("BITTEN!", 516, 158, 8, RED)

    # ketchup bailiff, small, bottom left corner
    outlined_rect(84, 892, 140, 986, RED, 5)
    polygon([(92, 892), (132, 892), (120, 856), (104, 856)], RED)
    polyline([(92, 892), (104, 856), (120, 856), (132, 892)], INK, 5)
    outlined_rect(102, 838, 122, 858, GOLD, 4)
    rect(84, 926, 140, 962, WHITE)
    eye(100, 908, 7, 9, 3, 0)
    eye(124, 908, 7, 9, 3, 0)
    line(102, 976, 122, 976, INK, 4)
    line(140, 940, 168, 916, INK, 12)          # tiny arm raised for order
    line(140, 940, 168, 916, RED, 7)
    circle(170, 914, 9, RED)

    # frost: speckles + icy corners (deterministic)
    for _ in range(700):
        x, y = rng.next(W), rng.next(H)
        edge = min(x, y, W - 1 - x, H - 1 - y)
        if edge < 130 and rng.next(130) > edge:
            px(x, y, FROST, 130)
            px(x + 1, y, FROST, 90)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        for r in range(90, 0, -14):
            ellipse(cx, cy, r, r, FROST, 16)
    # vignette
    for y in range(H):
        for x in range(0, W, 4):
            d = max(abs(x - 512), abs(y - 512))
            if d > 430:
                px(x, y, (0, 0, 0), min(70, (d - 430) // 2))


# ---------------------------------------------------------------- PNG out
def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        probe = os.path.join(out_dir, ".probe")
        with open(probe, "wb") as f:
            f.write(b"")
        os.remove(probe)
    except OSError:
        out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
