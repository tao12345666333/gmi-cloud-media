# Model catalog and parameters

Verified against `GET /models/{id}` on the GMI inference engine. Always re-check a
schema before relying on an option list — providers add and retire values.

```bash
B=https://console.gmicloud.ai/api/v1/ie/requestqueue/apikey
curl -s -H "Authorization: Bearer $GMI_API_KEY" "$B/models" | python3 -m json.tool
curl -s -H "Authorization: Bearer $GMI_API_KEY" "$B/models/MODEL_ID" | python3 -m json.tool
```

The catalog contains ~380 ids, most of them internal, dead, or test entries
(UUID-shaped ids, `*-capture-*`, `zero-cost-probe-*`). Ignore them; the ids below
are the ones worth using.

## Image generation and editing

### gpt-image-2.6-sunburst-generate / -edit  (primary choice)

| param | notes |
| --- | --- |
| `prompt` | required |
| `size` | any `WxH` string, but **total pixels must be 655360–8294400**. `1024x1024` and `1536x1024` are safe; `512x512` (262144 px) is rejected with a 400. |
| `quality` | `low` `medium` `high` `xhigh` `max` `auto` |
| `complexity` | `low` `medium` `high` — reasoning effort, `high` for dense scenes |
| `n` | variants per request (2 is a good default for exploration) |
| `output_format` | `png` `jpeg` `webp` `gif` |
| `output_compression` | jpeg/webp only |
| `background` | `transparent` `opaque` `auto` — use `transparent` for stickers/site art |
| `frame_count`, `frame_duration_ms` | for `output_format: gif` (animated stickers) |
| `moderation` | `auto` `low` |

`-edit` adds `image` (**array**: pass `[scene, character_reference]`),
`mask`, `markup`. This is the workhorse for keeping a character on-model,
generating story keyframes, and compositing references.

`-flare-*` variants are the same API with a different renderer flavour; worth one
comparison shot when the sunburst look is not landing.

### seedream-5.0-pro

Strong stylized/illustrative look, and the most predictable aspect handling.

| param | notes |
| --- | --- |
| `prompt`, `image` | `image` is a reference |
| `size` | `2K`, `3K`, or explicit: `2048x2048`, `2352x1760`, `2720x1536`, `3120x1344`, `1664x2496`, `1760x2352`, `1536x2720`, `2496x1664` |
| `sequential_image_generation` | `disabled` `auto` — `auto` + `max_images` for storyboards |
| `output_format` | `jpeg` `png` |
| `watermark` | keep `false` |

`seedream-5.0-lite` is the cheaper sibling.

### Others worth knowing

- `gemini-3-pro-image` / `gemini-3.1-flash-image` — good prompt adherence for
  infographics and layouts with text.
- `bria-image-remove-background`, `bria-extract-object` — cut-outs; useful as an
  alternative to `background: transparent`.
- `bria-image-increase-resolution`, `bria-video-increase-resolution` — upscalers.
- `wan2.7-image-pro`, `Z-Image-Turbo`, `Qwen-Image-2512`, `Flux2-Dev` — style
  alternatives (anime, photographic, painterly).

## Image → video

### kling-v3-image-to-video  (most reliable workhorse)

| param | notes |
| --- | --- |
| `image` | first frame URL (required) |
| `image_tail` | last frame URL; enables keyframe chaining |
| `prompt` | motion description |
| `negative_prompt` | use it: `text, watermark, flicker, blurry, extra limbs` |
| `duration` | **string** `"3"` … `"15"` |
| `mode` | `pro` `std` `4k` — `pro` = 1280×720 @ 24fps |
| `sound` | `on` `off` — model-generated SFX; usually `off`, score separately |

Sibling: `kling-v3-text-to-video`, `kling-o1-image-to-video`,
`kling-3.0-turbo-i2v` (cheaper/faster).

### veo-3.1-generate-001

| param | notes |
| --- | --- |
| `prompt`, `negativePrompt` | |
| `image` | first frame |
| `lastFrame` | end frame — treated as a hint; it was **not** honoured in testing |
| `reference_image` | subject reference |
| `durationSeconds` | `4` `6` `8` (integer, no other values) |
| `aspectRatio` | `16:9` `9:16` |
| `resolution` | `720p` `1080p` `4k` |
| `generateAudio` | boolean |
| `personGeneration` | `allow_all` `allow_adult` `disallow` |
| `seed` | repeatable output |

`veo-3.1-fast-generate-001` and `-lite-` trade quality for speed.

### seedance-2-5-260628  (text or image, flexible ratios)

| param | notes |
| --- | --- |
| `prompt` | |
| `duration` | integer seconds (4–30) |
| `resolution` | `480p` `720p` `1080p` |
| `ratio` | `16:9` `4:3` `1:1` `3:4` `9:16` `21:9` `adaptive` |
| `first_frame`, `last_frame`, `reference_images` | URL(s) |
| `reference_videos`, `reference_audios` | also accepted |
| `generate_audio`, `watermark`, `seed`, `web_search` | |

Also: `pixverse-v6-*`, `wan2.7-i2v`, `luma-ray-3-2-*`, `ltx-2-*`,
`skyreels-v4-*`, `Minimax-Hailuo-2.3`, `vidu-q3-pro-*`, `sora-2`.

## Music

`minimax-music-3.0` and `minimax-music-2.5` are the **only** music models. There
is no SFX model and no stem-separation model in the catalog.

| param | notes |
| --- | --- |
| `lyrics` | required; structure tags only for instrumentals |
| `prompt` | style brief |
| `sample_rate` | `16000` `24000` `32000` `44100` |
| `bitrate` | `32000` `64000` `128000` `256000` |
| `format` | `mp3` `wav` `pcm` |
| `lyrics_optimizer` | 3.0 only; let the model rewrite lyrics |

There is no `instrumental: true` flag and the models do sing. To get a score, pass
tag-only lyrics:

```
[Intro]

[Verse]

[Build Up]

[Chorus]

[Outro]
```

Vary the tags between variants (`[Inst]`, `♪`, `(music box solo)`) — some phrasings
suppress vocals better than others. Verify the result before shipping it as
instrumental.

## Speech

- `elevenlabs-tts-v3` — `text`, `voice_id` (enum of named voices), `stability`,
  `similarity_boost`, `style`, `speed`, `use_speaker_boost`, `output_format`,
  `seed`, `apply_text_normalization`. Best quality for narration.
- `elevenlabs-tts-multilingual-v2` — multilingual, good for zh/en mixes.
- `minimax-tts-speech-2.8-hd` / `-turbo`, `-2.6-*`, `-02-*`, `-01-*` — cheap batch TTS.
- `inworld-tts-2`, `Chatterbox-tts` — alternatives; `kling-custom-voice` and
  `minimax-audio-voice-clone-speech-*` for cloning.

Fetch the `voice_id` enum from the schema; ids differ from ElevenLabs' public docs.

## Chat / analysis (different host)

```
https://api.gmi-serving.com/v1/chat/completions
```

Same bearer key. Supports `input_audio` and `image_url` (including
`data:video/mp4;base64,...`) on multimodal models such as `google/gemini-3.8-flash`.

Two pitfalls that cost real time:

1. Python `urllib` gets `403` unless a `User-Agent` header is sent. Set
   `User-Agent: curl/8.7.1` and it works.
2. Key scope may not include the chat API, in which case you get `403` no matter
   what. Do not build an asset pipeline that depends on it; use local `ffmpeg`
   analysis (`astats`, `ebur128`, `showspectrumpic`) and let the user judge
   creative choices.

Absolute timestamps from the model are unreliable — segment the audio into chunks
and ask about each chunk when you need precise cue points.
