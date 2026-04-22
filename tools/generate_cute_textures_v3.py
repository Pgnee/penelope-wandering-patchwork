"""
Generate new textures for v3 content expansion:
- 3 new zone textures (moonlit_meadow, threadfall_cliffs, forgotten_wardrobe)
- 3 new zone illustrations for memory panel
- 8 new stuffie type textures
- 4 new prop/material textures
All 1024x1024 using AnimagineXL 3.1 via ComfyUI API.
"""

import json, urllib.request, urllib.parse, time, os, glob, random

SERVER    = "http://127.0.0.1:8188"
TEX_DIR   = "/home/p/PenelopeGame/godot/textures/3d"
ILLUS_DIR = "/home/p/PenelopeGame/godot/textures/ui"
MODEL     = "animagine-xl-3.1.safetensors"

QUALITY_PREFIX = (
    "masterpiece, best quality, ultra-detailed, 8k, "
    "cute, kawaii, cozy, soft pastel colors, game texture art, "
    "seamless tileable pattern, top-down orthographic view, "
    "no shadows, flat even lighting, "
)

ILLUS_PREFIX = (
    "masterpiece, best quality, ultra-detailed, 8k, "
    "cute kawaii illustration, cozy storybook art, soft pastel watercolor, "
    "children's book illustration style, warm soft lighting, "
)

NEGATIVE = (
    "lowres, bad anatomy, bad hands, missing fingers, extra digit, fewer digits, "
    "cropped, worst quality, low quality, jpeg artifacts, signature, watermark, "
    "username, blurry, artist name, 3d render, realistic photo, "
    "nsfw, nude, sexual, violence, dark, grungy, ugly, deformed, "
    "text, logo, border, frame, human, person, face"
)

TEXTURES = [
    # ── New zone textures ────────────────────────────────────────────────────
    (
        TEX_DIR + "/tex_moonlit_meadow_ground.png",
        QUALITY_PREFIX +
        "moonlit meadow ground texture from above, silver-blue grass with tiny glowing flowers, "
        "white moonflowers and silver dewdrops, soft midnight blue-violet tones, "
        "magical meadow under moonlight, kawaii fantasy, seamless tile top-down",
        1024, 1024
    ),
    (
        TEX_DIR + "/tex_moonlit_wall.png",
        QUALITY_PREFIX +
        "moonlit cottage wall texture, deep twilight blue-purple felt, "
        "tiny silver crescent moon and star embossed pattern, "
        "soft indigo lavender tones, dreamy night aesthetic, seamless tile",
        1024, 1024
    ),
    (
        TEX_DIR + "/tex_threadfall_rock.png",
        QUALITY_PREFIX +
        "cliffside rock texture with copper thread veins, "
        "warm grey stone with orange-copper metallic thread patterns running through it, "
        "fantasy rock with yarn thread inclusions, seamless tile, top-down",
        1024, 1024
    ),
    (
        TEX_DIR + "/tex_forgotten_wardrobe_wood.png",
        QUALITY_PREFIX +
        "old enchanted wardrobe interior texture, aged cedar wood with golden seams, "
        "warm amber cedar planks with tiny stitch patterns, "
        "magical old wood, patchwork world interior, seamless tile",
        1024, 1024
    ),
    (
        TEX_DIR + "/tex_forgotten_wall_patchwork.png",
        QUALITY_PREFIX +
        "patchwork quilt wall texture, dozens of colorful fabric patches, "
        "pastel pink lavender mint yellow peach patches stitched together, "
        "cute quilt with tiny heart and star embroidery, seamless tile, flat top view",
        1024, 1024
    ),
    # ── Zone illustrations for memory panel ──────────────────────────────────
    (
        ILLUS_DIR + "/illus_moonlit_meadow.png",
        ILLUS_PREFIX +
        "kawaii moonlit meadow scene, tiny stuffed animals exploring a silver meadow, "
        "moonflowers glowing softly, full moon above, silver dewdrops, "
        "magical night meadow, cozy storybook illustration, wide landscape",
        1024, 512
    ),
    (
        ILLUS_DIR + "/illus_threadfall_cliffs.png",
        ILLUS_PREFIX +
        "kawaii cliffside scene, colorful threads falling from sky like waterfalls, "
        "tiny stuffed animals climbing copper-veined cliffs, "
        "warm sunset colors, magical patchwork world, cozy adventure illustration",
        1024, 512
    ),
    (
        ILLUS_DIR + "/illus_forgotten_wardrobe.png",
        ILLUS_PREFIX +
        "kawaii magical wardrobe interior scene, "
        "tiny stuffed animals discovering a cozy room inside an old wardrobe, "
        "patchwork walls, golden light, memory panels on walls, "
        "wonder and warmth, children's book illustration",
        1024, 512
    ),
    # ── New stuffie type textures (for stuffie character previews) ────────────
    (
        TEX_DIR + "/tex_stuffie_deer.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed deer toy texture, warm fawn brown fur fabric, "
        "cream belly patch, tiny felt antlers detail, soft cottagecore aesthetic, "
        "stuffed animal texture top view, seamless",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_wolf.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed wolf toy texture, cool grey blue fur fabric, "
        "white fluffy belly patch, cute round ears, soft plush material, "
        "stuffed animal texture top view, seamless, pastel cool tones",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_frog.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed frog toy texture, mint green felt fabric, "
        "pale cream belly, tiny cute button eyes detail, "
        "soft stuffed frog texture top view, seamless, fresh mint pastel",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_hedgehog.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed hedgehog toy texture, warm brown felt with cream belly, "
        "tiny soft spine pattern on back, cute round ears, "
        "stuffed hedgehog texture top view, seamless, cozy earth tones",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_raccoon.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed raccoon toy texture, grey and white fur fabric, "
        "striped tail detail, cute black mask marking, cream belly, "
        "stuffed raccoon texture top view, seamless, soft grey pastel",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_lamb.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed lamb toy texture, fluffy white wool cloud texture, "
        "cream white with tiny curly wool patterns, very soft and fluffy, "
        "stuffed lamb texture top view, seamless, pure white pastel",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_turtle.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed turtle toy texture, sage green felt with hexagonal shell pattern, "
        "warm earth green tones, mossy shell texture, cute small limb patches, "
        "stuffed turtle texture top view, seamless",
        512, 512
    ),
    (
        TEX_DIR + "/tex_stuffie_mouse.png",
        QUALITY_PREFIX +
        "kawaii plush stuffed mouse toy texture, soft lavender-grey felt fabric, "
        "tiny pink inner ear detail, cream belly, round body, "
        "stuffed mouse texture top view, seamless, soft pastel lavender grey",
        512, 512
    ),
    # ── New material/prop textures ────────────────────────────────────────────
    (
        TEX_DIR + "/tex_moonlight_thread.png",
        QUALITY_PREFIX +
        "moonlight thread material texture, shimmering silver-white threads, "
        "ethereal glow, gossamer fine threads in silver blue, "
        "magical material texture, seamless tile, enchanted fabric",
        512, 512
    ),
    (
        TEX_DIR + "/tex_dream_dust.png",
        QUALITY_PREFIX +
        "dream dust material texture, swirling soft purple and lavender particles, "
        "tiny sparkling motes, dreamy haze, magical powder texture, "
        "soft glow, seamless tile, fantasy material",
        512, 512
    ),
    (
        TEX_DIR + "/tex_patchwork_fabric.png",
        QUALITY_PREFIX +
        "patchwork fabric material texture close-up, many small colorful patches, "
        "pastel rainbow fabric squares stitched with white thread, "
        "cute quilt squares pattern, seamless tile, kawaii craft",
        1024, 1024
    ),
    (
        TEX_DIR + "/tex_copper_metal.png",
        QUALITY_PREFIX +
        "copper needle metal surface texture, warm orange-gold copper, "
        "smooth polished metal with fine needle-like striations, "
        "fantasy metalwork material, seamless tile",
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


def make_workflow(positive, negative, width, height, steps=32, cfg=7.5, seed=None):
    if seed is None:
        seed = random.randint(0, 2**32 - 1)
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MODEL}},
        "2": {
            "class_type": "CLIPTextEncodeSDXL",
            "inputs": {
                "clip": ["1", 1],
                "text_g": positive, "text_l": positive,
                "width": width, "height": height,
                "target_width": width, "target_height": height,
                "crop_w": 0, "crop_h": 0,
            }
        },
        "3": {
            "class_type": "CLIPTextEncodeSDXL",
            "inputs": {
                "clip": ["1", 1],
                "text_g": negative, "text_l": negative,
                "width": width, "height": height,
                "target_width": width, "target_height": height,
                "crop_w": 0, "crop_h": 0,
            }
        },
        "4": {"class_type": "EmptyLatentImage",
              "inputs": {"width": width, "height": height, "batch_size": 1}},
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
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": "penelope_v3"}},
    }


def generate_all():
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(ILLUS_DIR, exist_ok=True)
    total = len(TEXTURES)

    for i, (out_path, positive, w, h) in enumerate(TEXTURES, 1):
        filename = os.path.basename(out_path)
        print(f"[{i}/{total}] {filename} ({w}x{h}) ...", flush=True)
        wf = make_workflow(positive, NEGATIVE, w, h)
        try:
            pid = queue_prompt(wf)
            data = wait_and_get_image(pid)
        except Exception as e:
            print(f"  Error: {e}", flush=True)
            data = None

        if data:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as f:
                f.write(data)
            print(f"  ✓ saved {len(data)//1024}KB -> {out_path}", flush=True)
        else:
            print(f"  ✗ FAILED — no image returned", flush=True)

        if i < total:
            time.sleep(1)

    print(f"\nDone! {total} textures generated.")


if __name__ == "__main__":
    generate_all()
