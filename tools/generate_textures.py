#!/usr/bin/env python3
"""
Generate game textures for "Penelope & the Wandering Patchwork"
using ComfyUI API at http://127.0.0.1:8188
"""

import json
import time
import uuid
import urllib.request
import urllib.error
import urllib.parse
import os
import sys

COMFY_URL = "http://127.0.0.1:8188"
OUTPUT_DIR = "/home/p/PenelopeGame/godot/textures/3d"
CHECKPOINT = "sd_xl_base_1.0.safetensors"

NEGATIVE_PROMPT = "blurry, low quality, watermark, text, signature, ugly, deformed, 3d render, photorealistic"

TEXTURES = [
    # (filename, prompt, width, height)
    # ENVIRONMENT TEXTURES
    (
        "tex_felt_wall_warm.png",
        "seamless tileable texture, warm cream peach felt fabric texture, visible weave pattern, cozy handcrafted look, soft fiber detail, close up macro, fabric surface, knitted felt material",
        512, 512
    ),
    (
        "tex_felt_wall_sage.png",
        "seamless tileable texture, sage green felt fabric texture, soft muted green wool felt, visible fiber weave, cozy handmade surface, close up macro fabric",
        512, 512
    ),
    (
        "tex_felt_wall_lavender.png",
        "seamless tileable texture, soft lavender purple felt wall texture, pastel purple wool felt fabric, visible weave, cozy handcrafted material, macro fabric detail",
        512, 512
    ),
    (
        "tex_wood_floor_warm.png",
        "seamless tileable texture, warm light wood plank floor, worn cozy wooden boards, light pine color, soft grain, cottagecore floor, planks side by side",
        512, 512
    ),
    (
        "tex_fabric_curtain.png",
        "seamless tileable texture, soft pink fabric curtain texture, gentle folds and drapes, sheer cotton fabric, light pastel pink, delicate textile",
        512, 512
    ),
    (
        "tex_rug_woven.png",
        "seamless tileable texture, woven rag rug in rainbow pastel colors, handwoven textile, colorful strips of fabric woven together, cozy cottagecore rug surface",
        512, 512
    ),
    (
        "tex_ceiling_plaster.png",
        "seamless tileable texture, soft cream plaster ceiling texture, smooth plastered surface with subtle imperfections, warm white ivory, cozy interior",
        512, 512
    ),
    (
        "tex_brick_exterior.png",
        "seamless tileable texture, small warm red orange brick texture, cottage exterior brickwork, rustic handmade bricks, earthy warm tones, cozy cottage",
        512, 512
    ),
    # NATURE/ZONE TEXTURES
    (
        "tex_felt_ground_green.png",
        "seamless tileable texture, soft green felt ground texture, slight fiber detail, mossy green wool felt surface, craft material ground cover, handmade look",
        512, 512
    ),
    (
        "tex_yarn_bark.png",
        "seamless tileable texture, twisted yarn as tree bark, pastel colored yarn wrapped around bark, colorful wool yarn tree surface, handcrafted whimsical tree texture",
        512, 512
    ),
    (
        "tex_button_surface.png",
        "seamless tileable texture, flat lay surface covered in colorful buttons, many different buttons close together, pastel and bright colors, sewing buttons overhead view",
        512, 512
    ),
    (
        "tex_cloud_fluff.png",
        "seamless tileable texture, fluffy white cloud cotton batting texture, soft white cotton stuffing, fluffy fiber material, dreamlike white fluff, craft batting",
        512, 512
    ),
    (
        "tex_sewing_metal.png",
        "seamless tileable texture, old worn metal sewing machine surface texture, aged painted metal, worn vintage machinery surface, scratched paint on cast iron",
        512, 512
    ),
    # UI TEXTURES
    (
        "tex_ui_panel_parchment.png",
        "parchment aged paper panel background texture, soft warm tones, slightly yellowed paper, old manuscript texture, warm cream ivory, gentle paper grain",
        512, 512
    ),
    (
        "tex_ui_chalkboard.png",
        "dark green chalkboard surface texture, slightly chalky dusty surface, school blackboard texture, matte dark green slate, faint chalk residue",
        512, 512
    ),
    (
        "tex_ui_wooden_frame.png",
        "warm wood picture frame border texture, decorative wooden frame, carved wood ornate border, warm honey pine wood, picture frame edge detail",
        512, 512
    ),
]


def build_workflow(prompt: str, negative_prompt: str, width: int, height: int, seed: int) -> dict:
    """Build a standard SDXL txt2img ComfyUI workflow."""
    return {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "cfg": 7.0,
                "denoise": 1.0,
                "latent_image": ["5", 0],
                "model": ["4", 0],
                "negative": ["7", 0],
                "positive": ["6", 0],
                "sampler_name": "euler",
                "scheduler": "normal",
                "seed": seed,
                "steps": 30
            }
        },
        "4": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {
                "ckpt_name": CHECKPOINT
            }
        },
        "5": {
            "class_type": "EmptyLatentImage",
            "inputs": {
                "batch_size": 1,
                "height": height,
                "width": width
            }
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "clip": ["4", 1],
                "text": prompt
            }
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "clip": ["4", 1],
                "text": negative_prompt
            }
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["3", 0],
                "vae": ["4", 2]
            }
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {
                "filename_prefix": "penelope_tex",
                "images": ["8", 0]
            }
        }
    }


def post_prompt(workflow: dict) -> str:
    """Post a workflow to ComfyUI and return the prompt_id."""
    client_id = str(uuid.uuid4())
    payload = json.dumps({
        "prompt": workflow,
        "client_id": client_id
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())
        return result["prompt_id"]


def poll_until_done(prompt_id: str, timeout: int = 600) -> dict:
    """Poll /history until the prompt is complete. Returns history entry."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}", timeout=10) as resp:
                history = json.loads(resp.read())
                if prompt_id in history:
                    entry = history[prompt_id]
                    status = entry.get("status", {})
                    if status.get("completed", False) or status.get("status_str") == "success":
                        return entry
                    # Check for error
                    if status.get("status_str") == "error":
                        raise RuntimeError(f"ComfyUI error: {status}")
        except urllib.error.URLError as e:
            print(f"  Poll error: {e}, retrying...")
        time.sleep(2)
    raise TimeoutError(f"Prompt {prompt_id} timed out after {timeout}s")


def download_image(filename: str, subfolder: str, output_path: str):
    """Download an image from ComfyUI /view endpoint."""
    params = f"filename={urllib.parse.quote(filename)}&subfolder={urllib.parse.quote(subfolder)}&type=output"
    url = f"{COMFY_URL}/view?{params}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    with open(output_path, "wb") as f:
        f.write(data)


def generate_texture(name: str, prompt: str, width: int, height: int) -> bool:
    """Generate a single texture. Returns True on success."""
    output_path = os.path.join(OUTPUT_DIR, name)
    seed = abs(hash(name)) % (2**32)

    print(f"\n[{name}] Generating {width}x{height}...")
    print(f"  Prompt: {prompt[:80]}...")

    workflow = build_workflow(prompt, NEGATIVE_PROMPT, width, height, seed)

    # Submit
    try:
        prompt_id = post_prompt(workflow)
        print(f"  Submitted prompt_id: {prompt_id}")
    except Exception as e:
        print(f"  ERROR submitting: {e}")
        return False

    # Poll
    try:
        print(f"  Waiting for completion...")
        entry = poll_until_done(prompt_id)
    except Exception as e:
        print(f"  ERROR polling: {e}")
        return False

    # Find output images
    outputs = entry.get("outputs", {})
    image_found = False
    for node_id, node_output in outputs.items():
        images = node_output.get("images", [])
        for img in images:
            img_filename = img["filename"]
            img_subfolder = img.get("subfolder", "")
            try:
                download_image(img_filename, img_subfolder, output_path)
                print(f"  Saved: {output_path}")
                image_found = True
                break
            except Exception as e:
                print(f"  ERROR downloading {img_filename}: {e}")
        if image_found:
            break

    if not image_found:
        print(f"  ERROR: No output image found in history entry")
        return False

    return True


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Checkpoint: {CHECKPOINT}")
    print(f"Total textures to generate: {len(TEXTURES)}")

    # Verify ComfyUI is reachable
    try:
        with urllib.request.urlopen(f"{COMFY_URL}/system_stats", timeout=5) as resp:
            stats = json.loads(resp.read())
            print(f"ComfyUI version: {stats['system']['comfyui_version']}")
    except Exception as e:
        print(f"ERROR: Cannot reach ComfyUI at {COMFY_URL}: {e}")
        sys.exit(1)

    successes = []
    failures = []

    for name, prompt, width, height in TEXTURES:
        output_path = os.path.join(OUTPUT_DIR, name)
        # Skip if already exists
        if os.path.exists(output_path):
            print(f"\n[{name}] Already exists, skipping.")
            successes.append(name)
            continue

        ok = generate_texture(name, prompt, width, height)
        if ok:
            successes.append(name)
        else:
            failures.append(name)

    print("\n" + "="*60)
    print(f"DONE. {len(successes)}/{len(TEXTURES)} textures generated successfully.")
    print("\nSUCCESSFUL:")
    for n in successes:
        print(f"  + {n}")
    if failures:
        print("\nFAILED:")
        for n in failures:
            print(f"  - {n}")

    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
