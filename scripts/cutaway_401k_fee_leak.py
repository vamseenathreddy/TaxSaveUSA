#!/usr/bin/env python3
"""Cutaway explainer: 401(k) fees as two leaking tanks. Same voice folder as animate.py.

    PYTHONPATH=scripts python3 scripts/cutaway_401k_fee_leak.py SPEC VOICE_DIR --out film.mp4 [--engine DIR]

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
    steel, grey = rgb(48, 156, 160), rgb(140, 148, 160)
    for cx in (-1.17, 1.17):  # two glass tanks, the front open
        s.add(box((cx, -2.55, -0.72), (2.0, 2.5, 0.1)), rgb(42, 70, 82))
        for y in (-1.28, -3.84):
            s.add(tube([(cx - 1.0, y, 0.1), (cx + 1.0, y, 0.1)], [0.09, 0.09]), steel)
        for x in (cx - 1.0, cx + 1.0):
            s.add(tube([(x, -1.28, 0.1), (x, -3.84, 0.1)], [0.09, 0.09]), steel)
    s.add(tube([(-1.17, -3.84, 0.2), (-1.17, -4.35, 0.2)], [0.08, 0.08]), rgb(36, 176, 104))  # thin leak
    s.add(tube([(1.17, -3.84, 0.2), (1.17, -4.35, 0.2)], [0.22, 0.22]), rgb(214, 52, 52))  # wide leak
    return s


STILL = scenery().arrays()
LOW, HIGH = -3.76, -1.38


def liquid(levels, t) -> Soup:
    s = Soup()
    for n, (cx, level) in enumerate(zip((-1.17, 1.17), levels)):
        top = LOW + (HIGH - LOW) * level
        xs = np.linspace(cx - 0.93, cx + 0.93, 24)
        for i in range(len(xs) - 1):
            x = (xs[i] + xs[i + 1]) / 2
            b = top + 0.03 * math.sin(x * 5 + t * 3)
            w = xs[1] - xs[0] + 0.004
            s.add(box((x, (LOW + b) / 2, -0.25), (w, b - LOW, 0.6)), rgb(40, 150, 110), oid=900001 + n)
            s.add(box((x, b, -0.24), (w, 0.07, 0.62)), rgb(150, 245, 190), oid=900011 + n)
    return s


def drips(t, i) -> Soup:
    s = Soup()
    for cx, many, r, on, colour in ((-1.17, 2, 0.08, i >= 2, rgb(110, 240, 170)),
                                    (1.17, 6, 0.14, i >= 3, rgb(255, 90, 70))):
        if on and i < 6:
            for k in range(many):
                u = (t * 1.2 + k / many) % 1
                s.add(ball((cx, -4.4 - u * 0.75, 0.3), (r, r * 1.35, r), detail=(10, 8)), colour)
    return s


def state(i, u):
    grow = ease(u * 1.5)
    a = 25000 if i < 4 else 25000 + (227000 - 25000) * (grow if i == 4 else 1)
    b = 25000 if i < 4 else 25000 + (163000 - 25000) * (grow if i >= 5 else 0)
    if i == 4:
        b = None
    level = lambda v: 0.28 + 0.66 * (v - 25000) / 202000
    return a, b, (level(a), level(b if b is not None else 25000))


VIEW = [((0, -2.0, 0), 16.0), ((0, -2.5, 0), 13.5), ((-0.4, -2.9, 0), 13.0), ((0.4, -2.9, 0), 13.0),
        ((0, -2.4, 0), 13.5), ((0, -2.4, 0), 13.5), ((0, -2.0, 0), 16.0)]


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
    a, b, levels = state(i, u)
    eye, target = view(t, i, st)
    moving = [liquid(levels, t), drips(t, i)]
    cam = camera(eye, target, 40)
    img = renderer.render([m.arrays() for m in moving if m.items], cam, eye,
                          focus=(0, -1.6, 0), reach=7.0, look=LOOK, still=STILL)
    f = an.Frame(np.dstack([img, np.full((H, W), 255, np.uint8)]).copy())
    for cx, value, fee, colour in ((-1.17, a, "0.5% FEES", an.MINT), (1.17, b, "1.5% FEES", (255, 110, 90))):
        x, y, _ = project(cam, (cx, -2.35, 0.3))
        f.text(x, y, "?" if value is None else f"${value:,.0f}", 74, an.WHITE, an.ANTON, stroke=6)
        f.text(x, y + 70, fee, 40, colour, an.ANTON, stroke=5)
    head, big, colour = [
        ("SAME SAVINGS", "VERY DIFFERENT ENDING", an.GOLD),
        ("$25,000 EACH", "7% A YEAR (ASSUMED)", an.WHITE),
        ("A TINY LEAK", "0.5% IN FEES", an.MINT),
        ("A BIGGER LEAK", "1.5% IN FEES", (255, 110, 90)),
        ("AFTER 35 YEARS", "ABOUT $227,000", an.MINT),
        ("THE BIGGER LEAK", "28% LESS", (255, 110, 90)),
        ("CHECK YOUR", "401(k) FEES", an.GOLD),
    ][i]
    pop = 1.0 if i == 0 else 0.85 + 0.15 * ease(st / 0.25)
    an.box(f.cr, 60, 232, 890, 250, 40, (0.06, 0.07, 0.16), 0.80)
    f.text(505, 295, head, 60, an.WHITE, an.ANTON, maxw=830, stroke=3)
    f.text(505, 400, big, 108 * pop, colour, an.ANTON, maxw=840, stroke=6)
    an.draw_caption(f, scenes[i]["groups"], st)
    f.text(505, 1565, "U.S. Labor Dept. example. No new deposits. Returns not guaranteed.", 30, an.WHITE,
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
