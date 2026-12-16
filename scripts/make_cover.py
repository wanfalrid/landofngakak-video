"""Thumbnail / cover 1080x1920 for TikTok, Reels and Shorts.

usage:
  python3 make_cover.py bg.png cover.png --kicker "BAGAIMANA JIKA... · EP 3" \
      --title "Bumi berhenti|berputar|*1 detik?"

--title: lines separated by "|"; a line starting with "*" is yellow (the keyword).
Title sits in the top block (y 270+), inside the 3:4 crop TikTok shows in the profile grid,
so the render behind it (from render_shots.py --cover) should keep Najwan in the lower half.
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_XB = os.path.join(HERE, "..", "assets", "fonts", "Poppins-ExtraBold.ttf")
INK, YELLOW, WHITE = (27, 21, 48), (255, 210, 63), (255, 255, 255)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bg")
    ap.add_argument("out")
    ap.add_argument("--title", required=True)
    ap.add_argument("--kicker", default="BAGAIMANA JIKA...")
    ap.add_argument("--size", type=int, default=104, help="title font px; shrinks to fit 960 px")
    ap.add_argument("--top", type=int, default=270)
    a = ap.parse_args()

    W, H = 1080, 1920
    img = Image.open(a.bg).convert("RGB")
    s = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    img = img.crop(((img.width - W) // 2, (img.height - H) // 2, (img.width - W) // 2 + W, (img.height - H) // 2 + H))

    lines = [(l[1:], YELLOW) if l.startswith("*") else (l, WHITE) for l in a.title.split("|")]
    size = a.size
    while size > 60:
        f = ImageFont.truetype(FONT_XB, size)
        if max(f.getlength(t) for t, _ in lines) <= 960:
            break
        size -= 4
    f = ImageFont.truetype(FONT_XB, size)
    fk = ImageFont.truetype(FONT_XB, 40)

    # kicker pill
    d = ImageDraw.Draw(img)
    kw = fk.getlength(a.kicker) + 2 * 2 * len(a.kicker)  # letter spacing ~2px
    pw, ph = int(kw + 56), 64
    px, py = (W - pw) // 2, a.top
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=ph // 2, fill=YELLOW)
    x = px + 28
    for ch in a.kicker:
        d.text((x, py + ph // 2), ch, font=fk, fill=INK, anchor="lm")
        x += fk.getlength(ch) + 2

    # title: soft drop shadow, then outlined text
    lh = int(size * 1.08)
    y0 = py + ph + 22
    shadow = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shadow)
    for i, (t, _) in enumerate(lines):
        sd.text((W // 2, y0 + i * lh + 12), t, font=f, anchor="mt", fill=150, stroke_width=6, stroke_fill=150)
    img.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    for i, (t, col) in enumerate(lines):
        d.text((W // 2, y0 + i * lh), t, font=f, anchor="mt", fill=col, stroke_width=max(5, size // 18), stroke_fill=INK)
    img.save(a.out)
    print("cover", a.out, f"title {size}px, bottom at y={y0 + len(lines) * lh}")


main()
