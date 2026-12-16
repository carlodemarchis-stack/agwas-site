#!/usr/bin/env python3
"""Square logos to lay over 16:9 video: the four bars with the name below on one line.
Three finishes: a solid black square, and transparent with white or ink text.

    python3 brand/export/make_video_logo.py

Writes video-logo-*.svg next to the other brand sources and video-logo-*-2160.png here.
The name is never abbreviated: the drawing is the stacked lockup, unchanged.
The PNGs are rendered by a headless Chromium (Brave or Chrome) with a transparent page.
"""
import pathlib, re, subprocess

HERE = pathlib.Path(__file__).resolve().parent
BRAND = HERE.parent
SIZE = 2160          # px, square
MARGIN = 0.07        # of the square, left and right
BLACK = "#000000"
W, H = 120, 55.90    # the lockup's own viewBox
BROWSERS = ["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def inner(svg):
    return re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)


def square(body, w, h, back=None):
    """Centre a w×h drawing in a square viewBox with side margins; `back` fills the whole square."""
    side = w / (1 - 2 * MARGIN)
    rect = '<rect width="%.2f" height="%.2f" fill="%s"/>' % (side, side, back) if back else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.2f %.2f">%s'
            '<g transform="translate(%.2f %.2f)">%s</g></svg>') % (side, side, rect, (side - w) / 2, (side - h) / 2, body)


def build():
    # the stacked lockup as it is: bars, then the name on one line
    white = inner((BRAND / "lockup-stacked-on-dark.svg").read_text())
    ink = inner((BRAND / "lockup-stacked.svg").read_text())
    return {"video-logo-black": square(white, W, H, back=BLACK),       # solid black square, over any footage
            "video-logo-on-dark": square(white, W, H),                 # transparent, dark footage
            "video-logo-on-light": square(ink, W, H)}                  # transparent, light backgrounds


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
