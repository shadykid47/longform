"""Vertical Short / Reel (1080x1920) cut from a finished Dossier render.

Layout (Halftone Dossier inks): hook headline on paper at the top, the 16:9 film in the middle,
the narration as captions below it (from captions.srt, which carries the script's spellings).
The audio is the final mix, faded at the cut points. Output stays under --max-mb so it can be
uploaded through Chrome (the extension's file upload caps at 10 MB).

Usage:
  .venv/bin/python channels/mark2market/dossier/shorts.py channels/mark2market/videos/<id>/final_dossier.mp4 channels/mark2market/videos/<id>/captions.srt \
      --start 397.6 --end 438.6 --hook 'NVIDIA HAD *30 DAYS* OF CASH LEFT' --out channels/mark2market/videos/<id>/shorts/s1.mp4
Words wrapped in *stars* print red.
"""
import argparse, re, subprocess, tempfile, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

INK = dict(paper=(240, 230, 207), navy=(20, 33, 61), yellow=(244, 182, 38), red=(213, 52, 42), cobalt=(47, 86, 200))
FONTS = Path(__file__).parent / "fonts"
W, H = 1080, 1920
VID_Y = 700                       # top of the 1080x608 film
CAP_Y = VID_Y + 608 + 60          # captions start


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def srt_cues(path):
    def sec(t):
        h, m, s = t.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    out = []
    for block in Path(path).read_text().strip().split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) >= 3 and "-->" in lines[1]:
            a, b = [sec(x.strip()) for x in lines[1].split("-->")]
            out.append((a, b, " ".join(lines[2:])))
    return out


def background(hook, path):
    im = Image.new("RGB", (W, H), INK["paper"])
    d = ImageDraw.Draw(im)
    # brand chip
    fc = font("JetBrainsMono.ttf", 30)
    chip = "MARK2MARKET · CASE FILE"
    cw = fc.getlength(chip)
    d.rectangle((60, 150, 60 + cw + 36, 200), fill=INK["navy"])
    d.text((78, 156), chip, font=fc, fill=INK["paper"])
    # headline, words in *stars* red; wrap to the width
    fh = font("BagelFatOne-Regular.ttf", 100)
    words = hook.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(x.strip("*") for x in cur + [w])
        if cur and fh.getlength(test) > W - 120:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    lines.append(cur)
    y = 250
    for ln in lines:
        x = 60
        for w in ln:
            red = w.startswith("*") or w.endswith("*")
            t = w.strip("*")
            if red:
                d.text((x + 5, y + 5), t, font=fh, fill=INK["navy"])
            d.text((x, y), t, font=fh, fill=INK["red"] if red else INK["navy"])
            x += fh.getlength(t + " ")
        y += 112
    # print frame around the film
    d.rectangle((0, VID_Y - 8, W, VID_Y + 608 + 8), fill=INK["navy"])
    im.save(path)


def word_cues(words_json, chapter_start, start, end, fixes):
    """3-4 word caption chunks from the alignment words (chapter-relative times), broken at punctuation.
    fixes maps misheard words to the script's spelling."""
    import json
    ws = [w for w in json.load(open(words_json)) if chapter_start + w["e"] > start and chapter_start + w["s"] < end]
    merged = []  # "8" + "%" and "$125" + ".53." are one word on screen
    for w in ws:
        if merged and w["w"][:1] in ".%,":
            merged[-1] = dict(merged[-1], w=merged[-1]["w"] + w["w"], e=w["e"])
        else:
            merged.append(dict(w))
    ws = merged
    out, cur = [], []
    for w in ws:
        t = w["w"]
        for k, v in fixes.items():
            t = t.replace(k, v)
        cur.append((chapter_start + w["s"] - start, chapter_start + w["e"] - start, t))
        if len(cur) >= 4 or t.endswith((".", "?", "!")) or t.endswith((",", ":")) and len(cur) >= 2:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    cues = []
    for i, c in enumerate(out):
        s0 = max(c[0][0], 0)
        e0 = out[i + 1][0][0] if i + 1 < len(out) else min(c[-1][1] + 0.4, end - start)
        txt = " ".join(x[2] for x in c).replace(" -", "-")
        txt = re.sub(r"(\d) \.(\d)", r"\1.\2", txt)  # "74 .8%" -> "74.8%"
        cues.append((s0, e0, txt))
    return cues


def caption_png(text, path):
    im = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font("ArchivoBlack-Regular.ttf", 76)
    lines = textwrap.wrap(text, width=18)[:2]
    y = 0
    for ln in lines:
        lw = f.getlength(ln)
        x = (W - lw) / 2
        d.rectangle((x - 18, y + 6, x + lw + 18, y + 102), fill=INK["yellow"])
        d.text((x, y), ln, font=f, fill=INK["navy"])
        y += 118
    im.save(path)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("video"); a.add_argument("srt")
    a.add_argument("--start", type=float, required=True); a.add_argument("--end", type=float, required=True)
    a.add_argument("--hook", required=True); a.add_argument("--out", required=True)
    a.add_argument("--max-mb", type=float, default=9.5)
    a.add_argument("--words", help="alignment words json of the chapter (preferred over the srt)")
    a.add_argument("--chapter-start", type=float, default=0.0)
    a.add_argument("--stills", help="JSON list or file: [{at, dur, prompt}] Antigravity 9:16 stills shown full frame (captions stay on top)")
    a.add_argument("--fix", default="", help="misheard=Script,other=Fix")
    o = a.parse_args()
    dur = o.end - o.start
    tmp = Path(tempfile.mkdtemp(prefix="short_"))
    background(o.hook, tmp / "bg.png")
    fixes = dict(p.split("=", 1) for p in o.fix.split(",") if "=" in p)
    cues = word_cues(o.words, o.chapter_start, o.start, o.end, fixes) if o.words else [(max(s, o.start) - o.start, min(e, o.end) - o.start, t) for s, e, t in srt_cues(o.srt) if e > o.start and s < o.end]
    inputs = ["-ss", f"{o.start:.3f}", "-t", f"{dur:.3f}", "-i", o.video, "-loop", "1", "-t", f"{dur:.3f}", "-i", str(tmp / "bg.png")]
    fl = [f"[0:v]scale={W}:608,setsar=1[film]", f"[1:v][film]overlay=0:{VID_Y}[b0]"]
    last = "b0"
    st_in = []
    if o.stills:
        import json, sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
        from pipeline import shorts as manifest
        raw = Path(o.stills).read_text() if Path(o.stills).exists() else o.stills
        out_p = Path(o.out)
        st = manifest.stills(out_p.parent.parent, out_p.stem, json.loads(raw), "mark2market")
        st_in, st_f, last = manifest.still_filter(2, st, last, 30)
        fl += st_f
        inputs += st_in
    n0 = 2 + len(st_in) // 2   # caption inputs follow the still inputs
    for i, (s, e, t) in enumerate(cues):
        caption_png(t, tmp / f"c{i}.png")
        inputs += ["-i", str(tmp / f"c{i}.png")]
        fl.append(f"[{last}][{n0 + i}:v]overlay=0:{CAP_Y}:enable='between(t,{s:.3f},{e:.3f})'[b{i + 1}]")
        last = f"b{i + 1}"
    fl.append(f"[0:a]afade=t=in:d=0.25,afade=t=out:st={max(dur - 0.8, 0):.3f}:d=0.8[a]")
    audio_k = 128
    vk = int(o.max_mb * 8 * 1000 / dur - audio_k - 40)  # kbit/s, with container headroom
    Path(o.out).parent.mkdir(parents=True, exist_ok=True)
    common = inputs + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-map", "[a]",
                       "-c:v", "libx264", "-preset", "slow", "-b:v", f"{vk}k", "-pix_fmt", "yuv420p", "-r", "30"]
    log = str(tmp / "pass")
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + common + ["-pass", "1", "-passlogfile", log, "-an", "-f", "mp4", "/dev/null"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + common + ["-pass", "2", "-passlogfile", log, "-c:a", "aac", "-b:a", f"{audio_k}k",
                                                               "-movflags", "+faststart", o.out], check=True)
    mb = Path(o.out).stat().st_size / 1e6
    print(f"{o.out}  {dur:.1f}s  {mb:.2f} MB  video {vk} kbit/s  {len(cues)} captions")


if __name__ == "__main__":
    main()
