#!/usr/bin/env python3
"""The text to record for a spec, with pause and breath marks: script_text.py SPEC"""
import json
import re
import sys

spec = json.load(open(sys.argv[1]))
out = []
for i, scene in enumerate(spec["scenes"]):
    text = scene["say"]
    if i % 2 == 0:  # a breath before the second sentence, where a person would take one
        text = re.sub(r"(?<=[.?!]) ", " <breath> ", text, count=1)
    for shown, said in spec.get("speak", {}).items():
        text = text.replace(shown, said)
    out.append(text)
print(" <long pause>\n\n".join(out))
