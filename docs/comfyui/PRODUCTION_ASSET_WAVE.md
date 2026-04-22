# 5090 Production Asset Wave

This is the working playbook for replacing the current weak room assets with
new production-ready bedroom art. It assumes:

- local ComfyUI on the 5090 at `http://127.0.0.1:8188`
- Blender for cleanup, retopo, UVs, baking, and final GLB export
- AI is used for ideation, lookdev, texture families, and sometimes base mesh
  exploration, but not accepted uncritically as final art

## Non-negotiable quality rule

Do not promote any AI-generated room shell or hero furniture directly into the
game just because it looks better than primitives. Hozy quality comes from:

- strong silhouette design
- restrained composition
- believable proportions
- tactile material response
- consistent style language across all hero pieces
- lighting that reveals shape instead of hiding problems

If a generated asset cannot survive Blender cleanup and real camera validation,
it is reference material, not a shipping asset.

## Asset wave order

### Wave 1: lookdev and references

Generate:

- 12 room mood frames
- 8 bed concepts
- 8 dresser/vanity concepts
- 8 bookshelf concepts
- 8 desk/chair nook concepts
- 10 material sheets for wood, painted trim, fabric, sheer curtains, brass,
  glass, rug pile

Accept only images that show:

- coherent princess/cozy identity
- domestic scale that feels believable
- soft but premium material reads
- no “AI wallpaper soup” or overdecorated surfaces

### Wave 2: blockout and composition lock

Use Blender blockouts to:

- lock room envelope
- lock bed/dresser/bookshelf/desk placement
- preserve gameplay zones and edit mode requirements
- validate all silhouettes from the real Three.js camera

Do not refine details before the room composition works as a whole.

### Wave 3: hero asset production

Build final hero assets in this order:

1. room shell
2. bed
3. dresser / vanity
4. bookshelf
5. desk
6. chair
7. rug

Each hero asset must have:

- high-poly or refined source
- clean game mesh
- clean UVs
- baked normal / AO / roughness variation
- named material slots compatible with the hybrid runtime material contract
- named anchors for support and attachment behavior

### Wave 4: supporting decor and polish

Build:

- nightstand
- plant
- wall decor
- hanging mobile
- tabletop props
- lamp/candle variations

Keep supporting assets quieter than heroes. Hozy works because the room has
hierarchy, not because every object is screaming for attention.

## ComfyUI workflow stack

Base stack:

- one model family per wave
- one style LoRA max at production time
- ControlNet for layout / pose / material guidance
- 4x upscale or latent upscale for review renders

Local machine check on 2026-04-19:

- checkpoints present: `sd_xl_base_1.0.safetensors`, `animagine-xl-3.1.safetensors`, `realisticVisionV51VAE.safetensors`, `v1-5-pruned-emaonly.safetensors`
- local texture nodes confirmed: `TextureOffset`, `MultiTextureBlender`, `TextureEqualizer`, `TextureTiler`, `TextureAnalyzer`, `SmartTextureResizer`

Recommended wave split:

- room concept and hero furniture concepts: Flux-first
- material sheet generation and stylized secondary props: SDXL-first

Why:

- Flux is stronger for composition and interior concept frames
- SDXL still tends to be easier for highly targeted decorative or material
  variants with LoRA-heavy stacks

## Recommended custom node stack

Pin these deliberately and record revisions in `WORKFLOWS.md`.

- `Comfy-Org/ComfyUI-Manager`
  Link: https://github.com/Comfy-Org/ComfyUI-Manager
  Use for controlled extension installs and updates.

- `rgthree/rgthree-comfy`
  Link: https://github.com/rgthree/rgthree-comfy
  Useful for more comfortable loader and workflow quality-of-life nodes.

- `Firetheft/ComfyUI_Civitai_Gallery`
  Link: https://github.com/Firetheft/ComfyUI_Civitai_Gallery
  Use for browsing Civitai references and examples inside ComfyUI, not as a
  license-free “download everything” button.

- `Kinglord/ComfyUI_LoRA_Sidebar`
  Link: https://github.com/Kinglord/ComfyUI_LoRA_Sidebar
  Use for local LoRA curation and preview management.

Only add more nodes when they solve a specific production problem. A bloated
Comfy install is not a stronger pipeline.

## Civitai intake policy

Use Civitai for:

- style LoRA discovery
- plush/material look references
- workflow references
- prompt studies

Do not use it as a blind asset source.

For each adopted model, LoRA, or workflow, record:

- source URL
- page title
- date checked
- last updated date if available
- intended use in Penelope
- reason it was accepted
- reason it would be rejected later

Reject immediately if:

- licensing is unclear for your intended use
- sample outputs are inconsistent
- it only looks good under heavy post effects
- it pushes the room toward noise, grime, or generic fantasy clutter

## Texture workflow

The current failure mode is treating texture generation as decoration pasted on
top of weak geometry. The correct texture workflow is:

1. generate material sheets and reference passes in ComfyUI
2. select a small family of approved materials
3. rebuild or unwrap the Blender asset to support those materials
4. bake supporting maps
5. use runtime overrides only where they improve iteration without weakening
   control

Texture classes to build first:

- painted cream trim
- blush painted furniture body
- dark warm wood
- honey wood
- plush rug pile
- quilt fabric
- sheer curtain translucency reference
- plush fur/felt breakup for stuffies

Every material sheet should be tested on a simple Blender proxy before it is
considered accepted.

## Runtime material contract

The Three.js side now supports hybrid manifests. Final production assets should
still obey a clean contract:

- stable slot names
- UVs present where runtime maps are expected
- reasonable texel density
- no “mystery” materials with generic names that force brittle substring hacks

## Local API execution

Official ComfyUI docs confirm local workflows are queued through `POST /prompt`
and polled through `/history/{prompt_id}`:

- docs: https://docs.comfy.org/development/comfyui-server/comms_routes

Use the repo runner:

```bash
python3 tools/comfy_workflow_runner.py \
  --workflow docs/comfyui/bg_room_day.json \
  --set 6.inputs.text="storybook princess bedroom, warm window light, premium toy-room interior" \
  --prefix room_wave01 \
  --download assets_source/comfy_runs/room_wave01.png
```

This runner is for exported API-format workflows, not for building graphs from
scratch.

## Final acceptance bar

Do not flip new room assets on by default unless:

- the room beats the old baseline frame aesthetically
- the shell no longer looks AI-generated
- the furniture silhouettes feel authored and premium
- the materials are calmer and more coherent than the current failed pass
- the room still feels like Penelope, not “generic cozy AI bedroom”
