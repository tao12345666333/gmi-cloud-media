# gmi-cloud-media

English | [简体中文](README.zh-CN.md)

Batch-oriented recipes and helper scripts for generating **images, video, music, and speech** with the [GMI Cloud](https://www.gmicloud.ai/) inference engine — and assembling the results into finished assets (brand kits, promo films, seamless web loops, illustration sets) with `ffmpeg`.

Every model is called through one uniform request-queue API, so a single ~100-line, stdlib-only helper drives all of them. No dependencies beyond Python 3 and ffmpeg.

## What's inside

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Agent-facing skill definition: how the API works, model quick picks, consistency prompting, pitfalls |
| `references/models.md` | Model catalog with verified parameter tables |
| `references/prompting.md` | Character/style lock blocks and prompt shapes per asset type |
| `references/pipeline.md` | End-to-end recipes: brand kit, promo film, music + narration, web loop, social assets |
| `scripts/gmi.py` | Submit → poll → download for any model, in one call |
| `scripts/upload.py` | Upload a local file and get back a public URL (needed for image-to-video and reference edits) |
| `examples/` | A complete launch kit produced by these recipes — see below |

## Examples

`examples/` contains a real, finished launch kit built entirely with this skill:
mascot concept sheets and a pose set, a 36-second promo film, a score and a
sonic logo, a sub-1 MB seamless web loop, and the OG/banner/sticker assets. The
five folders map one-to-one onto the recipes in `references/pipeline.md`, so you
can read a recipe and inspect its actual output.

Start with [`examples/README.md`](examples/README.md).

![Ankacloud launch kit banner, one of the assets in examples/](examples/05-illustrations-and-social/readme-banner-light.png)

## Prerequisites

- `GMI_API_KEY` in the environment (from your GMI Cloud console). Never commit it.
- `python3` (stdlib only — no pip installs)
- `ffmpeg` / `ffprobe`

## Quick start

Health check (~2 s, costs one low-quality image):

```bash
export GMI_API_KEY=...

python3 scripts/gmi.py gpt-image-2.6-sunburst-generate /tmp/gmi-check \
  '{"prompt":"a friendly round cloud creature","size":"1024x1024","quality":"low","n":1}'
```

Generate a video clip from an image:

```bash
python3 scripts/upload.py hero.png            # prints a public URL
python3 scripts/gmi.py kling-v3-image-to-video shot1 \
  '{"image":"https://...","prompt":"the cloud creature blinks and waves","duration":"5","mode":"pro"}'
```

List every available model and one model's parameter schema:

```bash
curl -s -H "Authorization: Bearer $GMI_API_KEY" \
  https://console.gmicloud.ai/api/v1/ie/requestqueue/apikey/models | python3 -m json.tool
```

## Typical workflow

Single API calls (above) are the building blocks; a finished asset goes through
this loop — full commands for each step are in [`references/pipeline.md`](references/pipeline.md),
and [`examples/`](examples/README.md) shows the real output of every step:

1. **Explore cheap and wide** — generate 4+ variants per concept at `quality: low/medium`, build a contact sheet with ffmpeg, pick one.
2. **Freeze the character** — write one reusable description block, generate a reference image, upload it with `scripts/upload.py`, and pass its URL into every later prompt. Text-only re-description drifts.
3. **Keyframe every shot** — one still image per scene from the same lock, then animate each with an image→video model. Submit all shots at once and poll in parallel (a clip takes 2–10 minutes).
4. **Audio in parallel** — generate 3 music/voice variants per brief, pick one, trim it to the cut with ffmpeg. Never stretch a track to fit.
5. **Assemble** — normalize clips to one timebase, join with crossfades, mix and `loudnorm`, export H.264 mp4 (+ VP9 webm and a poster JPEG for the web).

## Model quick picks

| Task | Models |
| --- | --- |
| Image (general) | `gpt-image-2.6-sunburst-generate` / `-edit` |
| Image (stylized) | `seedream-5.0-pro`, `gemini-3-pro-image` |
| Image → video | `kling-v3-image-to-video` (reliable, cheap), `veo-3.1-generate-001` (audio) |
| Text → video | `seedance-2-5-260628`, `kling-v3-text-to-video` |
| Music | `minimax-music-3.0` |
| Speech | `elevenlabs-tts-v3`, `minimax-tts-speech-2.8-hd` |

The catalog contains many dead and test entries; the ids above are the ones worth using. Model ids and parameters change over time — treat `GET /models` and `GET /models/{id}` as the source of truth before relying on any option list here.

## Using it as an agent skill

This repo doubles as a skill definition for coding agents such as [Amp](https://ampcode.com/): install it under your agent's skills directory and the agent gets the full recipe book (`SKILL.md` + `references/`) for producing media assets on request. Everything also works from a plain shell.

## License

[MIT](LICENSE)
