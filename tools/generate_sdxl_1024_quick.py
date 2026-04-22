"""
Immediate quality upgrade: regenerate key textures using SDXL at 1024x1024
with 60 steps DPM++ 2M SDE Karras — doubles resolution vs current 512x512.
Runs via ComfyUI API (animagine-xl-3.1 already loaded).
"""
import json, urllib.request, urllib.parse, time, os, random

SERVER  = "http://127.0.0.1:8188"
TEX_DIR = "/home/p/PenelopeGame/godot/textures/3d"
UI_DIR  = "/home/p/PenelopeGame/godot/textures/ui"
MODEL   = "animagine-xl-3.1.safetensors"

QUALITY = (
    "masterpiece, best quality, ultra-detailed, 8k uhd, "
    "cozy cottagecore kawaii, soft pastel, game texture art, "
    "seamless tileable, top-down orthographic, flat even lighting, no shadows, "
)
NEG = (
    "lowres, bad quality, blur, jpeg, watermark, text, logo, border, "
    "human, person, face, dark, grungy, harsh shadows, "
    "3d render, nsfw"
)

# Native SDXL resolution — 1024x1024
TEXTURES = [
    (TEX_DIR+"/tex_wood_floor_warm.png",
     QUALITY+"warm honey amber oak hardwood floor planks viewed from above, "
     "beautiful wood grain, subtle natural knots, warm caramel tones, "
     "cozy cottage interior floor, photorealistic wood texture, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_felt_wall_warm.png",
     QUALITY+"cozy warm ivory cream wallpaper, tiny delicate scattered flower dots, "
     "woven cottagecore fabric texture, warm off-white blush undertone, "
     "seamless tile wall surface",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_felt_wall_sage.png",
     QUALITY+"sage green felt wall texture, muted earthy herbal green, "
     "soft matte felt fabric with visible fine fiber weave, "
     "cozy kitchen cottagecore wall, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_felt_wall_lavender.png",
     QUALITY+"soft lavender lilac felt wall, dreamy pastel purple-violet, "
     "subtle matte fabric weave texture, cozy library room wall, "
     "seamless tile surface",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_ceiling_plaster.png",
     QUALITY+"cream white plaster ceiling, warm ivory off-white, "
     "very subtle stippled plaster texture, cozy interior ceiling, "
     "seamless tile, barely visible texture",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_rug_woven.png",
     QUALITY+"beautiful round woven wool rug viewed from above, "
     "concentric circles in cream, rose pink, dusty sage, warm amber, lavender, "
     "handwoven folk art pattern, visible yarn texture, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_felt_ground_green.png",
     QUALITY+"lush green felt ground viewed from above, "
     "deep emerald and moss green plush felt surface, "
     "tiny white flowers and dewdrops scattered sparsely, "
     "garden ground texture, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_brick_exterior.png",
     QUALITY+"cute pastel terracotta-rose cottage brick exterior, "
     "small warm bricks with cream mortar, slightly weathered and charming, "
     "cottagecore wall texture, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_button_surface.png",
     QUALITY+"surface covered in colorful decorative buttons, many sizes, "
     "pastel pink blue cream yellow green purple round buttons, "
     "cute button pattern flat top-down view, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_fabric_curtain.png",
     QUALITY+"flowing curtain fabric texture, warm cream blush pink sheer fabric, "
     "subtle floral woven pattern, gentle folds, "
     "cottagecore window curtain, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_yarn_bark.png",
     QUALITY+"tree bark wrapped in colorful yarn strands, "
     "warm grey-brown bark with wound pink yellow teal yarn, "
     "enchanted forest cottagecore, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_patchwork_fabric.png",
     QUALITY+"colorful patchwork quilt fabric close-up, "
     "small squares of pastel pink lavender mint yellow cream fabric, "
     "white thread seams visible, cozy handmade quilt, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_moonlit_wall.png",
     QUALITY+"deep twilight blue felt wall with embossed crescent moon and star pattern, "
     "midnight indigo navy fabric, tiny silver moons dots, "
     "magical night sky aesthetic, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_moonlit_meadow_ground.png",
     QUALITY+"moonlit meadow ground from above, silver-blue short grass, "
     "tiny glowing white moonflowers and dewdrops, "
     "midnight blue-violet magical meadow, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_forgotten_wall_patchwork.png",
     QUALITY+"colorful patchwork quilt wall texture, dozens of small fabric patches, "
     "pastel pink lavender mint peach cream patches with white thread stitching, "
     "tiny embroidered hearts and stars, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_threadfall_rock.png",
     QUALITY+"fantasy cliffside rock with copper thread veins, "
     "warm grey stone with flowing orange-copper metallic thread seams, "
     "yarn threads embedded in rock, seamless tile",
     1024, 1024, 60, 7.0),

    (TEX_DIR+"/tex_forgotten_wardrobe_wood.png",
     QUALITY+"aged enchanted cedar wood interior planks, "
     "warm amber caramel cedar with golden glowing magical seams between boards, "
     "ancient cozy wardrobe interior, seamless tile",
     1024, 1024, 60, 7.0),

    # ── Zone illustrations at 1536x768 (SDXL max practical wide) ─────────────
    (UI_DIR+"/illus_felt_flats.png",
     "masterpiece, best quality, ultra-detailed, kawaii storybook illustration, "
     "cozy felt flat meadow, tiny stuffed animals outside a cottage, "
     "rolling green felt hills, colorful flowers, sunny sky, "
     "soft pastel watercolor children's book art, wide landscape",
     1536, 768, 60, 7.0),

    (UI_DIR+"/illus_yarn_forest.png",
     "masterpiece, best quality, ultra-detailed, kawaii storybook illustration, "
     "enchanted yarn forest, trees with colorful yarn ball trunks, "
     "pink yellow teal yarn canopies, tiny stuffed animals exploring, "
     "soft pastel watercolor children's book art, wide landscape",
     1536, 768, 60, 7.0),

    (UI_DIR+"/illus_moonlit_meadow.png",
     "masterpiece, best quality, ultra-detailed, kawaii storybook illustration, "
     "moonlit silver meadow at night, tiny stuffed animals among glowing moonflowers, "
     "full moon above, silver dewdrops, magical night, "
     "soft pastel watercolor children's book art, wide landscape",
     1536, 768, 60, 7.0),

    (UI_DIR+"/illus_button_bog.png",
     "masterpiece, best quality, ultra-detailed, kawaii storybook illustration, "
     "whimsical button bog, giant mushroom houses on lily pads of buttons, "
     "colorful buttons floating, tiny stuffed animals on a raft, "
     "soft pastel watercolor children's book art, wide landscape",
     1536, 768, 60, 7.0),

    (UI_DIR+"/illus_cloud_peaks.png",
     "masterpiece, best quality, ultra-detailed, kawaii storybook illustration, "
     "crystal ice palace in the clouds, shimmering ice spires, "
     "blue-white palette, fluffy clouds, tiny stuffed animals at the gate, "
     "soft pastel watercolor children's book art, wide landscape",
     1536, 768, 60, 7.0),
]


def queue_prompt(prompt_dict):
    data = json.dumps({"prompt": prompt_dict}).encode()
    req = urllib.request.Request(f"{SERVER}/prompt", data=data,
                                  headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())["prompt_id"]


def wait_image(pid, timeout=300):
    for _ in range(timeout * 2):
        time.sleep(0.5)
        try:
            hist = json.loads(urllib.request.urlopen(f"{SERVER}/history/{pid}").read())
            if pid in hist:
                for node_id, out in hist[pid]["outputs"].items():
                    if "images" in out:
                        img = out["images"][0]
                        url = (f"{SERVER}/view?filename={urllib.parse.quote(img['filename'])}"
                               f"&type={img['type']}"
                               f"&subfolder={urllib.parse.quote(img.get('subfolder',''))}")
                        return urllib.request.urlopen(url).read()
        except Exception:
            pass
    return None


def make_wf(pos, neg, w, h, steps, cfg, seed=None):
    if seed is None:
        seed = random.randint(0, 2**32-1)
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MODEL}},
        "2": {"class_type": "CLIPTextEncodeSDXL",
              "inputs": {"clip": ["1", 1], "text_g": pos, "text_l": pos,
                         "width": w, "height": h, "target_width": w, "target_height": h,
                         "crop_w": 0, "crop_h": 0}},
        "3": {"class_type": "CLIPTextEncodeSDXL",
              "inputs": {"clip": ["1", 1], "text_g": neg, "text_l": neg,
                         "width": w, "height": h, "target_width": w, "target_height": h,
                         "crop_w": 0, "crop_h": 0}},
        "4": {"class_type": "EmptyLatentImage",
              "inputs": {"width": w, "height": h, "batch_size": 1}},
        "5": {"class_type": "KSampler",
              "inputs": {"model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
                         "latent_image": ["4", 0], "seed": seed, "steps": steps, "cfg": cfg,
                         "sampler_name": "dpmpp_2m_sde", "scheduler": "karras",
                         "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage",
              "inputs": {"images": ["6", 0], "filename_prefix": "penelope_1024"}},
    }


def run():
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(UI_DIR, exist_ok=True)
    total = len(TEXTURES)
    ok = 0

    for i, (path, pos, w, h, steps, cfg) in enumerate(TEXTURES, 1):
        name = os.path.basename(path)
        print(f"\n[{i}/{total}] {name} ({w}x{h}) steps={steps}", flush=True)
        try:
            pid = queue_prompt(make_wf(pos, NEG, w, h, steps, cfg))
            data = wait_image(pid, timeout=300)
            if data:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(data)
                print(f"  ✓ {len(data)//1024}KB -> {name}", flush=True)
                ok += 1
            else:
                print(f"  ✗ timeout", flush=True)
        except Exception as e:
            print(f"  ✗ {e}", flush=True)

    print(f"\nDone: {ok}/{total} generated.")


if __name__ == "__main__":
    run()
