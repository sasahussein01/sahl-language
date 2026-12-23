#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""توليد أصول «المعرض الغني» برمجياً بـPillow: رسوم أصلية هادئة
(تدرجات وطبقات وتفاصيل) وأيقونات PNG مرسومة. لا صور خارجية ولا حشو:
الحجم بييجي من تفاصيل الرسم نفسه. شغّله من جذر المشروع:
    python3 tools/generate_assets.py
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "assets", "images")
ICO = os.path.join(ROOT, "assets", "icons")
os.makedirs(IMG, exist_ok=True)
os.makedirs(ICO, exist_ok=True)

# لوحة هادئة: مريمي وتركوازي غامق ورملي دافئ وكريمي — من غير نيون
SAGE = (37, 107, 87)
SAGE_L = (78, 138, 116)
TEAL = (23, 77, 71)
SAND = (222, 196, 152)
CREAM = (248, 243, 231)
GOLD = (201, 162, 39)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def sky(w, h, top, mid, bot):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h
        c = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, bot, (t - 0.5) * 2)
        d.line([(0, y), (w, y)], fill=c)
    return im


def grain(im, amount=7, seed=1):
    rnd = random.Random(seed)
    px = im.load()
    w, h = im.size
    for _ in range(w * h // 6):
        x, y = rnd.randrange(w), rnd.randrange(h)
        n = rnd.randint(-amount, amount)
        r, g, b = px[x, y][:3]
        px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)),
                    max(0, min(255, b + n)))
    return im


def ridge(d, w, base, amp, color, seed, phase=0.0):
    rnd = random.Random(seed)
    pts = [(0, base)]
    for x in range(0, w + 40, 40):
        y = base - abs(math.sin(x / w * math.pi * 2.2 + phase)) * amp \
            - rnd.uniform(0, amp * 0.35)
        pts.append((x, y))
    pts += [(w, base + 400), (0, base + 400)]
    d.polygon(pts, fill=color)


def sun(d, cx, cy, r, color=(250, 224, 160)):
    for i in range(6, 0, -1):
        d.ellipse([cx - r * (1 + i * 0.35), cy - r * (1 + i * 0.35),
                   cx + r * (1 + i * 0.35), cy + r * (1 + i * 0.35)],
                  fill=lerp(color, (255, 255, 255), 0.12 * i))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def birds(d, w, h, seed, color=(40, 60, 55), n=14):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y, s = rnd.uniform(0, w), rnd.uniform(h * 0.06, h * 0.34), rnd.uniform(9, 22)
        d.arc([x - s, y - s * 0.5, x, y + s * 0.5], 200, 340, fill=color, width=3)
        d.arc([x, y - s * 0.5, x + s, y + s * 0.5], 200, 340, fill=color, width=3)


def palm(d, x, y, s, color=(27, 74, 60)):
    d.line([(x, y), (x + s * 0.18, y - s)], fill=color, width=max(5, int(s * 0.07)))
    tx, ty = x + s * 0.18, y - s
    for a in range(-160, 21, 24):
        rad = math.radians(a)
        ex, ey = tx + math.cos(rad) * s * 0.62, ty + math.sin(rad) * s * 0.34 + s * 0.16
        mx, my = tx + math.cos(rad) * s * 0.34, ty + math.sin(rad) * s * 0.30 - s * 0.10
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=color, width=max(4, int(s * 0.045)))


def ripples(d, w, y0, y1, seed, color=(255, 244, 214), n=260):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(y0, y1)
        ln = rnd.uniform(18, 90) * (0.4 + (y - y0) / max(1, (y1 - y0)))
        d.line([(x, y), (x + ln, y)], fill=color, width=2)


def save(im, name, q=88):
    im = im.filter(ImageFilter.GaussianBlur(0.4))
    path = os.path.join(IMG, name)
    im.save(path, quality=q)
    print(name, im.size, os.path.getsize(path))


def hero():
    w, h = 1600, 1000
    im = sky(w, h, (168, 205, 196), (238, 222, 184), (250, 236, 205))
    d = ImageDraw.Draw(im, "RGBA")
    sun(d, int(w * 0.70), int(h * 0.34), 92)
    ridge(d, w, int(h * 0.58), 150, (120, 160, 140), 3, 0.4)
    ridge(d, w, int(h * 0.66), 120, (74, 128, 104), 5, 1.6)
    # النهر
    d.rectangle([0, int(h * 0.68), w, h], fill=(52, 116, 108))
    for y in range(int(h * 0.68), h, 4):
        t = (y - h * 0.68) / (h * 0.32)
        d.line([(0, y), (w, y)], fill=lerp((96, 160, 148), (30, 84, 80), t))
    # انعكاس الشمس
    rnd = random.Random(9)
    for i in range(90):
        y = h * 0.70 + i * 3.4
        spread = 30 + i * 2.4
        x = w * 0.70 + rnd.uniform(-spread, spread)
        d.line([(x - rnd.uniform(14, 60), y), (x + rnd.uniform(14, 60), y)],
               fill=(252, 228, 168), width=3)
    ripples(d, w, int(h * 0.70), h - 8, 11)
    # ضفة قريبة ونخيل
    d.polygon([(0, h), (0, int(h * 0.86)), (int(w * 0.42), int(h * 0.94)),
               (int(w * 0.55), h)], fill=(33, 86, 66))
    d.polygon([(w, h), (w, int(h * 0.84)), (int(w * 0.78), int(h * 0.95)),
               (int(w * 0.66), h)], fill=(27, 74, 60))
    for x, y, s in [(90, 940, 300), (210, 965, 240), (1420, 950, 320), (1540, 975, 230)]:
        palm(d, x, y, s)
    # مركب شراعي صغير
    bx, by = int(w * 0.46), int(h * 0.80)
    d.polygon([(bx - 70, by), (bx + 80, by), (bx + 48, by + 26), (bx - 44, by + 26)],
              fill=(70, 48, 32))
    d.line([(bx, by), (bx, by - 130)], fill=(70, 48, 32), width=6)
    d.polygon([(bx + 6, by - 126), (bx + 6, by - 8), (bx + 74, by - 8)], fill=CREAM)
    d.polygon([(bx - 6, by - 110), (bx - 6, by - 8), (bx - 58, by - 8)],
              fill=(238, 226, 198))
    birds(d, w, h, 21)
    save(grain(im, 6, 31), "hero.jpg")


def coast():
    w, h = 1200, 900
    im = sky(w, h, (150, 198, 200), (220, 232, 214), (248, 238, 210))
    d = ImageDraw.Draw(im, "RGBA")
    sun(d, int(w * 0.22), int(h * 0.24), 64)
    d.rectangle([0, int(h * 0.52), w, int(h * 0.82)], fill=(64, 140, 140))
    for i in range(9):
        y = h * (0.55 + i * 0.03)
        pts = [(x, y + math.sin(x / 90 + i) * 7) for x in range(0, w + 30, 30)]
        d.line(pts, fill=(210, 238, 228), width=4)
    ripples(d, w, int(h * 0.54), int(h * 0.80), 41, n=180)
    d.polygon([(0, h), (0, int(h * 0.82)), (w, int(h * 0.76)), (w, h)], fill=SAND)
    rnd = random.Random(43)
    for _ in range(500):
        x, y = rnd.uniform(0, w), rnd.uniform(h * 0.80, h)
        d.ellipse([x, y, x + 4, y + 3], fill=lerp(SAND, (160, 128, 84), rnd.random()))
    # فنار
    lx, ly = int(w * 0.82), int(h * 0.78)
    for i, c in enumerate([(248, 243, 231), (178, 84, 64)] * 3):
        d.polygon([(lx - 34 + i * 3, ly - i * 62), (lx + 34 - i * 3, ly - i * 62),
                   (lx + 30 - i * 3, ly - (i + 1) * 62), (lx - 30 + i * 3, ly - (i + 1) * 62)],
                  fill=c)
    d.rectangle([lx - 26, ly - 404, lx + 26, ly - 372], fill=(52, 62, 60))
    d.polygon([(lx - 34, ly - 404), (lx + 34, ly - 404), (lx, ly - 446)], fill=TEAL)
    birds(d, w, h, 47)
    save(grain(im, 6, 51), "gallery-coast.jpg")


def dunes():
    w, h = 1200, 900
    im = sky(w, h, (196, 214, 196), (244, 224, 180), (252, 238, 204))
    d = ImageDraw.Draw(im, "RGBA")
    sun(d, int(w * 0.78), int(h * 0.26), 78, (252, 214, 140))
    for i, (base, amp, c) in enumerate([(0.62, 90, (232, 204, 156)),
                                        (0.74, 110, (220, 186, 130)),
                                        (0.90, 130, (202, 164, 106))]):
        pts = [(x, h * base - math.sin(x / w * math.pi * (1.4 + i * 0.4) + i) * amp)
               for x in range(0, w + 30, 30)] + [(w, h), (0, h)]
        d.polygon(pts, fill=c)
        crest = [(x, h * base - math.sin(x / w * math.pi * (1.4 + i * 0.4) + i) * amp)
                 for x in range(0, w + 30, 30)]
        d.line(crest, fill=lerp(c, (255, 250, 230), 0.45), width=5)
    # واحة
    d.ellipse([w * 0.16, h * 0.78, w * 0.46, h * 0.90], fill=(84, 156, 150))
    ripples(d, int(w * 0.44), int(h * 0.80), int(h * 0.88), 61, n=60)
    for x, y, s in [(150, 760, 210), (250, 790, 170), (500, 780, 190)]:
        palm(d, x, y, s)
    # قافلة بعيدة
    for i in range(4):
        cx, cy = int(w * (0.60 + i * 0.07)), int(h * 0.66) + (i % 2) * 8
        d.ellipse([cx - 22, cy - 16, cx + 22, cy + 8], fill=(96, 70, 44))
        d.line([(cx + 18, cy - 10), (cx + 34, cy - 34)], fill=(96, 70, 44), width=7)
        for dx in (-14, 12):
            d.line([(cx + dx, cy + 6), (cx + dx, cy + 30)], fill=(96, 70, 44), width=5)
    birds(d, w, h, 67, n=8)
    save(grain(im, 7, 71), "gallery-dunes.jpg")


def mountain():
    w, h = 1200, 900
    im = sky(w, h, (140, 182, 196), (214, 230, 220), (246, 240, 216))
    d = ImageDraw.Draw(im, "RGBA")
    sun(d, int(w * 0.84), int(h * 0.20), 56)
    for base, amp, c, seed in [(0.60, 300, (110, 150, 148), 73),
                               (0.68, 240, (70, 118, 108), 79)]:
        rnd = random.Random(seed)
        peaks = []
        x = -60
        while x < w + 60:
            peaks.append((x, h * base - rnd.uniform(amp * 0.45, amp)))
            x += rnd.uniform(140, 240)
            peaks.append((x, h * base - rnd.uniform(10, 60)))
        d.polygon(peaks + [(w, h * base + 60), (0, h * base + 60)], fill=c)
        for px, py in peaks[::2]:  # قمم بيضاء
            d.polygon([(px - 34, py + 52), (px, py), (px + 34, py + 52),
                       (px + 12, py + 40), (px, py + 54), (px - 14, py + 40)],
                      fill=(250, 250, 246))
    d.rectangle([0, int(h * 0.68), w, h], fill=(58, 124, 124))
    ripples(d, w, int(h * 0.70), h - 10, 83, n=240)
    # صنوبر على الضفاف
    rnd = random.Random(89)
    for _ in range(46):
        x = rnd.choice([rnd.uniform(0, w * 0.2), rnd.uniform(w * 0.8, w)])
        y, s = rnd.uniform(h * 0.72, h * 0.97), rnd.uniform(60, 150)
        for k in range(3):
            ww = s * (0.42 - k * 0.10)
            d.polygon([(x - ww, y - k * s * 0.3), (x + ww, y - k * s * 0.3),
                       (x, y - s * (0.55 + k * 0.3))], fill=(30, 82, 64))
    birds(d, w, h, 97, n=10)
    save(grain(im, 6, 101), "gallery-mountain.jpg")


def city():
    w, h = 1200, 900
    im = sky(w, h, (176, 200, 192), (240, 222, 186), (252, 238, 208))
    d = ImageDraw.Draw(im, "RGBA")
    sun(d, int(w * 0.16), int(h * 0.22), 62, (252, 216, 146))
    rnd = random.Random(103)
    for layer, (base, cmin, cmax) in enumerate([(0.78, (150, 172, 158), (176, 194, 176)),
                                                (0.92, (88, 124, 108), (112, 148, 124))]):
        x = -20
        while x < w:
            bw = rnd.uniform(70, 150)
            bh = rnd.uniform(h * 0.22, h * 0.52) * (0.8 + layer * 0.3)
            c = lerp(cmin, cmax, rnd.random())
            d.rectangle([x, h * base - bh, x + bw, h * base], fill=c)
            if rnd.random() < 0.4:  # قبة
                d.pieslice([x + bw * 0.15, h * base - bh - bw * 0.42,
                            x + bw * 0.85, h * base - bh + bw * 0.28],
                           180, 360, fill=lerp(c, TEAL, 0.35))
            for wy in range(int(h * base - bh + 22), int(h * base - 26), 34):
                for wx in range(int(x + 14), int(x + bw - 16), 30):
                    if rnd.random() < 0.75:
                        lit = rnd.random() < 0.3
                        d.rectangle([wx, wy, wx + 13, wy + 18],
                                    fill=(250, 224, 160) if lit else lerp(c, (240, 246, 238), 0.55))
            x += bw + rnd.uniform(6, 26)
    d.rectangle([0, int(h * 0.92), w, h], fill=(52, 96, 82))
    for x in range(30, w, 90):
        palm(d, x, h - 6, 120)
    birds(d, w, h, 107, n=12)
    save(grain(im, 6, 109), "gallery-city.jpg")


def garden():
    w, h = 1200, 900
    im = sky(w, h, (170, 208, 190), (232, 238, 206), (250, 242, 214))
    d = ImageDraw.Draw(im, "RGBA")
    sun(d, int(w * 0.86), int(h * 0.18), 54)
    ridge(d, w, int(h * 0.52), 90, (128, 172, 140), 113, 0.8)
    d.rectangle([0, int(h * 0.52), w, h], fill=(86, 150, 104))
    # ممر منحني
    pts = [(w * 0.46 + math.sin(t * 2.4) * 90, h * (0.54 + t * 0.46)) for t in
           [i / 40 for i in range(41)]]
    for i, (x, y) in enumerate(pts):
        r = 14 + i * 2.6
        d.ellipse([x - r, y - r * 0.4, x + r, y + r * 0.4], fill=(232, 216, 182))
    rnd = random.Random(127)
    for _ in range(900):  # زهور وعشب
        x, y = rnd.uniform(0, w), rnd.uniform(h * 0.54, h)
        c = rnd.choice([(246, 240, 220), (238, 196, 150), (196, 120, 96),
                        (120, 180, 128), (70, 140, 96)])
        r = rnd.uniform(3, 8) * (0.5 + (y / h))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    for x, y, s in [(140, 620, 260), (1040, 640, 290), (880, 560, 190)]:
        d.line([(x, y), (x, y - s * 0.55)], fill=(92, 66, 44), width=14)
        for dx, dy, r in [(0, -s * 0.72, s * 0.34), (-s * 0.24, -s * 0.56, s * 0.26),
                          (s * 0.24, -s * 0.56, s * 0.26)]:
            d.ellipse([x + dx - r, y + dy - r, x + dx + r, y + dy + r],
                      fill=(52, 122, 84))
        for _ in range(70):
            a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, s * 0.36)
            lx, ly = x + math.cos(a) * rr, y - s * 0.66 + math.sin(a) * rr * 0.8
            d.ellipse([lx - 6, ly - 6, lx + 6, ly + 6],
                      fill=rnd.choice([(74, 150, 104), (110, 178, 128), (240, 220, 170)]))
    birds(d, w, h, 131, n=9)
    save(grain(im, 6, 137), "gallery-garden.jpg")


def night():
    w, h = 1200, 900
    im = sky(w, h, (18, 42, 52), (32, 74, 80), (64, 110, 104))
    d = ImageDraw.Draw(im, "RGBA")
    rnd = random.Random(139)
    for _ in range(700):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h * 0.66)
        r = rnd.choice([1.4, 1.8, 2.4, 3.2])
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=lerp((200, 226, 220), (255, 250, 230), rnd.random()))
    # هلال
    d.ellipse([w * 0.76, h * 0.10, w * 0.76 + 130, h * 0.10 + 130], fill=(250, 240, 206))
    d.ellipse([w * 0.76 + 44, h * 0.10 - 18, w * 0.76 + 164, h * 0.10 + 112],
              fill=(24, 52, 62))
    ridge(d, w, int(h * 0.74), 150, (26, 66, 66), 149, 0.2)
    ridge(d, w, int(h * 0.86), 110, (18, 50, 50), 151, 1.4)
    # خيمة وضوء دافئ ونار صغيرة
    tx, ty = int(w * 0.34), int(h * 0.88)
    d.polygon([(tx - 150, ty), (tx, ty - 170), (tx + 150, ty)], fill=(222, 196, 152))
    d.polygon([(tx - 46, ty), (tx, ty - 104), (tx + 46, ty)], fill=(120, 84, 48))
    d.ellipse([tx + 190, ty - 46, tx + 250, ty], fill=(240, 160, 80))
    d.ellipse([tx + 204, ty - 70, tx + 236, ty - 8], fill=(252, 206, 120))
    for i in range(40):
        x, y = tx + 220 + rnd.uniform(-70, 70), ty - rnd.uniform(30, 150)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(252, 220, 160))
    save(grain(im, 5, 157), "gallery-night.jpg")


def cover():
    w, h = 1600, 800
    im = sky(w, h, (37, 107, 87), (52, 128, 110), (23, 77, 71))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(26):  # خطوط كنتور موجية
        y0 = 30 + i * 30
        pts = [(x, y0 + math.sin(x / 170 + i * 0.55) * 34) for x in range(0, w + 30, 30)]
        d.line(pts, fill=lerp((140, 196, 172), (240, 230, 196), i / 26), width=3)
    rnd = random.Random(163)
    for _ in range(260):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(2, 6)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(248, 243, 231))
    sun(d, int(w * 0.82), int(h * 0.30), 66, (250, 228, 172))
    save(grain(im, 6, 167), "profile-cover.jpg")


def icon(name, draw_fn, bg=SAGE):
    s = 512
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([26, 26, s - 26, s - 26], fill=bg + (255,))
    d.ellipse([26, 26, s - 26, s - 26], outline=(255, 255, 255, 90), width=6)
    draw_fn(d, s)
    path = os.path.join(ICO, name)
    im.save(path)
    print(name, im.size, os.path.getsize(path))


def star_pts(cx, cy, r, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def icons():
    white = (255, 255, 255, 255)
    icon("icon-star.png", lambda d, s: d.polygon(star_pts(s / 2, s / 2, 150), fill=white))
    icon("icon-sun.png", lambda d, s: (
        d.ellipse([s / 2 - 92, s / 2 - 92, s / 2 + 92, s / 2 + 92], fill=(250, 224, 160, 255)),
        [d.line([(s / 2 + math.cos(a) * 122, s / 2 + math.sin(a) * 122),
                 (s / 2 + math.cos(a) * 168, s / 2 + math.sin(a) * 168)],
                fill=(250, 224, 160, 255), width=26)
         for a in [i * math.pi / 4 for i in range(8)]]), bg=TEAL)

    def wave(d, s):
        for k, yy in enumerate([0.38, 0.54, 0.70]):
            pts = [(x, s * yy + math.sin(x / 58 + k) * 26) for x in range(96, s - 80, 12)]
            d.line(pts, fill=white if k == 1 else (190, 224, 206, 255), width=30)
    icon("icon-wave.png", wave)

    def leaf(d, s):
        d.pieslice([120, 96, 430, 430], 90, 270, fill=white)
        d.pieslice([120, 96, 430, 430], 270, 90, fill=(190, 224, 206, 255))
        d.line([(150, 396), (392, 140)], fill=SAGE + (255,), width=16)
    icon("icon-leaf.png", leaf)

    def mountain(d, s):
        d.polygon([(96, 392), (226, 168), (316, 300), (368, 216), (432, 392)], fill=white)
        d.polygon([(196, 214), (226, 168), (258, 216), (238, 204), (224, 220), (210, 202)],
                  fill=SAGE + (255,))
    icon("icon-mountain.png", mountain, bg=TEAL)

    def compass(d, s):
        d.ellipse([106, 106, s - 106, s - 106], outline=white, width=22)
        d.polygon([(s / 2, 140), (s / 2 + 44, s / 2), (s / 2, s - 140),
                   (s / 2 - 44, s / 2)], fill=white)
        d.ellipse([s / 2 - 22, s / 2 - 22, s / 2 + 22, s / 2 + 22], fill=GOLD + (255,))
    icon("icon-compass.png", compass)

    # أيقونة التطبيق: مربع مدور متدرج وورقة وموجة
    s = 512
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(s):
        c = lerp(SAGE_L, TEAL, y / s)
        d.line([(0, y), (s, y)], fill=c + (255,))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([8, 8, s - 8, s - 8], 118, fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im)
    d.polygon(star_pts(256, 216, 118), fill=(250, 240, 206, 255))
    for k, yy in enumerate([356, 404]):
        pts = [(x, yy + math.sin(x / 52 + k) * 18) for x in range(92, s - 80, 10)]
        d.line(pts, fill=(255, 255, 255, 235) if k == 0 else (190, 224, 206, 220), width=24)
    im.save(os.path.join(ICO, "app-icon.png"))
    print("app-icon.png", im.size, os.path.getsize(os.path.join(ICO, "app-icon.png")))


if __name__ == "__main__":
    hero(); coast(); dunes(); mountain(); city(); garden(); night(); cover(); icons()
