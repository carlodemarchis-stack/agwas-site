#!/usr/bin/env python3
"""YouTube channel art for A Guy With A Scarf.

    python3 brand/export/make_youtube.py

Writes youtube-picture.svg and youtube-banner.svg next to the other brand sources, and here:
    youtube-picture-1024.png        profile picture; YouTube crops it to a circle, so the mark sits inside one
    youtube-banner-2560x1440.png    banner; only the middle 1546 x 423 shows on every device, the lockup stays in it
The banner is the LinkedIn page cover's lockup (bars, name, second line) on Night, with nothing outside the safe area.
"""
import re

from make_ten_things import BARS_H, BARS_W, BRAND, GREY, HERE, INK, NIGHT, WHITE, bars, outline, place, render

SAFE_W, SAFE_H = 1546, 423          # YouTube's "visible on all devices" area, centred in 2560 x 1440
PICTURE_SCALE = 0.88                # the square mark, shrunk until its corners clear the circle
BANNER_MARGIN = 90                  # air left and right of the lockup inside the safe area


def picture():
    """The square dissolve mark on a full ink square, small enough for a round crop."""
    src = (BRAND / "mark-dissolve.svg").read_text()
    body = re.search(r"<svg[^>]*>(.*)</svg>", src, re.S).group(1)
    body = re.sub(r"^<rect[^>]*/>", "", body)                 # its own rounded tile
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="%s"/>'
            '<g transform="translate(16 16) scale(%.3f) translate(-16 -16)">%s</g></svg>' % (INK, PICTURE_SCALE, body))


def banner():
    """2560 x 1440 on Night; the cover's lockup, scaled to the safe area and centred."""
    W, H = 2560, 1440
    bw, gap = 429, 60                                         # the page cover's bars and the space before the name
    b, bh = bars(0, 192 - BARS_H * bw / BARS_W / 2, bw)
    name, _, name_w = place(outline("HelveticaNeue-Medium", "A Guy With A Scarf"), bw + gap, 196, WHITE, size=102.2)
    ref = outline("HelveticaNeue", "Carlo De Marchis · sports media, digital, AI")
    sub, _, sub_w = place(ref, bw + gap + 2, 271, GREY, width=880)
    width = bw + gap + max(name_w, sub_w + 2)
    top, bottom = 196 - 102.2 * 0.714, 271 + 8                # capitals of the name to the descenders of the second line
    k = (SAFE_W - 2 * BANNER_MARGIN) / width
    assert (bottom - top) * k < SAFE_H
    x, y = (W - width * k) / 2, H / 2 - (top + bottom) / 2 * k
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="%s"/>'
            '<g transform="translate(%.2f %.2f) scale(%.5f)">%s%s%s</g></svg>' % (W, H, W, H, NIGHT, x, y, k, b, name, sub))


if __name__ == "__main__":
    p, b = picture(), banner()
    (BRAND / "youtube-picture.svg").write_text(p)
    (BRAND / "youtube-banner.svg").write_text(b)
    for svg, name, w, h in ((p, "youtube-picture-1024.png", 1024, 1024), (b, "youtube-banner-2560x1440.png", 2560, 1440)):
        render(svg, HERE / name, w, h)
        print(name)
