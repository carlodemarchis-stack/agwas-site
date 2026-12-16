#!/usr/bin/env python3
"""Square logos to lay over 16:9 video: the four bars with the name below, on two lines so the
block fills the square. Three finishes: a solid ink tile, and transparent with white or ink text.

    python3 brand/export/make_video_logo.py

Writes video-logo-*.svg next to the other brand sources and video-logo-*-2160.png here.
The name is never abbreviated: the letters come from the outline in lockup-stacked.svg.
The PNGs are rendered by a headless Chromium (Brave or Chrome) with a transparent page.
"""
import pathlib, re, subprocess

HERE = pathlib.Path(__file__).resolve().parent
BRAND = HERE.parent
SIZE = 2160          # px, square
MARGIN = 0.03        # of the square, left and right, on the transparent versions
TILE_MARGIN = 0.09   # the same, inside the solid tile
WHITE, INK = "#ffffff", "#111111"
WIDTH = 118.6        # the bars and their last particle, in the mark's own units
BARS_TOP, BARS_H = 1.79, 29.02
GAP = 10.0           # bars to the top of the capitals
LEADING = 1.16       # line to line, in font sizes
BROWSERS = ["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def inner(svg):
    return re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)


def name_lines():
    """Split the one-line name outline into 'A Guy With' and 'A Scarf'; returns [(d, x0, x1)], cap height."""
    d = re.search(r'<path transform="[^"]*" d="([^"]+)"', (BRAND / "lockup-stacked.svg").read_text()).group(1)
    lines, cap = [[], []], 0.0
    for sub in re.findall(r"M[^M]*", d):
        xs, ys = [], []
        for cmd, args in re.findall(r"([MLHVQZ])([^MLHVQZ]*)", sub):
            n = [float(v) for v in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", args)]
            if cmd == "H": xs += n
            elif cmd == "V": ys += n
            else: xs += n[0::2]; ys += n[1::2]
        lines[0 if min(xs) < 72 else 1].append((sub, min(xs), max(xs)))   # the space after "With" sits at x 70 to 74
        cap = max(cap, -min(ys))
    return [("".join(s for s, _, _ in ln), min(a for _, a, _ in ln), max(b for _, _, b in ln)) for ln in lines], cap


def block(fill):
    """Bars with the two-line name below, WIDTH wide; returns (svg body, height)."""
    bars = inner((BRAND / "mark-dissolve-wide.svg").read_text())
    (d1, a1, b1), (d2, a2, _) = name_lines()[0]
    cap = name_lines()[1]
    k = WIDTH / (b1 - a1)                      # the longer line spans the bars
    size = cap / 0.714 * k                     # Helvetica Neue capitals are 0.714 of the font size
    base1 = BARS_H + GAP + cap * k
    base2 = base1 + size * LEADING
    text = "".join('<path transform="translate(%.3f %.3f) scale(%.4f)" d="%s" fill="%s"/>' % (-a * k, y, k, d, fill)
                   for d, a, y in ((d1, a1, base1), (d2, a2, base2)))
    return '<g transform="translate(0 %.2f)">%s</g>%s' % (-BARS_TOP, bars, text), base2


def square(body, w, h, tile=None):
    """Centre a w×h drawing in a square viewBox with side margins; `tile` fills the square behind it."""
    side = w / (1 - 2 * (TILE_MARGIN if tile else MARGIN))
    back = '<rect width="%.2f" height="%.2f" rx="%.2f" fill="%s"/>' % (side, side, side / 8, tile) if tile else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.2f %.2f">%s'
            '<g transform="translate(%.2f %.2f)">%s</g></svg>') % (side, side, back, (side - w) / 2, (side - h) / 2, body)


def build():
    white, h = block(WHITE)
    ink, _ = block(INK)
    return {"video-logo-tile": square(white, WIDTH, h, tile=INK),      # over any footage
            "video-logo-on-dark": square(white, WIDTH, h),             # no tile, dark footage
            "video-logo-on-light": square(ink, WIDTH, h)}              # no tile, light backgrounds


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
