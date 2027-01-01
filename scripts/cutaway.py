#!/usr/bin/env python3
"""Cutaway explainer: a credit card balance as an underground tank. Same voice folder as animate.py.

    PYTHONPATH=scripts python3 scripts/cutaway.py SPEC VOICE_DIR --out film.mp4 [--engine DIR]

The 3D rasterizer is mahanavi-spirituals' channels/stories/toon/engine.py (--engine is that repo's root).
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import animate as an

ap = argparse.ArgumentParser()
ap.add_argument("spec"); ap.add_argument("voice_dir"); ap.add_argument("--out"); ap.add_argument("--stills")
ap.add_argument("--at", default="0"); ap.add_argument("--engine", default="/home/claude/mahanavi-spirituals")
A = ap.parse_args()
sys.path[:0] = [A.engine, A.engine + "/src"]
from channels.stories.toon.engine import Renderer, Soup, ball, box, camera, capsule, project, rgb, tube, v3  # noqa: E402

W, H, FPS = 1080, 1920, 30
spec, scenes, total = an.load(A.spec, A.voice_dir)
START = [s["start"] for s in scenes]
rng = np.random.default_rng(7)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def scenery() -> Soup:
    s = Soup()
    soil, dark, deep = rgb(166, 92, 50), rgb(92, 48, 30), rgb(122, 66, 38)
    # the ground, cut open: around the pit, and the pit's back wall
    s.add(box((-4.4, -5.0, -0.6), (4.0, 10.0, 1.6)), soil)
    s.add(box((4.4, -5.0, -0.6), (4.0, 10.0, 1.6)), soil)
    s.add(box((0, -7.4, -0.6), (4.8, 5.6, 1.6)), deep)
    s.add(box((0, -2.3, -1.7), (4.8, 4.6, 0.6)), dark)
    s.add(box((0, -4.42, -0.5), (4.8, 0.4, 1.4)), rgb(214, 176, 112))  # sand bed
    for _ in range(420):  # stones in the soil
        x, y = rng.uniform(-6, 6), rng.uniform(-9.5, -0.3)
        if abs(x) < 2.5 and y > -4.6:
            continue
        s.add(ball((x, y, 0.2), v3(1, 0.7, 0.5) * rng.uniform(0.04, 0.13), detail=(8, 6)),
              rgb(*(188, 128, 82) if rng.random() < 0.6 else (110, 66, 44)))
    s.add(box((-4.4, 0.04, -1.2), (4.0, 0.14, 3.0)), rgb(104, 160, 62))
    s.add(box((4.4, 0.04, -1.2), (4.0, 0.14, 3.0)), rgb(104, 160, 62))
    s.add(box((0, -0.06, -1.5), (4.8, 0.14, 2.6)), rgb(176, 150, 112))
    # house
    s.add(box((-1.7, 0.75, -1.7), (1.6, 1.4, 1.0)), rgb(244, 232, 206))
    for i in range(6):
        s.add(box((-1.7, 1.52 + i * 0.13, -1.7), (1.9 - i * 0.3, 0.14, 1.2)), rgb(178, 62, 48))
    s.add(box((-1.9, 0.5, -1.18), (0.42, 0.85, 0.05)), rgb(120, 78, 48))
    s.add(box((-1.28, 0.85, -1.18), (0.42, 0.4, 0.05)), rgb(110, 190, 230))
    for x, z, k in ((-2.9, -2.4, 1.0), (2.9, -2.6, 1.2), (3.7, -1.6, 0.8), (-3.9, -1.5, 0.9)):
        s.add(capsule((x, 0, z), (x, 0.8 * k, z), 0.09), rgb(112, 76, 46))
        for dx, dy, r in ((0, 1.05, 0.46), (0.3, 0.85, 0.3), (-0.3, 0.9, 0.32)):
            s.add(ball((x + dx * k, dy * k, z), (r * k, r * k, r * k), detail=(12, 10)), rgb(70, 140, 60))
    # the tank: a dark back, steel rim and straps; the front is open so the inside shows
    s.add(box((0, -2.65, -0.75), (3.0, 2.5, 0.1)), rgb(42, 70, 82))
    for side in (-1, 1):
        s.add(ball((side * 1.5, -2.65, -0.74), (0.72, 1.25, 0.07), detail=(28, 20)), rgb(42, 70, 82))
    steel = rgb(48, 156, 160)
    for y in (-1.38, -3.92):
        s.add(tube([(-1.5, y, 0.1), (1.5, y, 0.1)], [0.1, 0.1]), steel)
    for side in (-1, 1):
        a = np.linspace(-math.pi / 2, math.pi / 2, 14)
        pts = [(side * (1.5 + 0.72 * math.cos(t)), -2.65 + 1.27 * math.sin(t), 0.1) for t in a]
        s.add(tube(pts, [0.1] * len(pts)), steel)
    for x in (-1.3, 1.3):
        s.add(box((x, -4.08, 0.0), (0.22, 0.34, 0.5)), rgb(130, 136, 146))
    # the interest pipe (red) from above, the payment drain (green) from below
    red, green, grey = rgb(214, 52, 52), rgb(36, 176, 104), rgb(140, 148, 160)
    s.add(tube([(1.0, 0.75, 0.2), (1.0, -1.38, 0.2)], [0.17, 0.17]), red)
    s.add(tube([(1.0, 0.75, 0.2), (2.35, 0.75, 0.2)], [0.17, 0.17]), red)
    s.add(box((2.5, 0.6, 0.1), (0.5, 1.1, 0.5)), grey)
    s.add(tube([(-1.0, -3.92, 0.2), (-1.0, -4.75, 0.2), (-3.2, -4.75, 0.2)], [0.17] * 3), green)
    return s


STILL = scenery().arrays()


def liquid(level, t) -> Soup:
    """the debt inside the tank, filled up to level (0 to 1), with a slow wave on top"""
    s = Soup()
    low, high = -3.82, -1.5
    top = low + (high - low) * level
    xs = np.linspace(-2.0, 2.0, 40)
    for i in range(len(xs) - 1):
        x = (xs[i] + xs[i + 1]) / 2
        over = max(0.0, abs(x) - 1.5)
        half = 1.17 * math.sqrt(max(0.0, 1 - (over / 0.64) ** 2))
        a, b = -2.65 - half, min(-2.65 + half, top + 0.035 * math.sin(x * 4 + t * 3))
        if b - a > 0.03:
            s.add(box((x, (a + b) / 2, -0.25), (xs[1] - xs[0] + 0.004, b - a, 0.6)), rgb(232, 74, 62), oid=900001)
            s.add(box((x, b, -0.24), (xs[1] - xs[0] + 0.004, 0.07, 0.62)), rgb(255, 168, 120), oid=900002)
    return s


def flows(t, i, st, level) -> Soup:
    s = Soup()
    surface = -3.82 + 2.32 * level
    if i >= 2 and i < 5:  # interest drops falling in
        for k in range(5):
            u = (t * 1.3 + k / 5) % 1
            y = -1.45 - u * (-1.45 - surface)
            s.add(ball((1.0, y, 0.3), (0.11, 0.15, 0.11), detail=(10, 8)), rgb(255, 90, 70))
    if 3 <= i < 6:  # what a payment really drains: a trickle at $100, a stream at $250
        many = 9 if i == 5 else 2
        speed = 1.6 if i == 5 else 0.6
        for k in range(many):
            u = (t * speed + k / many) % 1
            d = u * 2.6
            p = (-1.0, -3.95 - d, 0.42) if d < 0.8 else (-1.0 - (d - 0.8), -4.75, 0.42)
            s.add(ball(p, (0.13, 0.13, 0.13), detail=(10, 8)), rgb(90, 240, 150))
    return s


def level_at(i, u):
    if i < 5:
        return {0: 0.80 + 0.03 * math.sin(u * 6), 1: 0.80, 2: 0.80 + 0.07 * ease(u), 3: 0.87 - 0.09 * ease(u),
                4: 0.79}[i]
    return 0.79 * (1 - ease(u)) if i == 5 else 0.0


# camera: (target, distance) per scene, gliding between them
VIEW = [((0, -1.9, 0), 16.0), ((0, -2.3, 0), 13.0), ((0.25, -1.8, 0), 12.5), ((-0.3, -2.9, 0), 13.0),
        ((0, -2.1, 0), 14.5), ((-0.1, -2.6, 0), 13.0), ((0, -1.9, 0), 16.0)]


def view(t, i, st):
    (a, da), (b, db) = VIEW[max(0, i - 1)], VIEW[i]
    k = ease(st / 0.8) if i else 1.0
    target = v3(*a) * (1 - k) + v3(*b) * k
    dist = da * (1 - k) + db * k
    # the camera moves only between scenes and then stays put: a creeping camera made the edges shiver
    eye = target + v3(0, 1.3, dist)
    return eye, target


LOOK = {"top": rgb(70, 150, 232), "low": rgb(206, 236, 255), "fog": rgb(190, 220, 240), "fog_start": 30.0}
renderer = Renderer(ss=1.6)


def frame(t):
    i = max(k for k, s in enumerate(START) if s <= t + 1e-6)
    st = t - START[i]
    u = st / scenes[i]["dur"]
    level = level_at(i, u)
    eye, target = view(t, i, st)
    moving = [liquid(level, t), flows(t, i, st, level)]
    img = renderer.render([m.arrays() for m in moving if m.items], camera(eye, target, 40), eye,
                          focus=(0, -1.6, 0), reach=7.0, look=LOOK, still=STILL)
    f = an.Frame(np.dstack([img, np.full((H, W), 255, np.uint8)]).copy())
    owed = [5000, 5000, 5000 + 92 * ease(u), 5092 - 100 * ease(u), 4992, 5000 * (1 - ease(u)), 0][i]
    x, y, _ = project(camera(eye, target, 40), (0, -2.35, 0.3))
    f.text(x, y, f"${owed:,.0f}", 130, an.WHITE, an.ANTON, stroke=8)
    f.text(x, y + 100, "PAID OFF" if i == 6 else "YOU OWE", 52, an.MINT if i == 6 else an.GOLD, an.ANTON, stroke=5)
    head, big, colour = [
        ("CREDIT CARD DEBT", "WHY WON'T IT SHRINK?", an.GOLD),
        ("THE TANK = YOUR BALANCE", "$5,000  AT  22% APR", an.WHITE),
        ("INTEREST POURS IN", "+$92 A MONTH", (255, 110, 90)),
        ("YOU PAY $100", "ONLY $8 DRAINS", an.GOLD),
        ("STICK WITH $100", f"{int(11 * ease(st / 1.6)) or 1}+ YEARS", (255, 110, 90)),
        ("PAY $250 INSTEAD", "EMPTY IN ABOUT 2 YEARS", an.MINT),
        ("PAY MORE THAN", "THE MINIMUM", an.MINT),
    ][i]
    pop = 1.0 if i == 0 else 0.85 + 0.15 * ease(st / 0.25)
    an.box(f.cr, 60, 232, 890, 250, 40, (0.06, 0.07, 0.16), 0.80)
    f.text(505, 295, head, 60, an.WHITE, an.ANTON, maxw=830, stroke=3)
    f.text(505, 400, big, 108 * pop, colour, an.ANTON, maxw=840, stroke=6)
    an.draw_caption(f, scenes[i]["groups"], st)
    f.text(505, 1565, "Example: 22% APR, fixed payment, no new charges. Education only.", 30, an.WHITE,
           maxw=860, stroke=3)
    return f.image()


if A.stills:
    Path(A.stills).mkdir(parents=True, exist_ok=True)
    for k, t in enumerate(float(x) for x in A.at.split(",")):
        frame(min(t, total - 0.04)).save(f"{A.stills}/{k}.jpg", quality=90)
if A.out:
    wav = Path(A.out).with_suffix(".voice.raw")
    np.concatenate([s["audio"] for s in scenes]).tofile(wav)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(wav), "-stream_loop", "-1", "-i", str(an.BED),
        "-filter_complex", "[2:a]volume=0.10[m];[1:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", f"{total:.3f}", A.out], stdin=subprocess.PIPE)
    for k in range(int(round(total * FPS))):
        p.stdin.write(frame(k / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    wav.unlink()
print(f"{total:.1f}s " + " ".join(f"{s:.1f}" for s in START))
