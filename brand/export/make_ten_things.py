#!/usr/bin/env python3
"""LinkedIn assets for "10 Things to Consider", the showcase page under A Guy With A Scarf.

    python3 brand/export/make_ten_things.py

A sub-brand: the parent's ink tile, four bars and Helvetica Neue, with a large 10 as its own sign.
Writes ten-things-logo.svg and ten-things-cover.svg next to the other brand sources, and here:
    linkedin-10things-logo-400.png, -1024.png     page logo (LinkedIn asks for 300 x 300 or more, square)
    linkedin-10things-cover-2256x382.png          page cover (shown at 1128 x 191)
Text is outlined with CoreText (tools/textpath.swift), so the SVGs need no font installed.
The PNGs are rendered by a headless Chromium (Brave or Chrome).
"""
import json, pathlib, re, subprocess, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BRAND = HERE.parent
INK, NIGHT, WHITE, GREY = "#111111", "#070910", "#ffffff", "#A8A8A8"
BROWSERS = ["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
BARS_W, BARS_TOP, BARS_H = 118.64, 1.79, 29.02      # the ink of mark-dissolve-wide.svg, in its own units
CAP = 71.4                                           # Helvetica Neue capitals at size 100

_tool = None


def outline(font, text):
    """A line of text at size 100: {"d", "width", "bbox"}; compiled once per run."""
    global _tool
    if _tool is None:
        _tool = pathlib.Path(tempfile.mkdtemp()) / "textpath"
        subprocess.run(["swiftc", "-O", str(HERE / "tools" / "textpath.swift"), "-o", str(_tool)],
                       check=True, stderr=subprocess.DEVNULL)
    return json.loads(subprocess.check_output([str(_tool), font, "100", text]))


def place(o, x, base, fill, size=None, width=None):
    """Put an outline with its left ink edge at x and its baseline at `base`; returns (svg, size, ink width)."""
    x0, _, x1, _ = o["bbox"]
    k = size / 100 if size else width / (x1 - x0)
    return ('<path transform="translate(%.3f %.3f) scale(%.5f)" d="%s" fill="%s"/>' % (x - x0 * k, base, k, o["d"], fill),
            k * 100, (x1 - x0) * k)


def bars(x, y, w):
    """The four bars, w wide, their ink starting at (x, y); returns (svg, height)."""
    body = re.search(r"<svg[^>]*>(.*)</svg>", (BRAND / "mark-dissolve-wide.svg").read_text(), re.S).group(1)
    k = w / BARS_W
    return '<g transform="translate(%.3f %.3f) scale(%.5f)">%s</g>' % (x, y - BARS_TOP * k, k, body), BARS_H * k


def logo():
    """Square tile, 100 units: bars, a bold 10, the three words across the foot."""
    m, gap_top, gap_foot = 12.0, 8.0, 7.5
    w = 100 - 2 * m
    b, bh = bars(m, m, w)
    words, size, _ = place(outline("HelveticaNeue-Medium", "Things to Consider"), m, 100 - m, WHITE, width=w)
    cap = (100 - m - size * CAP / 100 - gap_foot) - (m + bh + gap_top)        # what is left for the 10
    ten, _, _ = place(outline("HelveticaNeue-Bold", "10"), m, m + bh + gap_top + cap, WHITE, size=cap / CAP * 100)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="%s"/>%s%s%s</svg>'
            % (INK, b, ten, words))


def cover():
    """2256 x 382, the parent cover's sizes; everything starts right of the logo, which covers the lower left."""
    W, H = 2256, 382
    x, bw, gap = 640, 372, 50                      # the page logo reaches x 520 on desktop, about 620 on a phone
    b, _ = bars(x, 192 - BARS_H * bw / BARS_W / 2, bw)
    title, _, _ = place(outline("HelveticaNeue-Medium", "10 Things to Consider"), x + bw + gap, 196, WHITE, size=102.2)
    # the parent's second line is 880 px wide: take the same type size from it
    ref = outline("HelveticaNeue", "Carlo De Marchis · sports media, digital, AI")
    sub_size = 880 / (ref["bbox"][2] - ref["bbox"][0]) * 100
    sub, _, _ = place(outline("HelveticaNeue", "by A Guy With A Scarf · sports media, digital, AI"),
                      x + bw + gap + 2, 271, GREY, size=sub_size)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="%s"/>%s%s%s</svg>'
            % (W, H, W, H, NIGHT, b, title, sub))


def render(svg, png, w, h):
    browser = next(b for b in BROWSERS if pathlib.Path(b).exists())
    page = png.with_suffix(".html")
    page.write_text('<!doctype html><style>html,body{margin:0}svg{display:block;width:%dpx;height:%dpx}</style>%s' % (w, h, svg))
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=%d,%d" % (w, h), "--screenshot=%s" % png, page.as_uri()],
                       check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        page.unlink()


if __name__ == "__main__":
    l, c = logo(), cover()
    (BRAND / "ten-things-logo.svg").write_text(l)
    (BRAND / "ten-things-cover.svg").write_text(c)
    for svg, name, w, h in ((l, "linkedin-10things-logo-400.png", 400, 400), (l, "linkedin-10things-logo-1024.png", 1024, 1024),
                            (c, "linkedin-10things-cover-2256x382.png", 2256, 382)):
        render(svg, HERE / name, w, h)
        print(name)
