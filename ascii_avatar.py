#!/usr/bin/env python3
"""Turn your GitHub avatar into a black-and-white ASCII portrait and inject it into README.md.

Usage:
    pip install pillow
    python ascii_avatar.py                 # downloads avatar, rewrites README.md
    python ascii_avatar.py me.jpg --width 70
    python ascii_avatar.py --light         # for light-mode readers (dark chars = dark pixels)

Time: O(W*H) over the resized image. Space: O(W*H).
"""
import argparse, io, re, sys, urllib.request
from PIL import Image, ImageOps, ImageEnhance

USER = "RounakChoudhary"
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"  # dark -> light

def load(src):
    if src:
        return Image.open(src)
    url = f"https://github.com/{USER}.png?size=400"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return Image.open(io.BytesIO(urllib.request.urlopen(req).read()))

def to_ascii(img, width, light):
    img = ImageOps.grayscale(img.convert("RGB"))
    img = ImageOps.autocontrast(img, cutoff=2)          # stretch histogram
    img = ImageEnhance.Contrast(img).enhance(1.4)
    h = max(1, int(img.height / img.width * width * 0.5))  # chars are ~2x taller than wide
    img = img.resize((width, h), Image.LANCZOS)
    ramp = RAMP[::-1] if light else RAMP                 # light mode: dark pixel -> dense char
    px = img.load()
    rows = []
    for y in range(h):
        row = "".join(ramp[px[x, y] * (len(ramp) - 1) // 255] for x in range(width))
        rows.append(row.rstrip())
    return "\n".join(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?")
    ap.add_argument("--width", type=int, default=64)
    ap.add_argument("--light", action="store_true")
    ap.add_argument("--readme", default="README.md")
    a = ap.parse_args()
    art = to_ascii(load(a.image), a.width, a.light)
    try:
        txt = open(a.readme, encoding="utf-8").read()
    except FileNotFoundError:
        print(art); return
    block = f"<!--ASCII-START-->\n```text\n{art}\n```\n<!--ASCII-END-->"
    new, n = re.subn(r"<!--ASCII-START-->.*?<!--ASCII-END-->", lambda m: block, txt, flags=re.S)
    if n == 0:
        sys.exit("Markers not found in README.md")
    open(a.readme, "w", encoding="utf-8").write(new)
    print(f"Injected {art.count(chr(10))+1} lines into {a.readme}")

if __name__ == "__main__":
    main()
