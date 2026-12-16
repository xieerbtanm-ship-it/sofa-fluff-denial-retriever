#!/usr/bin/env python3
"""Sofa Fluff Denial: a proud golden retriever, an exploded cushion, zero remorse.
Drawn entirely with Pillow shapes - no external assets."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
INK = (74, 44, 28)
random.seed(48346)


def font(size, bold=True):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size)
    return ImageFont.load_default()


def rr(d, box, r, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def ellipse(d, box, fill, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)


def fluff(d, cx, cy, s, tone=(255, 250, 238)):
    """Cushion stuffing: one irregular scalloped blob (not bubbles), with
    wispy strand arcs inside and a warm shadow along its base."""
    seed = random.random() * 6.28
    pts = []
    for i in range(28):
        a = i / 28 * 2 * math.pi
        r = s * (0.46 + 0.13 * math.sin(a * 3 + seed)
                 + 0.08 * math.sin(a * 5 + seed * 2)
                 + 0.05 * math.sin(a * 8 + seed))
        pts.append((cx + r * math.cos(a) * 1.18, cy + r * math.sin(a) * 0.82))
    shadow = [(x, y + s * 0.09) for x, y in pts]
    d.polygon(shadow, fill=(233, 214, 188))
    d.polygon(pts, fill=tone, outline=(205, 182, 152),
              width=max(2, int(s * 0.03)))
    # wispy strands
    for _ in range(4):
        x = cx + random.uniform(-0.42, 0.42) * s
        y = cy + random.uniform(-0.22, 0.22) * s
        w2, h2 = s * random.uniform(0.14, 0.24), s * 0.09
        d.arc([x - w2, y - h2, x + w2, y + h2], 10, 190,
              fill=(222, 200, 170), width=max(2, int(s * 0.028)))
    # a couple of stray fibres escaping the blob
    for _ in range(3):
        a = random.uniform(0, 6.28)
        x0, y0 = cx + math.cos(a) * s * 0.5, cy + math.sin(a) * s * 0.36
        d.line([(x0, y0), (x0 + math.cos(a) * s * 0.16,
                           y0 + math.sin(a) * s * 0.12 - s * 0.04)],
               fill=(222, 200, 170), width=max(2, int(s * 0.025)))


def main():
    img = Image.new("RGB", (W, H), (246, 224, 192))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- warm living-room wall: gentle vertical gradient + wainscot line
    for y in range(700):
        t = y / 700
        d.line([(0, y), (W, y)],
               fill=(int(250 - 22 * t), int(229 - 30 * t), int(198 - 38 * t)))
    d.rectangle([0, 688, W, 706], fill=(214, 176, 138))
    # floor boards
    d.rectangle([0, 706, W, H], fill=(176, 118, 76))
    for i, y in enumerate(range(742, H, 46)):
        d.line([(0, y), (W, y)], fill=(152, 98, 60), width=3)
        for x in range((i * 173) % 340, W, 340):
            d.line([(x, y), (x, y + 46)], fill=(152, 98, 60), width=3)
    # rug
    ellipse(d, [92, 756, 932, 1010], (168, 72, 62), outline=INK, width=5)
    ellipse(d, [138, 782, 886, 986], (196, 102, 82))
    ellipse(d, [196, 812, 828, 956], (222, 158, 116))

    # ---- window with afternoon light (left)
    rr(d, [56, 84, 300, 424], 18, (255, 244, 214), outline=INK, width=7)
    d.rectangle([72, 100, 284, 408], fill=(190, 222, 235))
    ellipse(d, [196, 118, 268, 190], (255, 214, 92))
    for cx, cy, s in [(128, 168, 74), (222, 292, 60), (120, 330, 52)]:
        for dx, dy, r in [(-0.4, 0.05, 0.42), (0, -0.16, 0.55), (0.42, 0.05, 0.4)]:
            ellipse(d, [cx + dx * s - r * s / 2, cy + dy * s - r * s / 2,
                        cx + dx * s + r * s / 2, cy + dy * s + r * s / 2],
                    (255, 255, 255))
    d.line([(178, 100), (178, 408)], fill=INK, width=7)
    d.line([(72, 254), (284, 254)], fill=INK, width=7)
    # curtain
    d.polygon([(56, 84), (118, 84), (96, 430), (56, 430)], fill=(198, 84, 70), outline=INK)
    d.polygon([(300, 84), (246, 84), (268, 430), (300, 430)], fill=(198, 84, 70), outline=INK)
    # light shaft
    d.polygon([(300, 150), (560, 700), (300, 700), (110, 424)],
              fill=(255, 236, 180, 46))

    # ---- crooked picture frame (right): a tiny innocent landscape
    frame = Image.new("RGBA", (250, 200), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    rr(fd, [4, 4, 246, 196], 10, (122, 78, 46), outline=INK, width=5)
    fd.rectangle([24, 24, 226, 176], fill=(186, 220, 232))
    ellipse(fd, [160, 38, 206, 84], (255, 214, 92))
    fd.polygon([(24, 176), (96, 92), (150, 176)], fill=(108, 158, 104))
    fd.polygon([(110, 176), (176, 104), (226, 176)], fill=(84, 134, 92))
    img.paste(frame.rotate(7, expand=True, resample=Image.BICUBIC), (726, 96), frame.rotate(7, expand=True, resample=Image.BICUBIC))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- sofa: deep teal, behind the dog
    SOFA, SOFA_D, SOFA_L = (52, 116, 118), (38, 92, 96), (78, 146, 146)
    # back
    rr(d, [150, 392, 874, 690], 56, SOFA, outline=INK, width=7)
    rr(d, [176, 416, 848, 560], 42, SOFA_L)
    # back cushions seams
    for x in (384, 640):
        d.line([(x, 430), (x, 648)], fill=SOFA_D, width=6)
    # arms
    rr(d, [104, 520, 252, 772], 48, SOFA, outline=INK, width=7)
    rr(d, [772, 520, 920, 772], 48, SOFA, outline=INK, width=7)
    ellipse(d, [118, 524, 240, 580], SOFA_L, outline=INK, width=6)
    ellipse(d, [784, 524, 906, 580], SOFA_L, outline=INK, width=6)
    # seat base
    rr(d, [214, 624, 810, 782], 34, SOFA_D, outline=INK, width=7)
    # surviving seat cushion (right, sagging) + its buttons
    rr(d, [540, 600, 792, 700], 30, SOFA_L, outline=INK, width=6)
    for x in (610, 680, 740):
        ellipse(d, [x - 8, 640, x + 8, 656], SOFA_D)
    # THE exploded cushion (left, big and unmistakable): torn orange shell
    # leaning against the sofa arm, jagged rip, stuffing bursting out.
    d.polygon([(196, 566), (392, 528), (452, 668), (258, 716), (188, 656)],
              fill=(232, 150, 72), outline=INK)
    d.polygon([(196, 566), (392, 528), (404, 566), (214, 602)],
              fill=(244, 172, 96))
    rip = [(238, 622), (288, 578), (318, 626), (362, 574), (392, 624),
           (428, 600), (424, 656), (372, 638), (340, 676), (302, 640),
           (262, 668), (240, 650)]
    d.polygon(rip, fill=(94, 52, 34), outline=INK)
    for cx, cy, s in [(292, 566, 104), (378, 556, 112), (338, 516, 84)]:
        fluff(d, cx, cy, s)
    # torn-off cushion corner on the floor, right side, still leaking fluff
    d.polygon([(700, 806), (838, 772), (872, 846), (744, 876)],
              fill=(232, 150, 72), outline=INK)
    d.polygon([(748, 818), (796, 796), (812, 830), (766, 848)],
              fill=(94, 52, 34), outline=INK)
    fluff(d, 792, 806, 96)
    # scattered fabric scraps
    for pts in [[(150, 812), (206, 792), (196, 834)],
                [(852, 716), (902, 700), (896, 742)],
                [(300, 756), (348, 742), (340, 776)]]:
        d.polygon(pts, fill=(232, 150, 72), outline=INK)
    # sofa feet
    for x in (196, 790):
        d.polygon([(x, 782), (x + 38, 782), (x + 30, 826), (x + 8, 826)],
                  fill=(96, 60, 36), outline=INK)

    # ---- airborne fluff storm + floor drifts (behind dog)
    for cx, cy, s in [(150, 470, 84), (250, 330, 66), (880, 430, 92),
                      (812, 300, 62), (660, 250, 54), (420, 300, 58),
                      (116, 640, 96), (908, 640, 100)]:
        fluff(d, cx, cy, s)
    for cx, cy, s in [(196, 896, 176), (828, 904, 184),
                      (318, 838, 118), (706, 836, 112)]:
        fluff(d, cx, cy, s)

    # ================= THE DOG =================
    GOLD, GOLD_D, GOLD_L, CREAM = (226, 164, 76), (196, 128, 48), (246, 198, 118), (255, 238, 204)
    cx = 512
    # tail: a feathery plume sweeping out to the right, wagging
    tail = [(cx + 116, 838), (cx + 224, 812), (cx + 322, 730), (cx + 356, 660),
            (cx + 300, 672), (cx + 232, 736), (cx + 172, 796), (cx + 124, 890)]
    d.polygon(tail, fill=GOLD, outline=INK)
    for i in range(4):
        t = i / 3
        d.line([(cx + 170 + 120 * t, 826 - 96 * t),
                (cx + 214 + 104 * t, 792 - 104 * t)],
               fill=GOLD_D, width=6)
    for r in (46, 76):
        d.arc([cx + 250 - r, 620 - r // 2, cx + 372 + r, 760 + r // 2],
              -58, 30, fill=(150, 104, 62), width=6)
    # haunches (sitting)
    ellipse(d, [cx - 196, 724, cx - 40, 902], GOLD, outline=INK, width=7)
    ellipse(d, [cx + 40, 724, cx + 196, 902], GOLD, outline=INK, width=7)
    # body, chest puffed out
    ellipse(d, [cx - 148, 520, cx + 148, 886], GOLD, outline=INK, width=7)
    ellipse(d, [cx - 92, 580, cx + 92, 872], CREAM)
    # soft chest-fur tufts
    for i in range(4):
        y = 626 + i * 52
        d.arc([cx - 44, y - 18, cx + 44, y + 30], 24, 156,
              fill=(232, 205, 164), width=7)
    # front legs, planted like a statue
    for sgn in (-1, 1):
        x0 = cx + sgn * 108
        rr(d, [min(x0, x0 + sgn * 58), 700, max(x0, x0 + sgn * 58), 896],
           26, GOLD, outline=INK, width=6)
        ellipse(d, [x0 + sgn * 6 - 46, 862, x0 + sgn * 6 + 46, 922],
                GOLD_L, outline=INK, width=6)
        for t in (-22, 0, 22):
            d.line([(x0 + sgn * 6 + t, 884), (x0 + sgn * 6 + t, 906)],
                   fill=INK, width=5)
    # red collar + tag (the respectable citizen look)
    d.arc([cx - 104, 500, cx + 104, 612], 18, 162, fill=(196, 58, 52), width=30)
    ellipse(d, [cx - 22, 578, cx + 22, 622], (248, 196, 72), outline=INK, width=5)
    d.text((cx, 600), "?", font=font(30), fill=INK, anchor="mm")

    # ears: long, wavy, golden-dark
    for sgn in (-1, 1):
        pts = []
        for i in range(15):
            t = i / 14
            x = cx + sgn * (118 + 44 * math.sin(t * math.pi) + 10 * math.sin(t * 9))
            y = 318 + t * 238
            pts.append((x, y))
        for i in range(14, -1, -1):
            t = i / 14
            x = cx + sgn * (66 + 18 * math.sin(t * math.pi))
            y = 330 + t * 214
            pts.append((x, y))
        d.polygon(pts, fill=GOLD_D, outline=INK)
    # head, chin high
    ellipse(d, [cx - 142, 268, cx + 142, 556], GOLD, outline=INK, width=7)
    ellipse(d, [cx - 104, 300, cx + 30, 430], GOLD_L)  # forehead sheen
    # muzzle
    ellipse(d, [cx - 84, 424, cx + 84, 552], CREAM, outline=INK, width=6)
    ellipse(d, [cx - 40, 428, cx + 40, 486], (52, 38, 34), outline=INK, width=4)
    ellipse(d, [cx - 26, 436, cx - 4, 454], (255, 255, 255, 190))
    # smug little smile, slightly to one side
    d.arc([cx - 46, 470, cx + 58, 540], 24, 128, fill=INK, width=7)
    d.line([(cx, 486), (cx, 506)], fill=INK, width=6)
    # innocent wide eyes, glancing AWAY from the cushion (to the right)
    for sgn in (-1, 1):
        ex = cx + sgn * 64
        ellipse(d, [ex - 34, 356, ex + 34, 434], (255, 255, 255), outline=INK, width=6)
        ellipse(d, [ex + 6, 372, ex + 33, 414], (58, 40, 30))
        ellipse(d, [ex + 12, 378, ex + 22, 390], (255, 255, 255))
        # raised innocent brows
        d.arc([ex - 38, 322, ex + 38, 372], 196, 330, fill=INK, width=8)
    # rosy cheek blush
    ellipse(d, [cx - 128, 452, cx - 76, 492], (244, 150, 120, 150))
    ellipse(d, [cx + 76, 452, cx + 128, 492], (244, 150, 120, 150))

    # ---- evidence ON the dog: fluff crown, ear tuft, paw tufts, chest bit
    fluff(d, cx - 36, 262, 118)
    fluff(d, cx + 52, 276, 84)
    fluff(d, cx - 148, 470, 76)
    fluff(d, cx - 168, 902, 76)
    fluff(d, cx + 172, 896, 80)
    fluff(d, cx + 30, 700, 64)
    # a stray fluff strand dangling from the mouth corner
    fluff(d, cx + 74, 522, 52)

    # ---- speech bubble: the official denial
    rr(d, [596, 66, 986, 216], 44, (255, 255, 255), outline=INK, width=7)
    d.polygon([(660, 206), (596, 300), (724, 212)], fill=(255, 255, 255))
    d.line([(660, 206), (596, 300)], fill=INK, width=7)
    d.line([(596, 300), (724, 212)], fill=INK, width=7)
    d.text((791, 116), "The cushion", font=font(52), fill=INK, anchor="mm")
    d.text((791, 172), "started it.", font=font(52), fill=(196, 58, 52), anchor="mm")

    # ---- foreground fluff drifts (kept low so the paws stay visible)
    for cx2, cy2, s in [(128, 972, 170), (896, 976, 176), (360, 992, 150),
                        (672, 988, 142)]:
        fluff(d, cx2, cy2, s)
    for _ in range(46):
        x, y = random.uniform(30, 994), random.uniform(240, 960)
        r = random.uniform(4, 11)
        ellipse(d, [x - r, y - r * 0.7, x + r, y + r * 0.7],
                (255, 252, 244, 220), outline=(216, 199, 176), width=2)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, "PNG", optimize=True)
    print(f"wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
