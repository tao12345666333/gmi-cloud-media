---
name: gmi-cloud-media
description: Generate images, video, music, and speech through the GMI Cloud inference engine, and assemble them into brand assets, promo videos, and site assets with ffmpeg. Use when the user asks for AI-generated imagery, mascots, logos, illustrations, video clips, soundtracks, voiceover, sonic logos, or a full brand/promo kit.
allowed-tools: Bash(curl:*), Bash(python3:*), Bash(ffmpeg:*), Bash(ffprobe:*), Read, Write, Edit
---

# GMI Cloud media generation

A batch-oriented recipe book for turning a GMI Cloud inference key into finished
image, video, and audio assets. Every model is called through one uniform
request-queue API, so a single helper script drives all of them.

## Prerequisites

The API key must be in the environment as `GMI_API_KEY`.

```bash
# never commit this file
set -a; . ./.env; set +a
test -n "$GMI_API_KEY" || echo "missing key"
```

If the key lives elsewhere, ask the user for it rather than guessing a path.
Do not echo the key into logs, commits, or artifact filenames.

Local tools used for assembly: `ffmpeg` / `ffprobe` (verify with `ffmpeg -version`)
and `python3`. Prefer ffmpeg over Pillow for conversion and contact sheets; Pillow
is only needed when a script must draw text, and may not be installed globally.

Quick health check (~2s, costs one low-quality image):

```bash
python3 ~/.agents/skills/gmi-cloud-media/scripts/gmi.py \
  gpt-image-2.6-sunburst-generate /tmp/gmi-check \
  '{"prompt":"a friendly round cloud creature","size":"1024x1024","quality":"low","n":1}'
```

## How the API works

Base URL:

```
https://console.gmicloud.ai/api/v1/ie/requestqueue/apikey
Authorization: Bearer $GMI_API_KEY
```

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/models` | all model ids: `{"model_ids": [...]}` |
| `GET` | `/models/{id}` | parameter schema for one model |
| `POST` | `/requests` | `{"model": id, "payload": {...}}` → `{"request_id": ...}` |
| `GET` | `/requests/{id}` | `{"status": ..., "outcome": {...}}` |

Status values to treat as finished: `success`, `finished`, `completed`.
Terminal failures: `failed`, `error`, `cancelled`.
`outcome` is a nested object; walk it recursively and collect every `http...`
string as a result URL. Some models return several (variants, thumbnails) — skip
URLs containing `thumbnail`.

Generation is asynchronous and slow (images ~10–60s, video clips 2–10 min,
music 1–3 min). Submit everything first, then poll in parallel; do not serially
block on each job.

The helper script does submit → poll → download in one call:

```bash
python3 scripts/gmi.py MODEL OUT_PREFIX '<json payload>'
# writes OUT_PREFIX-0.png, OUT_PREFIX-1.png, ...
```

Upload local files (needed for image-to-video, edit models, or as references):

```bash
python3 scripts/upload.py hero.png      # prints a public URL
```

Always resolve the parameter schema before a first use of an unfamiliar model —
signatures differ a lot (snake_case vs camelCase, string vs int durations).

## Choosing a model

Full catalog and parameter tables: **references/models.md**.

Quick picks:

- **Image, general:** `gpt-image-2.6-sunburst-generate`; reference-guided edits
  and character consistency: `...-sunburst-edit` with `image` as an array.
- **Image, stylized / anime-ish:** `seedream-5.0-pro`, `gemini-3-pro-image`.
- **Image → video:** `kling-v3-image-to-video` (reliable, cheap, 1280×720),
  `veo-3.1-generate-001` (audio, higher fidelity, ignores some params).
- **Text → video:** `seedance-2-5-260628`, `kling-v3-text-to-video`.
- **Music:** `minimax-music-3.0` (only music model family available).
- **Speech:** `elevenlabs-tts-v3`, `minimax-tts-speech-2.8-hd`.

## Prompting for consistency

The single most important technique: **lock the character with a reusable
description block** that is prepended verbatim to every prompt.

```
Keep the character exactly the same as the reference: <age/body/species>,
<color palette>, <outfit and props>, same <render style>. <scene...>
```

- Generate a reference image first, upload it, and pass its URL as `image` for
  every subsequent shot. Text-only re-description drifts badly across models.
- Also lock style in a second constant block (lighting, lens, mood, "no text
  unless specified, no watermark") and reuse it.
- Put negative constraints in `negative_prompt`: `text, subtitles, watermark,
  extra limbs, deformed beak, flicker, blurry`.
- For any asset that must be cropped later (vertical cut of a horizontal video),
  add "keep the subject centered horizontally with empty margin on both sides".
- Keep prompts parameterized in a Python dict of scenes, not scattered literals —
  see references/pipeline.md.

## Video specifics

- Kling `duration` is a **string** (`"5"`), Veo is `durationSeconds` as an
  **integer** restricted to 4/6/8.
- Kling pro mode renders 1280×720@24fps; upscale with
  `scale=...:flags=lanczos,unsharp=5:5:0.45` rather than asking for 4k.
- Chain shots by reusing a keyframe: pass the previous clip's end frame as
  `image_tail` (Kling) — but verify it actually respected the frame before
  building a long chain on it.
- Generate one still keyframe per shot with the image model, animate from those,
  and only then cut. Retiming a shot is then free.
- Record clip order and durations in code (a `CLIPS` list) so re-renders are
  reproducible.

## Music and audio specifics

- `minimax-music-3.0` requires `lyrics` and **always sings**. For a soundtrack,
  pass structural tags with no words:
  `"[Intro]\n\n[Verse]\n\n[Build Up]\n\n[Chorus]\n\n[Outro]"`.
  Tag-only lyrics reduce but do not guarantee instrumentals — always listen or
  inspect a spectrogram before shipping a track you believe is wordless.
- Write the style brief as: genre → brightness/energy → structure beat by beat →
  key and BPM → ending. Specifics ("four-on-the-floor kick", "supersaw drop",
  "final hit") map much better than adjectives.
- Generate 3 variants per brief (same prompt, different lyric tags), let the user
  pick. Do not silently choose.
- Ask for the exact duration you need and then trim with ffmpeg; models overshoot.
- Mixing chain that has worked well:
  `atrim` → `afade` in/out → `amix=inputs=N:normalize=0` → `loudnorm I=-16 TP=-1.5`.

## Assembly and delivery

- Render masters with `libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart`,
  AAC 192k.
- `ffmpeg` builds may lack `drawtext`; render caption/title overlays as PNGs with
  Pillow or resvg and composite with `overlay` enabled at timestamp windows.
- `xfade` requires matched timebases: apply `settb=1/24` to both inputs.
- For web loops: trim to a whole number of frames, crossfade the tail into the
  head, export muted VP9 webm plus H.264 mp4 and a poster JPEG.
- Produce a contact sheet (`tile` filter) per batch and look at it before
  presenting individual files — it catches off-model frames fast.

## Pitfalls

- The LLM chat API lives on a **different host**
  (`https://api.gmi-serving.com/v1/chat/completions`) and rejects Python urllib
  requests with `403` unless a `User-Agent` header is set. Some keys lack access
  entirely; do not depend on it for audio analysis — use `ffmpeg astats` /
  `ebur128` / `showspectrumpic` instead, or ask the user to listen.
- Upload `Content-Type` must match the signed `file_type` exactly
  (`jpeg`→`image/jpeg`, `jpg`→`image/jpg`); a mismatch returns
  `403 SignatureDoesNotMatch`. `scripts/upload.py` handles this; PNG uploads
  natively and other formats are converted to JPEG with ffmpeg first.
- `gpt-image-*` rejects sizes whose total pixels fall outside **655360–8294400**
  (`512x512` → `400`). `1024x1024`, `1536x1024`, `2048x1152` are all fine.
- Model ids contain dead/test entries. Prefer ids from the quick-pick list, and
  treat UUID-shaped or `*-capture-*` ids as noise.
- Never commit generated media into a repo unless it is a shipped site asset;
  keep working files in a scratch directory.

## References

- `references/models.md` — model catalog, parameter tables, per-model gotchas.
- `references/prompting.md` — character/style lock blocks and prompt shapes.
- `references/pipeline.md` — end-to-end recipes: brand kit, promo film, web loop,
  social card, brand-consistent illustration set.
- `scripts/gmi.py`, `scripts/upload.py` — the two helpers used throughout.
