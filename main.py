#!/usr/bin/env python3
"""The Pawprints Loop Back - wordless cat crime scene, pure stdlib.

A proud orange tabby sits beside the flowerpot it clearly toppled.
No words anywhere: the soil pawprints loop from the pot, around the
cat, and back to the pot, and one smudge sits on the cat's cheek.
Rendered at 2x and box-downsampled to a clean 1024x1024 PNG.
"""
import math
import os
import random
import struct
import zlib

S = 2
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)
rng = random.Random(20261223)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(px, py, col, a):
    if px < 0 or px >= W or py < 0 or py >= H:
        return
    if a >= 0.999:
        i = (py * W + px) * 3
        buf[i] = col[0]; buf[i + 1] = col[1]; buf[i + 2] = col[2]
    elif a > 0.003:
        i = (py * W + px) * 3
        ia = 1.0 - a
        buf[i] = clamp(buf[i] * ia + col[0] * a)
        buf[i + 1] = clamp(buf[i + 1] * ia + col[1] * a)
        buf[i + 2] = clamp(buf[i + 2] * ia + col[2] * a)


def span(y, x0, x1, col, a):
    """Fill one horizontal span (1024-space coords already scaled)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0:
        return
    if a >= 0.999:
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        buf[i:i + n * 3] = bytes(col) * n
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, col, a)


def rect(x0, y0, x1, y1, col, a=1.0):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        span(y, int(x0 * S), int(x1 * S), col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    if rot == 0.0:
        y0 = int((cy - ry) * S); y1 = int((cy + ry) * S)
        for y in range(y0, y1 + 1):
            dy = (y / S - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
            span(y, int((cx - dx) * S), int((cx + dx) * S), col, a)
    else:
        cr = math.cos(rot); sr = math.sin(rot)
        ext = math.sqrt((rx * cr) ** 2 + (ry * sr) ** 2)
        exty = math.sqrt((rx * sr) ** 2 + (ry * cr) ** 2)
        for y in range(int((cy - exty) * S), int((cy + exty) * S) + 1):
            for x in range(int((cx - ext) * S), int((cx + ext) * S) + 1):
                dx = x / S - cx; dy = y / S - cy
                u = (dx * cr + dy * sr) / rx
                v = (-dx * sr + dy * cr) / ry
                if u * u + v * v <= 1.0:
                    blend(x, y, col, a)


def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        fy = y / S
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i] * S), int(xs[i + 1] * S), col, a)


def capsule(x1, y1, x2, y2, r, col, a=1.0):
    minx = int((min(x1, x2) - r) * S); maxx = int((max(x1, x2) + r) * S)
    miny = int((min(y1, y2) - r) * S); maxy = int((max(y1, y2) + r) * S)
    dx = x2 - x1; dy = y2 - y1
    ll = dx * dx + dy * dy or 1.0
    for y in range(miny, maxy + 1):
        fy = y / S
        for x in range(minx, maxx + 1):
            fx = x / S
            t = max(0.0, min(1.0, ((fx - x1) * dx + (fy - y1) * dy) / ll))
            ddx = fx - (x1 + t * dx); ddy = fy - (y1 + t * dy)
            if ddx * ddx + ddy * ddy <= r * r:
                blend(x, y, col, a)


def line(pts, r, col, a=1.0):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col, a)
    for p in pts:
        ellipse(p[0], p[1], r, r, col, a)


def arc(cx, cy, rx, ry, a0, a1, r, col, alpha=1.0, steps=48):
    pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    line(pts, r, col, alpha)


def leaf(cx, cy, length, width, ang, col):
    ellipse(cx, cy, length, width, col, 1.0, ang)
    tipx = cx + length * math.cos(ang); tipy = cy + length * math.sin(ang)
    basex = cx - length * math.cos(ang); basey = cy - length * math.sin(ang)
    capsule(basex, basey, tipx, tipy, 1.6, (34, 92, 48), 0.55)


# ---------- palette ----------
INK = (74, 42, 28)
WALL_TOP = (250, 231, 199); WALL_BOT = (238, 205, 162)
FLOOR = (176, 118, 72); FLOOR_D = (146, 92, 52); FLOOR_L = (199, 142, 92)
RUG = (43, 116, 118); RUG_D = (32, 92, 96); RUG_L = (66, 140, 140)
ORANGE = (238, 138, 52); ORANGE_L = (250, 171, 84); ORANGE_D = (205, 102, 34)
STRIPE = (176, 78, 26); CREAM = (255, 238, 214); PINK = (242, 140, 150)
TERRA = (192, 92, 58); TERRA_L = (216, 122, 80); TERRA_D = (152, 66, 40)
SOIL = (74, 48, 32); SOIL_D = (52, 34, 22); SOIL_L = (104, 72, 46)
GREEN = (62, 148, 74); GREEN_D = (42, 112, 56); GREEN_L = (96, 178, 96)

# ---------- room ----------
for y in range(0, 640):
    t = y / 640.0
    col = tuple(clamp(WALL_TOP[i] * (1 - t) + WALL_BOT[i] * t) for i in range(3))
    rect(0, y, 1024, y + 1, col)
# subtle wallpaper dots
for gy in range(48, 610, 64):
    for gx in range(36 + (gy // 64 % 2) * 32, 1024, 64):
        ellipse(gx, gy, 4, 4, (232, 196, 152), 0.5)
# floor
rect(0, 640, 1024, 1024, FLOOR)
planks = [640, 690, 748, 816, 896, 1024]
for i in range(len(planks) - 1):
    y0, y1 = planks[i], planks[i + 1]
    col = FLOOR_L if i % 2 == 0 else FLOOR
    rect(0, y0, 1024, y1, col)
    rect(0, y0, 1024, y0 + 4, FLOOR_D)
    # staggered seams + grain
    off = (i * 263) % 512
    for sx in range(off - 512, 1100, 512):
        capsule(sx + (y0 - 640) * 0.12, y0, sx + (y1 - 640) * 0.12, y1, 2.2, FLOOR_D, 0.8)
    for g in range(26):
        gx = rng.uniform(0, 1000); gy = rng.uniform(y0 + 8, y1 - 8)
        gl = rng.uniform(50, 170)
        capsule(gx, gy, gx + gl, gy + rng.uniform(-3, 3), 1.4, FLOOR_D, 0.28)
rect(0, 622, 1024, 642, (252, 240, 220))
rect(0, 638, 1024, 644, (206, 172, 132))

# window, top-left, with sun
rect(70, 64, 372, 430, (146, 96, 62))
rect(84, 78, 358, 416, (196, 228, 238))
for y in range(78, 416):
    t = (y - 78) / 338.0
    col = (clamp(178 + 70 * t), clamp(220 + 26 * t), clamp(240 - 30 * t))
    rect(84, y, 358, y + 1, col)
ellipse(292, 138, 44, 44, (255, 226, 130), 0.95)
ellipse(292, 138, 66, 66, (255, 232, 150), 0.35)
ellipse(150, 150, 62, 24, (255, 252, 244), 0.9)
ellipse(196, 138, 46, 20, (255, 252, 244), 0.9)
ellipse(140, 300, 78, 26, (255, 252, 244), 0.75)
rect(212, 78, 230, 416, (146, 96, 62))
rect(84, 236, 358, 254, (146, 96, 62))
rect(54, 424, 390, 448, (170, 116, 76))
# curtains
for side, x0 in ((0, 44), (1, 352)):
    for k in range(5):
        x = x0 + k * 13
        capsule(x, 52, x + (10 if side == 0 else -6), 452, 11,
                (196, 84, 78) if k % 2 == 0 else (172, 66, 64))
capsule(36, 48, 406, 48, 7, (120, 78, 48))
ellipse(34, 48, 13, 13, (120, 78, 48)); ellipse(408, 48, 13, 13, (120, 78, 48))
# picture frame, top-right (a plain fish silhouette - no lettering)
rect(796, 84, 962, 252, (120, 78, 48))
rect(810, 98, 948, 238, (246, 238, 220))
ellipse(876, 168, 52, 26, (96, 156, 178))
poly([(922, 168), (956, 140), (956, 196)], (96, 156, 178))
ellipse(848, 160, 6, 6, (40, 60, 70))
arc(866, 168, 16, 20, -1.1, 1.1, 3, (70, 124, 146))
for bx, by in ((824, 126), (842, 112), (934, 214)):
    arc(bx, by, 7, 7, 0, 6.28, 2.2, (150, 196, 210))

# sun shaft across the room
poly([(120, 448), (380, 448), (760, 1024), (300, 1024)], (255, 228, 160), 0.16)
poly([(200, 448), (330, 448), (640, 1024), (430, 1024)], (255, 236, 180), 0.13)

# ---------- rug ----------
ellipse(540, 872, 452, 138, RUG_D)
ellipse(540, 864, 452, 138, RUG)
ellipse(540, 864, 408, 116, RUG_L, 0.55)
ellipse(540, 864, 372, 100, RUG)
for i in range(40):
    t = i / 40.0 * math.tau
    x = 540 + 452 * math.cos(t); y = 864 + 138 * math.sin(t)
    if y > 800:
        capsule(x, y, x + 14 * math.cos(t), y + 10 * math.sin(t), 2.4, (232, 214, 170), 0.8)
for i in range(28):
    t = i / 28.0 * math.tau
    ellipse(540 + 392 * math.cos(t), 864 + 108 * math.sin(t), 7, 4, (240, 206, 140), 0.75, t)

# ---------- watering can, upright and untouched, back right ----------
ellipse(934, 668, 74, 16, (90, 56, 34), 0.30)
poly([(892, 560), (972, 560), (982, 664), (882, 664)], (104, 168, 158))
poly([(892, 560), (920, 560), (916, 664), (882, 664)], (128, 190, 178))
ellipse(932, 560, 42, 13, (76, 138, 130))
ellipse(932, 558, 30, 8, (52, 104, 98))
capsule(896, 604, 850, 562, 11, (104, 168, 158))
ellipse(846, 558, 20, 14, (76, 138, 130), 1.0, -0.7)
arc(976, 606, 34, 52, -1.35, 1.35, 9, (76, 138, 130))
arc(932, 540, 34, 30, 3.35, 6.05, 7, (76, 138, 130))
ellipse(932, 618, 17, 17, (240, 206, 140))
ellipse(932, 618, 9, 9, (216, 170, 96))

# ---------- soil fan (under pot and cat) ----------
soil_blobs = [(300, 856, 190, 58), (210, 884, 150, 44), (420, 884, 170, 48),
              (330, 820, 150, 44), (150, 842, 92, 32), (500, 852, 110, 36)]
for cx, cy, rx, ry in soil_blobs:
    ellipse(cx, cy, rx, ry, SOIL_D, 0.9)
for cx, cy, rx, ry in soil_blobs:
    ellipse(cx - 8, cy - 8, rx * 0.88, ry * 0.82, SOIL)
for _ in range(420):
    ang = rng.uniform(0, math.tau); rr = math.sqrt(rng.random())
    x = 320 + 300 * rr * math.cos(ang); y = 862 + 74 * rr * math.sin(ang)
    ellipse(x, y, rng.uniform(2, 7), rng.uniform(1.5, 4.5),
            rng.choice([SOIL_D, SOIL_L, (128, 92, 60)]), 0.9)
for _ in range(60):
    x = rng.uniform(90, 640); y = rng.uniform(790, 960)
    ellipse(x, y, rng.uniform(2, 5), rng.uniform(1.5, 3.5), SOIL_D, 0.75)

# ---------- pawprint loop: the evidence ----------
def pawprint(cx, cy, ang, scale=1.0, alpha=0.92):
    cr = math.cos(ang); sr = math.sin(ang)
    def place(dx, dy, rx, ry):
        ellipse(cx + (dx * cr - dy * sr) * scale, cy + (dx * sr + dy * cr) * scale,
                rx * scale, ry * scale, SOIL_D, alpha, ang)
    place(0, 5, 13, 10)
    place(-15, -9, 6, 8); place(-5, -14, 6, 8)
    place(6, -14, 6, 8); place(16, -9, 6, 8)

loop = []
for i in range(17):
    t = math.pi * 0.94 + i / 16.0 * math.tau * 0.96
    loop.append((545 + 415 * math.cos(t), 868 + 112 * math.sin(t), t + math.pi / 2))
for i, (x, y, ang) in enumerate(loop):
    if 560 < x < 880 and y < 830:
        continue  # hidden behind the cat
    pawprint(x, y, ang + (0.16 if i % 2 else -0.16), 1.12 + 0.1 * (i % 3 == 0))
# extra prints climbing the left floor and returning on the right,
# so the loop reads even where the soil fan covers the rug
for x, y, ang in ((952, 800, 2.6), (930, 884, 2.2), (862, 942, 1.7)):
    pawprint(x, y, ang, 1.05, 0.85)

# ---------- splayed plant, roots up ----------
stem_base = (392, 806)
stems = [((250, 720), (168, 660)), ((300, 700), (238, 606)),
         ((352, 716), (330, 616)), ((268, 772), (160, 756)),
         ((330, 762), (268, 676))]
for mid, tip in stems:
    line([stem_base, mid, tip], 6, GREEN_D)
    line([stem_base, mid, tip], 2.6, GREEN_L, 0.7)
leaf_specs = [(176, 652, 52, 20, -0.7, GREEN), (238, 600, 56, 21, -1.15, GREEN_L),
              (332, 606, 50, 19, -1.45, GREEN), (150, 758, 54, 20, 0.25, GREEN_D),
              (262, 668, 48, 18, -0.85, GREEN_L), (214, 706, 44, 17, -0.35, GREEN),
              (300, 646, 42, 16, -1.0, GREEN_D), (120, 812, 40, 15, 0.5, GREEN)]
for cx, cy, ln, wd, ang, col in leaf_specs:
    leaf(cx, cy, ln, wd, ang, col)
# roots: pale squiggles out of the soil ball
ellipse(398, 812, 52, 40, SOIL)
for k in range(7):
    a = -2.6 + k * 0.42
    pts = [(398, 806)]
    for s in range(1, 5):
        pts.append((398 + 26 * s * math.cos(a + 0.35 * math.sin(s * 2 + k)),
                    806 + 20 * s * math.sin(a + 0.35 * math.sin(s * 2 + k))))
    line(pts, 2.2, (196, 168, 132), 0.8)
for _ in range(70):
    x = rng.gauss(398, 40); y = rng.gauss(812, 28)
    ellipse(x, y, rng.uniform(2, 6), rng.uniform(1.5, 4), rng.choice([SOIL_D, SOIL_L]))

# ---------- overturned terracotta pot ----------
ellipse(420, 892, 190, 36, (70, 42, 26), 0.32)
# body lying on its side, mouth facing left-down toward the spill;
# big and clear of the cat so the overturned pot reads at a glance
poly([(372, 700), (540, 748), (526, 892), (358, 852)], INK)
poly([(380, 710), (532, 756), (518, 884), (368, 844)], TERRA)
poly([(380, 710), (444, 728), (436, 862), (368, 844)], TERRA_L)
poly([(488, 744), (532, 756), (518, 884), (476, 874)], TERRA_D)
for t in (0.25, 0.5, 0.75):
    x_top = 380 + (532 - 380) * t; y_top = 710 + (756 - 710) * t
    x_bot = 368 + (518 - 368) * t; y_bot = 844 + (884 - 844) * t
    capsule(x_top, y_top, x_bot, y_bot, 4, TERRA_D, 0.55)
capsule(392, 742, 512, 782, 7, (232, 150, 108), 0.55)
# base disc on the right end
ellipse(528, 820, 30, 70, TERRA_D, 1.0, 0.24)
ellipse(533, 818, 20, 56, TERRA, 1.0, 0.24)
ellipse(535, 818, 7, 14, SOIL_D, 1.0, 0.24)
# rim + dark mouth on the left end
ellipse(374, 778, 40, 84, INK, 1.0, 0.24)
ellipse(377, 777, 37, 80, TERRA_L, 1.0, 0.24)
ellipse(370, 777, 28, 66, (58, 36, 24), 1.0, 0.24)
ellipse(365, 786, 19, 50, SOIL_D, 1.0, 0.24)
for _ in range(46):
    x = rng.gauss(368, 14); y = rng.gauss(782, 40)
    ellipse(x, y, rng.uniform(2, 5), rng.uniform(1.5, 4), SOIL_L, 0.9)
# broken shard in the foreground, clear of the cat and tail
poly([(150, 946), (226, 920), (246, 960), (176, 980)], INK)
poly([(156, 944), (222, 924), (240, 956), (180, 974)], TERRA)
poly([(156, 944), (190, 934), (200, 964), (180, 974)], TERRA_L)
capsule(170, 950, 216, 938, 2.5, TERRA_D, 0.7)

# ---------- the cat: large, upright, chest out, chin up ----------
ellipse(712, 902, 232, 44, (70, 42, 26), 0.34)
ellipse(712, 894, 210, 38, (70, 42, 26), 0.28)
# haunches and body
ellipse(712, 764, 196, 168, INK)
ellipse(712, 760, 190, 164, ORANGE)
ellipse(640, 700, 128, 150, ORANGE_L, 0.65)
ellipse(800, 730, 104, 140, ORANGE_D, 0.55)
poly([(596, 560), (828, 560), (884, 880), (540, 880)], ORANGE)
ellipse(712, 712, 168, 196, ORANGE)
ellipse(648, 660, 110, 160, ORANGE_L, 0.6)
ellipse(796, 690, 88, 150, ORANGE_D, 0.5)
# cream chest bib, puffed out
ellipse(700, 636, 96, 148, CREAM)
ellipse(692, 610, 76, 118, (255, 246, 230))
for k in range(5):
    arc(700, 560 + k * 44, 66 - k * 4, 30, 0.35, 2.8, 3, (238, 214, 182), 0.8)
# body stripes: short angled bands hugging each flank
for sx, sy, dx in ((566, 668, 46), (556, 752, 52),
                   (856, 668, -44), (866, 752, -50)):
    capsule(sx, sy, sx + dx, sy + 22, 8, STRIPE, 0.55)
# tail curled neatly around the front paws, over the body's base
tail_pts = []
for i in range(41):
    t = math.pi * 0.06 + i / 40.0 * math.pi * 0.88
    tail_pts.append((712 + 244 * math.cos(t), 838 + 88 * math.sin(t)))
line(tail_pts, 30, INK)
line(tail_pts, 25, ORANGE)
line([(x, y - 7) for x, y in tail_pts], 10, ORANGE_L, 0.7)
for i in range(5, 38, 6):
    x, y = tail_pts[i]
    capsule(x - 8, y - 20, x + 8, y + 20, 8, STRIPE, 0.85)
ellipse(tail_pts[-1][0], tail_pts[-1][1], 25, 22, INK)
ellipse(tail_pts[-1][0], tail_pts[-1][1], 22, 19, ORANGE_L)
capsule(tail_pts[-1][0] - 12, tail_pts[-1][1] - 12,
        tail_pts[-1][0] + 10, tail_pts[-1][1] + 14, 6, STRIPE, 0.8)
# hind paws splayed
for px, ang in ((556, 0.5), (866, -0.5)):
    ellipse(px, 884, 62, 34, INK, 1.0, ang)
    ellipse(px, 880, 58, 31, ORANGE_L, 1.0, ang)
    for toe in (-28, 0, 28):
        capsule(px + toe, 862, px + toe, 892, 3, STRIPE, 0.8)
# right front leg: straight, proud, planted
capsule(762, 640, 770, 856, 40, INK)
capsule(762, 640, 770, 856, 35, ORANGE)
capsule(748, 660, 754, 840, 13, ORANGE_L, 0.8)
for sy in (716, 772):
    capsule(736, sy, 796, sy + 8, 8, STRIPE, 0.8)
ellipse(772, 878, 52, 30, INK)
ellipse(772, 874, 48, 27, ORANGE_L)
for toe in (-24, 0, 24):
    capsule(772 + toe, 856, 772 + toe, 886, 3, STRIPE, 0.85)
# left front leg reaching possessively onto the pot's upper edge
capsule(646, 652, 534, 758, 34, INK)
capsule(646, 652, 534, 758, 29, ORANGE)
capsule(634, 656, 538, 742, 11, ORANGE_L, 0.85)
for t in (0.38, 0.62):
    x = 646 + (534 - 646) * t; y = 652 + (758 - 652) * t
    capsule(x - 22, y - 16, x + 18, y + 20, 7, STRIPE, 0.8)
ellipse(522, 772, 52, 31, INK, 1.0, 0.5)
ellipse(522, 768, 48, 28, ORANGE_L, 1.0, 0.5)
for toe in (-26, 0, 26):
    capsule(508 + toe, 748, 496 + toe, 780, 3, STRIPE, 0.85)
# soil on the guilty paw
for _ in range(16):
    ellipse(rng.gauss(516, 26), rng.gauss(776, 13),
            rng.uniform(2, 6), rng.uniform(1.5, 4), SOIL_D, 0.9)

# ears
for ex, flip in ((592, -1), (820, 1)):
    poly([(ex - 62 * flip, 300), (ex + 16 * flip, 150), (ex + 74 * flip, 286)], INK)
    poly([(ex - 54 * flip, 296), (ex + 14 * flip, 164), (ex + 66 * flip, 282)], ORANGE)
    poly([(ex - 30 * flip, 282), (ex + 12 * flip, 196), (ex + 42 * flip, 272)], PINK)
    poly([(ex - 16 * flip, 276), (ex + 10 * flip, 216), (ex + 28 * flip, 266)],
         (248, 178, 182))
    capsule(ex + 8 * flip, 176, ex + 2 * flip, 140, 4, STRIPE, 0.8)
# head, held high
ellipse(706, 372, 168, 152, INK)
ellipse(706, 368, 162, 147, ORANGE)
ellipse(648, 330, 104, 104, ORANGE_L, 0.65)
ellipse(786, 356, 78, 104, ORANGE_D, 0.45)
# cheek fluff
for cx, cy, ang in ((552, 420, 0.7), (560, 470, 0.4), (860, 420, -0.7), (852, 470, -0.4)):
    ellipse(cx, cy, 44, 26, ORANGE, 1.0, ang)
# forehead stripes
for sx, ln in ((650, 58), (706, 72), (762, 58)):
    capsule(sx, 232, sx + (706 - sx) * 0.12, 232 + ln, 9, STRIPE, 0.9)
for sx in (596, 816):
    capsule(sx, 300, sx + (706 - sx) * 0.22, 330, 8, STRIPE, 0.75)
    capsule(sx, 356, sx + (706 - sx) * 0.22, 380, 8, STRIPE, 0.65)
# muzzle and chin, lifted
ellipse(706, 452, 96, 66, CREAM)
ellipse(662, 446, 52, 42, (255, 246, 230))
ellipse(750, 446, 52, 42, (255, 246, 230))
ellipse(706, 500, 44, 26, CREAM)
# soil smudge on the left cheek - the tell
for dx, dy, rx, ry in ((0, 0, 30, 20), (-24, 12, 20, 13), (22, 14, 18, 12),
                       (-8, -16, 16, 10), (30, -6, 12, 9)):
    ellipse(600 + dx, 438 + dy, rx, ry, SOIL, 0.88, 0.4)
for _ in range(26):
    ellipse(rng.gauss(602, 30), rng.gauss(442, 18),
            rng.uniform(2, 6), rng.uniform(1.5, 4), SOIL_D, 0.95)
# nose and small innocent mouth
poly([(682, 428), (730, 428), (706, 456)], INK)
poly([(686, 430), (726, 430), (706, 452)], (232, 108, 124))
ellipse(696, 436, 9, 5, (250, 170, 178))
capsule(706, 452, 706, 468, 3.5, INK)
arc(688, 466, 19, 14, 0.15, 2.6, 3.5, INK)
arc(724, 466, 19, 14, 0.55, 3.0, 3.5, INK)
# huge innocent eyes, staring straight at the viewer
for ex in (632, 780):
    ellipse(ex, 356, 47, 54, INK)
    ellipse(ex, 356, 43, 50, (255, 252, 240))
    ellipse(ex, 360, 36, 44, (74, 168, 96))
    ellipse(ex, 360, 30, 38, (52, 148, 84))
    ellipse(ex, 362, 17, 30, (24, 26, 24))
    ellipse(ex - 13, 338, 11, 13, (255, 255, 255))
    ellipse(ex + 14, 382, 6, 7, (255, 255, 255), 0.9)
    arc(ex, 348, 46, 52, 3.45, 5.95, 7, INK)
    # raised brows: who, me?
    arc(ex, 288, 40, 20, 3.6, 5.8, 6, STRIPE, 0.9)
# whiskers
for side in (-1, 1):
    for k, dy in enumerate((-16, 2, 20)):
        x0 = 706 + side * 62; y0 = 446 + dy
        x1 = 706 + side * 212; y1 = y0 - 26 + k * 30
        capsule(x0, y0, x1, y1, 2.6, (255, 250, 238), 0.95)
        capsule(x0, y0 + 3, x1, y1 + 3, 1.4, (150, 110, 80), 0.5)
# a leaf stuck on the head, unnoticed
leaf(796, 238, 40, 16, -0.55, GREEN_L)
capsule(764, 254, 800, 232, 3, GREEN_D)

# ---------- light and finish ----------
poly([(120, 448), (380, 448), (760, 1024), (300, 1024)], (255, 232, 170), 0.07)
for _ in range(46):
    x = rng.uniform(140, 720); y = rng.uniform(120, 900)
    ellipse(x, y, rng.uniform(1.5, 3.5), rng.uniform(1.5, 3.5),
            (255, 244, 200), rng.uniform(0.25, 0.6))
# gentle vignette
for i in range(26):
    a = 0.012
    rect(0, i * 2, 1024, i * 2 + 2, (80, 48, 28), a * (26 - i) / 26)
    rect(0, 1024 - i * 2 - 2, 1024, 1024 - i * 2, (80, 48, 28), a * (26 - i) / 26)
    rect(i * 2, 0, i * 2 + 2, 1024, (80, 48, 28), a * (26 - i) / 26)
    rect(1024 - i * 2 - 2, 0, 1024 - i * 2, 1024, (80, 48, 28), a * (26 - i) / 26)


def write_png(path):
    out_w = out_h = 1024
    raw = bytearray()
    for y in range(out_h):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(out_w):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", out_w, out_h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
