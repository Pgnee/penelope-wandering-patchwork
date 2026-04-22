# Local “gold standard” art on your GPU (ComfyUI)

This is the **quality-first** path: use your **VRAM deliberately** for crisp storybook / plush-toy illustration, character sheets, and optional short loops. The shipped game loads PNGs from `godot/textures/` — replace them with exports from this pipeline and re-run Godot import.

## Hardware mindset (do not under-feed the GPU)

| VRAM | What to run comfortably |
|------|-------------------------|
| **8 GB** | SDXL + refiner or single-pass; Flux **GGUF / NF4** quant; lower resolution then **4× upscale** in a second pass. |
| **12–16 GB** | SDXL full weights + ControlNet; **Flux.1 dev** FP8 / optimized builds; light LoRA stacks. |
| **24 GB** | Flux.1 dev full precision + ControlNet + regional prompts; batch character sheets; heavier upscalers. |

Pair with **32 GB+ system RAM** and an **NVMe** drive so model loads and cache do not bottleneck you.

## Model families (pick **one** per project wave for consistency)

### Flux.1 dev (Black Forest Labs)

- **Why:** Strong composition, lighting, and “illustrated realism” at high resolution; excellent for **hero** stills and room illustrations.
- **VRAM:** Use **official FP8 / distilled** or community **GGUF** builds if you are VRAM-tight; on **24 GB** prefer **full** dev weights when batching hero art.
- **Get:** [Hugging Face — Black Forest Labs collections](https://huggingface.co/black-forest-labs) (follow their license for non-commercial vs commercial use).

### SDXL1.0 base (+ refiner optional)

- **Why:** Huge **LoRA** ecosystem (chibi, watercolor, plush, sticker, children’s book). Great for **repeatable props** and UI-adjacent illustration.
- **VRAM:** Comfortable on **10–12 GB** base alone; add refiner if you have headroom.
- **Get:** `stabilityai/stable-diffusion-xl-base-1.0` on Hugging Face; refiner `...-refiner-1.0`.

### SD3.x family

- **Why:** Alternative typography-friendly illustration stack; test against SDXL/Flux for **your** taste before locking a wave.

## LoRAs and style stacks (search Civitai / HF with these intents)

Use **one primary style LoRA** + **one optional character LoRA** you train or download (consistent bow / fur palette).

Suggested **search terms** on [Civitai](https://civitai.com/) or Hugging Face:

- `children book illustration`, `watercolor storybook`, `soft shading plush`, `kawaii pastel`, `stuffed animal`, `toy commercial`, `clean vector paint`
- For **UI**: `game UI icons pastel`, `mobile game buttons cute`, `sticker sheet`

**Strength starting points (SDXL):** style **0.6–0.9**, character **0.7–1.0** — tune so Penelope stays **recognizable** across poses.

## ControlNet (consistency without pain)

- **OpenPose / skeleton** — lock pose across `idle`, `pet`, `happy` frames.
- **Canny / lineart** — trace your rough layout for **rooms** and **props** so upgrades stay layout-compatible.
- **Depth** — separate foreground plush from background cottage.

Official ControlNet usage with ComfyUI: [ComfyUI ControlNet tutorial](https://docs.comfy.org/tutorials/controlnet/controlnet).

## Sprite frames and “real” motion1. **Still-first:** Generate **512–1024** character PNGs on **neutral background**, remove BG (BiRefNet / rembg / manual mask in Comfy), name to match `char_penelope_*` in the repo.
2. **Multi-frame idle:** 3–6 images with **tiny** pose deltas (or **AnimateDiff** / **WAN**-class video nodes if you run a **video-capable** stack), export every Nth frame, downscale, pack as `SpriteFrames` in Godot.
3. **Pet / react:** Short **4–8 frame** burst: squash anticipation, mid-squash, stretch, settle — either draw keys in Comfy with OpenPose or extract from a 0.5s clip.

VRAM-heavy **video** models are optional; **8–16 high-quality stills** often beat one long clip for a Godot `AnimatedSprite2D`.

## Upscaling (spend VRAM here for “wow”)

- Two-pass: **generate at 768–1024**, then **4× latent or pixel upscale** (e.g. **4x-UltraSharp**-class, or latent upscale nodes in Comfy).
- For backgrounds (`bg_cottage_*`), target **1920×1080** or **2048×1152** exports then let Godot scale.

## Batch naming (drop-in for this repo)

| Output | Filename pattern |
|--------|------------------|
| Cottage tiers | `bg_cottage_lvl01_day.png` … `lvl12` |
| Penelope moods | `char_penelope_idle_01.png`, `char_penelope_happy_01.png`, `char_penelope_sad_01.png`, `char_penelope_interact_01.png` |
| Decor | `prop_<catalog_id>_01.png` (see `godot/data/catalog.json`) |

After export: copy into `godot/textures/`, then:

```text
Godot_v4.2.x --path godot --headless --import
```

## Workflow hygiene

1. Pin **ComfyUI** + `custom_nodes` to a **known git revision**; note it in [WORKFLOWS.md](WORKFLOWS.md).
2. Save **full workflow JSON** per art wave under `docs/comfyui/` (dated).
3. Keep **one** active model family per visual pass so Penelope and the cottage **match**.

## NVIDIA / Comfy getting started

- [NVIDIA — RTX + ComfyUI overview](https://blogs.nvidia.com/blog/rtx-ai-garage-comfyui-tutorial/)
- [NVIDIA — Flux 2 + ComfyUI](https://blogs.nvidia.com/blog/rtx-ai-garage-flux-2-comfyui/) (check version vs your local install)

---

**Bottom line:** The in-repo Pillow generator is a **fallback** for fast iteration; **ComfyUI + SDXL or Flux + ControlNet + a strong style LoRA** is how you get “this looks like a real game product” art on your machine — and you should **use the VRAM** you have on upscaling and consistency passes, not on a single low-res draft.
