"""
Generate 16 kawaii / cozy SDXL textures via ComfyUI API and save them to
/home/p/PenelopeGame/godot/textures/3d/
"""

import json
import urllib.request
import urllib.parse
import time
import os
import glob
import shutil

SERVER    = "http://127.0.0.1:8188"
OUT_DIR   = "/home/p/PenelopeGame/godot/textures/3d"
COMFY_OUT = "/home/p/ComfyUI/output"

NEGATIVE = (
    "blurry, ugly, realistic photo, nsfw, sexual, violence, dark, grungy, "
    "low quality, watermark, text, logo"
)

TEXTURES = [
    (
        "tex_wood_floor_warm.png",
        "kawaii cozy wooden floor planks, warm honey pastel tones, cute grain pattern, "
        "seamless tile, top-down, soft lighting, game texture",
    ),
    (
        "tex_felt_wall_warm.png",
        "cozy cottage felt wall texture, warm cream ivory pastel, subtle soft texture, "
        "seamless, game art",
    ),
    (
        "tex_felt_wall_sage.png",
        "kawaii kitchen wall tile, sage mint green pastel, cute tiny flower pattern, "
        "seamless, game texture",
    ),
    (
        "tex_felt_wall_lavender.png",
        "library cozy wall, lavender purple pastel felt, tiny star pattern, seamless tile, "
        "soft, game art",
    ),
    (
        "tex_ceiling_plaster.png",
        "cozy cottage ceiling, soft cream white plaster, subtle cloud texture, seamless, game art",
    ),
    (
        "tex_rug_woven.png",
        "kawaii rainbow rug, colorful pastel woven textile, cute star and heart pattern, "
        "top-down, game texture",
    ),
    (
        "tex_felt_ground_green.png",
        "kawaii garden grass texture, mint green soft felt, tiny flower dots, seamless top-down, "
        "cute game art",
    ),
    (
        "tex_yarn_bark.png",
        "cozy yarn tree bark texture, warm brown with colorful yarn wrapped around, seamless, game art",
    ),
    (
        "tex_cloud_fluff.png",
        "kawaii fluffy cloud texture, white and pale blue, soft cotton candy, seamless, cute game art",
    ),
    (
        "tex_sewing_metal.png",
        "cute workshop workbench texture, pastel teal metal surface, subtle tool pattern, "
        "seamless, game art",
    ),
    (
        "tex_brick_exterior.png",
        "kawaii cottage exterior brick, warm pink pastel bricks, cute rounded edges, seamless, "
        "cozy game art",
    ),
    (
        "tex_button_surface.png",
        "kawaii button lily pad texture, green with colorful buttons dots, seamless, cute game art",
    ),
    (
        "tex_fabric_curtain.png",
        "cozy pastel pink curtain fabric, small flower pattern, soft linen texture, seamless, game art",
    ),
    (
        "tex_ui_chalkboard.png",
        "cute kawaii chalkboard texture, dark teal green with chalk dust, cozy, seamless, game art",
    ),
    (
        "tex_ui_panel_parchment.png",
        "cute kawaii notebook paper texture, cream pastel, tiny heart border, game UI panel background",
    ),
    (
        "tex_ui_wooden_frame.png",
        "kawaii wooden picture frame texture, warm honey wood grain, cute rounded, seamless, game UI",
    ),
]


# ---------------------------------------------------------------------------
# ComfyUI API helpers
# ---------------------------------------------------------------------------

def queue_prompt(prompt_dict: dict) -> str:
    data = json.dumps({"prompt": prompt_dict}).encode("utf-8")
    req = urllib.request.Request(
        f"{SERVER}/prompt",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    response = urllib.request.urlopen(req)
    return json.loads(response.read())["prompt_id"]


def wait_and_get_image(prompt_id: str, timeout: int = 180) -> bytes | None:
    for _ in range(timeout * 2):
        time.sleep(0.5)
        try:
            req = urllib.request.urlopen(f"{SERVER}/history/{prompt_id}")
            history = json.loads(req.read())
        except Exception:
            continue
        if prompt_id in history:
            outputs = history[prompt_id]["outputs"]
            for _node_id, output in outputs.items():
                if "images" in output:
                    img_info = output["images"][0]
                    subfolder = img_info.get("subfolder", "")
                    url = (
                        f"{SERVER}/view"
                        f"?filename={urllib.parse.quote(img_info['filename'])}"
                        f"&type={img_info['type']}"
                        f"&subfolder={urllib.parse.quote(subfolder)}"
                    )
                    img_req = urllib.request.urlopen(url)
                    return img_req.read()
    return None


def make_sdxl_workflow(
    positive_prompt: str,
    negative_prompt: str,
    width: int = 512,
    height: int = 512,
    steps: int = 20,
    cfg: float = 7.0,
    seed: int = -1,
) -> dict:
    import random
    if seed == -1:
        seed = random.randint(0, 2**32 - 1)
    return {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"},
        },
        "2": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["1", 1], "text": positive_prompt},
        },
        "3": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["1", 1], "text": negative_prompt},
        },
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": width, "height": height, "batch_size": 1},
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
                "sampler_name": "euler",
                "scheduler": "karras",
                "denoise": 1.0,
            },
        },
        "6": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]},
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {"images": ["6", 0], "filename_prefix": "penelope_tex"},
        },
    }


# ---------------------------------------------------------------------------
# Fallback: grab the most-recently-modified penelope_tex*.png from ComfyUI/output
# ---------------------------------------------------------------------------

def get_latest_comfy_png() -> str | None:
    pattern = os.path.join(COMFY_OUT, "penelope_tex*.png")
    matches = glob.glob(pattern)
    if not matches:
        return None
    return max(matches, key=os.path.getmtime)


# ---------------------------------------------------------------------------
# Main generation loop
# ---------------------------------------------------------------------------

def generate_all() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    total = len(TEXTURES)
    for idx, (filename, positive) in enumerate(TEXTURES, start=1):
        out_path = os.path.join(OUT_DIR, filename)
        print(f"[{idx}/{total}] Generating {filename} ...")

        workflow = make_sdxl_workflow(positive, NEGATIVE)

        try:
            prompt_id = queue_prompt(workflow)
        except Exception as exc:
            print(f"  ERROR queuing prompt: {exc}")
            continue

        # Try to get the image via the ComfyUI /history API
        image_bytes = wait_and_get_image(prompt_id, timeout=180)

        if image_bytes:
            with open(out_path, "wb") as fh:
                fh.write(image_bytes)
            print(f"  Saved via API -> {out_path}")
        else:
            # Fallback: copy the most recently written file from ComfyUI output dir
            latest = get_latest_comfy_png()
            if latest:
                shutil.copy2(latest, out_path)
                print(f"  Saved via file fallback ({os.path.basename(latest)}) -> {out_path}")
            else:
                print(f"  WARNING: could not retrieve image for {filename}")

        if idx < total:
            print("  Sleeping 3s before next generation...")
            time.sleep(3)

    print(f"\nDone! {total} textures processed -> {OUT_DIR}")


if __name__ == "__main__":
    generate_all()
