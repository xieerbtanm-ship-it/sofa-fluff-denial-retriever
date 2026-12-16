#!/usr/bin/env python3
"""Sofa Fluff Denial: a proud golden retriever, an exploded cushion, zero remorse.

Drawn entirely with a small hand-written rasterizer using ONLY the Python
standard library (math/os/random/struct/zlib) - no Pillow, no external
assets, no embedded images. The scene is rendered at 2x and box-downsampled
for anti-aliasing, then encoded as PNG by hand.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
INK = (74, 44, 28)
random.seed(48346)


# ---------------------------------------------------------------- rasterizer
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, color, alpha=255):
        """Fill horizontal span [x0, x1) on row y (canvas coords)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            ia = 255 - alpha
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i] = (r * alpha + px[i] * ia) // 255
                px[i + 1] = (g * alpha + px[i + 1] * ia) // 255
                px[i + 2] = (b * alpha + px[i + 2] * ia) // 255

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, int(x0 * SS), int(x1 * SS), color, alpha)

    def polygon(self, pts, color, alpha=255):
        """Scanline even-odd polygon fill; pts in image coords."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y_lo = max(0, int(math.floor(min(ys))))
        y_hi = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(p)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(math.ceil(nodes[i])),
                           int(math.ceil(nodes[i + 1])), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y_lo = max(0, int(math.floor(cy - ry)))
        y_hi = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y_lo, y_hi + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(math.ceil(cx - dx)), int(math.ceil(cx + dx)),
                       color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, p0, p1, width, color, alpha=255):
        """Thick line: quad plus round caps."""
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        self.circle(x0, y0, width / 2, color, alpha)
        self.circle(x1, y1, width / 2, color, alpha)

    def polyline(self, pts, width, color, alpha=255, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a, b, width, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        """Elliptical arc, angles in degrees (0=east, clockwise, y down)."""
        steps = max(8, int(abs(a1 - a0) / 6))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color, alpha)

    def ellipse_outline(self, cx, cy, rx, ry, width, color, alpha=255):
        self.arc(cx, cy, rx, ry, 0, 360, width, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=255):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)]:
            self.circle(cx, cy, r, color, alpha)

    def rounded_rect_outline(self, x0, y0, x1, y1, r, width, color):
        pts = []
        for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
            for i in range(9):
                a = math.radians(a0 + i * 90 / 8)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polyline(pts, width, color, closed=True)

    def downsample(self):
        """Box-downsample by SS, returning raw RGB rows for the PNG."""
        out_w, out_h = self.w // SS, self.h // SS
        px = self.px
        rows = []
        for y in range(out_h):
            # direct 2x2 average (SS is fixed at 2)
            row = bytearray(out_w * 3)
            b0 = (y * 2 * self.w) * 3
            b1 = ((y * 2 + 1) * self.w) * 3
            for x in range(out_w):
                i = x * 6
                o = x * 3
                row[o] = (px[b0 + i] + px[b0 + i + 3] +
                          px[b1 + i] + px[b1 + i + 3]) >> 2
                row[o + 1] = (px[b0 + i + 1] + px[b0 + i + 4] +
                              px[b1 + i + 1] + px[b1 + i + 4]) >> 2
                row[o + 2] = (px[b0 + i + 2] + px[b0 + i + 5] +
                              px[b1 + i + 2] + px[b1 + i + 5]) >> 2
            rows.append(bytes(row))
        return rows


def write_png(path, rows, w, h):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


# ------------------------------------------------------------- stroke lettering
def _arc_pts(cx, cy, rx, ry, a0, a1, steps=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
            for i in range(steps + 1)]


# Glyphs in a unit box: x 0..0.62, y 0 (cap top) .. 1 (baseline);
# lowercase x-height occupies y 0.36..1. Each glyph = list of polylines,
# plus optional filled dots as (x, y, r).
GLYPHS = {
    "T": ([[(0, 0), (0.62, 0)], [(0.31, 0), (0.31, 1)]], []),
    "h": ([[(0.06, 0), (0.06, 1)],
           [(0.06, 0.62)] + _arc_pts(0.32, 0.62, 0.26, 0.26, 180, 360)
           + [(0.58, 1)]], []),
    "e": ([_arc_pts(0.32, 0.68, 0.27, 0.32, 180, 360),
           [(0.05, 0.64), (0.59, 0.64)],
           _arc_pts(0.32, 0.68, 0.27, 0.32, 180, 35)], []),
    "c": ([_arc_pts(0.33, 0.68, 0.27, 0.32, -50, -310)], []),
    "u": ([[(0.06, 0.36), (0.06, 0.78)]
           + _arc_pts(0.32, 0.78, 0.26, 0.22, 180, 360)
           + [(0.58, 0.36)], [(0.58, 0.36), (0.58, 1)]], []),
    "s": ([[(0.56, 0.48), (0.38, 0.36), (0.16, 0.42), (0.10, 0.58),
            (0.28, 0.70), (0.50, 0.78), (0.54, 0.92), (0.34, 1.0),
            (0.08, 0.94)]], []),
    "i": ([[(0.31, 0.36), (0.31, 1)]], [(0.31, 0.14, 0.075)]),
    "o": ([_arc_pts(0.31, 0.68, 0.27, 0.32, 0, 360, 20)], []),
    "n": ([[(0.06, 1), (0.06, 0.36)],
           [(0.06, 0.62)] + _arc_pts(0.32, 0.62, 0.26, 0.26, 180, 360)
           + [(0.58, 1)]], []),
    "t": ([[(0.31, 0.12), (0.31, 0.88), (0.44, 1.0)],
           [(0.06, 0.44), (0.56, 0.44)]], []),
    "a": ([_arc_pts(0.30, 0.68, 0.26, 0.32, 0, 360, 20),
           [(0.56, 0.36), (0.56, 1)]], []),
    "r": ([[(0.06, 1), (0.06, 0.36)],
           [(0.06, 0.58), (0.30, 0.38), (0.56, 0.42)]], []),
    "d": ([_arc_pts(0.30, 0.68, 0.26, 0.32, 0, 360, 20),
           [(0.56, 0), (0.56, 1)]], []),
    ".": ([], [(0.14, 0.93, 0.075)]),
    "?": ([_arc_pts(0.31, 0.28, 0.24, 0.26, 180, 430) + [(0.31, 0.72)]],
          [(0.31, 0.95, 0.07)]),
    " ": ([], []),
}


def draw_text(cv, text, cx, cy, size, color):
    """Centered stroke text; size = cap height in px."""
    advance = size * 0.72
    total = advance * len(text) - size * 0.16
    x = cx - total / 2
    top = cy - size / 2
    width = size * 0.115
    for ch in text:
        strokes, dots = GLYPHS[ch]
        for line in strokes:
            cv.polyline([(x + gx * size, top + gy * size) for gx, gy in line],
                        width, color)
        for gx, gy, gr in dots:
            cv.circle(x + gx * size, top + gy * size, gr * size, color)
        x += advance


# ------------------------------------------------------------------- scene bits
def fluff(cv, cx, cy, s, tone=(255, 250, 238)):
    """Cushion stuffing: one irregular scalloped blob with wispy strands."""
    seed = random.random() * 6.28
    pts = []
    for i in range(36):
        a = i / 36 * 2 * math.pi
        r = s * (0.48 + 0.08 * math.sin(a * 3 + seed)
                 + 0.05 * math.sin(a * 5 + seed * 2)
                 + 0.03 * math.sin(a * 8 + seed))
        pts.append((cx + r * math.cos(a) * 1.18, cy + r * math.sin(a) * 0.82))
    cv.polygon([(x, y + s * 0.09) for x, y in pts], (233, 214, 188))
    cv.polygon(pts, tone)
    cv.polyline(pts, max(2, s * 0.03), (205, 182, 152), closed=True)
    for _ in range(4):
        x = cx + random.uniform(-0.42, 0.42) * s
        y = cy + random.uniform(-0.22, 0.22) * s
        cv.arc(x, y, s * random.uniform(0.14, 0.24), s * 0.09,
               190, 350, max(2, s * 0.028), (222, 200, 170))
    for _ in range(3):
        a = random.uniform(0, 6.28)
        x0, y0 = cx + math.cos(a) * s * 0.5, cy + math.sin(a) * s * 0.36
        cv.line((x0, y0),
                (x0 + math.cos(a) * s * 0.16,
                 y0 + math.sin(a) * s * 0.12 - s * 0.04),
                max(2, s * 0.025), (222, 200, 170))


def main():
    cv = Canvas(W * SS, H * SS, (246, 224, 192))

    # ---- warm living-room wall: vertical gradient + wainscot line
    for y in range(0, 700, 4):
        t = y / 700
        cv.rect(0, y, W, y + 4,
                (int(250 - 22 * t), int(229 - 30 * t), int(198 - 38 * t)))
    cv.rect(0, 688, W, 706, (214, 176, 138))
    # floor boards
    cv.rect(0, 706, W, H, (176, 118, 76))
    for i, y in enumerate(range(742, H, 46)):
        cv.line((0, y), (W, y), 3, (152, 98, 60))
        for x in range((i * 173) % 340, W, 340):
            cv.line((x, y), (x, y + 46), 3, (152, 98, 60))
    # rug
    cv.ellipse(512, 883, 420, 127, (168, 72, 62))
    cv.ellipse_outline(512, 883, 420, 127, 5, INK)
    cv.ellipse(512, 884, 374, 102, (196, 102, 82))
    cv.ellipse(512, 884, 316, 72, (222, 158, 116))

    # ---- window with afternoon light (left)
    cv.rounded_rect(56, 84, 300, 424, 18, (255, 244, 214))
    cv.rounded_rect_outline(56, 84, 300, 424, 18, 7, INK)
    cv.rect(72, 100, 284, 408, (190, 222, 235))
    cv.circle(214, 154, 34, (255, 214, 92))
    for cx, cy, s in [(128, 168, 74), (222, 292, 60), (120, 330, 52)]:
        for dx, dy, r in [(-0.4, 0.05, 0.42), (0, -0.16, 0.55),
                          (0.42, 0.05, 0.4)]:
            cv.circle(cx + dx * s, cy + dy * s, r * s / 2, (255, 255, 255))
    cv.line((178, 100), (178, 408), 7, INK)
    cv.line((72, 254), (284, 254), 7, INK)
    cv.polygon([(56, 84), (118, 84), (96, 430), (56, 430)], (198, 84, 70))
    cv.polyline([(56, 84), (118, 84), (96, 430), (56, 430)], 4, INK,
                closed=True)
    cv.polygon([(300, 84), (246, 84), (268, 430), (300, 430)], (198, 84, 70))
    cv.polyline([(300, 84), (246, 84), (268, 430), (300, 430)], 4, INK,
                closed=True)
    # light shaft
    cv.polygon([(300, 150), (560, 700), (300, 700), (110, 424)],
               (255, 236, 180), alpha=46)

    # ---- crooked picture frame (right): a tiny innocent landscape
    fcx, fcy, ang = 858, 312, math.radians(7)
    def rot(x, y):
        dx, dy = x - fcx, y - fcy
        return (fcx + dx * math.cos(ang) - dy * math.sin(ang),
                fcy + dx * math.sin(ang) + dy * math.cos(ang))
    frame = [rot(752, 240), rot(964, 240), rot(964, 384), rot(752, 384)]
    cv.polygon(frame, (122, 78, 46))
    cv.polyline(frame, 5, INK, closed=True)
    inner = [rot(770, 258), rot(946, 258), rot(946, 366), rot(770, 366)]
    cv.polygon(inner, (186, 220, 232))
    sx, sy = rot(914, 288)
    cv.circle(sx, sy, 23, (255, 214, 92))
    cv.polygon([rot(770, 366), rot(836, 290), rot(886, 366)], (108, 158, 104))
    cv.polygon([rot(850, 366), rot(908, 300), rot(946, 366)], (84, 134, 92))

    # ---- sofa: deep teal, behind the dog
    SOFA, SOFA_D, SOFA_L = (52, 116, 118), (38, 92, 96), (78, 146, 146)
    cv.rounded_rect(150, 392, 874, 690, 56, SOFA)
    cv.rounded_rect_outline(150, 392, 874, 690, 56, 7, INK)
    cv.rounded_rect(176, 416, 848, 560, 42, SOFA_L)
    for x in (384, 640):
        cv.line((x, 430), (x, 648), 6, SOFA_D)
    cv.rounded_rect(104, 520, 252, 772, 48, SOFA)
    cv.rounded_rect_outline(104, 520, 252, 772, 48, 7, INK)
    cv.rounded_rect(772, 520, 920, 772, 48, SOFA)
    cv.rounded_rect_outline(772, 520, 920, 772, 48, 7, INK)
    cv.ellipse(179, 552, 61, 28, SOFA_L)
    cv.ellipse_outline(179, 552, 61, 28, 6, INK)
    cv.ellipse(845, 552, 61, 28, SOFA_L)
    cv.ellipse_outline(845, 552, 61, 28, 6, INK)
    cv.rounded_rect(214, 624, 810, 782, 34, SOFA_D)
    cv.rounded_rect_outline(214, 624, 810, 782, 34, 7, INK)
    # surviving seat cushion (right, sagging) + buttons
    cv.rounded_rect(540, 600, 792, 700, 30, SOFA_L)
    cv.rounded_rect_outline(540, 600, 792, 700, 30, 6, INK)
    for x in (610, 680, 740):
        cv.circle(x, 648, 8, SOFA_D)
    # THE exploded cushion (left): torn orange shell, stuffing bursting out
    shell = [(196, 566), (392, 528), (452, 668), (258, 716), (188, 656)]
    cv.polygon(shell, (232, 150, 72))
    cv.polyline(shell, 5, INK, closed=True)
    cv.polygon([(196, 566), (392, 528), (404, 566), (214, 602)],
               (244, 172, 96))
    rip = [(238, 622), (288, 578), (318, 626), (362, 574), (392, 624),
           (428, 600), (424, 656), (372, 638), (340, 676), (302, 640),
           (262, 668), (240, 650)]
    cv.polygon(rip, (94, 52, 34))
    cv.polyline(rip, 4, INK, closed=True)
    for cx, cy, s in [(288, 560, 88), (380, 550, 94), (338, 512, 72)]:
        fluff(cv, cx, cy, s)
    # torn-off cushion corner on the floor, right side, still leaking fluff
    corner = [(700, 806), (838, 772), (872, 846), (744, 876)]
    cv.polygon(corner, (232, 150, 72))
    cv.polyline(corner, 5, INK, closed=True)
    hole = [(748, 818), (796, 796), (812, 830), (766, 848)]
    cv.polygon(hole, (94, 52, 34))
    cv.polyline(hole, 4, INK, closed=True)
    fluff(cv, 792, 806, 96)
    for pts in [[(150, 812), (206, 792), (196, 834)],
                [(852, 716), (902, 700), (896, 742)],
                [(300, 756), (348, 742), (340, 776)]]:
        cv.polygon(pts, (232, 150, 72))
        cv.polyline(pts, 4, INK, closed=True)
    for x in (196, 790):
        foot = [(x, 782), (x + 38, 782), (x + 30, 826), (x + 8, 826)]
        cv.polygon(foot, (96, 60, 36))
        cv.polyline(foot, 4, INK, closed=True)

    # ---- airborne fluff storm + floor drifts (behind dog)
    for cx, cy, s in [(150, 470, 84), (250, 330, 66), (880, 430, 92),
                      (352, 208, 56), (660, 250, 54), (420, 300, 58),
                      (116, 640, 96), (908, 640, 100)]:
        fluff(cv, cx, cy, s)
    for cx, cy, s in [(196, 896, 176), (828, 904, 184),
                      (318, 838, 118), (706, 836, 112)]:
        fluff(cv, cx, cy, s)

    # ================= THE DOG =================
    GOLD, GOLD_D, GOLD_L, CREAM = ((226, 164, 76), (196, 128, 48),
                                   (246, 198, 118), (255, 238, 204))
    cx = 512
    # tail: feathery plume sweeping right, wagging
    tail = [(cx + 116, 838), (cx + 216, 820), (cx + 300, 762), (cx + 344, 696),
            (cx + 352, 648), (cx + 312, 642), (cx + 262, 700), (cx + 200, 768),
            (cx + 158, 820), (cx + 124, 890)]
    cv.polygon(tail, GOLD)
    cv.polyline(tail, 5, INK, closed=True)
    plume = [(cx + 168, 812), (cx + 262, 764), (cx + 322, 700),
             (cx + 336, 660), (cx + 300, 664), (cx + 240, 722),
             (cx + 196, 782)]
    cv.polygon(plume, GOLD_L)
    for i in range(4):
        t = i / 3
        cv.line((cx + 170 + 120 * t, 826 - 96 * t),
                (cx + 214 + 104 * t, 792 - 104 * t), 6, GOLD_D)
    for r in (46, 76):
        cv.arc(cx + 330, 668, 40 + r, 52 + r // 2, -52, 26, 5, (170, 128, 84))
    # haunches (sitting)
    cv.ellipse(cx - 118, 813, 78, 89, GOLD)
    cv.ellipse_outline(cx - 118, 813, 78, 89, 7, INK)
    cv.ellipse(cx + 118, 813, 78, 89, GOLD)
    cv.ellipse_outline(cx + 118, 813, 78, 89, 7, INK)
    # body, chest puffed out
    cv.ellipse(cx, 703, 148, 183, GOLD)
    cv.ellipse_outline(cx, 703, 148, 183, 7, INK)
    cv.ellipse(cx, 726, 92, 146, CREAM)
    for i in range(4):
        y = 626 + i * 52
        cv.arc(cx, y + 6, 44, 24, 24, 156, 7, (232, 205, 164))
    # front legs, planted like a statue
    for sgn in (-1, 1):
        x0 = cx + sgn * 108
        lo, hi = min(x0, x0 + sgn * 58), max(x0, x0 + sgn * 58)
        cv.rounded_rect(lo, 700, hi, 896, 26, GOLD)
        cv.rounded_rect_outline(lo, 700, hi, 896, 26, 6, INK)
        cv.ellipse(x0 + sgn * 6, 892, 46, 30, GOLD_L)
        cv.ellipse_outline(x0 + sgn * 6, 892, 46, 30, 6, INK)
        for t in (-22, 0, 22):
            cv.line((x0 + sgn * 6 + t, 884), (x0 + sgn * 6 + t, 906), 5, INK)
    # red collar + tag (the respectable citizen look)
    cv.arc(cx, 556, 104, 56, 18, 162, 30, (196, 58, 52))
    cv.circle(cx, 600, 22, (248, 196, 72))
    cv.ellipse_outline(cx, 600, 22, 22, 5, INK)
    draw_text(cv, "?", cx, 600, 30, INK)

    # ears: long, wavy, golden-dark
    for sgn in (-1, 1):
        pts = []
        for i in range(15):
            t = i / 14
            pts.append((cx + sgn * (118 + 44 * math.sin(t * math.pi)
                                    + 10 * math.sin(t * 9)), 318 + t * 238))
        for i in range(14, -1, -1):
            t = i / 14
            pts.append((cx + sgn * (66 + 18 * math.sin(t * math.pi)),
                        330 + t * 214))
        cv.polygon(pts, GOLD_D)
        cv.polyline(pts, 5, INK, closed=True)
    # head, chin high
    cv.ellipse(cx, 412, 142, 144, GOLD)
    cv.ellipse_outline(cx, 412, 142, 144, 7, INK)
    cv.ellipse(cx - 37, 365, 67, 65, GOLD_L)   # forehead sheen
    # muzzle
    cv.ellipse(cx, 488, 84, 64, CREAM)
    cv.ellipse_outline(cx, 488, 84, 64, 6, INK)
    cv.ellipse(cx, 457, 40, 29, (52, 38, 34))
    cv.ellipse_outline(cx, 457, 40, 29, 4, INK)
    cv.ellipse(cx - 15, 445, 11, 9, (255, 255, 255), alpha=190)
    # smug little smile, slightly to one side
    cv.arc(cx + 6, 505, 52, 35, 24, 128, 7, INK)
    cv.line((cx, 486), (cx, 506), 6, INK)
    # innocent wide eyes, glancing AWAY from the cushion (to the right)
    for sgn in (-1, 1):
        ex = cx + sgn * 64
        cv.ellipse(ex, 395, 34, 39, (255, 255, 255))
        cv.ellipse_outline(ex, 395, 34, 39, 6, INK)
        cv.ellipse(ex + 19, 393, 14, 21, (58, 40, 30))
        cv.circle(ex + 17, 384, 6, (255, 255, 255))
        cv.arc(ex, 347, 38, 25, 196, 330, 8, INK)   # raised innocent brows
    cv.ellipse(cx - 102, 472, 26, 20, (244, 150, 120), alpha=150)
    cv.ellipse(cx + 102, 472, 26, 20, (244, 150, 120), alpha=150)

    # ---- evidence ON the dog: fluff crown, ear tuft, paw tufts, chest bit
    fluff(cv, cx - 36, 262, 118)
    fluff(cv, cx + 52, 276, 84)
    fluff(cv, cx - 148, 470, 76)
    fluff(cv, cx - 168, 902, 76)
    fluff(cv, cx + 172, 896, 80)
    fluff(cv, cx + 30, 700, 64)
    fluff(cv, cx + 74, 522, 52)   # stray strand at the mouth corner

    # ---- speech bubble: the official denial
    cv.rounded_rect(572, 62, 990, 218, 44, (255, 255, 255))
    tail_pts = [(660, 206), (596, 300), (724, 212)]
    cv.polygon(tail_pts, (255, 255, 255))
    cv.rounded_rect_outline(572, 62, 990, 218, 44, 7, INK)
    cv.rect(656, 200, 728, 214, (255, 255, 255))   # hide bubble edge at tail
    cv.line((660, 206), (596, 300), 7, INK)
    cv.line((596, 300), (724, 212), 7, INK)
    draw_text(cv, "The cushion", 781, 114, 46, INK)
    draw_text(cv, "started it.", 781, 172, 46, (196, 58, 52))

    # ---- foreground fluff drifts (kept low so the paws stay visible)
    for cx2, cy2, s in [(118, 984, 150), (906, 988, 154), (356, 1000, 132),
                        (676, 996, 126)]:
        fluff(cv, cx2, cy2, s)
    for _ in range(26):
        x, y = random.uniform(30, 994), random.uniform(240, 960)
        r = random.uniform(4, 11)
        cv.ellipse(x, y, r, r * 0.7, (255, 252, 244), alpha=220)
        cv.ellipse_outline(x, y, r, r * 0.7, 2, (216, 199, 176))

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, cv.downsample(), W, H)
    print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
