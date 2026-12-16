#!/usr/bin/env python3
"""Square logos to lay over 16:9 video: the four bars with the name below on one line.
A solid black square, the same on black in the logo's own proportion, and a transparent square
with white or ink text.

    python3 brand/export/make_video_logo.py

Writes video-logo-*.svg next to the other brand sources and video-logo-*-2160.png here.
The name is never abbreviated: the drawing is the stacked lockup, unchanged.
The PNGs are rendered by a headless Chromium (Brave or Chrome) with a transparent page.
"""
import pathlib, re, subprocess

HERE = pathlib.Path(__file__).resolve().parent
BRAND = HERE.parent
SIZE = 2160          # px wide
MARGIN = 0.07        # of the square, left and right
BLACK = "#000000"
W, H = 120, 55.90    # the lockup's own viewBox
INK_Y = 1.79, 54.12  # where its drawing starts and ends, top to bottom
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


def wide(body, w, h, back):
    """The drawing in its own proportion, the same margin on all four sides, on a solid `back`."""
    pad = w / (1 - 2 * MARGIN) * MARGIN
    top, bottom = INK_Y                       # the lockup's viewBox has air above the bars and below the name
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.2f %.2f"><rect width="%.2f" height="%.2f" fill="%s"/>'
            '<g transform="translate(%.2f %.2f)">%s</g></svg>') % (w + 2 * pad, bottom - top + 2 * pad, w + 2 * pad,
                                                                   bottom - top + 2 * pad, back, pad, pad - top, body)


def build():
    # the stacked lockup as it is: bars, then the name on one line
    white = inner((BRAND / "lockup-stacked-on-dark.svg").read_text())
    ink = inner((BRAND / "lockup-stacked.svg").read_text())
    return {"video-logo-black": square(white, W, H, back=BLACK),       # solid black square, over any footage
            "video-logo-black-wide": wide(white, W, H, BLACK),         # solid black, the lockup's own proportion
            "video-logo-on-dark": square(white, W, H),                 # transparent, dark footage
            "video-logo-on-light": square(ink, W, H)}                  # transparent, light backgrounds


def pixels(svg):
    """Output size: SIZE wide, height from the viewBox, rounded to an even number."""
    w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    return SIZE, int(round(SIZE * h / w / 2)) * 2


def render(svg_path, png_path, px):
    browser = next(b for b in BROWSERS if pathlib.Path(b).exists())
    page = svg_path.with_suffix(".html")
    page.write_text('<!doctype html><style>html,body{margin:0;background:transparent}'
                    'svg{display:block;width:%dpx;height:%dpx}</style>%s' % (px[0], px[1], svg_path.read_text()))
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--default-background-color=00000000", "--force-device-scale-factor=1",
                        "--window-size=%d,%d" % px, "--screenshot=%s" % png_path,
                        page.as_uri()], check=True, timeout=90,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        page.unlink()


if __name__ == "__main__":
    for name, svg in build().items():
        svg_path = BRAND / (name + ".svg")
        svg_path.write_text(svg)
        px = pixels(svg)
        png = HERE / ("%s-%s.png" % (name, SIZE if px[0] == px[1] else "%dx%d" % px))
        render(svg_path, png, px)
        print(png.name)
