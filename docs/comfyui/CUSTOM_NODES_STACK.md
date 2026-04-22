# Recommended ComfyUI Node Stack

This is the approved stack for Penelope's 5090 asset pipeline. The goal is to
keep the setup powerful without turning it into an unstable custom-node swamp.

## Official references

- ComfyUI docs home: https://docs.comfy.org/
- Custom node overview: https://docs.comfy.org/custom-nodes/overview
- Node documentation support: https://docs.comfy.org/custom-nodes/help_page
- Local API routes: https://docs.comfy.org/development/comfyui-server/comms_routes

The official docs matter because they define how local API execution, custom
nodes, and repo-safe workflow automation actually work.

## Core stack

### 1. ComfyUI Manager

- Repo: https://github.com/Comfy-Org/ComfyUI-Manager
- Purpose: install, pin, disable, and update custom nodes sanely
- Status: foundational

Use this first. If the manager is unhealthy, fix that before adding more
extensions.

### 2. rgthree comfy

- Repo: https://github.com/rgthree/rgthree-comfy
- Purpose: workflow ergonomics, loaders, quality-of-life improvements
- Status: highly recommended

This is a comfort/productivity layer, not a substitute for art direction.

### 3. Civitai Gallery

- Repo: https://github.com/Firetheft/ComfyUI_Civitai_Gallery
- Purpose: inspect Civitai images/models inside ComfyUI
- Status: optional but useful

Use it for browsing examples and comparing LoRA candidates. Do not let it drive
the project into “download random recipes until something works”.

### 4. LoRA Sidebar

- Repo: https://github.com/Kinglord/ComfyUI_LoRA_Sidebar
- Purpose: local LoRA browsing and preview management
- Status: recommended when testing multiple style LoRAs

This helps keep LoRA experiments organized, especially once you start pinning a
small approved style set.

## Nice-to-have exploration tools

### TextureAlchemy-style texture nodes

- Local evidence: your current ComfyUI exposes `TextureOffset`,
  `MultiTextureBlender`, `TextureEqualizer`, `TextureTiler`,
  `TextureAnalyzer`, and `SmartTextureResizer`
- Use case: generating tileable painted wood, fabric, rug, and trim references
- Status: already present locally and worth using for material-sheet passes

This is one of the few node families that directly helps the Penelope room
problem instead of just adding general UI convenience.

### Civitai Recipe Finder

- Reference: community node discussed at
  https://www.reddit.com/r/comfyui/comments/1necdiu
- Use case: inspect how others combine models/LoRAs/workflows
- Status: research only unless it proves stable on your machine

### SDVN comfy nodes

- Repo: https://github.com/StableDiffusionVN/SDVN_Comfy_node
- Use case: broader utility stack including model download helpers
- Status: only if a specific production need appears

## Installation policy

For each node:

1. install it through Manager or a clean git clone into `custom_nodes`
2. record the exact source repo and commit in `WORKFLOWS.md`
3. test a known-good workflow
4. keep it only if it improves production speed or control

Reject nodes that:

- overlap heavily with existing tools
- break after routine ComfyUI updates
- require too much client/server coupling for local API automation
- encourage sloppy workflow sprawl

## What to build ourselves

Build repo-local tools when the gap is about Penelope-specific production logic,
not because the community ecosystem is insufficient.

Good candidates for custom Penelope tooling:

- local workflow submission wrappers for exported API-format workflows
- prompt manifests for asset waves
- output QA checks
- asset naming / export normalizers
- Blender-side anchor and material-slot validators

Bad candidates:

- rewriting generic gallery, LoRA browser, or manager functionality
- making a custom node before the problem is clearly recurring

## Repo guidance

If we later add our own ComfyUI custom node or MCP bridge, it should live in a
project-local path and include:

- clear install instructions
- docs for the node itself
- minimal dependency footprint
- one narrow job tied to Penelope’s asset workflow
