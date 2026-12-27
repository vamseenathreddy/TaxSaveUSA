#!/usr/bin/env python3
"""Cut one recorded take of a whole script into scenes, using its pauses: split_take.py SPEC take.wav OUT
writes <OUT>/<i>.wav and <i>.json (word timings), the same files tts_lines.py makes."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf


def spoken(text, spec):
    for shown, said in spec.get("speak", {}).items():
        text = text.replace(shown, said)
    return len(text)


def pauses(a, rate):
    hop = rate // 100
    rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
    quiet = rms < max(0.006, 0.04 * np.percentile(rms, 90))
    out, i = [], 0
    while i < len(quiet):
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        if j - i >= 8 and i > 0 and j < len(quiet):
            out.append((i / 100, j / 100))
        i = j + 1
    return out


def cut(gaps, start, end, sizes, reach):
    """len(sizes)-1 pauses between start and end, in order, near where the text lengths say they fall"""
    chosen, last = [], start
    total = sum(sizes)
    for k in range(len(sizes) - 1):
        want = last + (end - last) * sizes[k] / sum(sizes[k:])
        near = [g for g in gaps if g[0] > last + 0.3 and g[1] < end and abs((g[0] + g[1]) / 2 - want) < reach]
        g = max(near, key=lambda g: (g[1] - g[0]) * 3 - abs((g[0] + g[1]) / 2 - want) * 0.6) if near else (want, want)
        chosen.append(g)
        last = g[1]
    edges = [start] + [x for g in chosen for x in g] + [end]
    return [(edges[2 * i], edges[2 * i + 1]) for i in range(len(sizes))], chosen


def run(spec_path, take, out):
    spec = json.loads(Path(spec_path).read_text())
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    a, rate = sf.read(take, dtype="float32")
    loud = np.flatnonzero(np.abs(a) > 0.01)
    gaps = pauses(a, rate)
    spans, chosen = cut(gaps, loud[0] / rate, loud[-1] / rate, [spoken(s["say"], spec) for s in spec["scenes"]], 2.5)
    print("scene pauses:", [round(y - x, 2) for x, y in chosen])
    for i, (scene, (s0, s1)) in enumerate(zip(spec["scenes"], spans)):
        phrases = re.split(r"(?<=[.?!,])\s+", scene["say"].strip())
        inner, _ = cut(gaps, s0, s1, [spoken(p, spec) for p in phrases], 1.0)
        words = []
        for phrase, (p0, p1) in zip(phrases, inner):
            toks = phrase.split()
            weights = [spoken(w, spec) + 1 for w in toks]
            t = p0 - s0
            for w, n in zip(toks, weights):
                d = (p1 - p0) * n / sum(weights)
                words.append([round(t, 3), round(d, 3), w])
                t += d
        sf.write(out / f"{i}.wav", a[max(0, int((s0 - 0.03) * rate)):int((s1 + 0.2) * rate)], rate)
        (out / f"{i}.json").write_text(json.dumps(words))


if __name__ == "__main__":
    run(*sys.argv[1:4])
