#!/usr/bin/env python3
"""Daily animated Shorts: two a day, each at a random minute in a US-Eastern window.

  anim_publish.py decide [--force]   prints "<slug> <date> <slot>" when a video is due (stdlib only)
  anim_publish.py post <slug> <date> <slot>   renders content/anim/queue/<slug>, uploads it, records it

Each queue folder is posted once, in name order. An empty queue posts nothing: content is never repeated.
"""
import json
import random
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "content/anim/queue"
STATE = ROOT / "state/anim.json"
WINDOWS = ((12 * 60, 13 * 60), (15 * 60, 17 * 60))  # minutes after midnight, US Eastern: lunch, then afternoon


def state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"posted": []}


def waiting():
    done = {p["slug"] for p in state()["posted"]}
    return sorted(d.name for d in QUEUE.iterdir() if (d / "spec.json").exists() and d.name not in done)


CATCH_UP_FROM = "2026-12-30"  # never back-fill days before this fix
CATCH_UP_UNTIL = 8 * 60  # US Eastern


def decide(force):
    now = datetime.now(ZoneInfo("America/New_York"))
    day, minute = now.date().isoformat(), now.hour * 60 + now.minute
    posted = {(p["date"], p["slot"]) for p in state()["posted"]}
    due = [(day, slot) for slot, (a, b) in enumerate(WINDOWS)
           if force or minute >= random.Random(f"{day}-{slot}").randrange(a, b)]
    # GitHub can leave hours between scheduled runs, so the evening slot may only be seen after midnight
    yesterday = (now.date() - timedelta(days=1)).isoformat()
    if minute < CATCH_UP_UNTIL and yesterday >= CATCH_UP_FROM:
        due.insert(0, (yesterday, 1))
    for day, slot in due:
        if (day, slot) not in posted:
            left = waiting()
            if not left:
                print("::warning::The video queue is empty, so nothing was posted.", file=sys.stderr)
                return
            if len(left) <= 4:
                print(f"::warning::Only {len(left)} videos left in the queue.", file=sys.stderr)
            print(left[0], day, slot)
            return


def post(slug, day, slot):
    if slug not in waiting():
        raise SystemExit(f"{slug} is not waiting to be posted")
    d, out = QUEUE / slug, ROOT / "out"
    out.mkdir(exist_ok=True)
    spec = json.loads((d / "spec.json").read_text())
    base = [sys.executable, str(ROOT / ("scripts/game.py" if spec.get("game") else "scripts/animate.py")), str(d / "spec.json"), str(d / "voice")]
    if (d / "short.mp4").exists():  # made beforehand (the cutaway films, scripts/cutaway.py)
        shutil.copy(d / "short.mp4", out / "short.mp4")
    else:
        subprocess.run(base + ["--out", str(out / "short.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "short.mp4"), "-frames:v", "1", str(out / "thumb.png")],
                   check=True)

    sys.path.insert(0, str(ROOT / "scripts"))
    import upload_to_youtube as yt
    yt.post_engagement_comment = lambda *args, **kwargs: None  # its stored comments are about other topics
    video_id, _ = yt.upload_short(out / "short.mp4", spec["title"], spec["description"], spec["tags"],
                                  privacy_override="public", playlist=spec["playlist"],
                                  thumbnail=str(out / "thumb.png"))
    data = state()
    data["posted"].append({"slug": slug, "date": day, "slot": int(slot), "id": video_id})
    STATE.write_text(json.dumps(data, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "decide":
        decide("--force" in sys.argv)
    else:
        post(*sys.argv[2:5])
