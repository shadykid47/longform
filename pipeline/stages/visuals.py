"""Stages: scenes (scene plan + word-accurate timing) and assets (one 1920x1080 still per scene).

Scene types (scenes/chNN.json):
  chart     {"chart": {"kind": line|bar|hbar|step|donut, "title", "x": [...], "y": [...],
                       "unit": "$B", "highlight": index, "annotations": [[x_index, "label"], ...]}}
  stat      {"stat": {"value": "$115.8B", "label": "revenue in one quarter"}}
  quote     {"quote": {"text": "...", "who": "..."}}
  title     {"prompt": "chapter or section title"}
  text_card {"prompt": "<= 8 words"}
  stock     {"prompt": "2-4 word Pexels query"}   (needs PEXELS_API_KEY; marked placeholder otherwise)
  image     {"prompt": "..."}                      (images.provider: stock -> Pexels; fal -> Flux)
  map       {"prompt": "place -> place"}           (rendered as a route card for now)
Every scene may carry "source": "..." which is printed bottom-left. "text" = exact narration covered.
"""
import json, os, re, shutil, subprocess, textwrap
from pathlib import Path
from difflib import SequenceMatcher
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pipeline.core import CONFIG, ROOT, Video, llm, extract_json, prompt_file, duration

W, H = CONFIG["video"]["resolution"]
ST = CONFIG.get("style", {})
BG = ST.get("bg", "#0E1116"); FG = ST.get("fg", "#EDEDE6"); MUTED = ST.get("muted", "#8B949E")
ACCENT = ST.get("accent", "#3FB68B"); DOWN = ST.get("down", "#E5534B")


# --- scene plan -------------------------------------------------------------
def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _time_scenes(v: Video, stem: str, sc: list):
    """Time every scene AND every script word from words/chNN.json (Whisper supplies times only; the
    on-screen words always come from the script). Falls back to a word-count share without timestamps."""
    total = duration(v.path("audio", stem + ".wav"))
    script_words = [w for s in sc for w in s["text"].split()]
    n = len(script_words) or 1
    wt = None
    wfile = v.path("words", stem + ".json")
    if wfile.exists():
        spoken = v.read_json(f"words/{stem}.json")
        a, b = [_norm(w) for w in script_words], [_norm(w["w"]) for w in spoken]
        known = {}
        for blk in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            for k in range(blk.size):
                known[blk.a + k] = spoken[blk.b + k]["s"]
        if len(known) >= 2:
            pts = sorted(known.items())
            wt, j = [], 0
            for idx in range(n):
                while j + 1 < len(pts) and pts[j + 1][0] <= idx:
                    j += 1
                lo = pts[j] if pts[j][0] <= idx else (0, 0.0)
                hi = next((p for p in pts[j:] if p[0] >= idx), (n, total))
                wt.append(lo[1] if hi[0] == lo[0] else lo[1] + (hi[1] - lo[1]) * (idx - lo[0]) / (hi[0] - lo[0]))
            for k in range(1, n):          # keep times monotonic
                wt[k] = max(wt[k], wt[k - 1])
    if wt is None:
        wt = [total * i / n for i in range(n)]
    i = 0
    for k, s in enumerate(sc):
        m = len(s["text"].split())
        s["id"] = f"{stem}_s{k:03d}"
        s["start"] = round(0.0 if k == 0 else wt[i], 3)
        s["_w"] = (i, m); i += m
    for k, s in enumerate(sc):
        end = sc[k + 1]["start"] if k + 1 < len(sc) else total
        s["dur"] = round(max(0.5, end - s["start"]), 3)
        a0, m = s.pop("_w")
        s["words_t"] = [[w, round(wt[a0 + j] - s["start"], 3)] for j, w in enumerate(s["text"].split())]
    return sc


def scenes(v: Video):
    vc = CONFIG["video"]
    for f in sorted(v.path("script").glob("ch??.md")):
        out = v.path("scenes", f.stem + ".json")
        if out.exists():
            sc = v.read_json(f"scenes/{f.stem}.json")
            words = v.path("words", f.stem + ".json")
            fresh = not words.exists() or words.stat().st_mtime < out.stat().st_mtime
            if all("start" in s for s in sc) and fresh:
                continue  # re-time automatically when the narration (words) is newer than the plan
        else:
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise RuntimeError(f"no scenes/{f.stem}.json and no ANTHROPIC_API_KEY: write the scene plan "
                                   "in chat (Claude) or add the key to .env")
            beats = v.path("script", f.stem + ".beats.json")
            from pipeline.stages.render import audio_profile, chapter_title
            plan = extract_json(llm(prompt_file("scenes", text=f.read_text(),
                                                beats=beats.read_text() if beats.exists() else "[]",
                                                scene_min=vc["scene_seconds"][0], scene_max=vc["scene_seconds"][1],
                                                wpm=vc["words_per_minute"], moods=", ".join(audio_profile()["moods"]),
                                                chapter_title=chapter_title(v, f.stem)), max_tokens=16000, video=v))
            sc = plan["scenes"] if isinstance(plan, dict) else plan
            if isinstance(plan, dict) and (plan.get("music") or plan.get("mood")):  # chapter music need lives beside the scene plan
                mp = v.path("scenes", "moods.json")
                moods = json.loads(mp.read_text()) if mp.exists() else {}
                moods[f.stem] = plan.get("music") or plan["mood"]   # a need dict or a mood (pipeline/music.py)
                mp.write_text(json.dumps(moods, indent=2))
        v.write_json(f"scenes/{f.stem}.json", _time_scenes(v, f.stem, sc))
        v.log(f"scenes {f.stem}: {len(sc)} scenes timed")


# --- drawing helpers -----------------------------------------------------------
FONT_PATHS = {
    "bold": [ROOT / "assets/fonts/bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
             "/Library/Fonts/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "regular": [ROOT / "assets/fonts/regular.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/Library/Fonts/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
}


def _font(size, weight="bold"):
    for p in FONT_PATHS[weight]:
        if os.path.exists(p):
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _canvas():
    """Dark background with a soft radial glow, the channel's base look."""
    img = Image.new("RGB", (W, H), BG)
    glow = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(glow)
    d.ellipse([W * 0.15, -H * 0.4, W * 0.85, H * 0.9], fill="#18222B")
    return Image.blend(img, glow.filter(ImageFilter.GaussianBlur(220)), 1.0)


def _source(d, text):
    if text:
        d.text((90, H - 70), f"Source: {text}", font=_font(26, "regular"), fill=MUTED)


def _wrap_draw(d, text, font, max_w, x, y, fill, line_gap=1.18, center=False):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= max_w:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    for ln in lines:
        lx = (W - d.textlength(ln, font=font)) / 2 if center else x
        d.text((lx, y), ln, font=font, fill=fill)
        y += font.size * line_gap
    return y


def text_card(text: str, out, bg=None, size=88, source=None):
    if bg:
        img = Image.open(bg).convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(8))
        img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    else:
        img = _canvas()
    d = ImageDraw.Draw(img)
    f = _font(size)
    lines = textwrap.wrap(text, 28)
    y = H / 2 - len(lines) * size * 0.6
    for ln in lines:
        d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=FG)
        y += size * 1.2
    _source(d, source)
    img.save(out, quality=92)


def stat_card(value, label, out, source=None, color=None):
    img = _canvas(); d = ImageDraw.Draw(img)
    vf = _font(230 if len(value) <= 9 else 160)
    vw = d.textlength(value, font=vf)
    d.text(((W - vw) / 2, H * 0.30), value, font=vf, fill=color or ACCENT)
    _wrap_draw(d, label, _font(54, "regular"), W * 0.7, 0, H * 0.30 + vf.size * 1.25, FG, center=True)
    _source(d, source)
    img.save(out, quality=92)


def quote_card(text, who, out, source=None):
    img = _canvas(); d = ImageDraw.Draw(img)
    d.rectangle([150, H * 0.28, 162, H * 0.62], fill=ACCENT)
    y = _wrap_draw(d, f"“{text}”", _font(72), W * 0.68, 220, H * 0.28, FG)
    d.text((220, y + 30), f"— {who}", font=_font(40, "regular"), fill=MUTED)
    _source(d, source)
    img.save(out, quality=92)


def title_card(text, out):
    img = _canvas(); d = ImageDraw.Draw(img)
    f = _font(110)
    d.rectangle([(W - 160) / 2, H * 0.40, (W + 160) / 2, H * 0.40 + 8], fill=ACCENT)
    _wrap_draw(d, text.upper(), f, W * 0.8, 0, H * 0.45, FG, center=True)
    img.save(out, quality=92)


def chart_image(spec: dict, out, source=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 22,
                         "axes.edgecolor": MUTED, "axes.labelcolor": FG, "xtick.color": MUTED,
                         "ytick.color": MUTED, "text.color": FG})
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=BG)
    ax = fig.add_axes([0.08, 0.16, 0.86, 0.66], facecolor=BG)
    kind, x, y = spec.get("kind", "bar"), spec.get("x", []), spec.get("y", [])
    unit, hl = spec.get("unit", ""), spec.get("highlight")
    colors = [ACCENT if (hl is None or i == hl) else "#2C3A44" for i in range(len(y))]
    if spec.get("negative_red"):
        colors = [DOWN if val < 0 else c for val, c in zip(y, colors)]
    dec = spec.get("decimals", 1)
    pre, post = ("$", unit[1:]) if unit.startswith("$") else ("", unit)
    fmt = lambda val: f"{pre}{val:,.{dec}f}{post}"
    if kind in ("line", "step"):
        xs = list(range(len(y)))
        if kind == "step":
            ax.step(xs, y, color=ACCENT, linewidth=5, where="post")
        else:
            ax.plot(xs, y, color=spec.get("color", ACCENT), linewidth=5)
        base = min(y) * 0.9 if min(y) > 0 else 0
        ax.fill_between(xs, y, base, color=spec.get("color", ACCENT), alpha=0.08,
                        **({"step": "post"} if kind == "step" else {}))
        step = max(1, len(xs) // 8)
        ax.set_xticks(xs[::step]); ax.set_xticklabels(x[::step])
        for idx, label in spec.get("annotations", []):
            ax.annotate(label, (idx, y[idx]), xytext=(0, 45), textcoords="offset points", ha="center",
                        fontsize=26, color=FG, fontweight="bold", arrowprops={"arrowstyle": "-", "color": MUTED})
            ax.plot([idx], [y[idx]], "o", color=FG, markersize=12)
    elif kind == "hbar":
        bars = ax.barh(x[::-1], y[::-1], color=colors[::-1])
        for b, val in zip(bars, y[::-1]):
            ax.text(b.get_width(), b.get_y() + b.get_height() / 2, "  " + fmt(val), va="center", fontsize=26, color=FG)
        ax.set_xticks([])
    elif kind == "donut":
        ax.set_position([0.2, 0.12, 0.45, 0.72])
        ax.pie(y, colors=[ACCENT, "#2C3A44", "#55626D", "#3A4752"][: len(y)], startangle=90, counterclock=False,
               wedgeprops={"width": 0.32, "edgecolor": BG, "linewidth": 4})
        for i, (lab, val) in enumerate(zip(x, y)):
            fig.text(0.66, 0.58 - i * 0.09, f"{lab}  {fmt(val)}", fontsize=32, color=ACCENT if i == 0 else FG)
    else:  # bar
        bars = ax.bar(x, y, color=colors, width=0.6)
        for b, val in zip(bars, y):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt(val), ha="center", va="bottom",
                    fontsize=28, color=FG, fontweight="bold")
        ax.set_yticks([])
    if spec.get("log"):
        ax.set_yscale("log")
    for side in ("top", "right") + (("left",) if kind in ("bar", "hbar") else ()):
        ax.spines[side].set_visible(False)
    if kind == "donut":
        ax.axis("off")
    fig.text(0.08, 0.88, spec.get("title", ""), fontsize=46, fontweight="bold", color=FG)
    if source:
        fig.text(0.047, 0.04, f"Source: {source}", fontsize=17, color=MUTED)
    tmp = str(out) + ".png"
    fig.savefig(tmp, facecolor=BG, dpi=100)
    plt.close(fig)
    Image.open(tmp).convert("RGB").save(out, quality=92); os.remove(tmp)


def route_card(text, out, source=None):
    img = _canvas(); d = ImageDraw.Draw(img)
    stops = [s.strip() for s in re.split(r"→|->", text) if s.strip()]
    n = len(stops); f = _font(44)
    xs = [W * (0.15 + 0.7 * i / max(1, n - 1)) for i in range(n)]
    d.line([(xs[0], H / 2), (xs[-1], H / 2)], fill="#2C3A44", width=8)
    for i, (x, s) in enumerate(zip(xs, stops)):
        d.ellipse([x - 22, H / 2 - 22, x + 22, H / 2 + 22], fill=ACCENT if i == n - 1 else FG)
        tw = d.textlength(s, font=f)
        d.text((x - tw / 2, H / 2 + (50 if i % 2 == 0 else -110)), s, font=f, fill=FG)
    _source(d, source)
    img.save(out, quality=92)


def placeholder(query, out):
    """Marked stand-in where stock footage will go (only when PEXELS_API_KEY is missing)."""
    img = _canvas(); d = ImageDraw.Draw(img)
    d.rectangle([60, 60, W - 60, H - 60], outline="#2C3A44", width=4)
    d.text((100, 95), "STOCK B-ROLL", font=_font(30), fill=DOWN)
    d.text((100, 140), query, font=_font(40, "regular"), fill=MUTED)
    img.save(out, quality=92)


# --- stock + upscale -----------------------------------------------------------
UPSCAYL = ["/Applications/Upscayl.app/Contents/Resources/bin/upscayl-bin",
           "/Applications/Upscayl.app/Contents/Resources/bin/upscayl-realesrgan"]


def upscale_if_small(path):
    """Real-ESRGAN via Upscayl's bundled CLI when an image is narrower than the frame; else Lanczos."""
    img = Image.open(path)
    if img.width >= W:
        return
    exe = next((p for p in UPSCAYL if os.path.exists(p)), None) or shutil.which("realesrgan-ncnn-vulkan")
    if exe:
        models = os.path.join(os.path.dirname(os.path.dirname(exe)), "models")
        tmp = str(path) + ".up.png"
        r = subprocess.run([exe, "-i", str(path), "-o", tmp, "-s", "4", "-n", "realesrgan-x4plus",
                            *(["-m", models] if os.path.isdir(models) else [])], capture_output=True)
        if r.returncode == 0 and os.path.exists(tmp):
            Image.open(tmp).convert("RGB").save(path, quality=92); os.remove(tmp); return
    scale = W / img.width
    img.convert("RGB").resize((W, round(img.height * scale)), Image.LANCZOS).save(path, quality=92)


def _pexels(query: str, out) -> bool:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return False
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                     params={"query": query, "orientation": "landscape", "per_page": 5}, timeout=60)
    photos = r.json().get("photos") if r.ok else None
    if not photos:
        return False
    best = max(photos, key=lambda p: p["width"])
    out.write_bytes(requests.get(best["src"]["original"], timeout=120).content)
    upscale_if_small(out)
    return True


def _pexels_video(query: str, out, min_dur: float) -> bool:
    """Download an HD stock clip (>= scene length when possible). Saved as assets/<id>.mp4."""
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return False
    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key},
                     params={"query": query, "orientation": "landscape", "per_page": 8, "size": "medium"}, timeout=60)
    vids = r.json().get("videos") if r.ok else None
    if not vids:
        return False
    vids.sort(key=lambda v: (v["duration"] < min_dur, -v["width"]))
    for v in vids:
        files = [f for f in v["video_files"] if f.get("width") and 1280 <= f["width"] <= 3840 and f.get("file_type") == "video/mp4"]
        if files:
            best = min(files, key=lambda f: abs(f["width"] - W))
            out.write_bytes(requests.get(best["link"], timeout=300).content)
            return True
    return False


def _fal(prompt: str, out):
    r = requests.post(f"https://fal.run/{CONFIG['images']['fal_model']}",
                      headers={"Authorization": f"Key {os.environ['FAL_KEY']}"},
                      json={"prompt": f"{prompt}. {CONFIG['images']['style']}",
                            "image_size": "landscape_16_9"}, timeout=300)
    r.raise_for_status()
    out.write_bytes(requests.get(r.json()["images"][0]["url"], timeout=120).content)


def _agy(prompt: str, out) -> bool:
    """Antigravity (tools/agy_image.py): default generator since 10 Dec 2026 (cheap). False on failure/quota."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    try:
        from agy_image import generate
        generate(Path(out), f"{prompt}. {CONFIG['images']['style']}", aspect="16:9")
        return True
    except Exception as e:
        print(f"agy image failed ({e}); falling back")
        return False


def make_image(prompt: str, out):
    prov = CONFIG["images"]["provider"]
    if prov == "agy" and _agy(prompt, out):
        pass
    elif prov == "agy" and _pexels(prompt, out):
        pass
    elif prov == "fal":
        _fal(prompt, out)
    elif prov == "stock" and _pexels(prompt, out):
        pass
    else:
        placeholder(prompt[:90], out)


def assets(v: Video):
    for f in sorted(v.path("scenes").glob("ch*.json")):
        for s in v.read_json(f"scenes/{f.name}"):
            out = v.path("assets", s["id"] + ".jpg")
            if out.exists():
                continue
            kind, p, src = s["type"], s.get("prompt", ""), s.get("source")
            if kind == "chart":
                chart_image(s["chart"], out, src)
            elif kind == "stat":
                stat_card(s["stat"]["value"], s["stat"]["label"], out, src, s["stat"].get("color"))
            elif kind == "quote":
                quote_card(s["quote"]["text"], s["quote"]["who"], out, src)
            elif kind == "title":
                title_card(p, out)
            elif kind == "text_card":
                text_card(p, out, source=src)
            elif kind == "map":
                route_card(p, out, src)
            elif kind == "stock":   # agy image (default) -> Pexels video -> Pexels photo -> nothing (kinetic captions)
                vid = v.path("assets", s["id"] + ".mp4")
                if CONFIG["images"]["provider"] == "agy" and not vid.exists() and _agy(s.get("image_prompt") or p, out):
                    continue
                if not vid.exists() and not _pexels_video(p, vid, s.get("dur", 6)):
                    _pexels(p, out)
            else:
                make_image(p, out)
        v.log(f"assets {f.stem} done")
