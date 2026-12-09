"""Mark2Market carousel: "What 'material weakness' means", 6 slides, 1080x1350 JPG, Halftone Dossier palette.
Facts come only from NVIDIA's Dec 4 2026 NT 10-Q as summarised in reports/nvidia-factcheck.md (section 1, item 3).
If the 10-Q itself is filed (due ~9 Dec), update slide 5 before approving.

  python3 channels/mark2market/social/make_carousel.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
OUT = HERE / "nvidia-material-weakness"
FONTS = HERE.parent / "dossier/fonts"
INK = dict(paper=(240, 230, 207), navy=(20, 33, 61), cobalt=(47, 86, 200), yellow=(244, 182, 38), red=(213, 52, 42))
W, H, M = 1080, 1350, 80

SLIDES = [
    dict(chip="CASE FILE  |  DEC 4 FILING", head="NVIDIA told the SEC its controls failed.",
         body="Here is what a \"material weakness\" means, and how to spot one in any company. Swipe.", big=True),
    dict(chip="01  THE BASICS", head="Internal control = the checks behind the numbers.",
         body="Who approves spending. Who signs off on revenue. Who must report a conflict of interest. "
              "They exist so the financial reports are right."),
    dict(chip="02  THE TERM", head="A material weakness is a gap, not a proven error.",
         body="It means there is a reasonable chance a big mistake in the financial statements would not be "
              "caught in time. The company has to say so publicly."),
    dict(chip="03  WHAT NVIDIA SAID", head="Two lines from the filing:",
         quotes=["Senior management \"failed to set an appropriate tone at the top.\"",
                 "Senior management \"failed to report their relationships as required.\""],
         source="NVIDIA, Form 12b-25 (NT 10-Q), filed Dec 4, 2026"),
    dict(chip="04  WHAT IT DID NOT SAY", head="It did not say past numbers were wrong.",
         body="The filing says prior financial statements are not misstated. The NT 10-Q is a notice that "
              "the quarterly report would be late, within a 5-day extension."),
    dict(chip="05  CHECK ANY COMPANY", head="Where to look yourself:",
         body="1. SEC EDGAR: search the company, filter for \"NT 10-Q\" or \"NT 10-K\".\n"
              "2. In a 10-K, read Item 9A. In a 10-Q, read Part I, Item 4.\n"
              "3. Search the filing for \"material weakness\".",
         foot="Full NVIDIA story on YouTube: @mark2market-yt\nNot financial advice."),
]


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def wrap(d, text, f, width):
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            test = f"{line} {word}".strip()
            if d.textlength(test, font=f) <= width:
                line = test
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def block(d, text, f, y, fill, gap=1.3):
    for ln in wrap(d, text, f, W - 2 * M):
        d.text((M, y), ln, font=f, fill=fill)
        y += int(f.size * gap)
    return y


def slide(i, s):
    im = Image.new("RGB", (W, H), INK["paper"])
    d = ImageDraw.Draw(im)
    d.rectangle((W - 14, 0, W, H), fill=INK["navy"])                       # print edge, as on the thumbnail
    fc = font("JetBrainsMono.ttf", 30)
    cw = d.textlength(s["chip"], font=fc)
    d.rectangle((M, 90, M + cw + 36, 140), fill=INK["navy"])
    d.text((M + 18, 96), s["chip"], font=fc, fill=INK["paper"])
    fh = font("ArchivoBlack-Regular.ttf", 96 if s.get("big") else 72)
    y = block(d, s["head"], fh, 200, INK["navy"], 1.18)
    d.rectangle((M, y + 20, M + 160, y + 32), fill=INK["red"])
    y += 80
    fb = font("JetBrainsMono.ttf", 40)
    if s.get("body"):
        y = block(d, s["body"], fb, y, INK["navy"], 1.45)
    for q in s.get("quotes", []):
        lines = wrap(d, q, fb, W - 2 * M - 40)
        hgt = len(lines) * 58 + 40
        d.rectangle((M, y, W - M, y + hgt), fill=INK["yellow"])
        for k, ln in enumerate(lines):
            d.text((M + 20, y + 20 + k * 58), ln, font=fb, fill=INK["navy"])
        y += hgt + 30
    if s.get("source"):
        block(d, "Source: " + s["source"], font("JetBrainsMono.ttf", 28), y + 10, INK["cobalt"])
    if s.get("foot"):
        block(d, s["foot"], font("JetBrainsMono.ttf", 32), H - 200, INK["red"])
    d.text((M, H - 70), "MARK2MARKET", font=font("ArchivoBlack-Regular.ttf", 30), fill=INK["navy"])
    d.text((W - M - 70, H - 66), f"{i}/{len(SLIDES)}", font=font("JetBrainsMono.ttf", 28), fill=INK["navy"])
    OUT.mkdir(exist_ok=True)
    im.save(OUT / f"{i:02d}.jpg", quality=92)


if __name__ == "__main__":
    for i, s in enumerate(SLIDES, 1):
        slide(i, s)
    print(f"wrote {len(SLIDES)} slides to {OUT}")
