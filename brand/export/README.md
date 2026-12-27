# Platform images, A Guy With A Scarf (2026-11-05)

Rendered from the SVGs in `brand/`. Upload as they are; no cropping needed.

## Substack (Settings → Publication details)
| File | Where | Note |
|---|---|---|
| `substack-logo-1024.png` | Logo (square) | ink tile; `-paper` is the white-tile alternative |
| `substack-wordmark-2400x600.png` | Wordmark (replaces the name in the header) | `-transparent` if the header is not pure white |
| `substack-cover-1200x630.png` | Cover / social preview image | `-dark` alternative |

## LinkedIn
| File | Where | Note |
|---|---|---|
| `linkedin-logo-400.png` | Company page logo (300×300 min) | `linkedin-logo-1024.png` if a larger upload is wanted |
| `linkedin-page-cover-2256x382-photo.png` | Company page cover (shown at 1128×191) | **preferred**: mark and name left, Carlo on the right; `-photo-dark` alternative |
| `linkedin-page-cover-2256x382.png` | Company page cover, no photo | `-white` alternative |
| `linkedin-profile-banner-1584x396-photo.png` | Personal profile background | same composition as the page cover; the round profile photo overlaps the bottom-left, check the mark clears it; `-photo-dark` alternative |
| `linkedin-profile-banner-1584x396.png` | Personal profile background, no photo | `-white` alternative |
| `linkedin-post-1200x627.png` | Link / post image | `-dark` alternative |

## LinkedIn showcase page: 10 Things to Consider
A sub-brand of A Guy With A Scarf: the same ink tile, bars and Helvetica Neue, with a large 10 as its own
sign. Made by `make_ten_things.py` in this folder (`python3 brand/export/make_ten_things.py`); the vector
sources are `brand/ten-things-logo.svg` and `brand/ten-things-cover.svg`, with the text outlined.

| File | Where | Note |
|---|---|---|
| `linkedin-10things-logo-400.png` | Page logo (300×300 min, square) | `linkedin-10things-logo-1024.png` if a larger upload is wanted |
| `linkedin-10things-cover-2256x382.png` | Page cover (shown at 1128×191) | content starts right of the logo, which covers the lower left on desktop and phone |

## Anywhere
| File | Where |
|---|---|
| `square-1080.png`, `square-1080-dark.png` | Instagram, avatars, slides, any square slot |

## Video (16:9 overlays)
2160 px wide PNGs, square unless noted: the bars with the name below on one line (the stacked lockup, unchanged). The name is
always written out, never abbreviated. Made by `make_video_logo.py` in this folder
(`python3 brand/export/make_video_logo.py`); the vector sources are `brand/video-logo-*.svg`.

| File | Where |
|---|---|
| `video-logo-black-2160.png` | Over any footage: solid black square (#000000), no alpha. Reads from about 220 px |
| `video-logo-black-wide-2160x1112.png` | The same on black in the lockup's own proportion (about 2:1), equal margin on all four sides |
| `video-logo-on-dark-2160.png` | Transparent, white text: dark footage, intro and end cards |
| `video-logo-on-light-2160.png` | Transparent, ink text: light backgrounds |

## YouTube channel

Made by `make_youtube.py` in this folder (`python3 brand/export/make_youtube.py`); the vector sources are
`brand/youtube-picture.svg` and `brand/youtube-banner.svg`.

| File | Where |
|---|---|
| `youtube-picture-1024.png` | Channel picture. YouTube crops it to a circle, so the square mark is smaller than on the LinkedIn tile and the ink fills the whole square |
| `youtube-banner-2560x1440.png` | Channel banner. The page cover's lockup on Night, kept inside the middle 1546 × 423 that every device shows; the rest is plain Night for TVs |

Regenerate: the renderer lives in the brand study's scratchpad; the geometry and colours are in `brand/README.md`.
