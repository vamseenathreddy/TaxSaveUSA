#!/usr/bin/env python3
"""Speak each scene of an animation spec (edge-tts): <out>/<i>.mp3 and <i>.json (word timings)."""
import asyncio
import json
import sys
from pathlib import Path

import edge_tts


async def speak(text, voice, rate, mp3):
    words = []
    for attempt in range(4):
        try:
            words = []
            com = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
            with open(mp3, "wb") as f:
                async for chunk in com.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        words.append([chunk["offset"] / 1e7, chunk["duration"] / 1e7, chunk["text"]])
            if words:
                return words
        except Exception as exc:  # the free service drops a request now and then
            print(f"retry {attempt}: {exc}", file=sys.stderr)
        await asyncio.sleep(3 * (attempt + 1))
    raise SystemExit("voice service gave no audio")


def run(spec_path, out):
    spec = json.loads(Path(spec_path).read_text())
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for i, scene in enumerate(spec["scenes"]):
        words = asyncio.run(speak(scene["say"], spec["voice"], spec.get("rate", "+0%"), out / f"{i}.mp3"))
        (out / f"{i}.json").write_text(json.dumps(words))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
