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

## Anywhere
| File | Where |
|---|---|
| `square-1080.png`, `square-1080-dark.png` | Instagram, avatars, slides, any square slot |

## Video (16:9 overlays)
Square 2160 px PNGs with an alpha channel, made by `make_video_logo.py` in this folder
(`python3 brand/export/make_video_logo.py`); the vector sources are `brand/video-logo-*.svg`.

| File | Where |
|---|---|
| `video-logo-agwas-tile-2160.png` | Corner logo over any footage: bars and AGWAS on a solid ink tile, rounded corners |
| `video-logo-name-tile-2160.png` | The same with the full name; needs about 300 px or more to read |
| `video-logo-agwas-on-dark-2160.png`, `video-logo-name-on-dark-2160.png` | No tile, white text: for dark footage, intro and end cards |
| `video-logo-agwas-on-light-2160.png`, `video-logo-name-on-light-2160.png` | No tile, ink text: for light backgrounds |

Regenerate: the renderer lives in the brand study's scratchpad; the geometry and colours are in `brand/README.md`.
