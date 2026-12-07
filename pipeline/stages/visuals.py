"""Stages: scenes (LLM scene plan + timing) and assets (one image per scene)."""
import os, textwrap
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pipeline.core import CONFIG, ROOT, Video, llm, extract_json, prompt_file, duration

W, H = CONFIG["video"]["resolution"]


def scenes(v: Video):
    vc = CONFIG["video"]
    for f in sorted(v.path("script").glob("ch*.md")):
        out = v.path("scenes", f.stem + ".json")
        if out.exists():
            continue
        text = f.read_text()
        sc = extract_json(llm(prompt_file("scenes", text=text, scene_min=vc["scene_seconds"][0],
                                          scene_max=vc["scene_seconds"][1], wpm=vc["words_per_minute"]),
                              max_tokens=16000, video=v))
        # Timing: share the chapter's real audio length by word count.
        # (Upgrade path: use TTS word timestamps for exact sync.)
        total_dur = duration(v.path("audio", f.stem + ".wav"))
        total_words = sum(len(s["text"].split()) for s in sc) or 1
        t = 0.0
        for i, s in enumerate(sc):
            s["id"] = f"{f.stem}_s{i:03d}"
            s["start"] = round(t, 3)
            s["dur"] = round(total_dur * len(s["text"].split()) / total_words, 3)
            t += s["dur"]
        v.write_json(f"scenes/{f.stem}.json", sc)
        v.log(f"scenes {f.stem}: {len(sc)} scenes")


# --- asset providers ----------------------------------------------------
def _font(size):
    for p in [ROOT / "assets/fonts/title.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def text_card(text: str, out, bg=None, size=88):
    img = Image.open(bg).convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(8)) if bg \
        else Image.new("RGB", (W, H), (18, 20, 26))
    if bg:
        img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    d = ImageDraw.Draw(img)
    lines = textwrap.wrap(text, 28)
    f = _font(size)
    y = H / 2 - len(lines) * size * 0.6
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y), ln, font=f, fill=(240, 240, 235))
        y += size * 1.2
    img.save(out, quality=92)


def _fal(prompt: str, out):
    r = requests.post(f"https://fal.run/{CONFIG['images']['fal_model']}",
                      headers={"Authorization": f"Key {os.environ['FAL_KEY']}"},
                      json={"prompt": f"{prompt}. {CONFIG['images']['style']}",
                            "image_size": "landscape_16_9"}, timeout=300)
    r.raise_for_status()
    out.write_bytes(requests.get(r.json()["images"][0]["url"], timeout=120).content)


def _pexels(query: str, out) -> bool:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return False
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                     params={"query": query, "orientation": "landscape", "per_page": 1}, timeout=60)
    photos = r.json().get("photos") if r.ok else None
    if not photos:
        return False
    out.write_bytes(requests.get(photos[0]["src"]["original"], timeout=120).content)
    return True


def make_image(prompt: str, out):
    if CONFIG["images"]["provider"] == "fal":
        _fal(prompt, out)
    else:
        text_card(f"[image] {prompt[:120]}", out, size=48)  # free placeholder for pipeline testing


def assets(v: Video):
    for f in sorted(v.path("scenes").glob("ch*.json")):
        for s in v.read_json(f"scenes/{f.name}"):
            out = v.path("assets", s["id"] + ".jpg")
            if out.exists():
                continue
            kind, p = s["type"], s["prompt"]
            if kind == "text_card":
                text_card(p, out)
            elif kind == "stock" and _pexels(p, out):
                pass
            else:  # image, chart, map, or stock fallback
                # TODO: charts -> matplotlib from LLM-specified data; maps -> static map renderer
                make_image(p, out)
        v.log(f"assets {f.stem} done")
