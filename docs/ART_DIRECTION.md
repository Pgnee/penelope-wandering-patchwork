# Art Direction — Penelope Game

## Visual identity

Penelope is a **cozy, warm, hand-crafted** world. Think children's storybook
illustration meets soft-toy catalogue. The look should feel inviting and
tactile — slightly painterly with gentle outlines rather than hard pixel art.

### Creative pillars (current direction)

- **Pink** — blush, rose, strawberry-milk accents; pair with cream and warm brown; avoid harsh neon magenta.
- **Cuteness** — rounded shapes, friendly teddy proportions, button eyes, stitched features.
- **Sparkles** — light glitter highlights, fairy-light accents, celebratory particles in UI and high-mood moments.
- **Fun** — readable silhouettes, bouncy poses, immediate visual feedback — still **no photoreal humans**; stuffed-toy and illustrated-room fidelity only.

Full ComfyUI prompt templates live in [comfyui/ASSET_PROMPTS.md](comfyui/ASSET_PROMPTS.md). Workflow pinning: [comfyui/WORKFLOWS.md](comfyui/WORKFLOWS.md).

## Perspective and camera

- **2D side-view** with a slight depth layer (parallax background optional).
- Camera is mostly static per scene; UI overlays on top.
- Resolution target: **1280x720** base viewport, scaled up via `canvas_items`.

## Colour palette

| Role | Hex | Swatch |
|---|---|---|
| Background warm | `#F2E0C8` | warm cream |
| Background cool | `#B8CDD9` | soft sky |
| Accent coral | `#E68080` | buttons, highlights |
| Accent lavender | `#C9A0DC` | secondary UI |
| Text / outline | `#402618` | dark brown |
| Stuffed animal body | `#8B6C5C` | teddy brown |
| Building wood | `#A0826D` | warm wood |

All colours should feel **desaturated and cozy**, never neon. Prefer pastel
tints for interactive elements.

## Typography

- Use Godot's default font for development.
- For release: a rounded sans-serif (e.g. Nunito, Quicksand) in Regular and
  Bold weights imported as `.ttf`.

## Character: Penelope

- **Species**: Teddy bear (stuffed animal, visible seams/stitching).
- **Poses needed**: idle, happy (eyes closed), sad (droopy ears), interact
  (arms up), sleeping.
- **Style**: soft shading, visible fabric texture hints, button eyes, stitched
  nose/mouth. No hard outlines; use colour value contrast.
- **Size on screen**: hero shots ~200–280px tall in the home viewport (scaled `AnimatedSprite2D`); replace placeholder SVG with ComfyUI exports when ready.

## Room / Background

- One main room for MVP: a cozy bedroom/den with warm lighting.
- Elements: wooden floor, a rug, a window with curtains, a shelf, a small
  bed/basket for Penelope.
- **Layering**: background (walls/window) → midground (furniture) →
  foreground (Penelope, decorations).

## UI

- Panels: rounded rectangles with **nine-patch** slicing for scalable
  containers, cream fill, subtle drop shadow.
- Buttons: rounded pill shape, solid pastel fill, darker text.
- Icons: simple flat illustrations (coin, heart, star, hammer).
- Mood bar: custom `StyleBox` with gradient fill (red → yellow → green).

## Asset export specs

| Type | Format | Size | Notes |
|---|---|---|---|
| Characters | PNG (RGBA) | 2x render, trim to sprite bounds | Remove background in post |
| Backgrounds | PNG or WebP | 1280x720 | Can be larger, cropped in-engine |
| UI panels | PNG (9-slice) | Variable, keep padding consistent | Mark slice margins |
| Icons | PNG (RGBA) | 64x64 or 128x128 | Power-of-two optional |
| Audio SFX | OGG Vorbis | — | Normalize to -3 dB |
| Music | OGG Vorbis | — | Loop-friendly cut points |

## ComfyUI generation tips

- Lock a **seed** for each character/element and iterate on prompt only.
- Use a **style LoRA** or reference image for consistency across batches.
- Upscale with Real-ESRGAN or similar if base resolution is too low.
- Always **remove background** (rembg or manual mask) before importing
  character sprites into Godot.
- Store the ComfyUI workflow JSON in `docs/comfyui/` for reproducibility.
