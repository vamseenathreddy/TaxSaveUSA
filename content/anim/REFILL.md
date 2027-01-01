# Keeping the TaxSaveUSA video queue filled

## Current rule (owner, 2 Jan 2027): cutaway films only
"Do this kind only." Every new video is a cutaway explainer like content/anim/queue/08c-debt-tank
(scripts/cutaway.py): a 3D scene cut open (tank, pipes, ground, machine), numbers that change on it, a still camera
inside each scene, words highlighted as spoken. The older card style and the Money Mission game are no longer made.
content/anim/parked/ holds the old queued videos: do not post or move them back. Money topics only.

Each run: if fewer than 3 videos wait, make up to 2 (always at least 1 waiting).
1. Topic: what US viewers search for now (best financial advice, investment decision, 401k, IRA, card debt,
   emergency fund; Jan 15 estimated tax, W-2s, April 15 IRA/HSA as the dates near). Check every figure on a primary source.
2. content/game/<slug>/spec.json with "scenes": [{"say": ...}] and "speak", voice recorded as in step 5 below,
   split with scripts/split_take.py, checked with scripts/check_voice.py.
3. scripts/cutaway_<slug>.py: copy scripts/cutaway.py and build that topic's own scene. Engine: a clone of
   mahanavi-spirituals (--engine). No creeping camera and no two faces in one plane (they shiver).
4. Look at stills, render, and put short.mp4 plus spec.json (title, description with source and "Education only,
   not financial advice.", tags, playlist "Money Ideas 2027", slug) in content/anim/queue/<next number>-<slug>/.
   anim_publish.py posts short.mp4 as it is. Use libx264 crf 22 so the file stays small.

## Older notes (voice steps and safety rules still apply)


Owner (27 Dec 2026): animated Shorts like the approved first one, natural voice, investment ideas,
how to stay safe in natural disasters, and whatever is trending in the US; "2027" in titles; a hook first;
ask to subscribe at the end ("money ideas every day" / "ideas every day", never a number a day); post
automatically; make it the best channel. GitHub posts two a day by itself (.github/workflows/anim-shorts.yml).

## Each run
1. Count waiting videos (queue folders whose name is not in state/anim.json). If 8 or more, stop.
2. Add up to 2 new ones (up to 3 if fewer than 3 wait). Mix money ideas and safety/trending about evenly.
   Look at what is trending in the US now. Never repeat a topic already in content/anim/queue.
   Skip partisan politics, casualties of real events, medical treatment advice and "buy this stock" picks.
3. Check every figure and safety step on a primary source (irs.gov, ssa.gov, ready.gov, cdc.gov, weather.gov,
   consumerfinance.gov). Projections state the assumed rate and that nothing is guaranteed.
4. Write content/anim/queue/<next two-digit number>-<slug>/spec.json like the existing ones: 6 to 8 scenes,
   short spoken lines, a hook in the first line, natural title, rich description with the source.
   Pictures: see art_icon and ART in scripts/animate.py; draw a new icon there if none fits.
5. Voice (free Gemini, Aoede): repo mahanavi-spirituals, workflow voice-sample.yml on main, inputs
   voice=Aoede, model=gemini-3.8-flash-lite-tts (or gemini-3.8-flash-tts), style = "An upbeat, warm American creator
   talking straight to one friend on a short video. Lively and engaging, natural breaths, caring on safety advice.
   Never sounds like reading.", text = output of scripts/script_text.py spec.json. Result: aoede.wav on branch
   voice-samples. One video at a time. The daily free limit is shared with Mahanavi, so take no more than needed;
   if the limit is used up, stop and try the next day.
6. scripts/split_take.py spec.json aoede.wav <folder>/voice, then check every clip with scripts/check_voice.py
   (pip install sherpa-onnx; model: github.com/k2-fsa/sherpa-onnx release asr-models,
   sherpa-onnx-whisper-base.en.tar.bz2, unpacked under /tmp/asr). If a clip's words do not match its line,
   re-run split_take.py with the right cut times as a 4th argument. Convert the wavs to .flac and delete the wavs.
7. Look at frames (scripts/animate.py spec.json voice --stills DIR --at 1,10,20), then commit and push to main.
8. Never commit or print channel numbers or any key: these repositories are public.

## Money Mission format (owner approved, 1 Jan 2027)
Money ideas are made as a game: a hook, a choice of A, B or C, a 3-2-1 countdown, each reveal with a number, the
winning order, then "Did you pick right?" and subscribe. Copy content/anim/queue/08b-money-mission-1000/spec.json
("game": true, drawn by scripts/game.py; building signs are in game.py and change with the topic). Start from what
people search for ("best financial advice", "investment decision") and say it in plain English.
