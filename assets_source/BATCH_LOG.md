# ComfyUI batch QA log (local only)

Log each generation batch before importing assets into `godot/textures/`.

| Date | Batch | Workflow / notes | Seed range | Files | Pass/Fail | Issues |
|------|-------|------------------|------------|-------|-----------|--------|
| 2026-04-11 | Procedural PNG (Pillow) | `tools/generate_penelope_art.py` — not ComfyUI; matches pink/cozy brief | n/a | 12 PNGs in `godot/textures/` | Pass | Replace with ComfyUI SDXL when workflow pinned in WORKFLOWS.md |
| | Style proof (4 imgs) | | | | | |

## Review cadence

- After the **style proof** (4 images): review all at 100% zoom; fix prompts before scaling up.
- Every **12–16** new outputs: review **every** file in the batch for drift, extra limbs, text blobs, wrong palette.

## Naming on import

Use `docs/PROJECT_STATUS_AND_ROADMAP.md` conventions, e.g. `char_penelope_idle_01.png`, `bg_cottage_lvl1_day.png`, `prop_rug_01.png`.

## Prompts

See the ultraplan **Asset Creation Bible** (master positive/negative templates and per-asset prompts). Paste the exact prompt used in the **Workflow / notes** column when debugging a bad batch.
