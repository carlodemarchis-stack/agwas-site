# aguywithascarf.com

The root site of A Guy With A Scarf: Carlo De Marchis, advisor in sports and media technology.
One page plus a deep dive on moderation and speaking, served by GitHub Pages from `docs/`.

```
agwas-site/
├── build.py          renders docs/ with jinja2, resizes images with Pillow, writes og.jpg, sitemap, CNAME
├── site.json         settings: domain, Umami id, links, the numbers printed on the page and their date
├── content.json      every line of copy: hero pickers, bio, stages, services, channels, the stage page
├── templates/        base.html, index.html, stage.html, 404.html, _record.html (the stage record, shared)
├── static/           style.css, site.js (the hero rotation), favicon.svg → copied into docs/
├── sources/          photos and app screenshots at full size (JPEG)
└── docs/             the generated site, what GitHub Pages serves
```

## Build

```bash
python3 build.py              # full build, image derivatives cached by source hash
python3 build.py --no-images  # template-only rebuild
```

Needs the system python3 with jinja2 and Pillow. The release count and per-app versions come from
`../dataviz/releases.json`, so the hub repo must sit next to this one. Then:

```bash
git add -A && git commit -m "content: …" && git push
```

## Editing

- Copy lives in `content.json`. Numbers that can go stale (followers, subscribers, episode counts)
  live in `site.json` under `numbers`, with `as_of`; the footer prints the date.
- A new photo: drop a JPEG in `sources/`, reference it by name with `pic("name", ...)` in a template
  or by the `img` field in `content.json`. The build writes four WebP widths.
- The hero pickers: `content.json` → `picker.who`, `picker.what` (option → the line of copy) and
  `picker.tour` (the pairings the ten-second rotation walks through).
- Stage record: `content.json` → `stages` (live) and `air` (hosted formats). The home page folds it
  behind a toggle; `/stage/` shows it in full.
- Upcoming: `content.json` → `events`, kept by hand. Each event carries `until` (its last day, ISO); the
  build lists only events that have not ended, inside the stage block of Work on the home page and as a
  section on `/stage/`, and shows nothing when none is left.
- About opens short: the title, `feature.text` as the brief intro and a Read more button. The longer story
  (`about.paras`, the Now/Before/Also lines, the scarf) and the small portrait come with Read more. On wide
  screens a LinkedIn Top Voice card sits beside it (`about.linkedin_card`, numbers from `site.json`).
- Calls to action: the labels live in `content.json` → `cta` (the hero's two buttons, the block that closes
  Services, the footer). One label for the contact link everywhere; `/stage/` alone keeps "Book a moderator".
  The email address is `links.email` in `site.json`.
- The top bar (`static/bar.js`, every page): the menu is sticky; past the first screen it shows the mark,
  the current section and a "Message me" button, slides away on the way down and returns on the way up.
  Sections have no sub-menus of their own.
  The same script shows a round back-to-top button, bottom right, once you are more than a screen down.
- Motion (home page only, `site.js` + the last block of `style.css`): the hero bars wipe in, blocks below the
  first screen rise in once, arrows nudge on hover, folds ease open. All of it is off under
  `prefers-reduced-motion`, and nothing is hidden unless the script runs. To check it, use a visible browser:
  the preview pane and headless Chrome do not advance animation frames reliably.
- Links: the four tiles and the service rows jump to sections of the home page; `→` marks a link to
  another page of this site, `↗` a link that leaves it. Cards and the footer lists carry no arrow.
- Vendor offer: `/offer/` is the two-page PDF rebuilt as a page inside the site's nav and footer: the PDF's
  own layout, measure (a 924px sheet) and typeface (Inter, self-hosted in `static/fonts/`), section for
  section. Only the top strip (the two download buttons) and the last row differ from the PDF. Copy in
  `content.json` → `offer_page`, word for word from the PDF; styles are the `.sheet` / `.sh-*` block. The
  page is `noindex` and is not in the nav or the sitemap: it is reached by link. To update the offer,
  overwrite the PDFs in `static/offer/` under the same names (the links stay stable) and carry any wording
  or design change into the page.

## Wallet card

`wallet/make_pass.py` builds `static/card/agwas-card.pkpass`, a card for Apple Wallet with a QR code to the
site (links on the back come from `site.json`). It is signed with the Pass Type ID
`pass.com.aguywithascarf.card`; the key and certificate live in `~/.config/agwas-wallet/`, never in this
repo, and the certificate expires on 1 January 2028. The site serves the card at `/card/agwas-card.pkpass`;
`/card/` redirects to it. It is reached by link only. Rebuild the card only when it changes: every build
re-signs it, so the file differs each time.

## Conventions

- Umami (self-hosted, `m.aguywithascarf.com`) on every page, with the `?noumami` opt-out line in the
  tag. Website id in `site.json`; also registered in `../umami-tools/website_ids.json` and `targets.py`.
- Canonical, Open Graph and Twitter tags on every page; `og.jpg` is 1200×630, generated from the hero.
- Domain: `aguywithascarf.com` (CNAME written by the build). `www` redirects to the bare domain.
- Copy follows the AGWAS writing standard: no dashes, numbers carry their date, first person only for
  judgement or something done.
