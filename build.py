#!/usr/bin/env python3
"""Render aguywithascarf.com into docs/ (GitHub Pages).

  python3 build.py               full build (image derivatives are cached by source hash)
  python3 build.py --no-images   template-only rebuild

Reads site.json (settings, links, numbers), content.json (every line of copy) and the hub's
../dataviz/releases.json (per-app versions and the release count). Images in sources/ become
WebP at four widths plus a JPEG og image. Needs python3 with jinja2 and Pillow.
"""
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.request
import urllib.parse
from html import unescape
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
IMG = os.path.join(DOCS, "img")
SRC = os.path.join(ROOT, "sources")
SIZES = {"xl": 2000, "l": 1400, "m": 900, "s": 540}
WEBP_QUALITY = 82
NO_IMAGES = "--no-images" in sys.argv
Image.MAX_IMAGE_PIXELS = None

SITE = json.load(open(os.path.join(ROOT, "site.json")))
CONTENT = json.load(open(os.path.join(ROOT, "content.json")))


# ---------------------------------------------------------------- releases (from the hub)
def fetch_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def releases():
    """The hub's release log: the sibling folder on the Mac, else the live file (the nightly Action)."""
    path = os.path.abspath(os.path.join(ROOT, SITE["releases_json"]))
    d = json.load(open(path)) if os.path.exists(path) else fetch_json(SITE["releases_url"])
    apps, total, first = {}, 0, None
    for a in d["apps"]:
        total += len(a["releases"])
        for r in a["releases"]:
            dt = datetime.date.fromisoformat(r["date"])
            first = dt if first is None or dt < first else first
        latest = a["releases"][0]
        apps[a["id"]] = {"version": latest["version"], "date": latest["date"], "n": len(a["releases"]), "name": a["name"]}
    return {"apps": apps, "total": total, "count": len(d["apps"]),
            "since": first.strftime("%-d %B %Y"), "updated": d.get("updated", "")}


# ---------------------------------------------------------------- latest from Substack
POSTS_CACHE = os.path.join(ROOT, "data", "posts.json")


def latest_posts(n=5):
    """The newest posts of the newsletter from Substack's public archive endpoint.
    Substack refuses GitHub's runners (403), so a successful fetch is cached in data/posts.json and
    the cache is served whenever the endpoint is unreachable: the list can go stale, never blank."""
    cached = json.load(open(POSTS_CACHE)) if os.path.exists(POSTS_CACHE) else []
    try:
        posts = fetch_json(SITE["substack_archive"])
    except Exception as e:  # the site must still build offline and in CI
        print(f"substack: skipped ({e}), serving {len(cached)} cached posts")
        return cached
    if isinstance(posts, dict):           # the endpoint started wrapping the list in {"posts": [...]} on 6 Nov 2026
        posts = posts.get("posts", [])
    out = []
    for p in posts:
        if not isinstance(p, dict) or p.get("type") not in ("newsletter", "podcast"):
            continue
        dt = datetime.datetime.strptime(p["post_date"][:10], "%Y-%m-%d").date()
        out.append({"title": p["title"].strip(), "url": p["canonical_url"], "date": dt.strftime("%-d %b %Y"),
                    "iso": dt.isoformat(), "paid": p.get("audience") == "only_paid",
                    "episode": p["title"].strip().startswith("Ep.")})
        if len(out) == n:
            break
    if out:
        os.makedirs(os.path.dirname(POSTS_CACHE), exist_ok=True)
        json.dump(out, open(POSTS_CACHE, "w"), indent=1, ensure_ascii=False)
    return out or cached


# ---------------------------------------------------------------- the writing section
ARTICLES_CACHE = os.path.join(ROOT, "data", "articles.json")
SKIP_HEADINGS = {"sources", "links", "guests", "my take", "executive summary", "full video episode on youtube",
                 "the directory behind this article", "so", "subscribe", "disclosure"}


def plain(h):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", h)).replace("\u00a0", " ")).strip()


def article_detail(slug):
    """What an article page shows beyond the title and subtitle: the article's own section headings
    and the paragraph it opens with. Carlo's words only; nothing here is written by the build."""
    body = fetch_json(f"{SITE['links']['substack']}api/v1/posts/{slug}").get("body_html") or ""
    heads = [(int(l), plain(t)) for l, t in re.findall(r"<h([2-4])[^>]*>(.*?)</h\1>", body, flags=re.S)]
    heads = [(l, t) for l, t in heads if t and t.lower().rstrip(":.") not in SKIP_HEADINGS]
    points = [t for l, t in heads if l == 2]
    if len(points) < 3:
        points = [t for l, t in heads]
    opening, n = [], 0
    for p in re.findall(r"<p[^>]*>(.*?)</p>", body, flags=re.S):
        t = plain(p)
        if len(t.split()) < 8:
            continue
        opening.append(t); n += len(t.split())
        if n >= 45 or len(opening) == 2:
            break
    return {"points": points[:12], "opening": opening}


def articles():
    """Long-form pieces since SITE.writing.since, newest first. Free ones get a page on the site; premium ones
    are listed and link to Substack. The list comes from Substack's archive (cursor-paged, 25 at a time); each
    article's headings are fetched once and kept in data/articles.json, which is also what a build without
    Substack (the nightly Action) serves."""
    W = SITE["writing"]
    cached = json.load(open(ARTICLES_CACHE)) if os.path.exists(ARTICLES_CACHE) else []
    known = {a["slug"]: a for a in cached}
    out, cursor = [], None
    try:
        while True:
            d = fetch_json(SITE["links"]["substack"] + "api/v1/archive?sort=new&limit=25"
                           + ("&cursor=" + urllib.parse.quote(cursor) if cursor else ""))
            page = d.get("posts", [])
            for p in page:
                iso = p["post_date"][:10]
                if iso < W["since"] or p.get("type") not in ("newsletter", "podcast") or (p.get("wordcount") or 0) < W["min_words"]:
                    continue
                a = {"slug": p["slug"], "title": p["title"].strip(), "subtitle": (p.get("subtitle") or "").strip(),
                     "url": p["canonical_url"], "iso": iso, "words": p["wordcount"],
                     "paid": p.get("audience") == "only_paid"}
                old = known.get(a["slug"], {})
                if not a["paid"]:
                    a.update({k: old[k] for k in ("points", "opening")} if "points" in old else article_detail(a["slug"]))
                out.append(a)
            cursor = d.get("nextCursor")
            if not cursor or not page or page[-1]["post_date"][:10] < W["since"]:
                break
    except Exception as e:
        print(f"substack: writing section served from cache, {len(cached)} articles ({e})")
        out = cached
    if out and out != cached:
        os.makedirs(os.path.dirname(ARTICLES_CACHE), exist_ok=True)
        json.dump(out, open(ARTICLES_CACHE, "w"), indent=1, ensure_ascii=False)
    themes = W["themes"]
    for a in out:
        hay = f" {a['title']} {a['subtitle']} ".lower()
        a["theme"] = next((t for t in themes if any(a["title"].lower().startswith(s) for s in t.get("starts", []))
                           or any(w in hay for w in t["words"])), themes[-1])
        a["date"] = datetime.date.fromisoformat(a["iso"]).strftime("%-d %b %Y")
        a["minutes"] = max(1, round(a["words"] / 230))
        a["path"] = None if a["paid"] else f"/writing/{a['slug']}/"
    return out


# ---------------------------------------------------------------- the latest day of Substack Notes
NOTES_CACHE = os.path.join(ROOT, "data", "notes.json")


def latest_notes():
    """Carlo's own Notes from the most recent day that has any, newest first, from Substack's public
    reader feed. Cached like the posts; replies and restacks are not his notes and are skipped."""
    cached = json.load(open(NOTES_CACHE)) if os.path.exists(NOTES_CACHE) else []
    try:
        feed = fetch_json(SITE["substack_notes"])
    except Exception as e:
        print(f"notes: skipped ({e}), serving {len(cached)} cached notes")
        return cached
    notes = []
    for it in feed.get("items", []):
        c = it.get("comment") or {}
        if it.get("type") != "comment" or c.get("user_id") != SITE["substack_user_id"]:
            continue
        body = (c.get("body") or "").strip()
        if c.get("ancestor_path") or not body:
            continue                      # replies and empty notes
        if c["id"] in SITE.get("hidden_notes", []):
            continue                      # notes Carlo asked to keep off the site
        url = f"https://substack.com/@aguywithascarf/note/c-{c['id']}"
        if body.startswith("http") and " " not in body:
            # a note that only shares a link: keep it when it shares one of his own posts, as that post
            shared = next((a.get("post") for a in (c.get("attachments") or []) if a.get("type") == "post" and a.get("post")), None)
            if not shared or not shared.get("title"):
                continue
            url = body.split("?")[0]          # the post itself, without the share tracking
            sub = (shared.get("subtitle") or "").strip()
            title = shared["title"].strip()
            body = "New article: " + (title if title[-1] in "?!" else title.rstrip(".") + ".") + (" " + sub if sub else "")
        # Substack stamps notes in UTC; the band shows Carlo's own clock (and groups the day by it)
        when = (datetime.datetime.strptime(c["date"][:19], "%Y-%m-%dT%H:%M:%S")
                .replace(tzinfo=datetime.timezone.utc).astimezone(ZoneInfo("Europe/Rome")))
        notes.append({"id": c["id"], "iso": when.date().isoformat(), "time": when.strftime("%H:%M"),
                      "date": when.strftime("%-d %b %Y"), "body": body,
                      "url": url,
                      "images": len(c.get("attachments") or [])})
    if not notes:
        return cached
    day = notes[0]["iso"]
    out = [n for n in notes if n["iso"] == day]
    os.makedirs(os.path.dirname(NOTES_CACHE), exist_ok=True)
    json.dump(out, open(NOTES_CACHE, "w"), indent=1, ensure_ascii=False)
    return out


def note_excerpt(body, limit=230):
    """First paragraph or so, trimmed at a word, for the band; the full note is one click away."""
    text = " ".join(body.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + " …"


# ---------------------------------------------------------------- images
def load_source(path):
    im = ImageOps.exif_transpose(Image.open(path))
    return im.convert("RGB") if im.mode != "RGB" else im


def derive(name):
    """sources/<name>.jpg -> docs/img/<name>-<size>.webp for every size (cached by source hash)."""
    src = os.path.join(SRC, name + ".jpg")
    if not os.path.exists(src):
        raise SystemExit(f"missing source image: {src}")
    stamp = os.path.join(IMG, name + ".hash")
    h = hashlib.md5(open(src, "rb").read()).hexdigest()
    outs = {k: os.path.join(IMG, f"{name}-{k}.webp") for k in SIZES}
    if os.path.exists(stamp) and open(stamp).read() == h and all(os.path.exists(p) for p in outs.values()):
        im = Image.open(src)
        return {"w": im.size[0], "h": im.size[1]}
    im = load_source(src)
    w, h0 = im.size
    for k, side in SIZES.items():
        out = im.copy()
        if out.size[0] > side:
            out.thumbnail((side, int(side * h0 / w) + 1), Image.LANCZOS)
        out.save(outs[k], "WEBP", quality=WEBP_QUALITY, method=5)
    open(stamp, "w").write(h)
    return {"w": w, "h": h0}


IMAGES = {}


def pic(name, alt="", cls="", sizes="100vw", eager=False, pos=None):
    """<img> with a WebP srcset. `sizes` is the CSS sizes attribute."""
    meta = IMAGES.get(name)
    if meta is None:
        meta = IMAGES[name] = derive(name) if not NO_IMAGES else {"w": 1600, "h": 1000}
    srcset = ", ".join(f"/img/{name}-{k}.webp {min(side, meta['w'])}w" for k, side in SIZES.items())
    style = f' style="object-position:{pos}"' if pos else ""
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return Markup(f'<img src="/img/{name}-l.webp" srcset="{srcset}" sizes="{sizes}" width="{meta["w"]}" '
                  f'height="{meta["h"]}" alt="{alt}"{" class=" + chr(34) + cls + chr(34) if cls else ""}{style} {load}>')


def og_image():
    """1200x630 JPEG: the hero photo with a black bar carrying the name."""
    out = os.path.join(DOCS, "og.jpg")
    im = load_source(os.path.join(SRC, "hero.jpg"))
    w, h = im.size
    tw, th = w, int(w * 630 / 1200)
    top = int((h - th) * 0.35)
    im = im.crop((0, top, tw, top + th)).resize((1200, 630), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    try:
        f1 = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 54)
        f2 = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    lines = [("A Guy With A Scarf", f1), ("Carlo De Marchis · Sports and media technology, from the vendor side", f2)]
    y = 630 - 60
    for text, f in reversed(lines):
        bbox = d.textbbox((0, 0), text, font=f)
        tw_, th_ = bbox[2] - bbox[0], bbox[3] - bbox[1]
        y -= th_ + 22
        d.rectangle([48, y - 10, 48 + tw_ + 36, y + th_ + 14], fill=(17, 17, 17))
        d.text((66, y - bbox[1]), text, font=f, fill=(255, 255, 255))
        y -= 6
    im.save(out, "JPEG", quality=86)


# ---------------------------------------------------------------- for search engines and AI assistants
def structured_data():
    """schema.org graph for every page's head: who Carlo is, the brand, and the things he has made.
    Only facts the pages already state."""
    base, L, N = SITE["base_url"], SITE["links"], SITE["numbers"]
    book = next(c for c in CONTENT["channels"] if c.get("book"))
    me, org = {"@id": base + "/#person"}, {"@id": base + "/#brand"}
    graph = [
        {"@type": "WebSite", "@id": base + "/#website", "url": base + "/", "name": SITE["site_name"],
         "description": SITE["description"], "inLanguage": "en", "publisher": me},
        {"@type": "Person", **me, "name": SITE["person"], "alternateName": SITE["site_name"], "url": base + "/",
         "image": base + "/img/portrait-xl.webp", "description": SITE["description"],
         "jobTitle": "Advisor in sports and media technology",
         "address": {"@type": "PostalAddress", "addressLocality": "Turin", "addressCountry": "IT"},
         "knowsAbout": ["Sports media technology"] + [k[0].upper() + k[1:] for k in CONTENT["picker"]["what"]],
         "knowsLanguage": ["en", "it"], "award": "LinkedIn Top Voice", "worksFor": org,
         "alumniOf": [{"@type": "Organization", "name": "Deltatre"},
                      {"@type": "CollegeOrUniversity", "name": "Harvard Business School"}],
         "sameAs": [L[k] for k in ("linkedin", "substack", "youtube", "instagram", "x", "spotify")]},
        {"@type": "Organization", **org, "name": SITE["site_name"], "url": base + "/",
         "logo": base + "/apple-touch-icon.png", "founder": me,
         "sameAs": [L["linkedin_page"], L["substack"], L["youtube"]]},
        {"@type": "Book", "name": book["title"], "alternateName": book["sub"], "author": me,
         "numberOfPages": int(book["n"]), "description": book["text"], "url": L["amazon"]},
        {"@type": "Course", "name": book["sub"], "provider": me, "url": L["course"],
         "description": "Twelve video lessons for technology vendors in sports and media, with a companion book."},
        {"@type": "PodcastSeries", "name": "A guy with a scarf", "author": me, "url": L["spotify"],
         "sameAs": [L["youtube"]],
         "description": f"Recorded interviews with the people who build, buy and run sports media technology. {N['episodes']} episodes."},
    ]
    return Markup(json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/"))


def fill(s):
    """{linkedin}, {email}, {dataviz} in a line of copy become the addresses in site.json."""
    return re.sub(r"\{(\w+)\}", lambda m: SITE["links"].get(m.group(1), m.group(0)), s)


def page_ld(*nodes):
    return Markup(json.dumps({"@context": "https://schema.org", "@graph": list(nodes)}, ensure_ascii=False).replace("</", "<\\/"))


def faq_ld(url, faq):
    return {"@type": "FAQPage", "@id": url + "#faq", "url": url, "mainEntity": [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": plain(fill(f["a"])).replace("\u2197", "").strip()}} for f in faq]}


def md(s):
    """A line of site copy as Markdown: links kept with full addresses, other tags and arrows dropped."""
    def link(m):
        href, text = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).replace("\u2197", "").replace("\u2192", "").strip()
        href = SITE["base_url"] + "/" + href if href.startswith("#") else SITE["base_url"] + href if href.startswith("/") else href
        return f"[{text}]({href})"
    s = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', link, s)
    return unescape(re.sub(r"<[^>]+>", "", s)).strip()


def llms_txt(posts, arts):
    """docs/llms.txt: the site as one plain page for AI assistants, written from the same copy as the pages."""
    C, L, N, base = CONTENT, SITE["links"], SITE["numbers"], SITE["base_url"]
    o = [f"# {SITE['person']} · {SITE['site_name']}", "", f"> {SITE['description']}", "",
         f"{SITE['site_name']} is the name {SITE['person']} publishes and works under. Site: {base}/", "",
         "## About", ""]
    o += [f"- {k}: {md(v)}" for k, v in C["about"]["meta"]]
    o += ["", "In his own words:", "", md(C["about"]["big"]), "", md(C["feature"]["title"]) + " " + md(C["feature"]["text"]), ""]
    for p in C["about"]["paras"][1:]:
        o += [md(p), ""]
    o += ["## Services", ""]
    o += [f"- {s['name']}: {md(s['text'])}" for s in C["services"]]
    o += ["", " · ".join(C["availability"]) + ".", ""]
    o += [f"- [{p['nav']}]({base}{p['path']}): {p['desc']}" for p in C["pages"].values()]
    o += ["", f"## {C['stage_page']['title']}", "", C["stage_lead"], ""]
    o += [f"- {s['date']}, {s['role'].lower()}: {md(s['where'])} {md(s['what'])}" for s in C["stages"]]
    o += ["", "Hosted online:", ""]
    o += [f"- {a['name']} ({a['n']} {a['unit']}): {md(a['text'])}" for a in C["air"]]
    o += ["", md(C["stage_page"]["offer"]), f"[The full stage record]({base}/stage/)", "", "## Interactive sport experiences and research", ""]
    o += [f"- [{w['name']}]({w['href']}): {md(w['text'])}" for w in C["work"]]
    o += ["", md(C["footer_note"]), "", "## Where to follow", ""]
    for c in C["channels"]:
        n = " ".join(x for x in (c.get("n", ""), c.get("unit", "")) if x)
        o.append(f"- [{c['k']}: {c['title']}]({L[c['href']]}) ({n}). {md(c['text'])}")
    o += ["", f"Numbers as of {N['as_of']}.", "", "## Latest articles", ""]
    o += [f"- [{p['title']}]({p['url']}), {p['date']}" for p in posts]
    o += ["", f"## Writing, by theme ({base}/writing/)", ""]
    for t in SITE["writing"]["themes"]:
        mine = [a for a in arts if a["theme"]["id"] == t["id"] and a["path"]]
        if mine:
            o += [f"### {t['name']}", ""] + [f"- [{a['title']}]({base}{a['path']}), {a['date']}" + (f": {a['subtitle']}" if a["subtitle"] else "") for a in mine] + [""]
    o += ["## Questions", ""]
    seen = set()
    for f in [f for p in C["pages"].values() for f in p["faq"]] + C["stage_page"]["faq"]:
        if f["q"] not in seen:
            seen.add(f["q"]); o += [f"**{f['q']}** {md(fill(f['a']))}", ""]
    o += ["## Contact", "", f"{C['cta']['line']} [{C['cta']['contact']}]({L['linkedin']})", ""]
    open(os.path.join(DOCS, "llms.txt"), "w", encoding="utf-8").write("\n".join(o))


# ---------------------------------------------------------------- render
def main():
    os.makedirs(IMG, exist_ok=True)
    env = Environment(loader=FileSystemLoader(os.path.join(ROOT, "templates")),
                      autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.globals.update(pic=pic, site=SITE, content=CONTENT, links=SITE["links"], numbers=SITE["numbers"],
                       base=SITE["base_url"], rel=releases(), posts=latest_posts(), notes=latest_notes(), year=datetime.date.today().year,
                       ld=structured_data(),
                       built=datetime.date.today().isoformat())
    env.filters["safe_html"] = lambda s: Markup(s)
    env.filters["fill"] = fill
    env.filters["cap"] = lambda s: s[0].upper() + s[1:]
    what = CONTENT["picker"]["what"]
    env.filters["what_text"] = lambda k: (lambda t: t[0].upper() + t[1:] + ("" if t[-1] in ".?!" else "."))(what[k][len(k):].lstrip(" :,"))
    env.filters["here"] = lambda s, path: s.replace('href="#', 'href="/#').replace(f' <a class="u" href="{path}">', "\x00").split("\x00")[0]   # anchors point home; no link to the page itself
    env.globals["services"] = {s["name"]: s["text"] for s in CONTENT["services"]}
    env.filters["excerpt"] = note_excerpt
    WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
    env.filters["words"] = lambda n: WORDS[n] if 0 <= int(n) < len(WORDS) else str(n)
    work_by_id = {w["id"]: w for w in CONTENT["work"]}
    env.globals["work_strip"] = [work_by_id[i] for i in CONTENT["work_strip"]]
    # "Upcoming" lists only events that have not ended; with none left the block hides itself
    env.globals["events"] = [e for e in CONTENT["events"] if e["until"] >= datetime.date.today().isoformat()]

    if not NO_IMAGES:
        derive("hero-portrait")          # referenced by the <picture> source, not through pic()
    pages = {"index.html": ("index.html", "home"), "stage/index.html": ("stage.html", "stage"),
             "brand/index.html": ("brand.html", "brand"), "offer/index.html": ("offer.html", "offer"),
             "404.html": ("404.html", "404")}
    for out, (tpl, page) in pages.items():
        html = env.get_template(tpl).render(page=page)
        path = os.path.join(DOCS, out)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write(html)

    # ---- the writing section and the service pages
    base, me = SITE["base_url"], {"@id": SITE["base_url"] + "/#person"}
    arts = articles()
    own = [a for a in arts if a["path"]]
    themes = [dict(t, articles=[a for a in arts if a["theme"]["id"] == t["id"]]) for t in SITE["writing"]["themes"]]
    themes = [t for t in themes if t["articles"]]

    def write(out, tpl, page, **kw):
        path = os.path.join(DOCS, out)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write(env.get_template(tpl).render(page=page, **kw))

    shutil.rmtree(os.path.join(DOCS, "writing"), ignore_errors=True)      # an unpublished article loses its page
    write("writing/index.html", "writing.html", "writing", themes=themes, page_ld=page_ld(
        {"@type": "CollectionPage", "@id": base + "/writing/", "url": base + "/writing/", "name": CONTENT["writing_page"]["head_title"],
         "description": CONTENT["writing_page"]["desc"], "author": me,
         "hasPart": [{"@type": "Article", "headline": a["title"], "url": base + a["path"], "datePublished": a["iso"]} for a in own]}))
    for a in own:
        same = [x for x in own if x["theme"]["id"] == a["theme"]["id"] and x is not a]
        i = next((n for n, x in enumerate(same) if x["iso"] < a["iso"]), 0)
        write(a["path"].strip("/") + "/index.html", "article.html", "article", a=a, more=(same[i:] + same[:i])[:4], page_ld=page_ld(
            {"@type": "Article", "@id": base + a["path"] + "#article", "headline": a["title"], "description": a["subtitle"],
             "datePublished": a["iso"], "inLanguage": "en", "author": me, "publisher": {"@id": base + "/#brand"},
             "url": base + a["path"], "mainEntityOfPage": base + a["path"], "isBasedOn": a["url"], "sameAs": a["url"],
             "articleSection": a["theme"]["name"]}))
    P = CONTENT["pages"]
    for key, sp in P.items():
        url = base + sp["path"]
        write(sp["path"].strip("/") + "/index.html", "service.html", "service", sp=sp,
              related=[a for a in own if a["theme"]["id"] == sp["theme"]][:4], others=[o for k, o in P.items() if k != key] + [{"path": "/stage/", "nav": "On stage, online and on air"}],
              page_ld=page_ld({"@type": "Service", "@id": url + "#service", "name": sp["head_title"], "description": sp["desc"],
                               "url": url, "provider": me, "areaServed": "Worldwide"}, faq_ld(url, sp["faq"])))
    write("stage/index.html", "stage.html", "stage", page_ld=page_ld(faq_ld(base + "/stage/", CONTENT["stage_page"]["faq"])))

    for f in os.listdir(os.path.join(ROOT, "static")):
        src = os.path.join(ROOT, "static", f)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(DOCS, f), dirs_exist_ok=True)
        else:
            shutil.copy(src, os.path.join(DOCS, f))
    if not NO_IMAGES:
        og_image()
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    open(os.path.join(DOCS, "CNAME"), "w").write(SITE["domain"] + "\n")
    with open(os.path.join(DOCS, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in ["/", "/stage/"] + [sp["path"] for sp in P.values()] + ["/writing/"] + [a["path"] for a in own] + ["/brand/"]:
            f.write(f"  <url><loc>{SITE['base_url']}{u}</loc></url>\n")
        f.write("</urlset>\n")
    llms_txt(env.globals["posts"], arts)
    open(os.path.join(DOCS, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE['base_url']}/sitemap.xml\n")
    n = sum(len(fs) for _, _, fs in os.walk(DOCS))
    print(f"built {len(pages) + len(P) + 1} pages and {len(own)} article pages, {len(IMAGES)} images x {len(SIZES)} sizes, {n} files in docs/")


if __name__ == "__main__":
    main()
