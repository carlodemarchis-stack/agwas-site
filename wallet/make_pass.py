#!/usr/bin/env python3
"""Build the A Guy With A Scarf card for Apple Wallet: static/card/agwas-card.pkpass,
which the site build publishes at /card/agwas-card.pkpass (and /card/ redirects to it).

The card is a "generic" pass: the mark and the name on a black ground, the portrait, and a QR code
that opens the site. Links come from ../site.json so the back of the card matches the site.

Signing needs a Pass Type ID certificate from the Apple Developer account. The private key never
enters this repo; everything secret lives in ~/.config/agwas-wallet/:

    pass.key   private key (made by `make_pass.py --csr`)
    pass.csr   the request to upload at developer.apple.com → Certificates → Pass Type ID Certificate
    pass.cer   the certificate Apple returns, saved here under this name
    wwdr.pem   Apple's intermediate that issued it (WWDR G4, from apple.com/certificateauthority), as PEM

    python3 wallet/make_pass.py --csr     # once: key + request
    python3 wallet/make_pass.py           # build, and sign when pass.cer is there
"""
import hashlib, json, os, re, subprocess, sys, zipfile
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONF = os.path.expanduser("~/.config/agwas-wallet")
BUILD = os.path.join(HERE, "build")
OUT = os.path.join(ROOT, "static", "card", "agwas-card.pkpass")
SITE = json.load(open(os.path.join(ROOT, "site.json")))
L = SITE["links"]

PASS_TYPE_ID = "pass.com.aguywithascarf.card"
TEAM_ID = "3CPD4769WX"


def svg_png(path, px):
    """Rasterise a brand SVG (rects and circles only, 32x32 viewBox) at px by px, 4x supersampled."""
    svg = open(path).read()
    k = px * 4 / 32
    im = Image.new("RGBA", (px * 4, px * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for tag, attrs in re.findall(r"<(rect|circle)\s([^>]*?)/?>", svg):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
        fill = a.get("fill", "#000")
        if tag == "rect":
            x, y, w, h = (float(a.get(n, 0)) * k for n in ("x", "y", "width", "height"))
            d.rounded_rectangle([x, y, x + w, y + h], radius=float(a.get("rx", 0)) * k, fill=fill)
        else:
            cx, cy, r = (float(a[n]) * k for n in ("cx", "cy", "r"))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    return im.resize((px, px), Image.LANCZOS)


def images():
    brand = os.path.join(ROOT, "static", "brand")
    portrait = Image.open(os.path.join(ROOT, "sources", "portrait.jpg")).convert("RGB")
    w, h = portrait.size
    for scale, tag in ((1, ""), (2, "@2x"), (3, "@3x")):
        svg_png(os.path.join(brand, "agwas-touch-icon.svg"), 29 * scale).save(os.path.join(BUILD, f"icon{tag}.png"))
        svg_png(os.path.join(brand, "agwas-mark.svg"), 50 * scale).save(os.path.join(BUILD, f"logo{tag}.png"))
        th = 90 * scale                                   # thumbnail: 90pt tall, the portrait's own 4:5
        portrait.resize((round(th * w / h), th), Image.LANCZOS).save(os.path.join(BUILD, f"thumbnail{tag}.png"))


def pass_json():
    host = lambda u: re.sub(r"^https?://(www\.)?", "", u).rstrip("/")
    back = [("Website", SITE["base_url"]), ("LinkedIn", L["linkedin"]), ("Newsletter on Substack", L["substack"]),
            ("Episodes on YouTube", L["youtube"]), ("Podcast on Spotify", L["spotify"]),
            ("Instagram", L["instagram"]), ("X", L["x"]), ("The book", L["amazon"])]
    return {
        "formatVersion": 1,
        "passTypeIdentifier": PASS_TYPE_ID,
        "teamIdentifier": TEAM_ID,
        "serialNumber": "agwas-card-1",
        "organizationName": "A Guy With A Scarf",
        "description": "A Guy With A Scarf card",
        "logoText": "A Guy With A Scarf",
        "backgroundColor": "rgb(17,17,17)",
        "foregroundColor": "rgb(255,255,255)",
        "labelColor": "rgb(168,168,168)",
        "generic": {
            "primaryFields": [{"key": "name", "value": SITE["person"]}],
            "secondaryFields": [{"key": "role", "label": "ADVISOR IN", "value": "Sports and media technology"}],
            "auxiliaryFields": [{"key": "base", "label": "BASED IN", "value": "Turin, Italy"},
                                {"key": "linkedin", "label": "LINKEDIN", "value": host(L["linkedin"]).split("/in/")[-1]}],
            "backFields": [{"key": f"b{i}", "label": label, "value": url} for i, (label, url) in enumerate(back)],
        },
        "barcodes": [{"format": "PKBarcodeFormatQR", "message": SITE["base_url"] + "/",
                      "messageEncoding": "iso-8859-1", "altText": SITE["domain"]}],
    }


def csr():
    os.makedirs(CONF, mode=0o700, exist_ok=True)
    key, req = os.path.join(CONF, "pass.key"), os.path.join(CONF, "pass.csr")
    if os.path.exists(key):
        raise SystemExit(f"{key} already exists; not overwriting it")
    subprocess.run(["openssl", "genrsa", "-out", key, "2048"], check=True, capture_output=True)
    os.chmod(key, 0o600)
    subprocess.run(["openssl", "req", "-new", "-key", key, "-out", req,
                    "-subj", "/CN=A Guy With A Scarf Wallet card/O=Carlo De Marchis/C=IT"], check=True)
    print("request written:", req)


def sign(manifest, signature):
    key, cer = os.path.join(CONF, "pass.key"), os.path.join(CONF, "pass.cer")
    if not (os.path.exists(key) and os.path.exists(cer)):
        return False
    pem, wwdr = os.path.join(BUILD, ".cert.pem"), os.path.join(CONF, "wwdr.pem")
    form = "PEM" if b"BEGIN CERTIFICATE" in open(cer, "rb").read() else "DER"
    subprocess.run(["openssl", "x509", "-inform", form, "-in", cer, "-out", pem], check=True)
    subprocess.run(["openssl", "smime", "-binary", "-sign", "-certfile", wwdr, "-signer", pem, "-inkey", key,
                    "-in", manifest, "-out", signature, "-outform", "DER"], check=True)
    os.remove(pem)
    return True


def main():
    if "--csr" in sys.argv:
        return csr()
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for f in os.listdir(BUILD):
        os.remove(os.path.join(BUILD, f))
    images()
    json.dump(pass_json(), open(os.path.join(BUILD, "pass.json"), "w"), indent=1, ensure_ascii=False)
    files = sorted(os.listdir(BUILD))
    manifest = os.path.join(BUILD, "manifest.json")
    json.dump({f: hashlib.sha1(open(os.path.join(BUILD, f), "rb").read()).hexdigest() for f in files}, open(manifest, "w"))
    signed = sign(manifest, os.path.join(BUILD, "signature"))
    if not signed:
        print(f"built wallet/build/ ({len(files)} files), NOT signed: no certificate in {CONF}")
        return
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(BUILD)):
            z.write(os.path.join(BUILD, f), f)
    print("signed:", OUT)


if __name__ == "__main__":
    main()
