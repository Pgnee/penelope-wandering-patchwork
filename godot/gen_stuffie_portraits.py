#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["requests", "Pillow"]
# ///
"""
Generate 24 stuffie portrait images via ComfyUI (local RTX 5090).
Uses animagine-xl-3.1 checkpoint for cute anime-style plush portraits.
Outputs 256x256 PNG files to threejs/portraits/
"""
import json, time, sys, base64, io, pathlib, requests
from PIL import Image

COMFY = "http://localhost:8188"
OUT   = pathlib.Path("/home/p/PenelopeGame/threejs/portraits")
OUT.mkdir(exist_ok=True)

STUFFIES = [
    ("flops",    "Bunny",    "fluffy cream bunny stuffed animal, long floppy ears, tiny pink nose, bright eyes"),
    ("patches",  "Bear",     "caramel brown teddy bear plushie, round ears, warm honey eyes, chubby cheeks"),
    ("mittens",  "Cat",      "silver-grey cat stuffed animal, pointed ears, mysterious green eyes, delicate whiskers"),
    ("sprout",   "Frog",     "bright green frog plushie, big round eyes on top, wide smile, tiny round body"),
    ("starfire", "Dragon",   "purple baby dragon plushie, tiny wings, small horns, stardust scales, cute snout"),
    ("dewdrop",  "Owl",      "blue-grey owl stuffed animal, enormous round eyes, feather tufts, small hooked beak"),
    ("rustle",   "Fox",      "orange fox plushie, pointy ears, fluffy white-tipped tail, clever bright eyes"),
    ("pebble",   "Elephant", "lavender-grey elephant plushie, big floppy ears, long gentle trunk, warm smile"),
    ("shimmer",  "Unicorn",  "pearl white unicorn stuffed animal, rainbow spiral horn, flowing pastel mane, magical eyes"),
    ("pip",      "Penguin",  "tuxedo penguin plushie, white belly, little orange beak and feet, round black eyes"),
    ("bramble",  "Deer",     "warm tan deer stuffed animal, tiny velvet antlers, big gentle eyes, soft spotted back"),
    ("smudge",   "Raccoon",  "grey raccoon plushie, black eye mask, ringed striped tail, mischievous smile"),
    ("mochi",    "Panda",    "round white panda stuffed animal, black eye patches and ears, chubby fluffy body"),
    ("cosmo",    "Narwhal",  "ocean blue narwhal plushie, long glowing spiral horn, fins, starry belly spots"),
    ("blossom",  "Bear",     "pink flower-patterned teddy bear, rose scent aura, soft rosy cheeks, petal ears"),
    ("fizz",     "Bunny",    "electric yellow bunny plushie, lightning bolt marking, speedy pose, bright spark eyes"),
    ("cobble",   "Hedgehog", "brown hedgehog stuffed animal, soft rounded spines, tiny pointy snout, berry-black eyes"),
    ("nebula",   "Cat",      "deep midnight blue cosmic cat plushie, constellation markings, galaxy swirl eyes"),
    ("bubbles",  "Whale",    "sky blue whale plushie, dreamy eyes, water-drop markings, small fins, gentle smile"),
    ("twigs",    "Fox",      "forest green fox stuffed animal, leaf-patterned fur, hidden in autumn foliage, bright eyes"),
    ("ember",    "Bear",     "deep crimson fire bear plushie, flame markings, ember-orange eyes, ancient and powerful"),
    ("dusk",     "Owl",      "twilight purple owl plushie, moon and star markings, silver-tipped feathers, midnight eyes"),
    ("nutmeg",   "Squirrel", "cinnamon squirrel stuffed animal, enormous fluffy tail, cheeky smile, acorn in paws"),
    ("glacier",  "Penguin",  "ice-blue glacier penguin plushie, crystal crown, frosted wing tips, regal cold eyes"),
]

POSITIVE_PREFIX = (
    "masterpiece, best quality, chibi, (cute stuffed animal:1.4), (plushie:1.3), "
    "kawaii, fabric texture, soft studio lighting, simple pastel background, "
    "front view portrait, centered, fluffy, expressive eyes, "
)
NEGATIVE = (
    "nsfw, adult content, realistic, photograph, 3d render, blurry, "
    "human, person, text, watermark, low quality, cropped, extra limbs"
)

def build_workflow(positive: str, seed: int) -> dict:
    return {
        "3": {"inputs": {"ckpt_name": "animagine-xl-3.1.safetensors"}, "class_type": "CheckpointLoaderSimple"},
        "6": {"inputs": {"text": positive, "clip": ["3", 1]}, "class_type": "CLIPTextEncode"},
        "7": {"inputs": {"text": NEGATIVE, "clip": ["3", 1]}, "class_type": "CLIPTextEncode"},
        "5": {"inputs": {
            "width": 832, "height": 1216, "batch_size": 1
        }, "class_type": "EmptyLatentImage"},
        "4": {"inputs": {
            "seed": seed, "steps": 28, "cfg": 7.0,
            "sampler_name": "euler_ancestral", "scheduler": "karras",
            "denoise": 1.0,
            "model": ["3", 0], "positive": ["6", 0], "negative": ["7", 0],
            "latent_image": ["5", 0]
        }, "class_type": "KSampler"},
        "8": {"inputs": {"samples": ["4", 0], "vae": ["3", 2]}, "class_type": "VAEDecode"},
        "9": {"inputs": {
            "filename_prefix": "stuffie_portrait",
            "images": ["8", 0]
        }, "class_type": "SaveImage"},
    }

def queue_prompt(workflow: dict) -> str:
    resp = requests.post(f"{COMFY}/prompt", json={"prompt": workflow, "client_id": "penelope-game"}, timeout=30)
    resp.raise_for_status()
    return resp.json()["prompt_id"]

def wait_for_image(prompt_id: str, timeout: int = 120) -> bytes | None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        hist = requests.get(f"{COMFY}/history/{prompt_id}", timeout=10).json()
        if prompt_id in hist:
            outputs = hist[prompt_id].get("outputs", {})
            for node_data in outputs.values():
                if "images" in node_data:
                    img_info = node_data["images"][0]
                    resp = requests.get(
                        f"{COMFY}/view",
                        params={"filename": img_info["filename"], "subfolder": img_info.get("subfolder",""), "type": img_info.get("type","output")},
                        timeout=30
                    )
                    return resp.content
            break  # prompt done but no images? exit
        time.sleep(2)
    return None

def crop_to_portrait(img_bytes: bytes, size: int = 256) -> bytes:
    """Crop to square portrait then resize."""
    img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    w, h = img.size
    # animagine outputs 832x1216 — crop top 70% for face portrait
    crop_h = int(h * 0.62)
    margin = (w - crop_h) // 2 if crop_h < w else 0
    if crop_h > w:
        # portrait taller than wide — crop center square from upper portion
        top = int(h * 0.05)
        img = img.crop((0, top, w, top + w))
    else:
        img = img.crop((margin, 0, w - margin, crop_h))
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()

def main():
    print(f"Generating {len(STUFFIES)} stuffie portraits via ComfyUI on RTX 5090...")
    import random
    rng = random.Random(42)

    for i, (sid, stype, desc) in enumerate(STUFFIES):
        out_path = OUT / f"{sid}.png"
        if out_path.exists():
            print(f"  [{i+1:02d}/{len(STUFFIES)}] {sid} — already exists, skipping")
            continue

        positive = POSITIVE_PREFIX + desc + f", {stype.lower()} plushie character"
        seed = rng.randint(0, 2**31)

        print(f"  [{i+1:02d}/{len(STUFFIES)}] {sid} ({stype})...", end=" ", flush=True)
        try:
            pid = queue_prompt(build_workflow(positive, seed))
            raw = wait_for_image(pid, timeout=90)
            if raw:
                portrait = crop_to_portrait(raw)
                out_path.write_bytes(portrait)
                print(f"✓ saved ({len(portrait)//1024}KB)")
            else:
                print("✗ timeout or no output")
        except Exception as e:
            print(f"✗ ERROR: {e}")

    print(f"\nDone. Portraits in: {OUT}")
    generated = list(OUT.glob("*.png"))
    print(f"Files: {len(generated)}/24")

if __name__ == "__main__":
    main()
