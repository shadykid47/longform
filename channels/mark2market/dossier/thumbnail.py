"""Halftone Dossier thumbnail (1280x720): a licensed real photo printed as navy halftone dots on paper,
a big red figure and a short navy line on a yellow highlighter band. Only the 5 inks.

Usage: .venv/bin/python channels/mark2market/dossier/thumbnail.py <photo> <out.jpg> --big "-$900B" --line "THE 12 DAYS"
       [--crop x0 y0 x1 y1] [--stamp "CASE FILE"]
The photo must be licensed for reuse (see assets/IMAGE-SOURCES.md). Never an AI likeness of a real person.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

INK = dict(paper=(240, 230, 207), navy=(20, 33, 61), cobalt=(47, 86, 200), yellow=(244, 182, 38), red=(213, 52, 42))
FONTS = Path(__file__).parent / "fonts"
W, H = 1280, 720


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def halftone(img, box, cell=9, gamma=0.7):
    """Navy dots on paper; dot area follows darkness. img is cropped and fitted to box (w, h)."""
    w, h = box
    g = ImageOps.autocontrast(ImageOps.fit(img.convert("L"), (w, h), Image.LANCZOS), cutoff=1)
    g = g.filter(ImageFilter.UnsharpMask(radius=2, percent=120))
    out = Image.new("RGB", (w * 2, h * 2), INK["paper"])  # draw at 2x, then downsample for clean dots
    d = ImageDraw.Draw(out)
    px = g.load()
    c2 = cell * 2
    for yy in range(0, h, cell):
        off = (cell // 2) if (yy // cell) % 2 else 0
        for xx in range(-off, w, cell):
            sx, sy = min(max(xx + cell // 2, 0), w - 1), min(yy + cell // 2, h - 1)
            dark = 1 - (px[sx, sy] / 255) ** gamma
            r = c2 * 0.62 * dark ** 0.8
            if r > 0.6:
                cx, cy = (xx + cell / 2) * 2, (yy + cell / 2) * 2
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=INK["navy"])
    return out.resize((w, h), Image.LANCZOS)


def fit_text(text, name, max_w, start):
    size = start
    while size > 20 and font(name, size).getlength(text) > max_w:
        size -= 4
    return font(name, size)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("photo"); a.add_argument("out")
    a.add_argument("--big", required=True); a.add_argument("--line", required=True)
    a.add_argument("--crop", type=int, nargs=4); a.add_argument("--stamp", default="CASE FILE")
    o = a.parse_args()

    src = Image.open(o.photo)
    if o.crop:
        src = src.crop(tuple(o.crop))
    canvas = Image.new("RGB", (W, H), INK["paper"])
    pw = 640
    canvas.paste(halftone(src, (pw, H)), (W - pw, 0))
    d = ImageDraw.Draw(canvas)
    d.rectangle((W - pw - 6, 0, W - pw, H), fill=INK["navy"])  # print edge

    # big figure: red with navy offset shadow
    fb = fit_text(o.big, "BagelFatOne-Regular.ttf", W - pw - 90, 260)
    fl = fit_text(o.line, "ArchivoBlack-Regular.ttf", W - pw - 120, 92)
    asc, desc = fl.getmetrics()
    bh = fb.getbbox(o.big)[3]
    bx, by = 48, (H - (bh + 40 + asc + desc)) // 2 + 30
    d.text((bx + 9, by + 9), o.big, font=fb, fill=INK["navy"])
    d.text((bx, by), o.big, font=fb, fill=INK["red"])

    # line on a yellow highlighter band
    lw = fl.getlength(o.line)
    ly = by + bh + 40
    d.rectangle((bx - 10, ly - 4, bx + lw + 18, ly + asc + desc - 6), fill=INK["yellow"])
    d.text((bx + 4, ly), o.line, font=fl, fill=INK["navy"])

    # stamp, rotated
    fs = font("AlfaSlabOne-Regular.ttf", 40)
    sw = int(fs.getlength(o.stamp)) + 40
    st = Image.new("RGBA", (sw, 74), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rectangle((2, 2, sw - 3, 71), outline=INK["red"], width=5)
    sd.text((20, 12), o.stamp, font=fs, fill=INK["red"])
    st = st.rotate(6, expand=True, resample=Image.BICUBIC)
    canvas.paste(st, (44, 44), st)

    Path(o.out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(o.out, quality=92)
    print(o.out)


if __name__ == "__main__":
    main()
