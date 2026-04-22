#!/usr/bin/env python3
"""
Penelope Game — Full asset generation pipeline.

Reads tools/asset_manifest_v2.yaml. For each asset:
  1. Generate a 1024×1024 reference image with FLUX.1-schnell (text→image)
  2. Run TRELLIS image-large (image→3D) to produce a GLB
  3. Save GLB to the target directory specified in the manifest

Usage:
    # Generate everything:
    python tools/asset_pipeline.py

    # Generate a single asset by id:
    python tools/asset_pipeline.py --only owl

    # Generate a category:
    python tools/asset_pipeline.py --only stuffies_reading

    # Skip image gen (use existing references in tmp/asset_refs/):
    python tools/asset_pipeline.py --skip-image-gen

    # Skip TRELLIS (only generate reference images):
    python tools/asset_pipeline.py --skip-trellis

    # Force overwrite existing GLBs:
    python tools/asset_pipeline.py --force

Required env (set BEFORE running):
    export CUDA_HOME=/usr/local/cuda-12.8
    export ATTN_BACKEND=sdpa            # NOT flash_attn
    export SPCONV_ALGO=native           # NOT auto
    export TORCH_COMPILE_DISABLE=1
    export TORCHDYNAMO_DISABLE=1
    export SYMPY_GROUND_TYPES=python
    source ~/miniconda3/etc/profile.d/conda.sh && conda activate trellis
"""
import argparse
import os
import sys
import time
import yaml
from pathlib import Path

# Force unbuffered output for live progress
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

# Required env vars (also set before launch in shell)
os.environ.setdefault("ATTN_BACKEND", "sdpa")
os.environ.setdefault("SPCONV_ALGO", "native")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")
os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("SYMPY_GROUND_TYPES", "python")

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "tools" / "asset_manifest_v2.yaml"
REF_IMG_DIR = REPO_ROOT / "tmp" / "asset_refs"
LOG_PATH = REPO_ROOT / "tools" / "asset_pipeline.log"

REF_IMG_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------------------------------------------
# Manifest loader
# -------------------------------------------------------------------------------------

def load_manifest():
    with open(MANIFEST_PATH, "r") as f:
        m = yaml.safe_load(f)
    style = m["style_lock"]
    items = []
    for category, group in m.items():
        if category == "style_lock":
            continue
        for asset_id, spec in group.items():
            items.append({
                "id": asset_id,
                "category": category,
                "output": spec["output"],
                "target_dir": spec["target_dir"],
                "prompt": spec["prompt"].strip(),
                "grade_unlock": spec.get("grade_unlock"),
                "style": style,
            })
    return items, style


def filter_items(items, only_arg):
    if not only_arg:
        return items
    keys = [s.strip() for s in only_arg.split(",")]
    return [
        it for it in items
        if it["id"] in keys or it["category"] in keys
    ]


# -------------------------------------------------------------------------------------
# Stage 1: Reference image generation (FLUX.1-schnell)
# -------------------------------------------------------------------------------------

_sdxl_pipe = None

def get_image_pipe():
    """Lazy-load SDXL base 1.0 pipeline (non-gated, ~5GB)."""
    global _sdxl_pipe
    if _sdxl_pipe is not None:
        return _sdxl_pipe
    print("[IMG] Loading SDXL base 1.0 (first run downloads ~5GB)...", flush=True)
    import torch
    from diffusers import StableDiffusionXLPipeline
    t0 = time.time()
    _sdxl_pipe = StableDiffusionXLPipeline.from_pretrained(
        "stabilityai/stable-diffusion-xl-base-1.0",
        torch_dtype=torch.float16,
        variant="fp16",
        use_safetensors=True,
    )
    _sdxl_pipe.to("cuda")
    print(f"[IMG] SDXL loaded in {time.time()-t0:.1f}s", flush=True)
    return _sdxl_pipe


def generate_reference_image(item, force=False):
    """Generate a 1024x1024 reference image and save to tmp/asset_refs/<id>.png."""
    out_path = REF_IMG_DIR / f"{item['id']}.png"
    if out_path.exists() and not force:
        print(f"[IMG] {item['id']}: using existing reference {out_path.name}", flush=True)
        return out_path

    style = item["style"]
    prompt = (
        f"{style['positive_prefix'].strip()}. "
        f"{item['prompt']}"
    )
    negative_prompt = style["negative_prefix"].strip()

    pipe = get_image_pipe()
    print(f"[IMG] {item['id']}: generating reference image...", flush=True)
    t0 = time.time()
    import torch
    image = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        guidance_scale=7.5,
        num_inference_steps=30,
        generator=torch.Generator(device="cuda").manual_seed(item["id"].__hash__() & 0xFFFFFFFF),
        width=style["defaults"]["width"],
        height=style["defaults"]["height"],
    ).images[0]
    image.save(out_path)
    print(f"[IMG] {item['id']}: saved to {out_path.name} ({time.time()-t0:.1f}s)", flush=True)
    return out_path


# -------------------------------------------------------------------------------------
# Stage 2: Image-to-3D (TRELLIS)
# -------------------------------------------------------------------------------------

_trellis_pipe = None

def get_trellis_pipe():
    """Lazy-load TRELLIS image-large pipeline."""
    global _trellis_pipe
    if _trellis_pipe is not None:
        return _trellis_pipe
    print("[TRELLIS] Loading image-large pipeline...", flush=True)
    sys.path.insert(0, os.path.expanduser("~/trellis"))
    from trellis.pipelines import TrellisImageTo3DPipeline
    t0 = time.time()
    _trellis_pipe = TrellisImageTo3DPipeline.from_pretrained("JeffreyXiang/TRELLIS-image-large")
    _trellis_pipe.cuda()
    print(f"[TRELLIS] Loaded in {time.time()-t0:.1f}s", flush=True)
    return _trellis_pipe


def generate_glb(item, ref_image_path, force=False):
    """Run TRELLIS on the reference image and save GLB to target_dir."""
    target_dir = REPO_ROOT / item["target_dir"]
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / item["output"]
    if out_path.exists() and not force:
        print(f"[GLB] {item['id']}: existing {out_path.relative_to(REPO_ROOT)} (use --force to overwrite)", flush=True)
        return out_path

    pipe = get_trellis_pipe()
    style = item["style"]["defaults"]

    from PIL import Image
    img = Image.open(ref_image_path).convert("RGB")
    print(f"[GLB] {item['id']}: TRELLIS inference...", flush=True)
    t0 = time.time()
    outputs = pipe.run(
        img,
        seed=style["trellis_seed"],
        sparse_structure_sampler_params={
            "steps": style["trellis_ss_steps"],
            "cfg_strength": style["trellis_ss_cfg"],
        },
        slat_sampler_params={
            "steps": style["trellis_slat_steps"],
            "cfg_strength": style["trellis_slat_cfg"],
        },
    )
    print(f"[GLB] {item['id']}: inference done in {time.time()-t0:.1f}s", flush=True)

    # Simple vertex-colour GLB export (no nvdiffrast needed)
    print(f"[GLB] {item['id']}: exporting GLB with vertex colours...", flush=True)
    t0 = time.time()
    import trimesh
    import numpy as np
    from scipy.spatial import cKDTree
    mesh = outputs["mesh"][0]
    verts = mesh.vertices.detach().cpu().numpy()
    faces = mesh.faces.detach().cpu().numpy()
    gs = outputs["gaussian"][0]
    gs_xyz = gs.get_xyz.detach().cpu().numpy()
    gs_features = gs.get_features.detach().cpu().numpy()
    gs_rgb = (gs_features[:, 0, :] * 0.28209479177387814 + 0.5).clip(0, 1)
    tree = cKDTree(gs_xyz)
    _, idx = tree.query(verts, k=1)
    vert_colors = (gs_rgb[idx] * 255).astype(np.uint8)
    vert_colors_rgba = np.hstack([vert_colors, np.full((len(vert_colors), 1), 255, dtype=np.uint8)])
    out_mesh = trimesh.Trimesh(vertices=verts, faces=faces, vertex_colors=vert_colors_rgba, process=False)
    out_mesh.export(str(out_path))
    print(f"[GLB] {item['id']}: saved {out_path.relative_to(REPO_ROOT)} ({time.time()-t0:.1f}s, {len(verts)} verts, {len(faces)} faces)", flush=True)
    return out_path


# -------------------------------------------------------------------------------------
# Main
# -------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="Comma-separated asset ids OR category names to process", default=None)
    parser.add_argument("--skip-image-gen", action="store_true", help="Use existing reference images")
    parser.add_argument("--skip-trellis", action="store_true", help="Only generate reference images")
    parser.add_argument("--force", action="store_true", help="Overwrite existing outputs")
    parser.add_argument("--list", action="store_true", help="List all assets in manifest and exit")
    args = parser.parse_args()

    items, _style = load_manifest()
    items = filter_items(items, args.only)

    if args.list:
        for it in items:
            grade = f" [grade {it['grade_unlock']}]" if it['grade_unlock'] is not None else ""
            print(f"  {it['category']}/{it['id']:25s} → {it['target_dir']}/{it['output']}{grade}")
        return

    print(f"=== Penelope asset pipeline — {len(items)} asset(s) ===", flush=True)
    if args.skip_image_gen:
        print("  → SKIPPING image generation; using existing refs in tmp/asset_refs/", flush=True)
    if args.skip_trellis:
        print("  → SKIPPING TRELLIS; only generating reference images", flush=True)

    log_lines = []
    overall_t0 = time.time()
    for i, item in enumerate(items, 1):
        print(f"\n--- [{i}/{len(items)}] {item['category']}/{item['id']} ---", flush=True)
        try:
            if args.skip_image_gen:
                ref_path = REF_IMG_DIR / f"{item['id']}.png"
                if not ref_path.exists():
                    print(f"  SKIP: no reference image at {ref_path}", flush=True)
                    log_lines.append(f"SKIP {item['id']}: no reference image")
                    continue
            else:
                ref_path = generate_reference_image(item, force=args.force)

            if not args.skip_trellis:
                glb_path = generate_glb(item, ref_path, force=args.force)
                log_lines.append(f"OK   {item['id']}: {glb_path.relative_to(REPO_ROOT)}")
            else:
                log_lines.append(f"IMG  {item['id']}: {ref_path.relative_to(REPO_ROOT)}")
        except Exception as e:
            print(f"  FAIL: {type(e).__name__}: {e}", flush=True)
            log_lines.append(f"FAIL {item['id']}: {type(e).__name__}: {e}")

    print(f"\n=== Done in {(time.time()-overall_t0)/60:.1f} min ===", flush=True)
    LOG_PATH.write_text("\n".join(log_lines) + "\n")
    print(f"Log saved to {LOG_PATH.relative_to(REPO_ROOT)}", flush=True)


if __name__ == "__main__":
    main()
