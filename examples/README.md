# Examples: a complete launch kit

Everything in this directory was produced end-to-end by this skill for a real
project (**ankacloud**) — no hand-drawn art, no stock assets, no post-production
outside `ffmpeg`. The folders are numbered to match the five recipes in
[`../references/pipeline.md`](../references/pipeline.md), so you can read a
recipe and look at its actual output side by side.

The subject matter is incidental. What's worth copying is the **shape** of each
deliverable: sizes, formats, durations, encode settings.

| # | Recipe | What it proves |
| --- | --- | --- |
| [01](#01--brand-kit) | §1 Brand kit: concept → mascot → pose set | One character stays consistent across models and rounds |
| [02](#02--promo-film) | §2 Promo film: keyframes → clips → edit | Shot-by-shot image→video assembles into a real film |
| [03](#03--music-and-narration) | §3 Music and narration | Score + a separately generated 3s sonic logo |
| [04](#04--web-loop) | §4 Seamless web loop | Ping-pong loop under 1 MB, encoded for the web |
| [05](#05--illustrations-and-social) | §5 Illustration set and social assets | Illustration batch + text rendered deterministically |

---

## 01 — Brand kit

The exploration round and the frozen character that came out of it.

| File | Size | Notes |
| --- | --- | --- |
| `concepts-4-models.jpg` | 1800×1200 | Contact sheet, 4 concepts × 4 variants, `quality: medium`. This is the sheet you show the user to pick from — keep it, users revisit rejected options |
| `mascot-poses.jpg` | 2048×1024 | Pose set from one frozen character lock: wave, thinking, celebrating, sleeping, error, running, reading, pointing |
| `anka-hero.webp` | 1024×1024 | Final hero render, lossless-ish WebP (q88) |
| `anka-perch.webp` | 1024×1024 | Pose variant, alpha preserved — this is the one that got composited onto page sections |
| `anka-lost.webp` | 1024×1024 | Pose variant, alpha preserved — used for the 404 / empty state |

The pose set is the payoff of recipe §1: generate cheap and wide first, freeze
the character lock once, then re-render every pose from that lock. Nothing here
was retouched between rounds.

## 02 — Promo film

| File | Size | Notes |
| --- | --- | --- |
| `ankacloud-promo-16x9-720p.mp4` | 1280×720, 35.9s | The finished film: 4 animated clips, crossfades, end card, mixed audio. H.264 CRF 27, `yuv420p`, `+faststart` |
| `contact-sheet-16x9.jpg` | 2304×1296 | Keyframes for the four landscape shots |
| `contact-sheet-9x16.jpg` | 2592×1152 | The same shots re-composed for the vertical cut |

The shipped master is 1080p; this copy is downscaled to 720p purely to keep the
repo small (34 MB → 5.6 MB). The cut itself is the interesting part: each shot
is a still keyframe animated by `kling-v3-image-to-video`, normalised to one
timebase, joined with `xfade`, and finished with `loudnorm I=-16`. Captions and
the end card are pre-rendered PNGs overlaid by `ffmpeg`, never `drawtext` — see
the warning in recipe §2.

The vertical variant is in the contact sheet but not shipped as video; it's the
same timeline with a different composition, which is the whole point of
generating keyframes at two aspect ratios before animating anything.

## 03 — Music and narration

| File | Size | Notes |
| --- | --- | --- |
| `score.mp3` | 39.2s | `minimax-music-3.0`, tag-only lyrics (no words), trimmed to the cut with fades at both ends |
| `sonic-logo.mp3` | 3.2s | A 3-second audio mark, generated separately and placed on the end card |

Two audio assets with two jobs: a bed that runs under the whole film, and a
short brand sting. The score came from three parallel variants of one prompt
(pick, don't regenerate serially). Note the length mismatch — the score is 39s
and the film is 36s, which is normal; always trim the track to the cut rather
than stretching it.

`sonic-logo.mp3` is also the file the edit timeline references, so if you change
it, re-run the mix.

## 04 — Web loop

| File | Size | Notes |
| --- | --- | --- |
| `anka-loop.webm` | 1280×720, 5.5s, 312 KB | VP9, CRF 34. Ping-ponged so the seam is invisible |
| `anka-loop.mp4` | 1280×720, 5.5s, 400 KB | H.264 CRF 24, fallback for Safari |
| `anka-loop-poster.jpg` | 1280×720, 92 KB | First frame, for the `poster` attribute |

This is the whole web integration — three files, no JS beyond a `<video>` tag:

```html
<video autoplay loop muted playsinline poster="anka-loop-poster.jpg" width="1280">
  <source src="anka-loop.webm" type="video/webm">
  <source src="anka-loop.mp4" type="video/mp4">
</video>
```

The ping-pong trick (`split → reverse → concat`) is what makes it loop instead
of stutter. Total is under 1 MB, comfortably inside the §4 budget of ~2 MB.

## 05 — Illustration set and social assets

| File | Size | Notes |
| --- | --- | --- |
| `stickers.jpg` | 1440×720 | Batch of illustration scenes from one style block at `quality: high` |
| `og.png` | 1200×630 | Open Graph card — text rendered with Pillow/resvg, not by the model |
| `readme-banner-light.png` | 1600×538 | README banner, light theme |
| `readme-banner-dark.png` | 1600×538 | README banner, dark theme |
| `social-preview.jpg` | 1280×640 | GitHub repository social preview |

The split here matters more than any individual asset: the **illustrations** are
model output, the **wordmark and text** are deterministic renders from a Python
script with the palette in one constant. Never let an image model draw your
wordmark — it will get it subtly wrong every time.

Delivering light *and* dark banners is a small thing that saves a round trip;
GitHub's theme is not knowable from the request.

---

## Licensing of these examples

The code and recipes in this repo are [MIT](../LICENSE). These example assets
depict the **ankacloud** brand and are included only as illustrations of output
quality and file shape — don't reuse the character or wordmark in your own
project. Re-run the recipes with your own brief and the structure carries over.

## A note on committing generated media

Recipe §5 ends with "generated media **not** committed to the repo". That rule is
about *consumer* projects: a launch kit is a build artifact, and a 30 MB binary
in git is forever. This repo is the exception by design — the point of shipping
examples is that you can inspect real outputs without an API key. If you fork
this to build your own kit, keep the media out of your application repo.
