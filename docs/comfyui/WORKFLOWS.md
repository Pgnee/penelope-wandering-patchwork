# ComfyUI workflow adoption log

ComfyUI runs **only on the local asset machine** — it is not part of the shipped Godot game. Use this file to pin **dated** workflows (prefer publication or update **after 2025-10-11** relative to the project calendar).

| Workflow / stack | Source URL | Date checked (YYYY-MM-DD) | Commit / version | Notes |
|------------------|------------|---------------------------|------------------|-------|
| Local GPU “gold standard” (models, LoRAs, VRAM) | [LOCAL_GOLD_STANDARD.md](LOCAL_GOLD_STANDARD.md) | 2026-04-11 | — | Flux vs SDXL, ControlNet, upscaling, file naming. |
| Production asset wave process | [PRODUCTION_ASSET_WAVE.md](PRODUCTION_ASSET_WAVE.md) | 2026-04-19 | — | Quality gate for replacing weak bedroom assets with production-ready room art. |
| Recommended custom node stack | [CUSTOM_NODES_STACK.md](CUSTOM_NODES_STACK.md) | 2026-04-19 | — | Official docs plus pinned GitHub repos for ComfyUI Manager, rgthree, and Civitai tooling. |
| SDXL illustration + upscale (template) | *Operator: add your exported JSON path under `docs/comfyui/`* | | | Replace placeholders when you import a graph. |
| Official ControlNet docs | https://docs.comfy.org/tutorials/controlnet/controlnet | | | Reference for ControlNet nodes. |
| Official local API routes | https://docs.comfy.org/development/comfyui-server/comms_routes | 2026-04-19 | — | `POST /prompt`, `GET /history/{prompt_id}`, `/view`, uploads, queue. |
| ComfyUI Wiki news | https://comfyui-wiki.com/en/news | | | Use post dates to confirm recency. |

## Policy

1. Do not adopt undated workflow JSON from random downloads; prefer Git **commit hash**, Civitai **modified** date, or forum OP date.
2. Pin ComfyUI core and `custom_nodes` to known-good revisions for batch reproducibility.
3. After updating this table, export the matching workflow JSON into `docs/comfyui/` if it is not already there.

## VRAM

This repo’s operator notes target high-VRAM local generation (see [README.md](README.md)). One model family per art wave (e.g. SDXL *or* Flux) for consistent look.
