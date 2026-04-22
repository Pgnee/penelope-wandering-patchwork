"""
Regenerate 5 key game textures using AnimagineXL 3.1 via ComfyUI API.
Uses improved prompts targeting cozy cottagecore/kawaii Hozy-style aesthetic.
Output: 512x512 PNG files (task spec), saved to godot/textures/3d/
"""

import json, urllib.request, urllib.parse, time, os, glob, random

SERVER    = "http://127.0.0.1:8188"
OUT_DIR   = "/home/p/PenelopeGame/godot/textures/3d"
COMFY_OUT = "/home/p/ai/ComfyUI/output"
MODEL     = "animagine-xl-3.1.safetensors"

QUALITY_PREFIX = (
    "masterpiece, best quality, ultra-detailed, "
    "soft pastel colors, cozy cottagecore kawaii art style, "
    "seamless tileable texture, top-down orthographic view, "
    "flat even lighting, no shadows, no borders, "
)

NEGATIVE = (
    "lowres, bad quality, jpeg artifacts, blurry, "
    "text, logo, watermark, signature, border, frame, "
    "human, person, face, character, "
    "dark, grungy, harsh lighting, shadows, "
    "nsfw, violence, realistic photo"
)

TEXTURES = [
    (
        "tex_wood_floor_warm.png",
        QUALITY_PREFIX +
        "warm honey oak wood floor planks viewed from above, "
        "amber honey caramel wood grain tones, visible wood grain lines, "
        "subtle tiny wood knots, neat parallel floor planks, "
        "cozy cottage interior floor, photorealistic soft warm wood, "
        "seamless tileable, 512x512",
        512, 512,
        35,   # steps
        7.0,  # cfg
    ),
    (
        "tex_felt_wall_warm.png",
        QUALITY_PREFIX +
        "cozy wallpaper texture, warm cream ivory color, "
        "tiny subtle delicate flower dot pattern scattered, "
        "cottagecore soft fabric feel, gentle woven texture, "
        "warm off-white with faint pink undertone, seamless tileable",
        512, 512,
        35,
        7.0,
    ),
    (
        "tex_felt_wall_sage.png",
        QUALITY_PREFIX +
        "sage green felt wall texture, muted sage mint green, "
        "soft matte finish, cozy kitchen cottage aesthetic, "
        "subtle fabric weave fiber pattern, "
        "earthy herbal green seamless tileable wall",
        512, 512,
        35,
        7.0,
    ),
    (
        "tex_felt_wall_lavender.png",
        QUALITY_PREFIX +
        "soft lavender lilac wall texture, cozy library room, "
        "pastel purple violet, subtle fabric woven texture, "
        "cottagecore dreamy soft purple, "
        "seamless tileable wall surface",
        512, 512,
        35,
        7.0,
    ),
    (
        "tex_ceiling_plaster.png",
        QUALITY_PREFIX +
        "cream white plaster ceiling texture, warm off-white ivory, "
        "very soft subtle plaster stipple texture, cozy interior ceiling, "
        "gentle warm white, barely visible texture variation, "
        "seamless tileable ceiling surface",
        512, 512,
        35,
        7.0,
    ),
]


def queue_prompt(prompt_dict):
    data = json.dumps({"prompt": prompt_dict}).encode("utf-8")
    req = urllib.request.Request(
        f"{SERVER}/prompt", data=data,
        headers={"Content-Type": "application/json"}
    )
    return json.loads(urllib.request.urlopen(req).read())["prompt_id"]


def wait_and_get_image(prompt_id, timeout=240):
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


def make_workflow(positive, negative, width, height, steps=35, cfg=7.0, seed=None):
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
            "inputs": {"images": ["6", 0], "filename_prefix": "penelope_tex5"}
        },
    }


def generate_all():
    os.makedirs(OUT_DIR, exist_ok=True)
    total = len(TEXTURES)
    results = []

    for i, (filename, positive, w, h, steps, cfg) in enumerate(TEXTURES, 1):
        out_path = os.path.join(OUT_DIR, filename)
        print(f"[{i}/{total}] {filename} ({w}x{h}) steps={steps} cfg={cfg} ...", flush=True)

        wf = make_workflow(positive, NEGATIVE, w, h, steps, cfg)
        data = None
        try:
            pid = queue_prompt(wf)
            print(f"  queued prompt_id={pid}", flush=True)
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
            kb = len(data) // 1024
            print(f"  saved {kb}KB -> {out_path}", flush=True)
            results.append((filename, True, kb))
        else:
            print(f"  FAILED — keeping existing file", flush=True)
            results.append((filename, False, 0))

        if i < total:
            time.sleep(2)

    print(f"\n=== Results ===")
    for fname, ok, kb in results:
        status = "OK" if ok else "FAILED"
        print(f"  {status:6s}  {fname}  {kb}KB")
    print(f"\nDone! {sum(1 for _,ok,_ in results if ok)}/{total} textures generated -> {OUT_DIR}")


if __name__ == "__main__":
    generate_all()
