"""Motion graphics: every chart/card scene is rendered as animated frames piped straight into ffmpeg.

Numbers count up, bars grow, lines draw, text reveals word by word, and the background drifts.
`kinetic` scenes (no footage available) show the narration itself, each word appearing as it is spoken,
using the word timestamps from the align stage.
"""
from __future__ import annotations
import math, re, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
from pipeline.core import CONFIG
from pipeline.stages.visuals import _font, BG, FG, MUTED, ACCENT, DOWN

W, H = CONFIG["video"]["resolution"]
FPS = CONFIG["video"]["fps"]
DIM = "#33414C"          # non-highlighted bars
GRID = (255, 255, 255, 10)


# --- easing / helpers -------------------------------------------------------------
def ease(x):                      # easeOutCubic, clamped
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def prog(t, start, length):
    return ease((t - start) / length) if length > 0 else float(t >= start)


def rgba(hex_, a=1.0):
    h = hex_.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (int(255 * a),)


@lru_cache(maxsize=4)
def _bg_big(accent: str):
    """Oversized background (gradient + glow + faint grid) cropped with a slow drift each frame."""
    pad = 160
    img = Image.new("RGB", (W + pad, H + pad), BG)
    glow = Image.new("RGB", img.size, BG)
    ImageDraw.Draw(glow).ellipse([W * 0.1, -H * 0.5, W * 0.95, H * 0.85], fill="#1A2630")
    img = glow.filter(ImageFilter.GaussianBlur(260))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for x in range(0, img.width, 120):
        d.line([(x, 0), (x, img.height)], fill=GRID, width=1)
    for y in range(0, img.height, 120):
        d.line([(0, y), (img.width, y)], fill=GRID, width=1)
    vign = Image.new("L", img.size, 0)
    ImageDraw.Draw(vign).ellipse([-W * 0.25, -H * 0.35, W * 1.25 + pad, H * 1.35 + pad], fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(200))
    base = Image.alpha_composite(img.convert("RGBA"), layer)
    dark = Image.new("RGBA", img.size, (5, 7, 9, 255))
    return Image.composite(base, dark, vign)


def background(t):
    big = _bg_big(ACCENT)
    ox = 80 + 60 * math.sin(t * 0.07); oy = 80 + 40 * math.cos(t * 0.05)
    return big.crop((int(ox), int(oy), int(ox) + W, int(oy) + H)).copy()


def text_center(d, text, font, y, fill):
    w = d.textlength(text, font=font); d.text(((W - w) / 2, y), text, font=font, fill=fill)


def wrap(d, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])


def source(d, text, a):
    if text and a > 0:
        d.text((110, H - 86), f"Source: {text}", font=_font(30, "regular"), fill=rgba(MUTED, 0.9 * a))


# --- number count-up ---------------------------------------------------------------
NUM = re.compile(r"^(.*?)(\d[\d,]*\.?\d*)(.*)$")


def count_up(value: str, p: float) -> str:
    m = NUM.match(value)
    if not m:
        return value
    pre, num, post = m.groups()
    dec = len(num.split(".")[1]) if "." in num else 0
    x = float(num.replace(",", "")) * p
    s = f"{x:,.{dec}f}" if "," in num else f"{x:.{dec}f}"
    return pre + s + post


# --- scene painters: (scene, t, dur, words) -> RGBA frame -------------------------------------
def paint_stat(s, t, dur, words):
    img = background(t).convert("RGBA"); layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    st = s["stat"]; col = st.get("color") or ACCENT
    vf = _font(280 if len(st["value"]) <= 8 else 210)
    pv = prog(t, 0.0, min(1.1, dur * 0.4))
    text_center(d, count_up(st["value"], pv), vf, H * 0.27, rgba(col, min(1, pv * 3)))
    pl = prog(t, 0.15, 0.6)
    lw = 340 * pl
    d.rectangle([(W - lw) / 2, H * 0.27 + vf.size * 1.12, (W + lw) / 2, H * 0.27 + vf.size * 1.12 + 6], fill=rgba(col, 0.9))
    pa = prog(t, 0.35, 0.6); lf = _font(62, "regular")
    y = H * 0.27 + vf.size * 1.3 + 30 * (1 - pa)
    for ln in wrap(d, st["label"], lf, W * 0.72):
        text_center(d, ln, lf, y, rgba(FG, pa)); y += lf.size * 1.25
    source(d, s.get("source"), prog(t, 0.6, 0.6))
    return Image.alpha_composite(img, layer)


def paint_text(s, t, dur, words, big=104):
    """Words of the card text appear one by one over the first ~45% of the scene."""
    img = background(t).convert("RGBA"); layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    f = _font(big); lines = wrap(d, s.get("prompt", ""), f, W * 0.78)
    toks = [w for ln in lines for w in ln.split()]; n = max(1, len(toks))
    span = min(dur * 0.45, 0.22 * n + 0.3)
    y = H / 2 - len(lines) * f.size * 0.62; k = 0
    for ln in lines:
        x = (W - d.textlength(ln, font=f)) / 2
        for w in ln.split():
            a = prog(t, span * k / n, 0.35)
            d.text((x, y + 24 * (1 - a)), w, font=f, fill=rgba(FG, a))
            x += d.textlength(w + " ", font=f); k += 1
        y += f.size * 1.22
    pl = prog(t, 0.0, 0.7); lw = 160 * pl
    d.rectangle([(W - lw) / 2, H / 2 - len(lines) * f.size * 0.62 - 50, (W + lw) / 2, H / 2 - len(lines) * f.size * 0.62 - 44], fill=rgba(ACCENT))
    source(d, s.get("source"), prog(t, 0.5, 0.6))
    return Image.alpha_composite(img, layer)


def paint_title(s, t, dur, words):
    s2 = dict(s); s2["prompt"] = s.get("prompt", "").upper()
    return paint_text(s2, t, dur, words, big=128)


def paint_quote(s, t, dur, words):
    img = background(t).convert("RGBA"); layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    q = s["quote"]; f = _font(76)
    lines = wrap(d, f"“{q['text']}”", f, W * 0.66)
    ph = prog(t, 0.0, 0.6)
    d.rectangle([180, H * 0.26, 192, H * 0.26 + (len(lines) * f.size * 1.2 + 90) * ph], fill=rgba(ACCENT))
    y = H * 0.26; n = sum(len(l.split()) for l in lines); k = 0
    for ln in lines:
        x = 250
        for w in ln.split():
            a = prog(t, 0.2 + min(dur * 0.4, 0.18 * n) * k / max(1, n), 0.3)
            d.text((x, y), w, font=f, fill=rgba(FG, a)); x += d.textlength(w + " ", font=f); k += 1
        y += f.size * 1.2
    d.text((250, y + 30), f"— {q['who']}", font=_font(44, "regular"), fill=rgba(MUTED, prog(t, 0.8, 0.5)))
    source(d, s.get("source"), prog(t, 0.8, 0.5))
    return Image.alpha_composite(img, layer)


def _fmt(spec, val):
    unit, dec = spec.get("unit", ""), spec.get("decimals", 1)
    pre, post = ("$", unit[1:]) if unit.startswith("$") else ("", unit)
    return f"{pre}{val:,.{dec}f}{post}"


def paint_chart(s, t, dur, words):
    img = background(t).convert("RGBA"); layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    c = s["chart"]; kind = c.get("kind", "bar"); x, y = c.get("x", []), c.get("y", [])
    hl = c.get("highlight")
    pt = prog(t, 0.0, 0.5)
    d.text((160 - 40 * (1 - pt), 110), c.get("title", ""), font=_font(66), fill=rgba(FG, pt))
    L, R, T, B = 200, W - 200, H * 0.30, H * 0.80
    lab, vfont = _font(44, "regular"), _font(52)
    if kind in ("bar", "step") or kind not in ("line", "hbar", "donut"):
        n = max(1, len(y)); gap = (R - L) / n; bw = min(300, gap * 0.58); top = max(y) or 1
        d.line([(L - 20, B), (R + 20, B)], fill=rgba(MUTED, 0.5), width=2)
        for i, val in enumerate(y):
            p = prog(t, 0.25 + 0.18 * i, 0.8)
            h = (B - T) * (val / top) * p; cx = L + gap * (i + 0.5)
            col = ACCENT if (hl is None or i == hl) else DIM
            if c.get("negative_red") and val < 0:
                col = DOWN
            d.rectangle([cx - bw / 2, B - h, cx + bw / 2, B], fill=rgba(col))
            if p > 0.05:
                txt = _fmt(c, val * p)
                d.text((cx - d.textlength(txt, font=vfont) / 2, B - h - 72), txt, font=vfont, fill=rgba(FG, min(1, p * 1.5)))
            d.text((cx - d.textlength(str(x[i]), font=lab) / 2, B + 22), str(x[i]), font=lab, fill=rgba(MUTED, pt))
    elif kind == "hbar":
        n = max(1, len(y)); gap = (B - T) / n; bh = gap * 0.55; top = max(y) or 1; Lb = 560
        for i, val in enumerate(y):
            p = prog(t, 0.25 + 0.15 * i, 0.8); cy = T + gap * (i + 0.5)
            col = ACCENT if (hl is None or i == hl) else DIM
            wpx = (R - Lb - 220) * (val / top) * p
            d.text((Lb - 30 - d.textlength(str(x[i]), font=lab), cy - 26), str(x[i]), font=lab, fill=rgba(FG, pt))
            d.rectangle([Lb, cy - bh / 2, Lb + wpx, cy + bh / 2], fill=rgba(col))
            d.text((Lb + wpx + 24, cy - 30), _fmt(c, val * p), font=vfont, fill=rgba(FG, min(1, p * 1.5)))
    elif kind == "line":
        lo, hi = min(y), max(y); rng = (hi - lo) or 1; n = len(y)
        pts = [(L + (R - L) * i / max(1, n - 1), B - (B - T) * (v - lo * 0.9) / (hi - lo * 0.9 or 1)) for i, v in enumerate(y)]
        p = prog(t, 0.2, min(2.0, dur * 0.5)); upto = p * (n - 1)
        k = int(upto); drawn = pts[:k + 1]
        if k < n - 1:
            f = upto - k; a, b = pts[k], pts[k + 1]; drawn.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        if len(drawn) > 1:
            d.line(drawn, fill=rgba(c.get("color", ACCENT)), width=7, joint="curve")
        ex, ey = drawn[-1]; d.ellipse([ex - 11, ey - 11, ex + 11, ey + 11], fill=rgba(FG))
        step = max(1, n // 6)
        for i in range(0, n, step):
            d.text((pts[i][0] - d.textlength(str(x[i]), font=lab) / 2, B + 22), str(x[i]), font=lab, fill=rgba(MUTED, pt))
        for idx, txt in c.get("annotations", []):
            if upto >= idx:
                a = prog(t, 0.2 + min(2.0, dur * 0.5) * idx / max(1, n - 1), 0.4)
                px, py = pts[idx]; d.text((px - d.textlength(txt, font=vfont) / 2, py - 90), txt, font=vfont, fill=rgba(FG, a))
    elif kind == "donut":
        tot = sum(y) or 1; cx, cy, r = W * 0.36, H * 0.56, 300; p = prog(t, 0.2, 1.2); start = -90
        cols = [ACCENT, DIM, "#55626D", "#3A4752"]
        for i, val in enumerate(y):
            ext = 360 * val / tot * p
            d.pieslice([cx - r, cy - r, cx + r, cy + r], start, start + ext, fill=rgba(cols[i % 4])); start += 360 * val / tot
        d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62], fill=rgba(BG))
        for i, (lb, val) in enumerate(zip(x, y)):
            a = prog(t, 0.6 + 0.2 * i, 0.5)
            d.text((W * 0.58, H * 0.42 + i * 110), f"{lb}   {_fmt(c, val)}", font=_font(56), fill=rgba(ACCENT if i == 0 else FG, a))
    source(d, s.get("source"), prog(t, 0.6, 0.6))
    return Image.alpha_composite(img, layer)


def paint_kinetic(s, t, dur, words):
    """Narration as on-screen type, each word appearing exactly as it is spoken; current word in accent."""
    img = background(t).convert("RGBA"); layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    toks = [(w["w"], w["s"]) for w in words] or [(w, i * dur / max(1, len(s["text"].split())))
                                                 for i, w in enumerate(s["text"].split())]
    f = _font(84 if len(toks) <= 14 else 70)
    lines, cur = [], []
    for w, ts in toks:
        test = " ".join(x for x, _ in cur + [(w, ts)])
        if d.textlength(test, font=f) > W * 0.76 and cur:
            lines.append(cur); cur = []
        cur.append((w, ts))
    lines.append(cur)
    lines = lines[-4:] if len(lines) > 4 else lines
    y = H / 2 - len(lines) * f.size * 0.65
    spoken = [i for i, (_, ts) in enumerate(toks) if ts <= t]
    cur_idx = spoken[-1] if spoken else -1; k = 0
    block_w = max(d.textlength(" ".join(w for w, _ in ln), font=f) for ln in lines)
    x0 = (W - block_w) / 2                      # left-aligned block, centred as a whole: text grows naturally
    d.rectangle([x0 - 46, y + 8, x0 - 38, y + len(lines) * f.size * 1.3 - 18], fill=rgba(ACCENT, 0.85))
    for ln in lines:
        x = x0
        for w, ts in ln:
            a = prog(t, ts - 0.05, 0.25)
            gi = toks.index((w, ts))
            col = ACCENT if gi == cur_idx else FG
            d.text((x, y + 18 * (1 - a)), w, font=f, fill=rgba(col, 0.25 + 0.75 * a if a > 0 else 0.0))
            x += d.textlength(w + " ", font=f); k += 1
        y += f.size * 1.3
    return Image.alpha_composite(img, layer)


PAINTERS = {"stat": paint_stat, "chart": paint_chart, "text_card": paint_text, "title": paint_title,
            "quote": paint_quote, "kinetic": paint_kinetic, "map": paint_text}
MOTION_TYPES = set(PAINTERS) - {"kinetic"}


def render_scene(s: dict, frames: int, out, encoder_args: list[str], words=None):
    """Paint `frames` frames for scene s and encode them to `out` (fades in/out over 6 frames)."""
    dur = frames / FPS
    painter = PAINTERS[s["type"] if s["type"] in PAINTERS else "kinetic"]
    if s["type"] == "map" and "prompt" in s:
        s = dict(s, prompt=s["prompt"].replace("->", "→"))
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *encoder_args, str(out)],
                            stdin=subprocess.PIPE)
    fade = min(6, frames // 4)
    for i in range(frames):
        t = i / FPS
        frame = painter(s, t, dur, words or []).convert("RGB")
        if i >= frames - fade and fade:      # short dip at the cut keeps hard cuts from feeling abrupt
            frame = Image.blend(frame, Image.new("RGB", (W, H), BG), 0.5 * (i - (frames - fade) + 1) / fade)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed rendering {s.get('id')}")
