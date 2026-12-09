"""Per-channel design overrides, edited on the dashboard's Channels page (tools/dashboard/server.py).

  channels/<slug>/brand/design.json   {"palette": {key: "#rrggbb"}, "fonts": {role: "<file>.ttf"},
                                       "voice": {"voice", "speed", "pause"}, "notes": "...", "updated", "via"}

Only overrides are stored; the defaults live in the renderer code (SPECS below mirrors them). Saving writes two files
next to the channel's renderer, which the renderer reads at load time:

  <renderer>/design.gen.json   palette overrides (Mark2Market iso/pal.js, Fallen Crowns style/fc.js)
  <renderer>/design.gen.css    @font-face rules with the same family and descriptors as index.html, so the last rule
                               (this file, linked after the <style> block) wins

Voice overrides are read by pipeline/stages/audio.py (Mark2Market) and channels/fallen-crowns/build.py.
A change applies to renders made after it. Chapters or chunks that already exist keep their look until re-rendered
(Mark2Market: iso/build.sh with REDO=1; Fallen Crowns: build.py re-renders chunks whose key changed, and
design.gen.* is part of that key).

  python -m pipeline.design show <slug>       effective design
  python -m pipeline.design gen <slug>        rewrite design.gen.* from design.json
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FONT_FILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.(ttf|otf|woff2?)$")
VOICE = re.compile(r"^[a-z]{2}_[a-z]{2,20}$")

# Renderer defaults. Keep in step with the renderer files named in each entry.
SPECS: dict[str, dict] = {
    "mark2market": {
        "renderer": "channels/mark2market/iso",
        "palette": [  # (key, label, default, what it colours) from iso/pal.js C and HUE
            ("paper", "Paper", "#f0e6cf", "Background of every scene"),
            ("card", "Card", "#f8f1de", "Cards and flat exhibits"),
            ("navy", "Ink (navy)", "#14213d", "Lines, text, shadows, night"),
            ("yellow", "Hero (yellow)", "#f4b626", "The subject of the video; reserved"),
            ("red", "Loss (red)", "#d5342a", "Below zero only, hatched"),
            ("green", "Kept (green)", "#1f9467", "Money kept or received"),
            ("cream", "Cream", "#fbf4e2", "Highlights and pale tints"),
            ("graphite", "Graphite", "#2b2f40", "Secondary dark"),
            ("pale", "Pale", "#d9cfb4", "Neutral structure"),
            ("hue_cost", "Cost", "#5f6680", "Money paid out: cost, burn, capex"),
            ("hue_compute", "Compute", "#1d2c52", "Chips, data centres, cloud, power"),
            ("hue_model", "Model", "#aeb5c8", "AI models, labs, software"),
            ("hue_stone", "Stone", "#d9cfb4", "Context, other players, people"),
        ],
        "fonts": [  # (role, label, CSS family, default file, [(weight, style) descriptors as in iso/index.html])
            ("head", "Headlines", "M2M Head", "Oswald-Bold.ttf", [("100 900", None)]),
            ("num", "Big numbers", "M2M Num", "Manrope-ExtraBold.ttf", [("100 900", None)]),
            ("sans", "Body text", "M2M Sans", "Manrope-SemiBold.ttf", [("100 600", None), ("650 750", None), ("751 900", None)]),
            ("mono", "Labels (mono)", "M2M Mono", "IBMPlexMono-Medium.ttf", [("100 500", None), ("501 650", None), ("651 900", None)]),
            ("hand", "Handwriting", "Caveat", "Caveat.ttf", [("400 700", None)]),
        ],
        "voice": {"voice": "am_adam", "speed": 0.95, "pause": 0.18, "source": "config.yaml tts"},
        "brand": "channels/mark2market/brand",
    },
    "fallen-crowns": {
        "renderer": "channels/fallen-crowns/style",
        "palette": [  # from style/fc.js C
            ("paper", "Parchment", "#E8D9B5", "Paper behind the map"),
            ("land", "Land", "#EADBB8", "Land fill"),
            ("sea", "Sea", "#D3C7A2", "Sea and lakes"),
            ("ink", "Iron-gall ink", "#2B2118", "Lines, text, coastlines"),
            ("ox", "Oxblood", "#7A1F1F", "Territory wash, accents"),
            ("gold", "Tarnished gold", "#A8843A", "Highlights, titles"),
        ],
        "fonts": [  # from style/index.html
            ("title", "Titles", "Cinzel", "Cinzel.ttf", [("400 900", None)]),
            ("body", "Body", "IM Fell English", "IMFell-Regular.ttf", [(None, None)]),
            ("body_italic", "Body italic", "IM Fell English", "IMFell-Italic.ttf", [(None, "italic")]),
        ],
        "voice": {"voice": "bm_george", "speed": 0.88, "pause": 0.28, "source": "build.py defaults"},
        "brand": "channels/fallen-crowns/brand/out",
    },
}
VOICES = ["am_adam", "am_michael", "am_onyx", "am_echo", "am_eric", "am_liam", "am_puck", "af_heart", "af_bella",
          "af_nicole", "af_sarah", "bm_george", "bm_lewis", "bm_daniel", "bm_fable", "bf_emma", "bf_isabella"]
IMAGE_EXT = (".png", ".jpg", ".jpeg")


def path(slug: str) -> Path:
    return ROOT / "channels" / slug / "brand" / "design.json"


def spec(slug: str) -> dict | None:
    return SPECS.get(slug)


def load(slug: str) -> dict:
    p = path(slug)
    try:
        d = json.loads(p.read_text()) if p.exists() else {}
    except ValueError:
        d = {}
    return d if isinstance(d, dict) else {}


def font_files(slug: str) -> list[str]:
    sp = spec(slug)
    if not sp:
        return []
    d = ROOT / sp["renderer"] / "fonts"
    return sorted(p.name for p in d.iterdir() if p.is_file() and FONT_FILE.match(p.name)) if d.is_dir() else []


def brand_images(slug: str) -> list[Path]:
    sp = spec(slug)
    if not sp:
        return []
    d = ROOT / sp["brand"]
    return sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT and not p.name.startswith(".")) \
        if d.is_dir() else []


def effective(slug: str) -> dict:
    """Everything the dashboard shows: defaults, current overrides, choices."""
    sp = spec(slug)
    if not sp:
        return {}
    o = load(slug)
    pal, fonts, voice = o.get("palette") or {}, o.get("fonts") or {}, o.get("voice") or {}
    vdef = voice_default(slug)
    return {
        "renderer": sp["renderer"],
        "palette": [{"key": k, "label": lab, "default": dv, "value": pal.get(k) or dv, "custom": k in pal, "use": use}
                    for k, lab, dv, use in sp["palette"]],
        "fonts": [{"role": r, "label": lab, "family": fam, "default": dv, "value": fonts.get(r) or dv, "custom": r in fonts}
                  for r, lab, fam, dv, _ in sp["fonts"]],
        "font_files": font_files(slug),
        "voice": {k: voice.get(k, vdef[k]) for k in ("voice", "speed", "pause")} | {"cb_voice": voice.get("cb_voice", "stock")} | {
            "default": {k: vdef[k] for k in ("voice", "speed", "pause")}, "custom": sorted(voice)},
        "voices": VOICES,
        "notes": o.get("notes", ""),
        "updated": o.get("updated"), "via": o.get("via"),
        "brand": [str(p.relative_to(ROOT / "channels")) for p in brand_images(slug)],
    }


def validate(slug: str, data: dict) -> dict:
    """Clean a design dict from the dashboard: only known keys, only valid values, defaults dropped."""
    sp = spec(slug)
    if not sp:
        raise ValueError("this channel has no design settings")
    out: dict = {}
    defaults = {k: dv for k, _, dv, _ in sp["palette"]}
    pal = {}
    for k, v in (data.get("palette") or {}).items():
        if k not in defaults:
            raise ValueError(f"unknown colour {k}")
        if not isinstance(v, str) or not HEX.match(v):
            raise ValueError(f"{k}: colour must look like #1a2b3c")
        if v.lower() != defaults[k].lower():
            pal[k] = v.lower()
    if pal:
        out["palette"] = pal
    fdef, files = {r: dv for r, _, _, dv, _ in sp["fonts"]}, set(font_files(slug))
    fonts = {}
    for r, v in (data.get("fonts") or {}).items():
        if r not in fdef:
            raise ValueError(f"unknown font role {r}")
        if not isinstance(v, str) or v not in files:
            raise ValueError(f"{r}: font file {v!r} is not in {sp['renderer']}/fonts")
        if v != fdef[r]:
            fonts[r] = v
    if fonts:
        out["fonts"] = fonts
    vdef, voice = voice_default(slug), {}
    vin = data.get("voice") or {}
    if "voice" in vin and vin["voice"] != vdef["voice"]:
        if not isinstance(vin["voice"], str) or not VOICE.match(vin["voice"]):
            raise ValueError("voice must be a Kokoro voice id like am_adam")
        voice["voice"] = vin["voice"]
    if vin.get("cb_voice") not in (None, "stock"):   # Chatterbox (Mac narration): stock voice or a clone of a Kokoro voice
        if vin["cb_voice"] not in VOICES:
            raise ValueError("Chatterbox voice must be stock or one of the Kokoro voice ids")
        voice["cb_voice"] = vin["cb_voice"]
    for k, lo, hi in (("speed", 0.5, 1.5), ("pause", 0.0, 2.0)):
        if k in vin and vin[k] is not None:
            try:
                x = round(float(vin[k]), 3)
            except (TypeError, ValueError):
                raise ValueError(f"{k} must be a number")
            if not lo <= x <= hi:
                raise ValueError(f"{k} must be between {lo} and {hi}")
            if abs(x - vdef[k]) > 1e-9:
                voice[k] = x
    if voice:
        out["voice"] = voice
    notes = str(data.get("notes") or "").strip()
    if len(notes) > 4000:
        raise ValueError("notes too long")
    if notes:
        out["notes"] = notes
    return out


def save(slug: str, data: dict, via: str = "dashboard") -> dict:
    clean = validate(slug, data)
    clean["updated"], clean["via"] = f"{datetime.now():%Y-%m-%d %H:%M}", via
    p = path(slug)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():  # keep the previous version, one step of undo
        p.with_suffix(".prev.json").write_text(p.read_text())
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)
    write_gen(slug)
    return clean


def write_gen(slug: str):
    """design.json -> <renderer>/design.gen.json + design.gen.css (always written, empty when nothing is overridden)."""
    sp = spec(slug)
    if not sp:
        return
    o = load(slug)
    rd = ROOT / sp["renderer"]
    (rd / "design.gen.json").write_text(json.dumps({"palette": o.get("palette") or {}}, indent=1) + "\n")
    css = ["/* generated by pipeline/design.py from channels/%s/brand/design.json; do not edit */" % slug]
    for role, _, fam, _, descs in sp["fonts"]:
        f = (o.get("fonts") or {}).get(role)
        if not f:
            continue
        for weight, style in descs:
            css.append(f'@font-face {{ font-family: "{fam}"; src: url(fonts/{f}); '
                       + (f"font-weight: {weight}; " if weight else "") + (f"font-style: {style}; " if style else "")
                       + "font-display: block; }")
    (rd / "design.gen.css").write_text("\n".join(css) + "\n")


def voice_default(slug: str) -> dict:
    sp = spec(slug) or {}
    d = dict(sp.get("voice") or {})
    if slug == "mark2market":  # run.py reads config.yaml tts; show what it really uses
        try:
            import yaml
            t = yaml.safe_load((ROOT / "config.yaml").read_text()).get("tts") or {}
            d.update({k: t[ck] for k, ck in (("voice", "kokoro_voice"), ("speed", "kokoro_speed"), ("pause", "kokoro_pause")) if ck in t})
        except Exception:
            pass
    return d


def voice(slug: str) -> dict:
    """Voice overrides for a channel ({} when none)."""
    return dict(load(slug).get("voice") or {})


def main(argv):
    if len(argv) == 2 and argv[0] == "show":
        print(json.dumps(effective(argv[1]), indent=2))
    elif len(argv) == 2 and argv[0] == "gen":
        write_gen(argv[1])
        print("ok")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
