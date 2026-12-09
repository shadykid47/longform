"""Check scenes/chNN.json plans against script/chNN.md: exact word coverage, types, no >3 same type in a row.
Usage: python tools/check_scene_plan.py <video_id> [chNN ...]"""
import json, re, sys
from pathlib import Path
V = Path("channels/mark2market/videos") / sys.argv[1]
chs = sys.argv[2:] or sorted(p.stem for p in (V / "script").glob("ch??.md"))
TYPES = {"stock", "chart", "stat", "quote", "title", "text_card", "map"}
ok = True
for ch in chs:
    p = V / "scenes" / f"{ch}.json"
    if not p.exists():
        print(ch, "MISSING"); ok = False; continue
    sc = json.loads(p.read_text())
    sc = sc["scenes"] if isinstance(sc, dict) else sc
    a = (V / "script" / f"{ch}.md").read_text().split()
    b = [w for s in sc for w in s["text"].split()]
    errs = []
    if a != b:
        i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
        errs.append(f"text mismatch at word {i}: script={a[i:i+6]} plan={b[i:i+6]} (len {len(a)} vs {len(b)})")
    run = 1
    for k, s in enumerate(sc):
        t = s.get("type")
        if t not in TYPES: errs.append(f"s{k} bad type {t}")
        if t == "chart":
            c = s.get("chart", {})
            if len(c.get("x", [])) != len(c.get("y", [])) or not c.get("y"): errs.append(f"s{k} chart x/y mismatch")
        if t == "stat" and not s.get("stat", {}).get("value"): errs.append(f"s{k} stat missing value")
        if t == "quote" and not s.get("quote", {}).get("text"): errs.append(f"s{k} quote missing text")
        if k and t == sc[k-1].get("type"):
            run += 1
            if run > 3: errs.append(f"s{k} >3 '{t}' in a row")
        else: run = 1
    types = {}
    for s in sc: types[s.get("type")] = types.get(s.get("type"), 0) + 1
    print(ch, f"{len(sc)} scenes", types, "OK" if not errs else "")
    for e in errs: print("   ", e); ok = False
sys.exit(0 if ok else 1)
