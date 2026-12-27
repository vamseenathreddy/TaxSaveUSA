#!/usr/bin/env python3
"""Speak each scene of an animation spec with Kokoro (free, open model): <out>/<i>.wav and <i>.json
(word timings). Phrases are spoken one by one, so captions stay locked to the voice.
Model files (KOKORO_DIR): kokoro-v1.0.onnx and voices-v1.0.bin from the kokoro-onnx releases."""
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro


def trim(a, rate):
    loud = np.flatnonzero(np.abs(a) > 0.008)
    return a[max(0, loud[0] - rate // 50): loud[-1] + rate // 20] if len(loud) else a


def run(spec_path, out):
    spec = json.loads(Path(spec_path).read_text())
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    home = Path(os.environ.get("KOKORO_DIR", "models"))
    tts = Kokoro(str(home / "kokoro-v1.0.onnx"), str(home / "voices-v1.0.bin"))
    for i, scene in enumerate(spec["scenes"]):
        parts, words, at, rate = [], [], 0.0, 24000
        for phrase in filter(None, re.split(r"(?<=[.?!,])\s+", scene["say"].strip())):
            spoken = phrase
            for shown, said in spec.get("speak", {}).items():
                spoken = spoken.replace(shown, said)
            audio, rate = tts.create(spoken, voice=spec["voice"], speed=1.0, lang="en-us")
            audio = trim(audio, rate)
            dur = len(audio) / rate
            toks = phrase.split()
            total = sum(len(w) + 1 for w in toks)
            t = at
            for w in toks:
                d = dur * (len(w) + 1) / total
                words.append([t, d, w])
                t += d
            gap = 0.16 if phrase[-1] in ".?!" else 0.05
            parts += [audio, np.zeros(int(gap * rate), np.float32)]
            at += dur + int(gap * rate) / rate
        sf.write(out / f"{i}.wav", np.concatenate(parts), rate)
        (out / f"{i}.json").write_text(json.dumps(words))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
