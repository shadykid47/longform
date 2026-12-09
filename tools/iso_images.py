#!/usr/bin/env python3
"""Images for a Mark2Market video in the iso renderer (channels/mark2market/iso): AI illustrations + licensed photos.

Media live per video, because scene ids repeat across videos:
  channels/mark2market/videos/<id>/media/photos.json   mapping (list of entries, format below)
  channels/mark2market/videos/<id>/media/ai/*.jpg      AI illustrations (Google Antigravity, tools/agy_image.sh)
  channels/mark2market/videos/<id>/media/photos/*.jpg  licensed real photos (Wikimedia Commons)
iso/prep.py stages the current video's photos.json + files into iso/media/live/ for the renderer; a video without
media/photos.json renders with no images.

Commands (python3 tools/iso_images.py ...):
  candidates <vid>          list stock scenes (prompt, length, narration) not covered by a hand design or already mapped
  gen <vid> <plan.json>     generate AI images one at a time (never in parallel) with tools/agy_image.sh, skip files that
                            exist, and upsert each into media/photos.json. plan.json: [{"id": "ai_wafer", "scene_ids":
                            ["ch04_s009"], "caption": "SILICON WAFER", "prompt": "close-up of ..."}, ...]
  stub <vid>                print an assets/IMAGE-SOURCES.md section for every entry in media/photos.json (paste it in)
  credits <vid>             write videos/<vid>/photo-credits.md: CC BY / CC BY-SA credit lines + the AI disclosure,
                            for the YouTube description

photos.json entry (photos): {"id", "file": "photos/x.jpg", "subject", "caption", "credit": "Author / Wikimedia Commons",
  "author", "license": "CC BY-SA 4.0", "license_url", "source_url", "commons_curid", "scene_ids": [...], "focus": [x, y], "crop": [x0, y0, x1, y1] (optional), "stage": "dive"|"stand" (optional)}
AI entries add "illustration": true, "tool": "Google Antigravity (agy)", "prompt", "date"; "file": "ai/ai_x.jpg".
Look at every generated image before using it: no logos, no readable or garbled text, no faces / uncanny people.
"""
import datetime, glob, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M2M = ROOT / "channels" / "mark2market"
STYLE = ("Photorealistic editorial photograph, natural light, high detail. Generic scene only: absolutely no text, no letters, "
         "no numbers, no signs, no logos, no brand marks, no screens with readable writing, no people or faces")


def vdir(vid):
    v = M2M / "videos" / vid
    if not (v / "scenes").is_dir():
        sys.exit(f"no scenes in {v}")
    return v


def load(vid):
    f = vdir(vid) / "media" / "photos.json"
    return json.loads(f.read_text()) if f.exists() else []


def save(vid, P):
    f = vdir(vid) / "media" / "photos.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(P, indent=1, ensure_ascii=False) + "\n")


def candidates(vid):
    v = vdir(vid)
    designed = set()
    for f in glob.glob(str(M2M / "iso" / "designs" / "*.js")):
        designed |= set(re.findall(r"\bch\d\d_s\d\d\d\b", Path(f).read_text()))
    mapped = {i for p in load(vid) for i in p.get("scene_ids", [])}
    for f in sorted((v / "scenes").glob("ch??.json")):
        for s in json.loads(f.read_text()):
            if s.get("type") != "stock":
                continue
            flag = "MAPPED " if s["id"] in mapped else "design?" if s["id"] in designed else "       "
            print(f"{flag} {s['id']} {s['dur']:5.1f}s | {s.get('prompt', '')[:40]:40} | {s['text'][:90]}")
    print("\n'design?' = the id appears in iso/designs/*.js (designs are per video; check before mapping).")


def gen(vid, plan_file):
    v = vdir(vid)
    plan = json.loads(Path(plan_file).read_text())
    P = load(vid)
    today = datetime.date.today().isoformat()
    for it in plan:
        rel = it.get("file") or f"ai/{it['id']}.jpg"
        out = v / "media" / rel
        prompt = f"{it['prompt']}. {STYLE}"
        if not out.exists():
            print(f"[agy] {it['id']} ...", flush=True)
            r = subprocess.run(["sh", str(ROOT / "tools" / "agy_image.sh"), str(out), prompt])   # one call at a time
            if r.returncode or not out.exists():
                print(f"[agy] FAILED {it['id']}", flush=True)
                continue
        e = next((p for p in P if p["id"] == it["id"]), None)
        if e is None:
            e = {"id": it["id"]}
            P.append(e)
        e.update({"file": rel, "subject": "ILLUSTRATION · " + it["caption"], "caption": it["caption"],
                  "credit": "AI illustration (Google Antigravity)", "license": "generated", "illustration": True,
                  "tool": "Google Antigravity (agy)", "prompt": prompt, "date": e.get("date") or today,
                  "scene_ids": it["scene_ids"], "focus": it.get("focus", [.5, .5]), "video": vid})
        save(vid, P)
        print(f"[agy] ok {it['id']} -> {out}", flush=True)


def stub(vid):
    P = load(vid)
    base = f"channels/mark2market/videos/{vid}/media/"
    ph = [p for p in P if not p.get("illustration")]
    ai = [p for p in P if p.get("illustration")]
    print(f"## {vid} (iso renderer; mapping: {base}photos.json)\n")
    if ph:
        print("| File | Subject | Author | Licence | Source URL | Attribution line | Scenes |\n|---|---|---|---|---|---|---|")
        for p in ph:
            print(f"| {base}{p['file']} | {p['subject']} | {p.get('author', p['credit'])} | {p['license']} | {p['source_url']} | {attribution(p)} | {', '.join(p['scene_ids'])} |")
    if ai:
        print(f"\n### AI illustrations ({vid}): ILLUSTRATION · AI-GENERATED (ANTIGRAVITY) · NOT A PHOTO\n")
        print("Generic scenes only: no people, logos, readable text or real events. Labelled on screen with the line above.\n")
        print("| File | Scenes | Date | Prompt |\n|---|---|---|---|")
        for p in ai:
            print(f"| {base}{p['file']} | {', '.join(p['scene_ids'])} | {p.get('date', '')} | {p.get('prompt', '').replace('|', '/')} |")


def attribution(p):
    lic, url = p["license"], p.get("license_url", "")
    if not lic.startswith("CC BY"):
        return f"Photo: {p.get('author', p['credit'])}, {lic}, via Wikimedia Commons (attribution not required)"
    return f"Photo: {p.get('author', p['credit'])}, {lic} ({url}), via Wikimedia Commons, {p['source_url']}"


def credits(vid):
    P = [p for p in load(vid) if p.get("scene_ids")]
    lines = [f"<!-- photo credits for {vid}: generated by tools/iso_images.py credits; paste into the YouTube description -->", ""]
    cc = [p for p in P if not p.get("illustration") and p["license"].startswith("CC BY")]
    if cc:
        lines.append("Photo credits (Wikimedia Commons):")
        for p in cc:
            link = f"https://commons.wikimedia.org/?curid={p['commons_curid']}" if p.get("commons_curid") else p["source_url"]
            lines.append(f"- {p['subject']}: {p.get('author', p['credit'])}, {p['license']} ({p.get('license_url', '')}), {link}")
    other = [p for p in P if not p.get("illustration") and not p["license"].startswith("CC BY")]
    if other:
        lines.append("Public-domain / CC0 photos (credit as courtesy): " + "; ".join(f"{p['subject']} ({p.get('author', p['credit'])})" for p in other))
    n_ai = sum(1 for p in P if p.get("illustration"))
    if n_ai:
        lines += ["", f"{n_ai} AI illustrations (Google Antigravity) of generic places and objects appear in this video; each is labelled on screen "
                  "\"ILLUSTRATION · AI-GENERATED (ANTIGRAVITY) · NOT A PHOTO\". They show no real people, products or events."]
    f = vdir(vid) / "photo-credits.md"
    f.write_text("\n".join(lines) + "\n")
    print(f"wrote {f}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] in ("candidates", "stub", "credits"):
        {"candidates": candidates, "stub": stub, "credits": credits}[a[0]](a[1])
    elif len(a) == 3 and a[0] == "gen":
        gen(a[1], a[2])
    else:
        sys.exit(__doc__)
