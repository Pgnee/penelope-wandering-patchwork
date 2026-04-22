# Asset prompts (ComfyUI, local batch only)

Use with your pinned workflow from [WORKFLOWS.md](WORKFLOWS.md). Prefer **1024×1024** (or 1024×1536 for wide room shots) before a single quality upscale. Log batches in [../../assets_source/BATCH_LOG.md](../../assets_source/BATCH_LOG.md).

## Master positive prefix

```text
(masterpiece, best quality, high detail:1.2), cozy casual game asset, soft storybook illustration,
pastel pink and cream color story, cute, sparkly highlights, gentle rim light, warm and fun,
stuffed animal toy aesthetic, fabric texture, visible stitching, clean readable shapes,
no human child, no realistic human, [ASSET_SPECIFIC], simple background for cutout OR full room scene as specified,
professional 2D game art
```

## Master negative

```text
photorealistic human, realistic skin, gore, horror, nsfw, worst quality, low quality, blurry,
jpeg artifacts, watermark, signature, text, logo, ui, mockup, 3d render look, harsh neon,
extra limbs, deformed, mutated, cropped badly, duplicate character, muddy colors, dark moody lighting
```

## Character — Penelope idle (cutout)

```text
[PREFIX] single teddy bear plush toy named Penelope, sitting pose facing camera,
soft rose-pink ribbon bow, button eyes shiny black, stitched nose and smile,
fluffy light brown mohair-style fur, slightly oversized head, adorable proportions,
tiny sparkle glints on eyes and bow, white studio background, centered, full body visible, soft shadow under paws only
```

## Character — happy / sad / interact

**Happy**

```text
[PREFIX] same teddy bear, eyes closed happy crescent, small blush patches on cheeks,
arms slightly raised in joy, sparkles and tiny stars around head (subtle, not clutter),
same bow and materials, white background, full body
```

**Sad**

```text
[PREFIX] same teddy bear, slightly droopy ears, small shiny tear shape (stylized fabric patch not realistic tear),
eyes slightly down, muted sparkles, still cute not depressing, white background, full body
```

**Interact**

```text
[PREFIX] same teddy bear, gentle squash-and-stretch pose, small heart icons floating nearby (illustrated, not emoji font),
blush, sparkles, expression of delight, white background, full body
```

## Room — cottage interior

**Level 1**

```text
[PREFIX] cozy cottage interior side view, soft pink walls and cream wainscoting,
round window with pastel curtains, wooden floor warm honey tone, cute rug with simple pattern,
small shelf with teacup and plant, fairy lights subtle, sparkles in air near window light,
empty space in foreground for character placement, 1280x720 friendly composition, horizontal wide shot
```

**Level 2–3**

```text
[PREFIX] same room DNA as level 1 but more decorated: extra plush cushions, more plants,
prettier lamp with pink shade, more fairy lights, still uncluttered game background,
wider floor space, consistent palette
```

## Decor props (white background, cut out)

- **Rug:** `[PREFIX] top-down view cute oval rug, pastel pink and cream pattern, soft pile texture, white background, single object`
- **Plant:** `[PREFIX] kawaii potted plant, ceramic pot with pink hearts, round leaves, sparkles on leaves, white background`
- **Wall art:** `[PREFIX] framed picture of abstract hearts and stars, pink frame, white background, single object`
- **Lamp:** `[PREFIX] small bedside lamp, pink lampshade, warm glow painted not HDR, white background`

## UI frame (optional)

```text
[PREFIX] game UI panel frame, rounded rectangle, cream fill soft gradient, pink border, subtle sparkle border trim,
empty center, high resolution, flat orthographic, no text, no icons inside
```

## Import names

Match [../PROJECT_STATUS_AND_ROADMAP.md](../PROJECT_STATUS_AND_ROADMAP.md): `char_penelope_{pose}_01.png`, `bg_cottage_lvl{N}_day.png`, `prop_{name}_01.png`.
