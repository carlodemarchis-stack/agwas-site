#!/usr/bin/env python3
"""Square logos to lay over 16:9 video: the four bars plus the name or the initials,
transparent (white or ink text) and on a solid ink tile.

    python3 brand/export/make_video_logo.py

Writes video-logo-*.svg next to the other brand sources and video-logo-*-2160.png here.
The PNGs are rendered by a headless Chromium (Brave or Chrome) with a transparent page.
"""
import pathlib, re, subprocess, sys
from fontTools.ttLib import TTCollection
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = pathlib.Path(__file__).resolve().parent
BRAND = HERE.parent
SIZE = 2160          # px, square
MARGIN = 0.08        # of the square, left and right
TILE_MARGIN = 0.14   # the same, when the square is a solid tile
WHITE, INK = "#ffffff", "#111111"
BROWSERS = ["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def inner(svg):
    return re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)


def initials_path(text, width, fill):
    """AGWAS in Helvetica Neue Medium, outlined, scaled to `width`; returns (path, cap height)."""
    font = next(f for f in TTCollection("/System/Library/Fonts/HelveticaNeue.ttc").fonts
                if f["name"].getDebugName(4) == "Helvetica Neue Medium")
    glyphs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    names = [cmap[ord(c)] for c in text]
    lsb = hmtx[names[0]][1]
    # the ink runs from the first glyph's left bearing to the last glyph's right edge
    pen0 = SVGPathPen(glyphs)
    advance = sum(hmtx[n][0] for n in names)
    from fontTools.pens.boundsPen import BoundsPen
    bp = BoundsPen(glyphs); x = 0
    for n in names:
        glyphs[n].draw(TransformPen(bp, (1, 0, 0, 1, x, 0))); x += hmtx[n][0]
    x0, y0, x1, y1 = bp.bounds
    k = width / (x1 - x0)
    x = 0
    for n in names:
        glyphs[n].draw(TransformPen(pen0, (k, 0, 0, -k, (x - x0) * k, 0))); x += hmtx[n][0]
    cap = font["OS/2"].sCapHeight * k
    return '<path d="%s" fill="%s"/>' % (pen0.getCommands(), fill), cap


def square(body, w, h, tile=None):
    """Centre a w×h drawing in a square viewBox with side margins; `tile` fills the square behind it."""
    side = w / (1 - 2 * (TILE_MARGIN if tile else MARGIN))
    back = '<rect width="%.2f" height="%.2f" rx="%.2f" fill="%s"/>' % (side, side, side / 8, tile) if tile else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.2f %.2f">%s'
            '<g transform="translate(%.2f %.2f)">%s</g></svg>') % (side, side, back, (side - w) / 2, (side - h) / 2, body)


def build():
    out = {}
    bars = inner((BRAND / "mark-dissolve-wide.svg").read_text())
    for tone, fill in (("on-dark", WHITE), ("on-light", INK)):
        # the name: the stacked lockup as it is
        src = "lockup-stacked-on-dark.svg" if tone == "on-dark" else "lockup-stacked.svg"
        name = inner((BRAND / src).read_text())
        out["video-logo-name-%s" % tone] = square(name, 120, 55.90)
        # the initials, as wide as the bars and their particles
        path, cap = initials_path("AGWAS", 118.6, fill)
        gap = 9.0
        body = bars + '<g transform="translate(0 %.2f)">%s</g>' % (30.9 + gap + cap, path)
        out["video-logo-agwas-%s" % tone] = square(body, 118.6, 30.9 + gap + cap)
        if tone == "on-dark":   # solid ink tile, for footage that changes under the logo
            out["video-logo-name-tile"] = square(name, 120, 55.90, tile=INK)
            out["video-logo-agwas-tile"] = square(body, 118.6, 30.9 + gap + cap, tile=INK)
    return out


def render(svg_path, png_path):
    browser = next(b for b in BROWSERS if pathlib.Path(b).exists())
    page = svg_path.with_suffix(".html")
    page.write_text('<!doctype html><style>html,body{margin:0;background:transparent}'
                    'svg{display:block;width:%dpx;height:%dpx}</style>%s' % (SIZE, SIZE, svg_path.read_text()))
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--default-background-color=00000000", "--force-device-scale-factor=1",
                        "--window-size=%d,%d" % (SIZE, SIZE), "--screenshot=%s" % png_path,
                        page.as_uri()], check=True, timeout=90,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        page.unlink()


if __name__ == "__main__":
    for name, svg in build().items():
        svg_path = BRAND / (name + ".svg")
        svg_path.write_text(svg)
        png = HERE / ("%s-%d.png" % (name, SIZE))
        render(svg_path, png)
        print(png.name)
