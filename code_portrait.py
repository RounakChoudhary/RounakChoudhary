#!/usr/bin/env python3
"""Render the GitHub avatar as a blue code-text portrait (portrait.svg).

Idea (from the reference screenshot): a portrait formed entirely by tiny
programming tokens on a dark background -- bright areas of the photo become
light-blue code words, the dark hair/shadows become deep-blue words, and a
vivid cyan accent picks out the smile. The README embeds the SVG; GitHub
renders it as an image, so the theme is always the same blue-on-navy.

Usage:
    pip install pillow
    python code_portrait.py                 # download avatar, write portrait.svg
    python code_portrait.py me.jpg          # from a local photo
    python code_portrait.py --preview png   # also render a PNG preview (Pillow)

The crop defaults are tuned to the current avatar (head + shoulders).
Override with --crop x0,y0,x1,y1 (fractions) if the picture changes.
"""
import argparse, io, random, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

USER = "RounakChoudhary"
DEFAULT_CROP = (0.525, 0.32, 0.675, 0.515)   # face + hair, (x0, y0, x1, y1)
TOKENS = ["if", "fn", "=>", "{}", "[]", "++", "--", "::", "->", "01", "10",
          "x;", "y;", "{;", "};", "a=", "b=", "0x", "1;", "i+", "n;"]
ACCENT = (34, 211, 238)        # vivid cyan for the smile line
COLS, ROWS = 44, 54
MARGIN = 36
SVG_W, SVG_H = 760, 880


def load(src):
    if src:
        return Image.open(src)
    url = f"https://github.com/{USER}.png?size=800"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return Image.open(io.BytesIO(urllib.request.urlopen(req).read()))


def hexcol(rgb):
    return "#%02x%02x%02x" % rgb


def build_cells(img, crop):
    """Return (cols, rows) grid of (token, rgb, opacity)."""
    w, h = img.convert("RGB").size
    box = tuple(int(v * d) for v, d in zip(crop, (w, h, w, h)))
    photo = img.convert("RGB").crop(box)
    gray = ImageOps.grayscale(photo)
    cw, ch = gray.size
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).ellipse([cw * 0.04, ch * 0.03, cw * 0.92, ch * 0.97], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(cw * 0.045))
    small = gray.resize((COLS, ROWS), Image.LANCZOS)
    small = ImageOps.autocontrast(small, cutoff=1)
    msmall = mask.resize((COLS, ROWS), Image.LANCZOS)
    rng = random.Random(7)
    # Smile accent box in crop-relative coords (mouth area of the tuned crop)
    mx0, my0, mx1, my1 = 0.35, 0.72, 0.80, 0.88
    cells = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            tok = rng.choice(TOKENS)
            if msmall.getpixel((c, r)) < 128:
                row.append((tok, (37, 64, 110), 0.0))  # outside oval: blank (clean vignette)
                continue
            v = small.getpixel((c, r))
            raw = v / 255.0
            # Bold 3-tone posterize: white skin/teeth, mid-blue tee/shadow, deep-blue hair/eyes
            if v >= 175:
                rgb, opacity = (232, 246, 255), 1.0
            elif v >= 105:
                rgb, opacity = (79, 156, 249), 0.92
            elif v >= 55:
                rgb, opacity = (37, 99, 235), 0.85
            else:
                rgb, opacity = (30, 64, 175), 0.78
            fx, fy = c / COLS, r / ROWS
            if mx0 <= fx <= mx1 and my0 <= fy <= my1 and raw < 0.45:
                rgb, opacity = ACCENT, 1.0  # cyan smile line
            row.append((tok, rgb, round(opacity, 2)))
        cells.append(row)
    return cells


def write_svg(cells, path):
    cw = (SVG_W - 2 * MARGIN) / COLS
    ch = (SVG_H - 2 * MARGIN) / ROWS
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SVG_W} {SVG_H}" '
        f'width="{SVG_W}" height="{SVG_H}" role="img" aria-label="Code portrait of {USER}">',
        "<defs>",
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0" stop-color="#0a1f44"/><stop offset="0.55" stop-color="#071224"/>',
        '<stop offset="1" stop-color="#0b2a5b"/></linearGradient>',
        '<radialGradient id="glow" cx="0.5" cy="0.42" r="0.55">',
        '<stop offset="0" stop-color="#2563eb" stop-opacity="0.35"/>',
        '<stop offset="1" stop-color="#2563eb" stop-opacity="0"/></radialGradient>',
        "</defs>",
        f'<rect width="{SVG_W}" height="{SVG_H}" rx="28" fill="url(#bg)"/>',
        f'<rect width="{SVG_W}" height="{SVG_H}" rx="28" fill="url(#glow)"/>',
        '<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="11" font-weight="600" textLength="{cw * 0.94:.1f}" lengthAdjust="spacingAndGlyphs">',
    ]
    for r, row in enumerate(cells):
        y = MARGIN + (r + 0.78) * ch
        for c, (tok, rgb, opacity) in enumerate(row):
            if opacity <= 0.0:
                continue
            x = MARGIN + c * cw
            esc = tok.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            out.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{hexcol(rgb)}" '
                       f'opacity="{opacity}">{esc}</text>')
    out.append("</g></svg>")
    open(path, "w", encoding="utf-8").write("\n".join(out))


def write_preview(cells, path):
    """PNG approximation of the SVG (for local visual checking)."""
    scale = 2
    canvas = Image.new("RGB", (SVG_W * scale, SVG_H * scale), (7, 18, 36))
    glow = Image.new("L", canvas.size, 0)
    gd = ImageDraw.Draw(glow)
    gw, gh = canvas.size
    gd.ellipse([gw * 0.12, gh * 0.02, gw * 0.88, gh * 0.84], fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    canvas = Image.composite(Image.new("RGB", canvas.size, (29, 78, 216)), canvas, glow.point(lambda v: v // 3))
    d = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 21)
    cw = (SVG_W - 2 * MARGIN) / COLS * scale
    ch = (SVG_H - 2 * MARGIN) / ROWS * scale
    for r, row in enumerate(cells):
        for c, (tok, rgb, opacity) in enumerate(row):
            if opacity <= 0.0:
                continue
            col = tuple(round(bg + (fg - bg) * opacity) for bg, fg in zip((7, 18, 36), rgb))
            d.text((MARGIN * scale + c * cw, MARGIN * scale + r * ch), tok, font=font, fill=col)
    canvas.save(path)


def parse_crop(text):
    vals = tuple(float(v) for v in text.split(","))
    if len(vals) != 4 or not (0.0 <= vals[0] < vals[2] <= 1.0 and 0.0 <= vals[1] < vals[3] <= 1.0):
        raise argparse.ArgumentTypeError(f"bad --crop value: {text!r} (want x0,y0,x1,y1 within 0..1)")
    return vals


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", nargs="?")
    ap.add_argument("--crop", type=parse_crop, default=DEFAULT_CROP)
    ap.add_argument("--out", default="portrait.svg")
    ap.add_argument("--preview", nargs="?", const="portrait_preview.png", default=None)
    a = ap.parse_args()
    cells = build_cells(load(a.image), a.crop)
    write_svg(cells, a.out)
    print(f"Wrote {a.out} ({COLS}x{ROWS} code cells)")
    if a.preview:
        write_preview(cells, a.preview)
        print(f"Wrote preview {a.preview}")


if __name__ == "__main__":
    main()
