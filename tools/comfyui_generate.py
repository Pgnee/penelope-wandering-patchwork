#!/usr/bin/env python3
"""
Generate a single image via ComfyUI API.

Usage:
  python3 comfyui_generate.py --positive "cute stuffed bear" --output bear.png

Requires ComfyUI running at http://127.0.0.1:8188.
Stdlib only (no pip dependencies).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid


COMFYUI_DIR = os.path.expanduser("~/ai/ComfyUI")
DEFAULT_SERVER = "http://127.0.0.1:8188"

# Proven negative for Penelope game assets
DEFAULT_NEGATIVE = (
    "photorealistic human, realistic skin, anime girl, anime character, manga, cartoon human, "
    "gore, horror, nsfw, worst quality, low quality, blurry, jpeg artifacts, watermark, signature, "
    "text, logo, ui, mockup, 3d render, harsh neon, extra limbs, deformed, mutated, cropped, "
    "duplicate character, muddy colors, dark moody lighting"
)


def _request_json(url: str, data: bytes | None = None, method: str = "GET") -> dict:
    """Make an HTTP request and return parsed JSON."""
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, context=ctx, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_checkpoint(server: str, prefer: str | None = None) -> str:
    """Auto-detect best available checkpoint. Prefer SDXL base over anime models."""
    try:
        models = _request_json(f"{server}/api/models/checkpoints")
    except Exception:
        # Fallback: try object_info
        info = _request_json(f"{server}/object_info/CheckpointLoaderSimple")
        models = info["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]

    if not models:
        raise SystemExit("No checkpoints found in ComfyUI.")

    if prefer and prefer in models:
        return prefer

    # Priority order: sd_xl_base > pony > anything non-animagine > animagine (last resort)
    priority = [
        ("sd_xl_base", 100),
        ("pony", 80),
        ("v1-5-pruned", 60),
    ]
    avoid = ["animagine"]  # anime-tuned, bad for plush/storybook

    best = None
    best_score = -1
    for m in models:
        ml = m.lower()
        if any(a in ml for a in avoid):
            score = 0
        else:
            score = 10  # default non-avoided
            for pattern, s in priority:
                if pattern in ml:
                    score = s
                    break
        if score > best_score:
            best_score = score
            best = m

    print(f"Selected checkpoint: {best}", file=sys.stderr)
    return best


def build_workflow(
    positive: str,
    negative: str,
    checkpoint: str,
    width: int = 1024,
    height: int = 1024,
    steps: int = 28,
    cfg: float = 7.0,
    seed: int = -1,
    sampler: str = "dpmpp_2m",
    scheduler: str = "karras",
    batch_size: int = 1,
    prefix: str = "comfyui_out",
    lora: str | None = None,
    lora_strength: float = 0.8,
) -> dict:
    """Build a minimal txt2img API workflow dict.

    If seed == -1, uses a random seed.
    If lora is provided, injects a LoraLoader between checkpoint and sampler.
    """
    if seed == -1:
        import random
        seed = random.randint(0, 2**32 - 1)

    wf = {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": checkpoint},
        },
        "2": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": positive, "clip": ["1", 1]},
        },
        "3": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative, "clip": ["1", 1]},
        },
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": width, "height": height, "batch_size": batch_size},
        },
        "5": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["1", 0],
                "positive": ["2", 0],
                "negative": ["3", 0],
                "latent_image": ["4", 0],
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": sampler,
                "scheduler": scheduler,
                "denoise": 1.0,
            },
        },
        "6": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]},
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {"images": ["6", 0], "filename_prefix": prefix},
        },
    }

    # Inject LoRA if requested
    if lora:
        wf["10"] = {
            "class_type": "LoraLoader",
            "inputs": {
                "model": ["1", 0],
                "clip": ["1", 1],
                "lora_name": lora,
                "strength_model": lora_strength,
                "strength_clip": lora_strength,
            },
        }
        # Rewire: sampler and CLIP encoders use LoRA output instead of checkpoint directly
        wf["2"]["inputs"]["clip"] = ["10", 1]
        wf["3"]["inputs"]["clip"] = ["10", 1]
        wf["5"]["inputs"]["model"] = ["10", 0]

    return wf


def queue_prompt(server: str, workflow: dict) -> str:
    """Queue a workflow and return the prompt_id."""
    client_id = str(uuid.uuid4())
    body = json.dumps({"prompt": workflow, "client_id": client_id}).encode("utf-8")
    resp = _request_json(f"{server}/prompt", data=body, method="POST")
    pid = resp.get("prompt_id")
    if not pid:
        raise SystemExit(f"No prompt_id in response: {resp}")
    return pid


def wait_for_completion(server: str, prompt_id: str, timeout: float = 600.0, poll: float = 2.0) -> dict | None:
    """Poll /history until the prompt completes. Returns the history entry or None on timeout."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            hist = _request_json(f"{server}/history/{prompt_id}")
            if prompt_id in hist:
                entry = hist[prompt_id]
                if entry.get("outputs"):
                    return entry
                status = entry.get("status", {})
                if status.get("status_str") == "error":
                    print(f"Generation error: {status}", file=sys.stderr)
                    return entry
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
            pass
        time.sleep(poll)
    return None


def copy_output_image(server: str, entry: dict, dest: str) -> str | None:
    """Download the first output image from a completed history entry to dest path."""
    for node_id, node_out in entry.get("outputs", {}).items():
        images = node_out.get("images", [])
        if not images:
            continue
        img = images[0]
        filename = img["filename"]
        subfolder = img.get("subfolder", "")
        img_type = img.get("type", "output")

        url = f"{server}/view?filename={filename}&subfolder={subfolder}&type={img_type}"
        req = urllib.request.Request(url)
        ctx = ssl.create_default_context()

        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:
            with open(dest, "wb") as f:
                shutil.copyfileobj(resp, f)

        print(f"Saved: {dest}", file=sys.stderr)
        return dest
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a single image via ComfyUI API.")
    ap.add_argument("--positive", required=True, help="Positive prompt text.")
    ap.add_argument("--negative", default=DEFAULT_NEGATIVE, help="Negative prompt text.")
    ap.add_argument("--output", default="output.png", help="Output file path.")
    ap.add_argument("--checkpoint", default=None, help="Checkpoint name (auto-detected if omitted).")
    ap.add_argument("--lora", default=None, help="LoRA filename to inject.")
    ap.add_argument("--lora-strength", type=float, default=0.8, help="LoRA strength (default 0.8).")
    ap.add_argument("--steps", type=int, default=28, help="Sampling steps.")
    ap.add_argument("--cfg", type=float, default=7.0, help="CFG scale.")
    ap.add_argument("--width", type=int, default=1024, help="Image width.")
    ap.add_argument("--height", type=int, default=1024, help="Image height.")
    ap.add_argument("--seed", type=int, default=-1, help="Seed (-1 for random).")
    ap.add_argument("--sampler", default="dpmpp_2m", help="Sampler name.")
    ap.add_argument("--scheduler", default="karras", help="Scheduler name.")
    ap.add_argument("--server", default=DEFAULT_SERVER, help="ComfyUI server URL.")
    ap.add_argument("--prefix", default="comfyui_gen", help="ComfyUI filename prefix.")
    ap.add_argument("--timeout", type=float, default=600.0, help="Max seconds to wait.")
    ap.add_argument("--dry-run", action="store_true", help="Print workflow JSON and exit.")
    args = ap.parse_args()

    ckpt = args.checkpoint or pick_checkpoint(args.server)

    wf = build_workflow(
        positive=args.positive,
        negative=args.negative,
        checkpoint=ckpt,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        seed=args.seed,
        sampler=args.sampler,
        scheduler=args.scheduler,
        prefix=args.prefix,
        lora=args.lora,
        lora_strength=args.lora_strength,
    )

    if args.dry_run:
        print(json.dumps(wf, indent=2))
        return

    print(f"Queuing generation: {ckpt}, {args.steps} steps, {args.width}x{args.height}", file=sys.stderr)
    pid = queue_prompt(args.server, wf)
    print(f"prompt_id: {pid}", file=sys.stderr)

    print("Waiting for completion...", file=sys.stderr)
    entry = wait_for_completion(args.server, pid, timeout=args.timeout)
    if not entry:
        raise SystemExit("Timeout waiting for generation.")

    result = copy_output_image(args.server, entry, args.output)
    if not result:
        raise SystemExit("No output image found in history.")

    print(f"Done: {result}")


if __name__ == "__main__":
    main()
