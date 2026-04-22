"""
Generate 16 kawaii game textures using AnimagineXL 3.1 via ComfyUI API.
1024x1024, high steps, proper anime art style prompts.
"""

import json, urllib.request, urllib.parse, time, os, glob, shutil, random

SERVER    = "http://127.0.0.1:8188"
OUT_DIR   = "/home/p/PenelopeGame/godot/textures/3d"
COMFY_OUT = "/home/p/ai/ComfyUI/output"
MODEL     = "animagine-xl-3.1.safetensors"

QUALITY_PREFIX = (
    "masterpiece, best quality, ultra-detailed, 8k, "
    "cute, kawaii, cozy, soft pastel colors, game texture art, "
    "seamless tileable pattern, top-down orthographic view, "
    "no shadows, flat even lighting, "
)

NEGATIVE = (
    "lowres, bad anatomy, bad hands, missing fingers, extra digit, fewer digits, "
    "cropped, worst quality, low quality, jpeg artifacts, signature, watermark, "
    "username, blurry, artist name, 3d render, realistic photo, "
    "nsfw, nude, sexual, violence, dark, grungy, ugly, deformed, "
    "text, logo, border, frame, human, person, face"
)

TEXTURES = [
    (
        "tex_wood_floor_warm.png",
        QUALITY_PREFIX +
        "cozy wooden floor planks viewed from above, warm honey and caramel wood grain, "
        "soft pastel peach tones, tiny cute wood knots, neat parallel planks, "
        "seamless tile texture, gentle warm lighting, storybook cottage floor",
        1024, 1024
    ),
    (
        "tex_felt_wall_warm.png",
        QUALITY_PREFIX +
        "soft cream felt fabric wall texture, warm ivory pastel, "
        "tiny subtle woven fiber pattern, cozy cottage wall, "
        "seamless tile, gentle texture, very soft, light peachy undertone",
        1024, 1024
    ),
    (
        "tex_felt_wall_sage.png",
        QUALITY_PREFIX +
        "sage mint green kitchen wall tile texture, pale mint green pastel, "
        "tiny white daisy flower repeat pattern, soft ceramic tile with rounded corners, "
        "seamless tile, kawaii kitchen aesthetic, spring freshness",
        1024, 1024
    ),
    (
        "tex_felt_wall_lavender.png",
        QUALITY_PREFIX +
        "lavender purple library wall texture, soft lilac pastel, "
        "tiny golden star and moon repeat motif, cozy bookshelf alcove wall, "
        "seamless tile, magical library atmosphere, dreamy soft purple",
        1024, 1024
    ),
    (
        "tex_ceiling_plaster.png",
        QUALITY_PREFIX +
        "cozy cottage ceiling texture viewed from below, soft warm cream white, "
        "subtle plaster stipple texture, tiny pale gold star dots scattered, "
        "seamless tile, overhead view, gentle warm white, storybook ceiling",
        1024, 1024
    ),
    (
        "tex_rug_woven.png",
        QUALITY_PREFIX +
        "kawaii round rug texture top view, colorful pastel rainbow yarn, "
        "concentric oval pattern with tiny hearts and stars, "
        "pink lavender mint coral yellow woven wool, "
        "seamless tile, overhead flat view, cute cozy living room rug",
        1024, 1024
    ),
    (
        "tex_felt_ground_green.png",
        QUALITY_PREFIX +
        "kawaii garden ground texture from above, bright mint and sage green, "
        "tiny colorful wildflowers dots, small mushrooms, soft grass blades, "
        "spring garden felt craft aesthetic, seamless tile top-down",
        1024, 1024
    ),
    (
        "tex_yarn_bark.png",
        QUALITY_PREFIX +
        "magical yarn-wrapped tree bark texture, warm russet brown wood, "
        "colorful yarn threads in pink purple teal wrapped around bark, "
        "seamless tile, whimsical patchwork world aesthetic, cozy forest",
        1024, 1024
    ),
    (
        "tex_cloud_fluff.png",
        QUALITY_PREFIX +
        "fluffy cloud and sky texture, white cotton candy clouds, "
        "pale sky blue background, soft billowing cumulus shapes, "
        "dreamy pastel sky, seamless tile, overhead view from above clouds",
        1024, 1024
    ),
    (
        "tex_sewing_metal.png",
        QUALITY_PREFIX +
        "kawaii workshop workbench surface texture, soft teal blue-green, "
        "tiny sewing needle thread spool scissor pattern, "
        "cute craft workshop surface, seamless tile, pastel craft aesthetic",
        1024, 1024
    ),
    (
        "tex_brick_exterior.png",
        QUALITY_PREFIX +
        "cute cottage exterior wall texture, warm rose pink bricks, "
        "cream mortar lines, rounded friendly brick shapes, "
        "storybook cottage facade, seamless tile, pastel pink brick",
        1024, 1024
    ),
    (
        "tex_button_surface.png",
        QUALITY_PREFIX +
        "kawaii button bog swamp texture, lush green lily pad surface, "
        "colorful button flowers, red blue yellow green buttons as flowers, "
        "seamless tile, patchwork world aesthetic, top-down swamp",
        1024, 1024
    ),
    (
        "tex_fabric_curtain.png",
        QUALITY_PREFIX +
        "soft cotton curtain fabric texture, warm cream white with pink rose pattern, "
        "small delicate rosebuds and leaves, gently ruffled linen weave, "
        "seamless tile, cozy cottage window curtain fabric",
        1024, 1024
    ),
    (
        "tex_ui_chalkboard.png",
        QUALITY_PREFIX +
        "kawaii chalkboard surface texture, dark teal green blackboard, "
        "subtle chalk dust haze, soft texture, cozy classroom aesthetic, "
        "seamless tile, no text no writing",
        512, 512
    ),
    (
        "tex_ui_panel_parchment.png",
        QUALITY_PREFIX +
        "cozy notebook paper panel texture, warm cream parchment, "
        "faint ruled lines, tiny rose corner decoration, "
        "kawaii journal aesthetic, seamless, UI panel background",
        512, 512
    ),
    (
        "tex_ui_wooden_frame.png",
        QUALITY_PREFIX +
        "kawaii wooden picture frame texture, warm honey pine wood grain, "
        "smooth rounded edges, tiny carved flower corner details, "
        "seamless tile, cozy game UI frame",
        512, 512
    ),
]


def queue_prompt(prompt_dict):
    data = json.dumps({"prompt": prompt_dict}).encode("utf-8")
    req = urllib.request.Request(
        f"{SERVER}/prompt", data=data,
        headers={"Content-Type": "application/json"}
    )
    return json.loads(urllib.request.urlopen(req).read())["prompt_id"]


def wait_and_get_image(prompt_id, timeout=180):
    for _ in range(timeout * 2):
        time.sleep(0.5)
        try:
            resp = urllib.request.urlopen(f"{SERVER}/history/{prompt_id}")
            history = json.loads(resp.read())
            if prompt_id in history:
                outputs = history[prompt_id]["outputs"]
                for node_id, output in outputs.items():
                    if "images" in output:
                        img = output["images"][0]
                        url = (
                            f"{SERVER}/view?filename={urllib.parse.quote(img['filename'])}"
                            f"&type={img['type']}"
                            f"&subfolder={urllib.parse.quote(img.get('subfolder',''))}"
                        )
                        return urllib.request.urlopen(url).read()
        except Exception:
            pass
    return None


def get_latest_comfy_image():
    """Fallback: grab the most recently modified png from ComfyUI output."""
    files = glob.glob(os.path.join(COMFY_OUT, "*.png"))
    if not files:
        return None
    latest = max(files, key=os.path.getmtime)
    with open(latest, "rb") as f:
        return f.read()


def make_workflow(positive, negative, width, height, steps=30, cfg=7.5, seed=None):
    if seed is None:
        seed = random.randint(0, 2**32 - 1)
    return {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": MODEL}
        },
        "2": {
            "class_type": "CLIPTextEncodeSDXL",
            "inputs": {
                "clip": ["1", 1],
                "text_g": positive,
                "text_l": positive,
                "width": width,
                "height": height,
                "target_width": width,
                "target_height": height,
                "crop_w": 0,
                "crop_h": 0,
            }
        },
        "3": {
            "class_type": "CLIPTextEncodeSDXL",
            "inputs": {
                "clip": ["1", 1],
                "text_g": negative,
                "text_l": negative,
                "width": width,
                "height": height,
                "target_width": width,
                "target_height": height,
                "crop_w": 0,
                "crop_h": 0,
            }
        },
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": width, "height": height, "batch_size": 1}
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
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 1.0,
            }
        },
        "6": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]}
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {"images": ["6", 0], "filename_prefix": "penelope_cute"}
        },
    }


def generate_all():
    os.makedirs(OUT_DIR, exist_ok=True)
    total = len(TEXTURES)

    for i, (filename, positive, w, h) in enumerate(TEXTURES, 1):
        out_path = os.path.join(OUT_DIR, filename)
        print(f"[{i}/{total}] {filename} ({w}x{h}) ...", flush=True)

        wf = make_workflow(positive, NEGATIVE, w, h)
        try:
            pid = queue_prompt(wf)
            data = wait_and_get_image(pid)
            if data is None:
                print("  API timeout — trying filesystem fallback", flush=True)
                time.sleep(3)
                data = get_latest_comfy_image()
        except Exception as e:
            print(f"  Error: {e} — trying filesystem fallback", flush=True)
            time.sleep(3)
            data = get_latest_comfy_image()

        if data:
            with open(out_path, "wb") as f:
                f.write(data)
            print(f"  ✓ saved {len(data)//1024}KB -> {out_path}", flush=True)
        else:
            print(f"  ✗ FAILED — keeping existing file", flush=True)

        if i < total:
            time.sleep(2)

    print(f"\nDone! {total} textures -> {OUT_DIR}")


if __name__ == "__main__":
    generate_all()
