# ComfyUI Workflow Library

This folder stores exported ComfyUI workflow JSONs used to generate assets for
Penelope Game. Each workflow is a complete graph you can drag-and-drop into
ComfyUI's canvas.

## Hardware

- **GPU**: NVIDIA RTX 5090 (32 GB VRAM)
- **ComfyUI**: latest from <https://github.com/comfyanonymous/ComfyUI>
- Base model: SDXL or Pony Diffusion v6 (fits comfortably in VRAM with room
  for ControlNet, upscale, and LoRA stacks)

- **Workflow log / pins:** [WORKFLOWS.md](WORKFLOWS.md) (dates, commits).
- **Prompt library:** [ASSET_PROMPTS.md](ASSET_PROMPTS.md).
- **Production wave guide:** [PRODUCTION_ASSET_WAVE.md](PRODUCTION_ASSET_WAVE.md).
- **Custom node stack:** [CUSTOM_NODES_STACK.md](CUSTOM_NODES_STACK.md).
- **Civitai intake template:** [CIVITAI_INTAKE_TEMPLATE.md](CIVITAI_INTAKE_TEMPLATE.md).
- **Batch QA log:** `assets_source/BATCH_LOG.md`.
- **Offline / CI raster pass:** `tools/generate_penelope_art.py` (Pillow) writes PNGs into `godot/textures/` in the naming style of the Asset Bible; run `Godot --path godot --import` afterward. Swap these for ComfyUI exports when your pinned workflow is ready.

## Workflow naming convention

```
<category>_<subject>_<variant>.json
```

Examples:

- `char_penelope_idle.json` — Penelope idle pose generation
- `bg_room_day.json` — Daytime room background
- `ui_button_coral.json` — UI button assets
- `api_room_concept_sdxl.json` — actual API-format starter for room concept generation
- `api_material_sheet_sdxl.json` — actual API-format starter for material-sheet generation

## Recommended node pipeline

```
Prompt → KSampler (SDXL) → VAE Decode → RemBG (background removal)
       ↘ ControlNet (pose/depth, optional)
                          → Real-ESRGAN 4x upscale → Save PNG
```

## Steps to use

1. Open ComfyUI (typically `python main.py` in the ComfyUI directory).
2. Drag a `.json` workflow file onto the canvas.
3. Adjust prompt/seed as needed, then click **Queue Prompt**.
4. Outputs land in `ComfyUI/output/`. Copy trimmed assets into
   `assets_source/` and then into `godot/textures/` after any cleanup.

## Prompt style guide

Positive prompt template:

```
(stuffed teddy bear:1.3), cozy storybook illustration, soft pastel colors,
warm lighting, fabric texture, visible stitching, button eyes,
[specific pose/scene description], white background
```

Negative prompt:

```
photo, realistic, 3d render, dark, scary, neon, text, watermark, signature
```

## Batch generation

With 32 GB VRAM you can queue many images. A suggested batch workflow:

1. Generate 8-16 variants per character pose (different seeds).
2. Cherry-pick the best 1-2.
3. Touch up in Krita/Photoshop (fix limbs, clean edges).
4. Export to `godot/textures/` at final size.

## LoRA / style notes

If a consistent style LoRA is trained or downloaded, record it here:

- **LoRA name**: (none yet)
- **Trigger words**: (none yet)
- **Weight**: typically 0.6–0.8

Update this section as the art pipeline matures.
