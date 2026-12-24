"""make_icons.py: favicon + PWA icons for a revision app.

A single serif letter (Literata semibold by default) in the course accent, on a
rounded square, with a short brass rule under it. Produces everything the
template's index.html and manifest.webmanifest point at:

    icons/favicon.ico        16, 32, 48 (browser tab)
    icons/icon-192.png       PWA / Android
    icons/icon-512.png       PWA splash
    icons/maskable-512.png   full-bleed, glyph inside the 80% safe zone
    icons/apple-touch-icon.png  180, full-bleed (iOS rounds it itself)

With --share it also writes a 1200x630 editorial link-preview card
(icons/share.png) on the warm paper background using --title/--subtitle/--code.

Usage:
    python make_icons.py APP_DIR --letter E --accent "#2B4C7E" --name "ECON101 Revision" --short ECON101 [--font path.ttf|.woff]
    python make_icons.py APP_DIR --share --accent "#2B4C7E" --code ECON101 --title "Economics" --subtitle "Micro & macro"

With --name it also writes APP_DIR/manifest.webmanifest.

The font must be TrueType/OpenType or WOFF (not WOFF2). If --font is omitted the
script uses the Literata bundled in assets/fonts/ (SIL Open Font License).
"""
import argparse, glob, os, sys
from PIL import Image, ImageDraw, ImageFont

CREAM = (255, 253, 248)
PAPER = (248, 244, 236)
BRASS = (196, 154, 74)
INK = (30, 26, 20)
MUTED = (107, 98, 85)
# Tiny optical shifts (fraction of the tile box) for asymmetric letterforms.
OPTICAL_NUDGE = {
    'D': (-0.008, 0.0),
    'F': (0.012, 0.0),
    'P': (0.010, 0.0),
    'Q': (0.0, 0.010),
    'L': (-0.010, 0.0),
    'T': (0.0, -0.006),
}


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def find_font():
    here = os.path.dirname(os.path.abspath(__file__))
    pats = [os.path.join(here, "..", "assets", "fonts", "literata-latin-600-normal.woff"),
            "~/fonts/node_modules/@fontsource/literata/files/literata-latin-600-normal.woff",
            "./node_modules/@fontsource/literata/files/literata-latin-600-normal.woff",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"]
    for p in pats:
        for m in glob.glob(os.path.expanduser(p)):
            return m
    sys.exit("No font found: pass --font path/to/serif.ttf")


def _glyph_mask(letter, font_path, fs):
    """Draw letter on an L mask and return the cropped mask of actual inked pixels."""
    fs = max(1, int(fs))
    font = ImageFont.truetype(font_path, fs)
    pad = max(16, fs // 2)
    canvas = Image.new("L", (fs * 2 + pad * 2, fs * 3 + pad * 2), 0)
    ImageDraw.Draw(canvas).text((pad, pad), letter, font=font, fill=255)
    bbox = canvas.getbbox()
    if not bbox:
        return Image.new("L", (1, 1), 0), font
    return canvas.crop(bbox), font


def render(size, letter, accent, font_path, full_bleed, safe=0.8, ss=4):
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if full_bleed:
        d.rectangle([0, 0, S, S], fill=accent)
        box = S * safe
        off = (S - box) / 2
    else:
        r = S * 0.22
        d.rounded_rectangle([0, 0, S - 1, S - 1], r, fill=accent)
        box = S
        off = 0
    # fit the actual inked glyph height (no side-bearing drift) to ~52% of the box
    fs0 = int(box * 0.9)
    mask0, _ = _glyph_mask(letter, font_path, fs0)
    scale = (box * 0.52) / max(1, mask0.height)
    mask, _ = _glyph_mask(letter, font_path, max(1, round(fs0 * scale)))
    gw, gh = mask.width, mask.height
    dx, dy = OPTICAL_NUDGE.get(letter, (0.0, 0.0))
    cx = off + box / 2 + dx * box
    top = off + box * 0.18 + dy * box
    gx = round(cx - gw / 2)
    gy = round(top)
    im.paste(CREAM + (255,), (gx, gy), mask)
    # brass rule
    rw, rh = box * 0.34, max(ss * 2, box * 0.045)
    ry = top + gh + box * 0.075
    d.rounded_rectangle([cx - rw / 2, ry, cx + rw / 2, ry + rh], rh / 2, fill=BRASS)
    return im.resize((size, size), Image.LANCZOS)


def _wrap_text(draw, text, font, max_width):
    words = str(text).split()
    lines, cur = [], ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if draw.textlength(trial, font=font) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_share(title, subtitle, code, accent, font_path, letter=None,
                 width=1200, height=630):
    """Crisp 1200x630 editorial share card on warm paper using the course accent."""
    im = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(im)
    tile_letter = (letter or (code or title or 'R').strip()[:1] or 'R').upper()
    accent_rgb = hex2rgb(accent) if isinstance(accent, str) else tuple(accent)

    # left accent spine
    d.rounded_rectangle([80, 92, 92, 540], 6, fill=accent_rgb)

    # eyebrow: code · REVISION KIT
    eyebrow = ((code.strip().upper() + ' · ') if code and code.strip() else '') + 'REVISION KIT'
    f_eyebrow = ImageFont.truetype(font_path, 26)
    d.text((132, 88), eyebrow, font=f_eyebrow, fill=accent_rgb)

    # accent tile with letter at top right
    tile = render(128, tile_letter, accent_rgb, font_path, False, ss=2)
    im.paste(tile, (width - 128 - 80, 80), tile.getchannel('A'))

    # title
    title = (title or code or 'Revision Kit').strip()
    max_title_w = width - 132 - 80 - 170
    fs = 82
    while fs > 40:
        f_title = ImageFont.truetype(font_path, fs)
        lines = _wrap_text(d, title, f_title, max_title_w)
        if len(lines) <= 3:
            break
        fs -= 4
    line_h = int(fs * 1.14)
    y = 154
    for line in lines:
        d.text((132, y), line, font=f_title, fill=INK)
        y += line_h

    # subtitle
    if subtitle and subtitle.strip():
        sfs = 34
        max_sub_w = width - 132 - 80
        while sfs > 22:
            f_sub = ImageFont.truetype(font_path, sfs)
            sub_lines = _wrap_text(d, subtitle, f_sub, max_sub_w)
            if len(sub_lines) <= 2:
                break
            sfs -= 2
        y += 16
        for line in sub_lines:
            d.text((132, y), line, font=f_sub, fill=MUTED)
            y += int(sfs * 1.28)

    # footer
    f_foot = ImageFont.truetype(font_path, 22)
    d.text((132, height - 82), 'Revision Kit · offline revision app', font=f_foot, fill=MUTED)
    d.rounded_rectangle([width - 80 - 40, height - 76, width - 80, height - 72], 2, fill=BRASS)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app")
    ap.add_argument("--letter")
    ap.add_argument("--accent", required=True)
    ap.add_argument("--font")
    ap.add_argument("--name", help="app name for manifest.webmanifest, e.g. 'ECON101 Revision'")
    ap.add_argument("--short", help="short name under the home-screen icon, e.g. 'ECON101'")
    ap.add_argument("--bg", default="#F8F4EC", help="splash background (the engine's paper colour)")
    ap.add_argument("--share", action="store_true", help="also write icons/share.png (1200x630)")
    ap.add_argument("--title", help="share card title")
    ap.add_argument("--subtitle", help="share card subtitle")
    ap.add_argument("--code", help="share card course code eyebrow, e.g. ECON101")
    a = ap.parse_args()
    if not a.letter and not a.share:
        ap.error("--letter is required unless --share is used")
    font = a.font or find_font()
    acc = hex2rgb(a.accent)
    out = os.path.join(a.app, "icons")
    os.makedirs(out, exist_ok=True)

    if a.letter or not a.share:
        render(192, a.letter, acc, font, False).save(os.path.join(out, "icon-192.png"))
        render(512, a.letter, acc, font, False).save(os.path.join(out, "icon-512.png"))
        render(512, a.letter, acc, font, True).save(os.path.join(out, "maskable-512.png"))
        render(180, a.letter, acc, font, True, safe=0.86).save(os.path.join(out, "apple-touch-icon.png"))
        big = render(256, a.letter, acc, font, False)
        big.save(os.path.join(out, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])

    if a.share:
        card = render_share(a.title, a.subtitle, a.code, acc, font, letter=a.letter)
        card.save(os.path.join(out, "share.png"), optimize=True)

    if a.name:
        import json
        man = {"name": a.name, "short_name": a.short or a.name, "start_url": "./", "scope": "./", "display": "standalone",
               "background_color": a.bg, "theme_color": a.accent,
               "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                         {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
                         {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
        json.dump(man, open(os.path.join(a.app, "manifest.webmanifest"), "w"), indent=1, ensure_ascii=False)
    print("icons written to", out, "using", os.path.basename(font))


if __name__ == "__main__":
    main()
