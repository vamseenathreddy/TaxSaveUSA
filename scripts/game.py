#!/usr/bin/env python3
"""Money Mission: a game-style TaxSaveUSA Short (original city, player and HUD).  Same arguments as animate.py."""
import argparse, math, random, subprocess
from pathlib import Path

import numpy as np

import animate as an
from animate import W, H, FPS, ANTON, GOLD, MINT, WHITE, RED, BED, box, disc, line, coin, ease, pop

SKY = ((20, 16, 60), (120, 58, 130), (255, 140, 90))
DOORS = {"a": (200, "BANK", "CHECKING", (74, 158, 255)), "b": (540, "CARD", "PAY DEBT", (255, 99, 132)),
         "c": (880, "WORK", "401(k) MATCH", (64, 224, 160))}
rng = random.Random(7)
TOWERS = [(x, rng.randint(260, 620), rng.randint(120, 190), rng.random()) for x in range(-40, 2300, 175)]
STARS = [(rng.randint(0, W), rng.randint(0, 520), rng.random()) for _ in range(60)]


def city(cr, t, scroll):
    for k in range(40):
        u = k / 39
        a, b, v = (SKY[0], SKY[1], u / 0.6) if u < 0.6 else (SKY[1], SKY[2], (u - 0.6) / 0.4)
        box(cr, 0, k * 30, W, 31, 0, tuple(int(a[i] + (b[i] - a[i]) * v) for i in range(3)))
    for x, y, p in STARS:
        disc(cr, x, y, 2.5, WHITE, 0.35 + 0.35 * math.sin(t * 2 + p * 6))
    disc(cr, 900, 560, 110, (255, 214, 130), 0.9)
    for x, h, w, p in TOWERS:
        x = (x - scroll * 0.35) % 2300 - 200
        box(cr, x, 1160 - h, w, h, 8, (34, 24, 70))
        for wy in range(int(1190 - h), 1120, 56):
            for wx in range(int(x + 16), int(x + w - 30), 44):
                if (wx * 7 + wy * 13 + int(p * 99)) % 5 < 2:
                    box(cr, wx, wy, 22, 28, 3, (255, 210, 120), 0.75)
    box(cr, 0, 1160, W, 70, 0, (120, 112, 150))
    box(cr, 0, 1230, W, H - 1230, 0, (40, 38, 58))
    for k in range(-1, 8):
        box(cr, (k * 200 - scroll) % 1600 - 250, 1300, 110, 16, 8, GOLD, 0.9)


def hero(cr, x, y, t, moving, happy=False, k=1.0):
    cr.save(); cr.translate(x, y); cr.scale(k, k)
    s = math.sin(t * 11) if moving else 0.0
    bob = abs(math.sin(t * 11)) * 8 if moving else math.sin(t * 2.5) * 3
    disc(cr, 0, 6, 70, (0, 0, 0), 0.22)
    line(cr, [(-22, -110 - bob), (-22 + 40 * s, -12)], (40, 52, 92), 34)
    line(cr, [(22, -110 - bob), (22 - 40 * s, -12)], (52, 66, 112), 34)
    box(cr, -56, -250 - bob, 112, 150, 40, (255, 122, 48))
    box(cr, -6, -240 - bob, 12, 130, 5, WHITE, 0.8)
    if happy:
        line(cr, [(-48, -215 - bob), (-100, -300 - bob)], (255, 122, 48), 28)
        line(cr, [(48, -215 - bob), (100, -300 - bob)], (255, 122, 48), 28)
    else:
        line(cr, [(-48, -215 - bob), (-76 - 24 * s, -140 - bob)], (255, 122, 48), 28)
        line(cr, [(48, -215 - bob), (76 + 24 * s, -140 - bob)], (255, 122, 48), 28)
    disc(cr, 0, -315 - bob, 68, (236, 180, 140))
    box(cr, -72, -392 - bob, 144, 62, 30, (64, 224, 160)); box(cr, 20, -344 - bob, 80, 18, 9, (44, 190, 132))
    for dx in (-22, 22):
        disc(cr, dx, -316 - bob, 9, (30, 24, 30))
    an.col(cr, (120, 40, 44)); cr.set_line_width(8); cr.arc(0, -296 - bob, 24, 0.5, math.pi - 0.5); cr.stroke()
    cr.restore()


def shop(f, key, t, lit, dim):
    cr = f.cr
    x, name, sub, rgb = DOORS[key]
    k = 1.07 if lit else 1.0
    cr.save(); cr.translate(x, 1160); cr.scale(k, k)
    if lit:
        disc(cr, 0, -200, 230, rgb, 0.22 + 0.08 * math.sin(t * 8))
    box(cr, -145, -390, 290, 390, 22, (58, 46, 104))
    box(cr, -160, -420, 320, 105, 26, rgb)
    box(cr, -62, -200, 124, 200, 18, (20, 16, 40))
    box(cr, -120, -285, 80, 62, 10, (255, 214, 130), 0.85); box(cr, 40, -285, 80, 62, 10, (255, 214, 130), 0.85)
    disc(cr, 0, -505, 55, WHITE)
    cr.restore()
    f.text(x, 1160 - 367 * k, name, 68, (20, 16, 40), ANTON)
    f.text(x, 1160 - 505 * k, key.upper(), 82, rgb, ANTON)
    f.text(x, 1262, sub, 38, WHITE, ANTON, maxw=300, stroke=5)
    if dim:
        box(cr, x - 165, 590, 330, 570, 20, (10, 8, 30), 0.5)


def hud(f, cash, mission="MISSION: DON'T WASTE IT", stars=0):
    cr = f.cr
    box(cr, 40, 140, 560, 92, 22, (0, 0, 0), 0.55)
    f.text(320, 186, mission, 40, GOLD, ANTON, maxw=520)
    box(cr, 640, 140, 320, 92, 22, (0, 0, 0), 0.55)
    coin(cr, 692, 186, 30)
    f.text(946, 186, f"${cash:,.0f}", 58, MINT, ANTON, anchor="rm")
    for i in range(3):
        for k in range(10):
            r, ang = (30, 13)[k % 2], -math.pi / 2 + k * math.pi / 5
            (cr.move_to if k == 0 else cr.line_to)(70 + i * 68 + r * math.cos(ang), 280 + r * math.sin(ang))
        cr.close_path()
        an.col(cr, GOLD if i < stars else (150, 140, 170))
        cr.fill()


def banner(f, top, big, st, rgb=GOLD):
    g = pop(st / 0.3)
    f.text(540, 362, top, 70 * g, WHITE, ANTON, maxw=920, stroke=6)
    f.text(540, 478, big, 140 * g, rgb, ANTON, maxw=940, stroke=10)


def confetti(cr, t, st):
    r = random.Random(3)
    for i in range(70):
        x, v = r.randint(0, W), r.randint(420, 820)
        y = (st * v + r.randint(0, 900)) % 1300 + 200
        box(cr, x + 30 * math.sin(t * 4 + i), y, 16, 26, 4, (GOLD, MINT, (255, 99, 132), (74, 158, 255))[i % 4])


def frame(spec, scenes, t):
    i = max(k for k, s in enumerate(scenes) if s["start"] <= t + 1e-6)
    s, st = scenes[i], t - scenes[i]["start"]
    kind = s["kind"]
    f = an.Frame(np.zeros((H, W, 4), np.uint8))
    cr = f.cr
    if kind == "hook":
        city(cr, t, t * 420)
        hero(cr, 360, 1190, t, True, k=1.25)
        fall = ease(st / 0.7)
        y = 360 + 520 * fall + 12 * math.sin(t * 5)
        disc(cr, 770, y, 150, GOLD, 0.25)
        box(cr, 680, y - 70, 180, 170, 70, (52, 170, 110)); box(cr, 735, y - 110, 70, 60, 20, (52, 170, 110))
        f.text(770, y + 14, "$", 110, WHITE, ANTON)
        hud(f, 1000 * ease(st / 0.8))
        f.text(540, 500, "YOU GOT $1,000", 120 * (1.0 if t < 0.05 else pop(st / 0.3)), WHITE, ANTON, maxw=940, stroke=9)
        f.text(540, 650, "ONE MOVE DOUBLES IT", 92, GOLD, ANTON, maxw=940, stroke=8)
    elif kind in ("choose", "a", "b", "c"):
        city(cr, t, 0)
        for key in DOORS:
            shop(f, key, t, key == kind, kind != "choose" and key != kind)
        if kind == "choose":
            hud(f, 1000)
            banner(f, "YOU HAVE 3 SECONDS", "A, B or C?", st)
            left = s["dur"] - st
            if left < 2.6:
                n = min(3, max(1, int(left / 0.85) + 1))
                disc(cr, 540, 1440, 82, (0, 0, 0), 0.6); disc(cr, 540, 1440, 70, RED)
                f.text(540, 1440, str(n), 100, WHITE, ANTON)
        else:
            x = 540 + (DOORS[kind][0] - 540) * ease(st / 0.6)
            hero(cr, x, 1222, t, st < 0.6, happy=kind != "a" and st > 0.6, k=0.62)
            if kind == "a":
                hud(f, 1000, stars=0); banner(f, "MONEY FELL ASLEEP", "ABOUT $0", st, RED)
            elif kind == "b":
                hud(f, 1000 + 220 * ease(st / 2.0), stars=2); banner(f, "DEBT DAMAGE BLOCKED", "SAVE ~$220/YR", st, MINT)
            else:
                hud(f, 1000 + 1000 * ease(st / 1.8), stars=3); banner(f, "IF YOUR JOB MATCHES 100%", "$2,000", st, GOLD)
                confetti(cr, t, st)
    elif kind == "order":
        city(cr, t, t * 120)
        hud(f, 2000, "WINNING ORDER", 3)
        for n, (txt, rgb, at) in enumerate((("1  GET THE MATCH", MINT, 0.9), ("2  KILL CARD DEBT", (255, 99, 132), 2.2),
                                            ("3  CASH CUSHION", (74, 158, 255), 3.4))):
            if st >= at:
                y = 400 + n * 190
                g = pop((st - at) / 0.3)
                box(cr, 540 - 440 * g, y, 880 * g, 150, 36, (0, 0, 0), 0.65); box(cr, 540 - 440 * g, y, 24, 150, 10, rgb)
                f.text(540, y + 75, txt, 88 * g, rgb, ANTON, maxw=780)
        hero(cr, 540, 1250, t, True, k=0.8)
    else:
        city(cr, t, t * 300)
        hud(f, 2000, "MISSION COMPLETE", 3)
        banner(f, "DID YOU PICK RIGHT?", "COMMENT A, B, C", st)
        hero(cr, 540, 1150, t, False, happy=True, k=1.1)
        confetti(cr, t, st)
    if kind != "choose":
        an.draw_caption(f, s["groups"], st)
    f.text(500, 1560, "Education only, not financial advice. Match rules vary by employer.", 27, (230, 225, 240), maxw=900)
    box(cr, 0, 0, W * t / (scenes[-1]["start"] + scenes[-1]["dur"]), 12, 0, GOLD)
    return f.image()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("voice_dir"); ap.add_argument("--out"); ap.add_argument("--stills")
    ap.add_argument("--at", default="0")
    a = ap.parse_args()
    spec, scenes, total = an.load(a.spec, a.voice_dir)
    if a.stills:
        Path(a.stills).mkdir(parents=True, exist_ok=True)
        for k, t in enumerate(float(x) for x in a.at.split(",")):
            frame(spec, scenes, min(t, total - 0.04)).save(f"{a.stills}/{k}.jpg", quality=90)
    if a.out:
        wav = Path(a.out).with_suffix(".voice.raw")
        np.concatenate([s["audio"] for s in scenes]).tofile(wav)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(wav), "-stream_loop", "-1", "-i", str(BED),
            "-filter_complex", "[2:a]volume=0.10[m];[1:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", f"{total:.3f}", a.out], stdin=subprocess.PIPE)
        for k in range(int(round(total * FPS))):
            p.stdin.write(frame(spec, scenes, k / FPS).tobytes())
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg failed")
        wav.unlink()
    print(f"{total:.1f}s " + " ".join(f"{s['start']:.1f}" for s in scenes))


if __name__ == "__main__":
    main()
