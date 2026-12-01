# End-to-end recipes

Five pipelines that between them cover almost every media ask. Each one is
submit-all-then-poll, never wait-per-request — image jobs take 10–60s, video
2–10min, music 1–3min, so serialising turns a 4-minute job into a 40-minute one.

```bash
set -a; . ./.env; set +a        # provides GMI_API_KEY
S=~/.agents/skills/gmi-cloud-media/scripts
```

## 1. Brand kit: concept → mascot → pose set

```bash
# round 1: cheap exploration, 4 variants each
for i in 1 2 3 4; do
  python3 $S/gmi.py gpt-image-2.6-sunburst-generate concept-$i \
    '{"prompt":"character concept, a friendly cloud creature for a developer tool, soft 3D-lite illustration, plain off-white background, centered, generous margin","size":"1024x1024","quality":"medium","n":4}' &
done; wait

# contact sheet for the user to pick from
ffmpeg -y -pattern_type glob -i 'concept-*.png' \
  -vf "scale=400:-2,tile=4x2:padding=8:margin=8" -frames:v 1 concept-sheet.png
```

Once the user picks a concept, freeze the character lock (see
`prompting.md`), then re-render it large and pass it as a reference for every
pose. Poses worth generating for a mascot set: wave, thinking, celebrating,
sleeping, error/sad, running, reading, pointing.

Deliverables that always get asked for: 1024² avatar, transparent SVG-ish PNG,
`favicon.ico` at 16/32/48, 1200×630 og card, README banner at 2048×512.

## 2. Promo film: keyframes → clips → edit

```bash
# a) keyframes, one per shot, all referencing the same character
python3 $S/gmi.py gpt-image-2.6-sunburst-edit kf-01 \
  '{"image":["'"$(python3 $S/upload.py scene-01.png | tail -1)"'","'"$(python3 $S/upload.py mascot.png | tail -1)"'"],"prompt":"Place the character from the second image into the scene from the first. Keep it exactly identical. Cinematic wide, 16:9, locked-off composition, generous margins.","size":"1536x1024","quality":"high"}'

# b) animate each keyframe — submit every clip at once
for i in 01 02 03 04; do
  python3 $S/gmi.py kling-v3-image-to-video clip-$i \
    '{"image":"<uploaded kf-'$i'.png>","prompt":"locked-off camera, gentle parallax, the creature drifts slightly and blinks, cloth-like cloud motion","negative_prompt":"text, watermark, flicker, warping, morphing, camera shake","duration":"5","mode":"pro","sound":"off"}' &
done; wait
```

Clip length is quantised by the model (`"5"` and `"8"` are the sweet spots).
Generate slightly **longer** than the cut needs — you will trim the first and
last 0.3s to kill the model's settle frames.

```bash
# c) normalise every clip to one format, then concat with crossfades
for f in clip-*.mp4; do
  ffmpeg -y -i "$f" -vf "scale=1920:1080:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,fps=24,settb=1/24" \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -an "norm-$f"
done
# xfade requires settb=1/24 on both inputs or it errors on mismatched timebases
ffmpeg -y -i norm-clip-01.mp4 -i norm-clip-02.mp4 -filter_complex \
  "[0][1]xfade=transition=fade:duration=0.4:offset=4.6[v]" -map "[v]" -c:v libx264 -crf 18 join.mp4
```

Bump the video model's 1280×720 output to 1080p with lanczos + unsharp; a real
upscale model (`bria-video-increase-resolution`) is better but slower.

Finish the film:

```bash
ffmpeg -y -i join.mp4 -i score.mp3 -i narration.mp3 \
  -filter_complex "[1:a]atrim=0:32,afade=t=in:st=0:d=0.6,afade=t=out:st=31.2:d=0.8[a1]; \
                   [2:a]adelay=1200|1200,volume=1.0[a2]; \
                   [a1][a2]amix=inputs=2:normalize=0:duration=longest,\
loudnorm=I=-16:TP=-1.5:LRA=11[a]" \
  -map 0:v -map "[a]" -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart promo.mp4
```

Add captions and the end card as **pre-rendered PNGs**, not `drawtext` — ffmpeg
on macOS/Homebrew ships without libfreetype often enough that building the
pipeline on `drawtext` is a trap. Render text with Pillow or `resvg`, overlay
with `overlay=enable='between(t,2,5)'`.

## 3. Music and narration

```bash
# three variants of the same brief, let the user pick
for v in a b c; do
  python3 $S/gmi.py minimax-music-3.0 music-$v \
    '{"prompt":"uplifting cinematic tech launch, 120 BPM, driving arpeggiated synths, warm analog bass, soft orchestral swell at the build, bright clean mix","lyrics":"[Intro]\n\n[Verse]\n\n[Build Up]\n\n[Chorus]\n\n[Outro]","format":"mp3","sample_rate":"44100","bitrate":"256000"}' &
done; wait
```

The models always sing; tag-only lyrics suppress vocals best. Always trim the
generated track to the cut, never stretch it. Fade both ends.

Narration via `elevenlabs-tts-v3`; pull `voice_id` from the schema. For a film,
generate narration **after** the cut is locked so timings are known, then place
clips with `adelay`.

Check the mix numerically instead of guessing:

```bash
ffmpeg -hide_banner -i promo.mp4 -af ebur128=framelog=quiet -f null - 2>&1 | tail -20
ffmpeg -hide_banner -i promo.mp4 -af astats=metadata=1 -f null - 2>&1 | grep -E "RMS level|Peak level"
```

## 4. Seamless web loop

Two encodes plus a poster; a `<video>` element with all three is the whole
integration.

```bash
# ping-pong the loop so the seam disappears, then encode both codecs
ffmpeg -y -i loop-src.mp4 -filter_complex \
  "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0,fps=24,scale=1280:-2[v]" \
  -map "[v]" -an -c:v libvpx-vp9 -crf 34 -b:v 0 loop.webm
ffmpeg -y -i loop-src.mp4 -filter_complex "[0:v]fps=24,scale=1280:-2[v]" \
  -map "[v]" -an -c:v libx264 -crf 24 -pix_fmt yuv420p -movflags +faststart loop.mp4
ffmpeg -y -i loop.mp4 -vframes 1 -q:v 3 poster.jpg
```

Keep the web loop under ~2MB. If it exceeds that, drop to 960px wide before
touching the CRF, and cut the loop to 4–6s.

## 5. Illustration set and social assets

Batch every illustration in one submit-then-poll pass with a shared character and
style block, `quality: high`, and a scene list in code:

```python
SCENES = {
    "pipeline": "the creature assembling floating translucent cards into a channel, isometric",
    "observability": "the creature looking through a small telescope at a chart of glowing lines",
    "security": "the creature standing guard with a tiny round shield, one eye squinting",
}
```

Then render the text-bearing assets deterministically — `og.png` at 1200×630,
`README` banner at 2048×512, `favicon` — with Pillow or resvg, pulling the brand
palette from one constant. Never let the image model draw the wordmark.

## Delivery checklist

- [ ] every project asset in a numbered directory with its `payload.json`
- [ ] a contact sheet per round kept, so the user can revisit rejected options
- [ ] video: `-pix_fmt yuv420p -movflags +faststart`, loudnorm `I=-16`
- [ ] web: webm + mp4 + poster, under 2MB
- [ ] text on a separate overlay path, never baked into a generated frame
- [ ] generated media **not** committed to the repo; artifacts live outside it
