#!/usr/bin/env python3
"""Animated TaxSaveUSA Short: a talking presenter, a moving picture per scene and captions
timed to the voice.  animate.py SPEC VOICE_DIR --out x.mp4 [--stills DIR --at 1,9]"""
import argparse
import json
import math
import random
import subprocess
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
ANTON = str(ROOT / "assets/fonts/Anton-Regular.ttf")
BLACK = str(ROOT / "assets/fonts/ArchivoBlack-Regular.ttf")
BED = ROOT / "assets/audio/beds/calm.mp3"
GOLD, MINT, WHITE, RED, NAVY = (255, 199, 44), (64, 224, 160), (255, 255, 255), (255, 99, 99), (10, 22, 48)
THEMES = [((9, 24, 60), (22, 78, 120)), ((30, 14, 66), (86, 44, 128)), ((4, 46, 46), (12, 108, 88)),
          ((52, 16, 30), (120, 44, 60))]
FONTS = {}


def font(path, size):
    if (path, size) not in FONTS:
        FONTS[path, size] = ImageFont.truetype(path, size)
    return FONTS[path, size]


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def pop(x):
    x = min(1.0, max(0.0, x))
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def col(cr, rgb, a=1.0):
    cr.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, a)


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def disc(cr, x, y, r, rgb, a=1.0):
    col(cr, rgb, a)
    cr.arc(x, y, r, 0, 2 * math.pi)
    cr.fill()


def box(cr, x, y, w, h, r, rgb, a=1.0):
    col(cr, rgb, a)
    rrect(cr, x, y, w, h, r)
    cr.fill()


def line(cr, pts, rgb, width, a=1.0):
    col(cr, rgb, a)
    cr.set_line_width(width)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.stroke()


def coin(cr, x, y, r, spin=1.0):
    cr.save()
    cr.translate(x, y)
    cr.scale(max(0.12, abs(spin)), 1)
    disc(cr, 0, 0, r, (196, 138, 10))
    disc(cr, 0, -3, r * 0.92, GOLD)
    disc(cr, 0, -3, r * 0.66, (255, 222, 110))
    line(cr, [(0, -r * 0.45), (0, r * 0.34)], (176, 122, 6), r * 0.13)
    col(cr, (176, 122, 6))
    cr.set_line_width(r * 0.13)
    cr.arc_negative(0, -r * 0.2, r * 0.22, -0.3, math.pi / 2)
    cr.arc(0, r * 0.1, r * 0.22, -math.pi / 2, math.pi - 0.3)
    cr.stroke()
    cr.restore()


class Frame:
    """One frame: cairo shapes first, then words drawn with Pillow."""

    def __init__(self, bg):
        self.buf = bg.copy()
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H, data=memoryview(self.buf).cast('B'), stride=W * 4)
        self.cr = cairo.Context(self.surface)
        self.words = []

    def text(self, x, y, s, size, rgb=WHITE, path=BLACK, maxw=None, stroke=0, anchor="mm"):
        self.words.append((x, y, s, size, rgb, path, maxw, stroke, anchor))

    def image(self):
        self.surface.flush()
        img = Image.fromarray(self.buf[:, :, [2, 1, 0]])
        d = ImageDraw.Draw(img)
        for x, y, s, size, rgb, path, maxw, stroke, anchor in self.words:
            if size < 8:
                continue
            f = font(path, int(size))
            if maxw and f.getlength(s) > maxw:
                f = font(path, int(size * maxw / f.getlength(s)))
            d.text((x, y), s, font=f, fill=rgb, anchor=anchor, stroke_width=stroke, stroke_fill=NAVY)
        return img


def background(theme):
    top, bottom = (np.array(c, np.float32) for c in THEMES[theme % len(THEMES)])
    k = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    rows = top * (1 - k) + bottom * k
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.clip(1 - np.hypot(xx - 540, yy - 930) / 820, 0, 1) ** 2 * 46
    rgb = np.clip(rows[:, None, :] + glow[..., None], 0, 255).astype(np.uint8)
    out = np.full((H, W, 4), 255, np.uint8)
    out[..., :3] = rgb[..., ::-1]
    return out


RNG = random.Random(7)
MOTES = [(RNG.random() * W, RNG.random() * H, RNG.uniform(16, 44), RNG.uniform(30, 90), RNG.random() * 6) for _ in range(16)]


def motes(cr, t):
    for x, y, r, v, ph in MOTES:
        yy = (y - v * t) % (H + 100) - 50
        coin_x = x + 24 * math.sin(t + ph)
        col(cr, GOLD, 0.10)
        cr.arc(coin_x, yy, r, 0, 2 * math.pi)
        cr.fill()


def presenter(f, t, level, female, point):
    cr = f.cr
    x, y = 215, 1000 + 6 * math.sin(t * 2.2)
    skin, hair = (236, 180, 140), (52, 30, 24) if female else (38, 28, 24)
    shirt = (233, 92, 120) if female else (48, 126, 214)
    disc(cr, x, 1228, 120, (0, 0, 0), 0.18) if False else None
    if female:
        box(cr, x - 108, y - 118, 216, 250, 100, hair)
    box(cr, x - 125, y + 98, 250, 165, 78, shirt)
    box(cr, x - 26, y + 62, 52, 62, 20, (222, 164, 126))
    col(cr, WHITE)
    cr.move_to(x - 40, y + 100)
    cr.line_to(x, y + 148)
    cr.line_to(x + 40, y + 100)
    cr.fill()
    disc(cr, x - 92, y, 18, skin)
    disc(cr, x + 92, y, 18, skin)
    disc(cr, x, y - 6, 93, skin)
    col(cr, hair)
    cr.arc(x, y - 12, 97, math.pi * 1.02, math.pi * 1.98)
    cr.curve_to(x + 40, y - 54, x - 30, y - 50, x - 94, y - 18)
    cr.fill()
    blink = 0.12 if (t % 3.4) < 0.13 else 1.0
    for dx in (-33, 33):
        cr.save()
        cr.translate(x + dx, y - 8)
        cr.scale(1, blink)
        disc(cr, 0, 0, 16, WHITE)
        disc(cr, 3 if point else 0, 1, 9, (30, 24, 30))
        disc(cr, 6, -3, 3, WHITE)
        cr.restore()
        line(cr, [(x + dx - 17, y - 34 - 3 * level), (x + dx + 17, y - 37 - 3 * level)], hair, 8)
    disc(cr, x - 56, y + 24, 14, (240, 120, 120), 0.35)
    disc(cr, x + 56, y + 24, 14, (240, 120, 120), 0.35)
    if level > 0.08:
        cr.save()
        cr.translate(x, y + 42)
        cr.scale(1, 0.25 + 0.75 * level)
        disc(cr, 0, 0, 26, (112, 34, 44))
        disc(cr, 0, 13, 14, (232, 110, 120))
        cr.restore()
    else:
        col(cr, (150, 60, 60))
        cr.set_line_width(8)
        cr.arc(x, y + 24, 28, 0.6, math.pi - 0.6)
        cr.stroke()
    lift = 18 * math.sin(t * 3)
    line(cr, [(x + 95, y + 165), (x + 150, y + 175), (x + 190, y + 92 - lift)], shirt, 46)
    disc(cr, x + 194, y + 80 - lift, 27, skin)


# ---- pictures: each draws inside x 440..920, y 740..1230; t = seconds into the scene ----
def art_hook(f, t, dur):
    cr = f.cr
    box(cr, 520, 930, 330, 290, 70, (255, 255, 255), 0.16)
    level = ease(t / max(1.5, dur * 0.8))
    for row in range(int(level * 6) + 1):
        for k in range(4):
            coin(cr, 565 + k * 80 + (row % 2) * 14, 1180 - row * 44, 34)
    box(cr, 560, 895, 250, 40, 18, (220, 232, 255))
    for i in range(4):
        p = (t * 0.9 + i / 4) % 1
        coin(cr, 610 + i * 50, 740 + 170 * p * p, 34, math.cos(t * 5 + i))


def art_limit(f, t, dur):
    cr = f.cr
    for i, (year, val, hgt, c) in enumerate((("2026", "$24,500", 250, (150, 170, 210)), ("2027", "$25,500", 340, MINT))):
        g = ease((t - 0.3 - i * 0.9) / 1.0)
        x = 480 + i * 230
        h = max(2, hgt * g)
        box(cr, x, 1170 - h, 180, h, 24, c)
        f.text(x + 90, 1170 - h - 36, val, 54 * g, WHITE, maxw=200)
        f.text(x + 90, 1212, year, 50, WHITE)
    g = ease((t - 2.2) / 0.5)
    if g > 0:
        line(cr, [(700, 830), (890, 830)], GOLD, 0.1)
        f.text(570, 790, "+$1,000", 76 * pop((t - 2.2) / 0.5), GOLD, ANTON, stroke=5)


def art_grow(f, t, dur):
    cr = f.cr
    box(cr, 450, 760, 470, 460, 36, (0, 0, 0), 0.25)
    g = ease((t - 0.6) / max(2.0, dur - 2.0))
    top = 1000 * (1.07 ** 30 - 1) / 0.07
    pts = []
    for i in range(int(g * 30) + 1):
        v = 1000 * (1.07 ** i - 1) / 0.07
        pts.append((485 + i * 13.3, 1150 - 270 * v / top))
    for i in range(0, 31, 3):
        v = 1000 * i
        h = max(4, 270 * v / top)
        if i <= g * 30:
            box(cr, 476 + i * 13.3, 1154 - h, 18, h, 6, (150, 170, 210), 0.75)
    if len(pts) > 1:
        line(cr, pts, MINT, 14)
        coin(cr, pts[-1][0], pts[-1][1], 30, math.cos(t * 6))
    value = 1000 * (1.07 ** (g * 30) - 1) / 0.07
    f.text(685, 815, f"${value:,.0f}" if g < 1 else "about $94,000", 62, GOLD, ANTON, maxw=420)
    f.text(685, 1190, f"year {int(round(g * 30))}  |  grey = what you put in", 30, WHITE, maxw=440)


def art_risk(f, t, dur):
    cr = f.cr
    box(cr, 450, 780, 470, 420, 36, (0, 0, 0), 0.25)
    pts = [(480 + i * 5, 1100 - i * 2.6 - 52 * math.sin(i * 0.23 - t * 2.4) - 24 * math.sin(i * 0.57 - t * 3.1))
           for i in range(int(2 + 80 * ease(t / 1.6)))]
    line(cr, pts, RED if math.cos(t * 2.4) < 0 else MINT, 14)
    disc(cr, *pts[-1], 22, WHITE)
    f.text(685, 835, "UP AND DOWN", 52, WHITE, ANTON)


def art_match(f, t, dur):
    cr = f.cr
    for i, (name, c) in enumerate((("YOU", (48, 126, 214)), ("EMPLOYER", MINT))):
        x = 560 + i * 240
        n = int(ease((t - 0.4 - i * 1.0) / 1.2) * 6)
        for k in range(n):
            coin(cr, x, 1110 - k * 38, 62, 1.0)
        box(cr, x - 105, 1150, 210, 68, 26, c)
        f.text(x, 1184, name, 36, NAVY, maxw=190)
    g = pop((t - 2.0) / 0.5) if t > 2.0 else 0
    if g:
        f.text(680, 810, "FREE MONEY", 70 * g, GOLD, ANTON, stroke=5)


def art_raise(f, t, dur):
    cr = f.cr
    g = pop(t / 0.6)
    box(cr, 690 - 170 * g, 760, 340 * g, 250 * g, 30, WHITE)
    box(cr, 690 - 170 * g, 760, 340 * g, 72 * g, 30, RED)
    f.text(690, 796, "JANUARY", 46 * g, WHITE)
    f.text(690, 924, "2027", 116 * g, NAVY, ANTON)
    k = ease((t - 1.4) / 1.0)
    box(cr, 480, 1100, 420, 34, 17, (255, 255, 255), 0.25)
    box(cr, 480, 1100, 210 + 70 * k, 34, 17, MINT)
    disc(cr, 690 + 70 * k, 1117, 36, GOLD)
    f.text(690, 1190, "5%" if k < 0.5 else "6%", 74, GOLD, ANTON)
    f.text(690, 1055, "your contribution (example)", 32, WHITE, maxw=420)


def art_funds(f, t, dur):
    cr = f.cr
    for i, (name, c, h) in enumerate((("HIGH FEE", RED, 150), ("LOW FEE", MINT, 280))):
        x = 560 + i * 240
        box(cr, x - 100, 850, 200, 320, 44, WHITE, 0.16)
        g = ease((t - 0.3) / 2.0)
        box(cr, x - 86, 1156 - h * g, 172, max(4, h * g), 30, GOLD)
        box(cr, x - 80, 822, 160, 34, 14, (220, 232, 255))
        box(cr, x - 105, 1190, 210, 58, 24, c)
        f.text(x, 1219, name, 34, NAVY, maxw=185)
    for k in range(3):
        p = (t * 1.1 + k / 3) % 1
        coin(cr, 450 + 30 * p, 1120 + 100 * p, 20, math.cos(t * 8 + k))
    f.text(680, 775, "same savings, different fees", 34, WHITE, maxw=440)


def art_end(f, t, dur):
    cr = f.cr
    rng = random.Random(3)
    for _ in range(36):
        x, y, v = 440 + rng.random() * 480, rng.random() * 500, 90 + rng.random() * 160
        box(cr, x, 740 + (y + v * t) % 500, 14, 22, 4, rng.choice([GOLD, MINT, RED, WHITE]), 0.8)
    swing = math.sin(t * 9) * 0.22 * max(0, 1 - ((t % 2.2) / 1.4))
    cr.save()
    cr.translate(690, 800)
    cr.rotate(swing)
    col(cr, GOLD)
    cr.move_to(-120, 190)
    cr.curve_to(-70, 160, -100, 20, 0, 20)
    cr.curve_to(100, 20, 70, 160, 120, 190)
    cr.fill()
    disc(cr, 0, 214, 28, GOLD)
    disc(cr, 0, 18, 18, GOLD)
    cr.restore()
    s = 1 + 0.05 * math.sin(t * 6)
    box(cr, 690 - 200 * s, 1090 - 55 * s, 400 * s, 110 * s, 55, (230, 33, 23))
    f.text(690, 1090, "SUBSCRIBE", 56 * s, WHITE)


# ---- picture library for any topic: s["art"] == "icon", with "icon", optional "label" and "mark" (ok|no) ----
def house(cr, x, y, k=1.0, roof=RED):
    box(cr, x - 130 * k, y - 40 * k, 260 * k, 200 * k, 14, (236, 240, 250))
    col(cr, roof)
    cr.move_to(x - 165 * k, y - 30 * k)
    cr.line_to(x, y - 175 * k)
    cr.line_to(x + 165 * k, y - 30 * k)
    cr.fill()
    box(cr, x - 32 * k, y + 60 * k, 64 * k, 100 * k, 10, (150, 100, 70))
    for dx in (-95, 45):
        box(cr, x + dx * k, y + 2 * k, 50 * k, 50 * k, 8, (120, 180, 240))


def person(cr, x, y, pose="stand", rgb=GOLD):
    if pose == "crawl":
        disc(cr, x + 70, y - 40, 30, rgb)
        line(cr, [(x - 50, y - 20), (x + 45, y - 30)], rgb, 44)
        line(cr, [(x - 50, y - 15), (x - 75, y + 40), (x - 120, y + 42)], rgb, 26)
        line(cr, [(x + 30, y - 20), (x + 55, y + 42)], rgb, 24)
    elif pose == "duck":
        disc(cr, x + 40, y - 45, 30, rgb)
        line(cr, [(x - 40, y - 5), (x + 25, y - 30)], rgb, 50)
        line(cr, [(x - 40, y), (x - 20, y + 45), (x - 80, y + 48)], rgb, 26)
        line(cr, [(x + 20, y - 20), (x + 55, y - 62), (x + 25, y - 76)], rgb, 20)
    else:
        disc(cr, x, y - 120, 32, rgb)
        line(cr, [(x, y - 80), (x, y)], rgb, 46)
        line(cr, [(x, y), (x - 34, y + 90)], rgb, 24)
        line(cr, [(x, y), (x + 34, y + 90)], rgb, 24)
        line(cr, [(x - 55, y - 20), (x, y - 65), (x + 55, y - 20)], rgb, 18)


def car(cr, x, y, rgb=RED):
    box(cr, x - 85, y - 75, 170, 80, 36, rgb)
    box(cr, x - 150, y - 20, 300, 80, 30, rgb)
    box(cr, x - 62, y - 62, 56, 42, 10, (190, 225, 255))
    box(cr, x + 8, y - 62, 56, 42, 10, (190, 225, 255))
    for dx in (-90, 90):
        disc(cr, x + dx, y + 62, 34, (30, 40, 66))
        disc(cr, x + dx, y + 62, 13, (200, 205, 220))


def water(cr, t, top, bottom=1220):
    for k, a in ((0, 0.85), (1, 0.6)):
        col(cr, (50, 140, 230), a)
        cr.move_to(450, bottom)
        for x in range(450, 921, 10):
            cr.line_to(x, top + 14 * k + 12 * math.sin(x * 0.03 - t * (4 + k)))
        cr.line_to(920, bottom)
        cr.fill()


def art_icon(f, t, dur, s):
    cr, name = f.cr, s["icon"]
    x, y = 690, 1000
    if name == "quake":
        j = 9 * math.sin(t * 34)
        house(cr, x + j, y)
        line(cr, [(470, 1185), (560, 1170), (610, 1200), (690, 1168), (760, 1202), (830, 1172), (905, 1188)], GOLD, 12)
    elif name == "table":
        j = 3 * math.sin(t * 30)
        box(cr, 490 + j, 890, 400, 44, 14, (176, 116, 70))
        for lx in (515, 835):
            box(cr, lx + j, 925, 30, 240, 10, (150, 98, 60))
        person(cr, 680, 1100, "duck")
    elif name == "door":
        box(cr, 580, 800, 220, 390, 14, (236, 240, 250))
        box(cr, 604, 824, 172, 366, 8, (150, 100, 70))
        disc(cr, 745, 1010, 13, GOLD)
    elif name == "outside":
        house(cr, 760, 1030, 0.75)
        person(cr, 530 + 50 * min(t, 1.5), 1070)
    elif name == "generator":
        house(cr, 530, 1060, 0.55)
        box(cr, 770, 1055, 140, 100, 18, (250, 150, 40))
        box(cr, 790, 1075, 60, 40, 8, (30, 40, 66))
        for i in range(4):
            p = (t * 0.7 + i / 4) % 1
            disc(cr, 900 - 30 * p, 1040 - 190 * p, 16 + 30 * p, (190, 196, 210), 0.65 * (1 - p))
        line(cr, [(625, 1190), (760, 1190)], GOLD, 10)
        for ex, d in ((625, 1), (760, -1)):
            line(cr, [(ex + 22 * d, 1170), (ex, 1190), (ex + 22 * d, 1210)], GOLD, 10)
    elif name == "heater":
        box(cr, x - 105, y - 110, 210, 280, 30, (236, 240, 250))
        for i in range(5):
            box(cr, x - 80, y - 80 + i * 44, 160, 22, 11, (250, 140, 40), 0.65 + 0.35 * math.sin(t * 5 + i))
        for dx in (-75, 45):
            box(cr, x + dx, y + 170, 30, 24, 8, (200, 205, 220))
        for side in (-1, 1):
            for i in range(3):
                p = (t * 0.8 + i / 3) % 1
                col(cr, GOLD, 1 - p)
                cr.set_line_width(12)
                cr.arc(x + side * (110 + 90 * p), y + 20, 45, -0.8 if side > 0 else math.pi - 0.8, 0.8 if side > 0 else math.pi + 0.8)
                cr.stroke()
    elif name == "cola_2027":
        g = pop(t / 0.6)
        box(cr, x - 170 * g, y - 190, 340 * g, 320 * g, 30, WHITE)
        box(cr, x - 170 * g, y - 190, 340 * g, 80 * g, 30, RED)
        f.text(x, y - 150, "JANUARY 2027", 40 * g, WHITE, maxw=320)
        f.text(x, y + 10, "+3.6%", 110 * g, NAVY, ANTON, maxw=320)
        coin(cr, x + 150, y + 150, 46, math.cos(t * 5))
    elif name == "detector":
        for i in range(3):
            p = (t * 0.9 + i / 3) % 1
            col(cr, GOLD, 1 - p)
            cr.set_line_width(12)
            cr.arc(x, y - 20, 120 + 110 * p, 0, 2 * math.pi)
            cr.stroke()
        disc(cr, x, y - 20, 140, (236, 240, 250))
        disc(cr, x, y - 20, 94, (206, 212, 228))
        disc(cr, x, y - 20, 24, RED if (t * 2.5) % 1 < 0.5 else (120, 40, 50))
    elif name in ("flood_walk", "flood_car"):
        rise = ease(t / 2.5)
        if name == "flood_walk":
            person(cr, x, 1090)
            water(cr, t, 1185 - 55 * rise)
        else:
            car(cr, x + 14 * math.sin(t * 1.8) * rise, 1050)
            water(cr, t, 1180 - 110 * rise)
    elif name == "turn":
        water(cr, t, 1150)
        car(cr, 760 - 120 * ease((t - 0.3) / 2.0), 1010, (64, 160, 224))
        col(cr, GOLD)
        cr.set_line_width(26)
        cr.arc(690, 865, 62, math.pi, 2.35 * math.pi)
        cr.stroke()
        line(cr, [(600, 850), (628, 885), (662, 858)], GOLD, 24)
    elif name == "smoke":
        for i in range(9):
            disc(cr, 470 + i * 55, 810 + 22 * math.sin(t * 2 + i), 70, (150, 156, 172), 0.72)
        person(cr, 660 + 40 * math.sin(t * 0.8), 1130, "crawl")
        line(cr, [(470, 1185), (910, 1185)], WHITE, 8)
    elif name == "stopwatch":
        k = min(1.0, t / max(2.0, dur - 0.8))
        box(cr, x - 30, 782, 60, 60, 12, (200, 206, 222))
        disc(cr, x, 1010, 190, (200, 206, 222))
        disc(cr, x, 1010, 164, WHITE)
        col(cr, RED, 0.8)
        cr.move_to(x, 1010)
        cr.arc(x, 1010, 150, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(0.001, k))
        cr.fill()
        secs = int(s.get("seconds", 120) * k)
        f.text(x, 1010, f"{secs // 60}:{secs % 60:02d}", 110, NAVY, ANTON)
    elif name == "exits":
        for i, dx in enumerate((-125, 125)):
            box(cr, x + dx - 90, 850, 180, 330, 14, (236, 240, 250))
            box(cr, x + dx - 70, 870, 140, 310, 8, (150, 100, 70) if i == 0 else (120, 180, 240))
            f.text(x + dx, 815, f"WAY {i + 1}", 62 * pop((t - i * 0.6) / 0.4), GOLD, ANTON, stroke=4)
    elif name == "phone":
        box(cr, x - 130, 790, 260, 420, 46, (30, 40, 66))
        box(cr, x - 112, 812, 224, 376, 26, (236, 240, 250))
        box(cr, x - 92, 860 + 8 * math.sin(t * 7), 184, 110, 22, RED)
        f.text(x, 915 + 8 * math.sin(t * 7), "ALERT", 50, WHITE)
    elif name == "health":
        box(cr, x - 170, 900, 340, 270, 70, WHITE, 0.16)
        for row in range(int(ease(t / 2.5) * 4) + 1):
            for k in range(4):
                coin(cr, x - 120 + k * 80, 1135 - row * 46, 34)
        disc(cr, x, 830, 74, WHITE)
        box(cr, x - 17, 782, 34, 96, 8, RED)
        box(cr, x - 48, 813, 96, 34, 8, RED)
    elif name == "hold":
        g = pop(t / 0.6)
        box(cr, x - 170 * g, 810, 340 * g, 330 * g, 30, WHITE)
        box(cr, x - 170 * g, 810, 340 * g, 84 * g, 30, MINT)
        f.text(x, 852, "HOLD", 52 * g, NAVY)
        f.text(x, 995, "1 YEAR", 110 * g, NAVY, ANTON, maxw=300)
        f.text(x, 1085, "+ 1 DAY", 66 * g, RED, ANTON)
    elif name == "rates":
        for i, (lab, hgt) in enumerate((("0%", 40), ("15%", 170), ("20%", 250))):
            g = ease((t - 0.3 - i * 0.6) / 0.8)
            bx = 480 + i * 150
            box(cr, bx, 1180 - max(4, hgt * g), 120, max(4, hgt * g), 18, (MINT, GOLD, RED)[i])
            f.text(bx + 60, 1140 - hgt * g, lab, 60 * g, WHITE, ANTON, stroke=4)
    elif name == "deduction_2027":
        g = pop(t / 0.6)
        box(cr, x - 150 * g, 800, 300 * g, 390 * g, 26, WHITE)
        box(cr, x - 150 * g, 800, 300 * g, 80 * g, 26, (48, 126, 214))
        f.text(x, 840, "TAX 2027", 46 * g, WHITE, maxw=270)
        for i in range(5):
            box(cr, x - 110, 920 + i * 52, 220 * ease((t - 0.4 - i * 0.2) / 0.6), 20, 10, (170, 180, 205))
        coin(cr, x + 150, 1160, 52, math.cos(t * 5))
    elif name == "pipe":
        box(cr, 450, 850, 380, 80, 20, (160, 170, 190))
        box(cr, 770, 850, 80, 190, 20, (160, 170, 190))
        box(cr, 750, 1025, 120, 36, 12, (200, 205, 220))
        box(cr, 580, 790, 100, 30, 12, RED)
        box(cr, 615, 805, 30, 55, 8, (200, 205, 220))
        for i in range(3):
            p = (t * 0.9 + i / 3) % 1
            disc(cr, 810, 1080 + 130 * p * p, 18, (70, 160, 240), 1 - 0.5 * p)
        for i, (fx, fy) in enumerate(((520, 1060), (640, 1140), (490, 1180))):
            for a in range(3):
                an = a * math.pi / 3 + t * 0.5 + i
                dx, dy = 38 * math.cos(an), 38 * math.sin(an)
                line(cr, [(fx - dx, fy - dy), (fx + dx, fy + dy)], WHITE, 8)
    elif name == "savings":
        box(cr, x - 190, 820, 380, 360, 70, WHITE, 0.16)
        for row in range(int(ease(t / 2.5) * 6) + 1):
            for k in range(4):
                coin(cr, x - 120 + k * 80 + (row % 2) * 12, 1135 - row * 46, 34)
    elif name == "snow_car":
        car(cr, x, 1060, (64, 160, 224))
        col(cr, WHITE)
        cr.move_to(450, 1220)
        for sx in range(450, 921, 10):
            cr.line_to(sx, 1130 - 14 * math.sin(sx * 0.025))
        cr.line_to(920, 1220)
        cr.fill()
        for i in range(30):
            p = (t * 0.22 + i * 0.137) % 1
            disc(cr, 455 + (i * 89) % 460 + 12 * math.sin(t * 2 + i), 760 + 430 * p, 5 + i % 4, WHITE, 0.9)
    elif name == "match_2027":
        for i, (who, amt, c, rows) in enumerate((("YOU", "$2,000", (48, 126, 214), 6), ("MATCH", "$1,000", MINT, 3))):
            bx = 560 + i * 240
            n = int(ease((t - 0.3 - i * 1.0) / 1.2) * rows)
            for k in range(n):
                coin(cr, bx, 1110 - k * 38, 62)
            box(cr, bx - 105, 1150, 210, 68, 26, c)
            f.text(bx, 1184, who, 40, NAVY, maxw=190)
            if n:
                f.text(bx, 1055 - (n - 1) * 38 - 25, amt, 60, WHITE, ANTON, stroke=4)
    elif name == "mileage_2027":
        box(cr, 450, 1150, 470, 56, 14, (70, 78, 100))
        for i in range(5):
            box(cr, 460 + (i * 100 - t * 160) % 430, 1173, 40, 10, 5, GOLD)
        car(cr, x, 1062 + 3 * math.sin(t * 9), (64, 160, 224))
        g = pop(t / 0.6)
        box(cr, x - 160 * g, 790, 320 * g, 140 * g, 30, WHITE)
        f.text(x, 790 + 70 * g, "IRS 2027", 56 * g, NAVY, ANTON, maxw=290)
    elif name == "fridge":
        box(cr, x - 140, 780, 280, 420, 34, (236, 240, 250))
        box(cr, x - 140, 930, 280, 10, 4, (160, 170, 190))
        for hy in (820, 965):
            box(cr, x + 85, hy, 18, 80, 9, (120, 130, 155))
        for fx, fy in ((x - 40, 855),):
            for a in range(3):
                an = a * math.pi / 3 + t * 0.5
                dx, dy = 42 * math.cos(an), 42 * math.sin(an)
                line(cr, [(fx - dx, fy - dy), (fx + dx, fy + dy)], (70, 160, 240), 10)
        disc(cr, x - 40, 1070, 60, (48, 126, 214))
        line(cr, [(x - 40, 1070), (x - 40, 1033)], WHITE, 10)
        an = t * 1.2 - math.pi / 2
        line(cr, [(x - 40, 1070), (x - 40 + 40 * math.cos(an), 1070 + 40 * math.sin(an))], WHITE, 10)
    elif name == "ira_2027":
        g = pop(t / 0.6)
        box(cr, x - 170 * g, 810, 340 * g, 340 * g, 30, WHITE)
        box(cr, x - 170 * g, 810, 340 * g, 84 * g, 30, RED)
        f.text(x, 852, "APRIL 2027", 48 * g, WHITE, maxw=310)
        f.text(x, 1010, "15", 170 * g, NAVY, ANTON)
        f.text(x, 1110, "IRA DEADLINE", 38 * g, NAVY, maxw=300)
        coin(cr, x + 160, 1160, 50, math.cos(t * 5))
    elif name == "debris":
        col(cr, (120, 92, 70))
        cr.move_to(450, 1200)
        for px, py in ((450, 820), (530, 790), (920, 1150), (920, 1200)):
            cr.line_to(px, py)
        cr.fill()
        for tx, ty in ((505, 800), (580, 838), (640, 890)):
            line(cr, [(tx, ty), (tx, ty - 75)], (40, 34, 34), 12)
            line(cr, [(tx, ty - 50), (tx + 22, ty - 72)], (40, 34, 34), 8)
        house(cr, 830, 1080, 0.45)
        for i in range(8):
            p = (t * 0.45 + i / 8) % 1
            disc(cr, 520 + 290 * p, 840 + 300 * p + 10 * math.sin(t * 9 + i), 22 + 20 * p, (96, 68, 48))
        for i in range(3):
            p = (t * 0.6 + i / 3) % 1
            disc(cr, 540 + 300 * p, 830 + 295 * p, 20, (150, 156, 172))
        for i in range(5):
            line(cr, [(470 + i * 95, 760 - 30 * (i % 2)), (450 + i * 95, 810 - 30 * (i % 2))], (70, 160, 240), 7)
    mark = s.get("mark")
    if mark and t > 0.5:
        g = pop((t - 0.5) / 0.4)
        disc(cr, 870, 800, 58 * g, (36, 190, 120) if mark == "ok" else (222, 52, 60))
        if mark == "ok":
            line(cr, [(845, 802), (864, 822), (897, 780)], WHITE, 16 * g)
        else:
            line(cr, [(846, 776), (894, 824)], WHITE, 16 * g)
            line(cr, [(894, 776), (846, 824)], WHITE, 16 * g)
    if s.get("label"):
        f.text(690, 1232, s["label"], 38, WHITE, maxw=440, stroke=3)


ART = {"hook": art_hook, "limit": art_limit, "grow": art_grow, "risk": art_risk, "match": art_match,
       "raise": art_raise, "funds": art_funds, "end": art_end}


def captions(words):
    """Short caption groups: (start, [(t, word), ...])."""
    groups, cur = [], []
    for start, dur, word in words:
        if cur and (len(cur) >= 5 or len(" ".join(w for _, w in cur) + word) > 28):
            groups.append(cur)
            cur = []
        cur.append((start, word))
    if cur:
        groups.append(cur)
    return groups


def draw_caption(f, groups, t):
    live = None
    for g in groups:
        if g[0][0] <= t + 0.05:
            live = g
    if not live:
        return
    cap = font(BLACK, 56)
    lines, cur = [], []
    for item in live:
        if cur and cap.getlength(" ".join(w for _, w in cur + [item])) > 780:
            lines.append(cur)
            cur = []
        cur.append(item)
    lines.append(cur)
    y0 = 1340
    box(f.cr, 70, y0 - 58, 860, 76 * len(lines) + 40, 36, (0, 0, 0), 0.45)
    for n, ln in enumerate(lines):
        x = 500 - cap.getlength(" ".join(w for _, w in ln)) / 2
        for i, (start, word) in enumerate(ln):
            after = [s for s, _ in live if s > start]
            now = start <= t + 0.05 and (not after or t + 0.05 < min(after))
            f.text(x, y0 + n * 76, word, 56, GOLD if now else WHITE, anchor="lm")
            x += cap.getlength(word + " ")


def pcm(path, rate=24000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16)


def load(spec_path, voice_dir):
    spec = json.loads(Path(spec_path).read_text())
    scenes, start = [], 0.0
    for i, s in enumerate(spec["scenes"]):
        words = json.loads((Path(voice_dir) / f"{i}.json").read_text())
        audio = pcm(next(p for p in (Path(voice_dir) / f"{i}.{e}" for e in ("flac", "wav")) if p.exists()))
        # cut the service's trailing silence so lines follow each other closely
        dur = words[-1][0] + words[-1][1] + 0.22 + (1.2 if i == len(spec["scenes"]) - 1 else 0)
        if (Path(voice_dir) / "continuous").exists():  # one recorded take: play it exactly as spoken
            dur = len(audio) / 24000 + (1.2 if i == len(spec["scenes"]) - 1 else 0)
        else:
            dur = round(dur * FPS) / FPS
        n = int(dur * 24000)
        audio = np.pad(audio[:n], (0, max(0, n - len(audio))))
        scenes.append(dict(s, start=start, dur=dur, audio=audio, groups=captions(words)))
        start += dur
    return spec, scenes, start


def frame(spec, scenes, bgs, t):
    i = max(k for k, s in enumerate(scenes) if s["start"] <= t + 1e-6)
    s, st = scenes[i], t - scenes[i]["start"]
    f = Frame(bgs[i % len(bgs)])
    cr = f.cr
    motes(cr, t)
    box(cr, 240, 150, 600, 86, 43, WHITE, 0.14)
    f.text(540, 193, "TAXSAVEUSA  |  2027", 40, GOLD)
    g = 1.0 if i == 0 else pop(st / 0.35)
    f.text(540, 476, s["head"], 84 * g, WHITE, ANTON, maxw=860, stroke=4)
    f.text(540, 634, s["big"], 190 * g, GOLD, ANTON, maxw=900, stroke=9)
    n = int(st * 24000)
    chunk = s["audio"][max(0, n - 500):n + 900].astype(np.float32)
    level = min(1.0, float(np.sqrt(np.mean(chunk ** 2))) / 5200) if len(chunk) else 0.0
    at = 2.6 if (i == 0 and t < 0.05) else st
    if s["art"] == "icon":
        art_icon(f, at, s["dur"], s)
    else:
        ART[s["art"]](f, at, s["dur"])
    presenter(f, t, level, spec["voice"].startswith(("af_", "bf_")), s["art"] != "end")
    draw_caption(f, s["groups"], st)
    f.text(500, 1538, spec.get("note", "Education only, not financial advice"), 28, (210, 220, 240))
    box(cr, 0, 0, W * t / (scenes[-1]["start"] + scenes[-1]["dur"]), 12, 0, GOLD)
    return f.image()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("voice_dir")
    ap.add_argument("--out")
    ap.add_argument("--stills")
    ap.add_argument("--at", default="0")
    a = ap.parse_args()
    spec, scenes, total = load(a.spec, a.voice_dir)
    theme = sum(map(ord, spec["slug"]))
    bgs = [background(theme), background(theme + 1)]
    if a.stills:
        Path(a.stills).mkdir(parents=True, exist_ok=True)
        for k, t in enumerate(float(x) for x in a.at.split(",")):
            frame(spec, scenes, bgs, min(t, total - 0.04)).save(f"{a.stills}/{k}.jpg", quality=90)
    if a.out:
        wav = Path(a.out).with_suffix(".voice.raw")
        np.concatenate([s["audio"] for s in scenes]).tofile(wav)
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
               "-i", "-", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(wav), "-stream_loop", "-1", "-i", str(BED),
               "-filter_complex", "[2:a]volume=0.10[m];[1:a][m]amix=inputs=2:duration=first:normalize=0,"
               "loudnorm=I=-15:TP=-1.5[a]", "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", f"{total:.3f}", a.out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for k in range(int(round(total * FPS))):
            p.stdin.write(frame(spec, scenes, bgs, k / FPS).tobytes())
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg failed")
        wav.unlink()
    print(f"{total:.1f}s " + " ".join(f"{s['start']:.1f}" for s in scenes))


if __name__ == "__main__":
    main()
