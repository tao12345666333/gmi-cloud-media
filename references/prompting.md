# Prompting for consistency

The hard problem is not making one good image. It is making the twentieth image
look like it belongs to the same set as the first.

## 1. Write the character lock block once

After the first concept the user approves, freeze a description and prepend it
**verbatim** to every later prompt. Do not paraphrase it, do not reorder it.

```
CHARACTER (keep exactly, do not redesign):
a small round cloud creature, body is a soft cumulus cloud with five visible
puffs, pastel off-white #F7F5FF, two tiny black dot eyes set wide apart,
no mouth, two stubby arms, floating, no legs, no outline stroke,
soft cel shading with a single warm rim light.
```

Keep it in the script as a constant and interpolate scene text after it:

```python
CHARACTER = """CHARACTER (keep exactly, do not redesign): ..."""

STYLE = """STYLE: soft 3D-lite illustration, thick soft cel shading, subtle paper
grain, limited palette (off-white, periwinkle #6C7BFF, warm accent #FFB86B),
generous negative space, no text, no watermark, no border, no logo."""

prompt = f"{CHARACTER}\n\nSTYLE: ...\n\nSCENE: {scene}\n\nCOMPOSITION: {comp}"
```

Sections in this order — character, style, scene, composition — because the
character block must dominate. Burying it in the middle of a paragraph loses it.

## 2. Reference-image editing beats text re-description

For anything that must match an approved asset exactly, stop describing it and
pass it:

```json
{
  "model": "gpt-image-2.6-sunburst-edit",
  "payload": {
    "image": ["https://<uploaded scene plate>", "https://<uploaded approved character>"],
    "prompt": "Place the character from the second image into the scene from the first image. Keep the character's proportions, colours and facial features exactly. Match the scene lighting.",
    "size": "1536x1024",
    "quality": "high"
  }
}
```

Pass references in the order the prompt calls them out ("the second image"), and
number them in the prompt. `seedream-5.0-pro` takes a single `image` reference and
follows it well too.

## 3. Negative prompts do real work in video models

Kling and Veo both accept them and both drift without them:

```
negative_prompt: "text, watermark, logo, subtitles, flicker, jitter, warping,
blur, low resolution, extra limbs, distorted face, morphing, camera shake,
duplicate subject"
```

Video models also need the camera nailed down. Say what the camera does, or it
invents a move: `"locked-off camera, no camera movement"` or
`"slow 5% push in, no pan, no tilt"`.

## 4. Composition rules that survive video conversion

Anything generated as an image will later be animated, cropped to a loop, and
cropped again to a social card. Plan for all three:

- **Centre the subject and leave ≥15% empty margin** on every side. Video models
  zoom slightly; edge-touching subjects get decapitated.
- **16:9 for film** (`1536x1024` or `2048x1152`), **1:1 for avatars and og cards**,
  **9:16 only when the output is deliberately vertical**.
- **Keep the subject's feet/float height consistent** across a shot so the video
  model has less to interpolate.
- **No text in generated frames.** Render text with Pillow or resvg afterwards —
  image models produce broken glyphs and localized text is unrecoverable.

## 5. Prompt shapes per asset type

**Concept sheet** (exploration, cheap):

```
n=4, quality=medium, no character lock yet
"character concept, {idea}, soft 3D-lite illustration, plain background"
```
Then build a contact sheet and let the user pick. Never pick for them.

**Mascot pose set**: character lock + one pose per request, same `size`, same
`quality`, batch them, contact-sheet the result, regenerate only the outliers.

**Hero illustration**: character lock + explicit composition, plus
`"leave the left third empty for text"` when an overlay will land there.

**Story keyframe**: character lock + scene + `"cinematic wide shot, 16:9,
consistent lighting with the previous shot"`. These become first frames for
image→video, so bias towards calm, readable, well-lit frames — a dynamic pose
makes the video model thrash.

**Transparent sticker**: `background: transparent`, `output_format: png`, and no
ground shadow in the prompt (shadows come back as opaque rectangles).

**Social card / og image**: generate the art only, then composite the title in
Pillow at `1200x630` with the subject inside the safe 1000px centre.

## 6. Iteration discipline

- Generate **2–4 variants**, not one. Single-shot requests look fine alone and
  wrong in a set.
- Change **one** variable per round (pose, or palette, or camera). Changing three
  makes the result uninformative.
- Keep every accepted asset in a numbered directory and record the exact payload
  next to it in a `payload.json`. When a later shot drifts, diff the payloads
  first.
- Re-read `GET /models/{id}` before a big batch. Enums move.
