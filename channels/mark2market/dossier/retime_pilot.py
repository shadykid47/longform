#!/usr/bin/env python3
"""Re-split a chapter's timed scenes (channels/mark2market/videos/<id>/scenes/ch01.json) into the pilot's 19 scene boundaries,
so channels/mark2market/dossier/pilot_open.js (the approved hand-directed cold open) runs on the new narration timing.
Usage: retime_pilot.py <ch01.json> <pilot scenes_timed.json> <out.json>"""
import json, re, sys
src, pilot, out = sys.argv[1:4]
S = json.load(open(src)); P = json.load(open(pilot))
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
words = [(w, s["start"] + t) for s in S for w, t in s["words_t"]]
end = S[-1]["start"] + S[-1]["dur"]
res, k = [], 0
for i, p in enumerate(P):
    n = len(p["text"].split())
    chunk = words[k:k + n]
    # tolerate the one wording change ("more than" -> "close to"): compare word counts, warn on text drift
    diff = [(a, b) for (a, _), b in zip(chunk, p["text"].split()) if norm(a) != norm(b)]
    if diff: print(f"scene {i}: wording differs {diff}", file=sys.stderr)
    k += n
    st = chunk[0][1] if i else 0.0
    res.append({**p, "text": " ".join(w for w, _ in chunk), "start": round(st, 3),
                "words_t": [[w, round(t - st, 3)] for w, t in chunk]})
assert k == len(words), f"word count mismatch: pilot {k} vs new {len(words)}"
for i, r in enumerate(res):
    r["dur"] = round((res[i + 1]["start"] if i + 1 < len(res) else end) - r["start"], 3)
json.dump(res, open(out, "w"), indent=1)
print(f"ok: {len(res)} scenes, {end:.2f}s")
