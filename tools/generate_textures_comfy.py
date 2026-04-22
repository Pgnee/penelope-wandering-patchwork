#!/usr/bin/env python3
"""
Generate Penelope / Hozy textures through the local ComfyUI API.

This runner reads tools/asset_prompts.yaml, submits text-to-image jobs against
the local ComfyUI server, optionally upscales with 4x-UltraSharp, verifies the
result with V1/V2/V3 checks, and writes final PNGs into threejs/assets/generated.
"""

from __future__ import annotations

import argparse
import io
import json
import random
import sys
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

import yaml
from PIL import Image, ImageEnhance, ImageStat


ROOT = Path("/home/p/PenelopeGame")
PROMPT_FILE = ROOT / "tools" / "asset_prompts.yaml"
OUT_DIR = ROOT / "threejs" / "assets" / "generated"
STAGING_DIR = ROOT / "assets_source" / "comfy_runs" / "texture_candidates"
COMFY_URL = "http://127.0.0.1:8188"


def load_prompt_library() -> dict[str, Any]:
    with PROMPT_FILE.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def comfy_get(path: str) -> Any:
    with urllib.request.urlopen(f"{COMFY_URL}{path}", timeout=30) as response:
        return json.load(response)


def comfy_post(path: str, payload: dict[str, Any]) -> Any:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{COMFY_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def comfy_view(filename: str, subfolder: str = "", file_type: str = "output") -> bytes:
    query = urllib.parse.urlencode({"filename": filename, "subfolder": subfolder, "type": file_type})
    with urllib.request.urlopen(f"{COMFY_URL}/view?{query}", timeout=60) as response:
        return response.read()


def wait_for_prompt(prompt_id: str, poll_s: float = 1.5, timeout_s: float = 1200.0) -> dict[str, Any]:
    start = time.time()
    while True:
        history = comfy_get(f"/history/{prompt_id}")
        if history and prompt_id in history:
            return history[prompt_id]
        if time.time() - start > timeout_s:
            raise TimeoutError(f"Timed out waiting for ComfyUI prompt {prompt_id}")
        time.sleep(poll_s)


def join_prompt(prefix: str, body: str) -> str:
    return f"{prefix.strip()}, {body.strip()}"


def build_workflow(entry_name: str, entry: dict[str, Any], style_lock: dict[str, Any], checkpoint: str, upscale_model: str) -> dict[str, Any]:
    width = int(entry.get("width", style_lock["defaults"].get("width", 1024)))
    height = int(entry.get("height", style_lock["defaults"].get("height", 1024)))
    steps = int(entry.get("steps", style_lock["defaults"].get("steps", 32)))
    cfg = float(entry.get("cfg", style_lock["defaults"].get("cfg", 7.5)))
    sampler = entry.get("sampler", style_lock["defaults"].get("sampler", "euler_ancestral"))
    scheduler = entry.get("scheduler", style_lock["defaults"].get("scheduler", "karras"))
    seed = int(entry.get("seed", random.randrange(0, 2**63)))
    target_size = int(entry.get("target_size", style_lock["defaults"].get("target_size", 2048)))
    filename_prefix = f"penelope_{entry_name}_{uuid.uuid4().hex[:8]}"

    positive = join_prompt(style_lock["positive_prefix"], entry["positive"])
    negative = join_prompt(style_lock["negative_prefix"], entry.get("negative", ""))

    workflow_kind = entry.get("workflow", "standard")
    workflow = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": positive, "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["1", 1]}},
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": width, "height": height, "batch_size": 1},
        },
        "5": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["1", 0],
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": sampler,
                "scheduler": scheduler,
                "positive": ["2", 0],
                "negative": ["3", 0],
                "latent_image": ["4", 0],
                "denoise": 1.0,
            },
        },
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
    }
    final_image_node = "6"
    next_node = 7
    if workflow_kind == "tile_surface":
        workflow[str(next_node)] = {
            "class_type": "TextureOffset",
            "inputs": {
                "image": [final_image_node, 0],
                "offset_x": 0.5,
                "offset_y": 0.5,
                "rotation": 0.0,
                "wrap_mode": "repeat",
                "edge_mask_width": 0.15,
            },
        }
        next_node += 1
        workflow[str(next_node)] = {
            "class_type": "MultiTextureBlender",
            "inputs": {
                "base": [final_image_node, 0],
                "layer1": [str(next_node - 1), 0],
                "layer1_mode": "soft_light",
                "layer1_opacity": 0.35,
                "layer1_mask": [str(next_node - 1), 1],
            },
        }
        next_node += 1
        workflow[str(next_node)] = {
            "class_type": "TextureEqualizer",
            "inputs": {
                "image": [str(next_node - 1), 0],
                "radius": 90.0,
                "strength": 0.7,
                "preserve_color": True,
                "method": "soft_light",
            },
        }
        next_node += 1
        workflow[str(next_node)] = {
            "class_type": "TextureTiler",
            "inputs": {
                "image": [str(next_node - 1), 0],
                "tile_x": 2,
                "tile_y": 2,
                "scale_to_input": True,
            },
        }
        final_image_node = str(next_node)
        next_node += 1
    workflow[str(next_node)] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": upscale_model}}
    upscale_loader = str(next_node)
    next_node += 1
    workflow[str(next_node)] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": [upscale_loader, 0], "image": [final_image_node, 0]}}
    upscale_node = str(next_node)
    next_node += 1
    scale_input = upscale_node
    if workflow_kind == "tile_surface":
        workflow[str(next_node)] = {
            "class_type": "SmartTextureResizer",
            "inputs": {
                "image": [upscale_node, 0],
                "target_megapixels": 4.0 if target_size >= 2048 else 2.0,
                "multiple_of": 32,
                "resize_mode": "fit_exact",
                "scaling_method": "lanczos",
            },
        }
        scale_input = str(next_node)
        next_node += 1
    workflow[str(next_node)] = {
        "class_type": "ImageScale",
        "inputs": {
            "image": [scale_input, 0],
            "upscale_method": "lanczos",
            "width": target_size,
            "height": target_size if width == height else int(round(target_size * (height / width))),
            "crop": "disabled",
        },
    }
    scaled_node = str(next_node)
    next_node += 1
    if workflow_kind == "tile_surface":
        workflow[str(next_node)] = {
            "class_type": "TextureAnalyzer",
            "inputs": {
                "image": [scaled_node, 0],
                "check_seamless": True,
                "edge_tolerance": 0.08,
            },
        }
        next_node += 1
    workflow[str(next_node)] = {"class_type": "SaveImage", "inputs": {"images": [scaled_node, 0], "filename_prefix": filename_prefix}}
    return workflow


def extract_saved_image(history: dict[str, Any]) -> tuple[bytes, dict[str, Any]]:
    outputs = history.get("outputs", {})
    for node_output in outputs.values():
        images = node_output.get("images", [])
        if images:
            image_info = images[0]
            return comfy_view(
                image_info["filename"],
                image_info.get("subfolder", ""),
                image_info.get("type", "output"),
            ), image_info
    raise RuntimeError("ComfyUI history did not include any saved images")


def v1_check(img: Image.Image, entry: dict[str, Any]) -> tuple[bool, str]:
    stat = ImageStat.Stat(img.convert("RGB"))
    stddev = max(stat.stddev)
    size_ok = img.width >= 256 and img.height >= 256
    verify = entry.get("verify", {})
    variance_ok = stddev > float(verify.get("v1_stddev_min", 12))
    if not size_ok:
        return False, f"image too small ({img.width}x{img.height})"
    if not variance_ok:
        return False, f"low variance ({stddev:.2f})"
    return True, "ok"


def v2_check(img: Image.Image, entry: dict[str, Any]) -> tuple[bool, str]:
    stat = ImageStat.Stat(img.convert("RGB"))
    contrast = max(stat.stddev)
    verify = entry.get("verify", {})
    if contrast <= float(verify.get("v2_contrast_min", 20)):
        return False, f"contrast too low ({contrast:.2f})"
    return True, "ok"


def v3_check(img: Image.Image, entry: dict[str, Any]) -> tuple[bool, str]:
    rgb = img.convert("RGB")
    sample = rgb.resize((min(256, rgb.width), min(256, rgb.height)))
    pixels = list(sample.getdata(band=None))
    if not pixels:
        return False, "no pixels"
    warm = 0
    cool = 0
    pure_black = 0
    pure_white = 0
    for r, g, b in pixels[:: max(1, len(pixels) // 25000)]:
        mx = max(r, g, b)
        mn = min(r, g, b)
        v = mx / 255.0
        s = 0 if mx == 0 else (mx - mn) / mx
        if mx == mn:
            h = 0.0
        elif mx == r:
            h = (60 * ((g - b) / (mx - mn)) + 360) % 360
        elif mx == g:
            h = 60 * ((b - r) / (mx - mn) + 2)
        else:
            h = 60 * ((r - g) / (mx - mn) + 4)
        if 0 <= h <= 40 and s > 0.15 and v > 0.15:
            warm += 1
        if 130 <= h <= 180 and s > 0.12 and v > 0.12:
            cool += 1
        if r < 10 and g < 10 and b < 10:
            pure_black += 1
        if r > 245 and g > 245 and b > 245:
            pure_white += 1
    sample_count = max(1, len(pixels[:: max(1, len(pixels) // 25000)]))
    warm_ratio = warm / sample_count
    cool_ratio = cool / sample_count
    black_ratio = pure_black / sample_count
    white_ratio = pure_white / sample_count
    verify = entry.get("verify", {})
    warm_min = float(verify.get("warm_min", 0.25))
    cool_min = float(verify.get("cool_min", 0.0))
    black_max = float(verify.get("black_max", 0.05))
    white_max = float(verify.get("white_max", 0.15))
    if warm_ratio < warm_min:
        return False, f"warm ratio too low ({warm_ratio:.2%})"
    if cool_ratio < cool_min:
        return False, f"cool ratio too low ({cool_ratio:.2%})"
    if black_ratio > black_max:
        return False, f"too much pure black ({black_ratio:.2%})"
    if white_ratio > white_max:
        return False, f"too much pure white ({white_ratio:.2%})"
    return True, "ok"


def ensure_alpha(entry: dict[str, Any], img: Image.Image) -> Image.Image:
    if not entry.get("alpha"):
        return img.convert("RGBA")
    rgba = img.convert("RGBA")
    alpha = Image.new("L", rgba.size, color=140)
    rgba.putalpha(alpha)
    return rgba


def verification_summary(results: dict[str, tuple[bool, str]]) -> str:
    return ", ".join(f"{name}:{reason}" for name, (ok, reason) in results.items() if not ok) or "ok"


def save_candidate_image(img: Image.Image, name: str, attempt: int) -> Path:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    out_path = STAGING_DIR / f"{name}_attempt{attempt:02d}.png"
    img.save(out_path)
    return out_path


def save_verified_image(img_bytes: bytes, entry: dict[str, Any]) -> tuple[Image.Image, dict[str, tuple[bool, str]], dict[str, Any]]:
    img = Image.open(io.BytesIO(img_bytes))
    img = ensure_alpha(entry, img)
    results = {"V1": v1_check(img, entry), "V2": v2_check(img, entry), "V3": v3_check(img, entry)}
    return img, results, {"width": img.width, "height": img.height}


def generate_one(name: str, entry: dict[str, Any], style_lock: dict[str, Any], checkpoint: str, upscale_model: str, retries: int) -> Path:
    last_error = None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, retries + 1):
        workflow = build_workflow(name, entry, style_lock, checkpoint, upscale_model)
        response = comfy_post("/prompt", {"prompt": workflow, "client_id": f"penelope-{uuid.uuid4().hex[:8]}"})
        prompt_id = response["prompt_id"]
        history = wait_for_prompt(prompt_id)
        img_bytes, image_info = extract_saved_image(history)
        img, verification, meta = save_verified_image(img_bytes, entry)
        candidate_path = save_candidate_image(img, name, attempt)
        if all(ok for ok, _ in verification.values()):
            out_path = OUT_DIR / entry["output"]
            img.save(out_path)
            print(
                json.dumps(
                    {
                        "entry": name,
                        "output": str(out_path),
                        "candidate": str(candidate_path),
                        "source_file": image_info,
                        "verification": verification,
                        "meta": meta,
                        "attempt": attempt,
                    }
                )
            )
            return out_path
        last_error = f"Verification failed: {verification_summary(verification)}"
        print(
            json.dumps(
                {
                    "entry": name,
                    "candidate": str(candidate_path),
                    "verification": verification,
                    "attempt": attempt,
                    "status": "retrying",
                }
            ),
            file=sys.stderr,
        )
    raise RuntimeError(f"{name} failed after {retries} attempts. Last error: {last_error}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Penelope textures from the local ComfyUI prompt library")
    parser.add_argument("--only", nargs="*", help="Generate only the named prompt entries")
    parser.add_argument("--checkpoint", default="sd_xl_base_1.0.safetensors")
    parser.add_argument("--upscale-model", default="4x-UltraSharp.pth")
    parser.add_argument("--retries", type=int, default=4)
    return parser.parse_args()


def validate_environment(checkpoint: str, upscale_model: str) -> None:
    checkpoints = comfy_get("/models/checkpoints")
    upscale_models = comfy_get("/models/upscale_models")
    if checkpoint not in checkpoints:
        raise RuntimeError(f"Checkpoint {checkpoint!r} not available: {checkpoints}")
    if upscale_model not in upscale_models:
        raise RuntimeError(f"Upscale model {upscale_model!r} not available: {upscale_models}")


def main() -> int:
    args = parse_args()
    library = load_prompt_library()
    style_lock = library["style_lock"]
    textures = library["textures"]
    validate_environment(args.checkpoint, args.upscale_model)
    selected = args.only or list(textures.keys())
    missing = [name for name in selected if name not in textures]
    if missing:
        raise SystemExit(f"Unknown prompt entries: {missing}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in selected:
        generate_one(name, textures[name], style_lock, args.checkpoint, args.upscale_model, args.retries)
    return 0


if __name__ == "__main__":
    sys.exit(main())
