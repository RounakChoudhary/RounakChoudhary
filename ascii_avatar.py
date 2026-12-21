#!/usr/bin/env python3
"""Turn your GitHub avatar into a recognizable ASCII portrait in README.md.

Why this version looks different from a naive converter
--------------------------------------------------------
The avatar is a busy outdoor photo (waterfall, rocks, trees) where the face
occupies only ~15% of the frame. Squashing the whole square into 64 characters
with a 70-character ramp produces texture noise, not a portrait. So this
script, by default:

1. Crops to the face/hair bounding box (tuned fractions below, override with
   --crop / --no-crop).
2. Applies an oval vignette, blanking the cluttered background corners.
3. Posterizes to 5 mid-tone glyphs (# * + = :). Mid-tone glyphs have partial
   ink coverage, so the portrait stays visible on BOTH GitHub light themes
   (positive image) and dark themes (negative image) -- a full "space..@"
   ramp vanishes at one extreme on one of the themes.

Usage:
    pip install pillow
    python ascii_avatar.py                  # download avatar, rewrite README.md
    python ascii_avatar.py me.jpg           # from a local photo
    python ascii_avatar.py --width 96
    python ascii_avatar.py --crop 0.50,0.30,0.70,0.52
    python ascii_avatar.py --no-crop        # full-frame conversion
    python ascii_avatar.py --dark-bg        # dense chars = bright pixels

Time: O(W*H) over the resized crop. Space: O(W*H).
"""
import argparse, io, re, sys, urllib.request
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

USER = "RounakChoudhary"
# Face + hair bounding box in the current avatar, as (x0, y0, x1, y1) fractions.
# Adjust if the profile picture changes a lot; --crop overrides at runtime.
DEFAULT_CROP = (0.53, 0.315, 0.67, 0.505)
# Dark -> bright. Partial-coverage glyphs only: visible on light AND dark themes.
RAMP = "#*+=:"
# Brightness thresholds separating the 5 poster levels.
BUCKETS = (70, 105, 145, 185)


def load(src):
    if src:
        return Image.open(src)
    url = f"https://github.com/{USER}.png?size=800"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return Image.open(io.BytesIO(urllib.request.urlopen(req).read()))


def parse_crop(text):
    try:
        vals = tuple(float(v) for v in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"bad --crop value: {text!r} (want x0,y0,x1,y1)")
    if len(vals) != 4 or not (0.0 <= vals[0] < vals[2] <= 1.0 and 0.0 <= vals[1] < vals[3] <= 1.0):
        raise argparse.ArgumentTypeError(f"bad --crop value: {text!r} (want x0,y0,x1,y1 within 0..1)")
    return vals


def to_ascii(img, width, crop, dark_bg):
    img = img.convert("RGB")
    mask = None
    if crop:
        w, h = img.size
        box = tuple(int(v * d) for v, d in zip(crop, (w, h, w, h)))
        img = img.crop(box)
    gray = ImageOps.grayscale(img)
    if crop:  # oval vignette: blank the background corners outside the head
        cw, ch = gray.size
        mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(mask).ellipse([cw * 0.03, ch * 0.02, cw * 0.97, ch * 0.98], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(cw * 0.06))
        gray = Image.composite(gray, Image.new("L", (cw, ch), 255), mask)
    # Characters are ~2x taller than wide, hence the 0.5 aspect factor.
    h = max(1, int(width * gray.height / gray.width * 0.5))
    im = gray.resize((width, h), Image.LANCZOS)
    im = ImageOps.autocontrast(im, cutoff=1)
    im = ImageEnhance.Contrast(im).enhance(1.3)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=2))
    mpx = mask.resize((width, h), Image.LANCZOS).load() if mask is not None else None
    ramp = RAMP[::-1] if dark_bg else RAMP  # index 0 = darkest bucket
    px = im.load()
    rows = []
    for y in range(h):
        row = []
        for x in range(width):
            if mpx is not None and mpx[x, y] < 128:
                row.append(" ")
                continue
            idx = sum(px[x, y] >= b for b in BUCKETS)  # 0 darkest .. 4 brightest
            row.append(ramp[idx])
        rows.append("".join(row).rstrip())
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", nargs="?")
    ap.add_argument("--width", type=int, default=80)
    ap.add_argument("--crop", type=parse_crop, default=DEFAULT_CROP,
                    help="face box x0,y0,x1,y1 as fractions (default: tuned to current avatar)")
    ap.add_argument("--no-crop", action="store_true", help="convert the full frame, no oval vignette")
    ap.add_argument("--dark-bg", action="store_true",
                    help="dense chars = bright pixels (for dark-only viewers)")
    ap.add_argument("--light", action="store_true",
                    help="accepted for compatibility; the default ramp is already light-theme safe")
    ap.add_argument("--readme", default="README.md")
    a = ap.parse_args()
    crop = None if a.no_crop else a.crop
    art = to_ascii(load(a.image), a.width, crop, a.dark_bg)
    assert "```" not in art, "portrait would break the README code fence"
    try:
        txt = open(a.readme, encoding="utf-8").read()
    except FileNotFoundError:
        print(art)
        return
    block = f"<!--ASCII-START-->\n```text\n{art}\n```\n<!--ASCII-END-->"
    new, n = re.subn(r"<!--ASCII-START-->.*?<!--ASCII-END-->", lambda m: block, txt, flags=re.S)
    if n == 0:
        sys.exit("Markers not found in README.md")
    open(a.readme, "w", encoding="utf-8").write(new)
    print(f"Injected {art.count(chr(10)) + 1} lines into {a.readme}")


if __name__ == "__main__":
    main()
