"""
FLUX.1-dev Texture Generator for Penelope's Cottage
=====================================================
Uses black-forest-labs/FLUX.1-dev via HuggingFace diffusers.
Runs at full bfloat16 precision with model_cpu_offload to fit 32GB VRAM.
Generates all game textures at 1024x1024 (tiles) and 2048x1024 (illustrations).

FLUX advantages over AnimagineXL:
  - Uses ~20-24 GB VRAM vs ~5 GB
  - Transformer architecture (not UNet) — fundamentally better quality
  - Excellent at seamless patterns, fabric textures, complex materials
  - Natural language prompts instead of comma-tag soup
  - 50 steps at guidance_scale=3.5 — optimal for detail
"""

import os, sys, time, random, argparse
import torch
from pathlib import Path

TEX_DIR   = "/home/p/PenelopeGame/godot/textures/3d"
UI_DIR    = "/home/p/PenelopeGame/godot/textures/ui"
MODEL_ID  = "shuttleai/shuttle-3-diffusion"

# ──────────────────────────────────────────────────────────────────────────────
# Texture definitions — FLUX natural-language prompts
# Each entry: (filename, prompt, width, height, steps, guidance)
# ──────────────────────────────────────────────────────────────────────────────

ROOM_TEXTURES = [
    # ── Floors ────────────────────────────────────────────────────────────────
    (
        TEX_DIR + "/tex_wood_floor_warm.png",
        "An overhead orthographic view of warm honey-oak hardwood floor planks, "
        "seamlessly tileable texture. Amber and caramel wood grain tones with "
        "subtle natural knots and fine grain lines running diagonally. Cozy "
        "cottage interior aesthetic. Soft warm lighting baked in. No shadows, "
        "no objects, pure flat floor surface filling the entire frame. "
        "Photorealistic material, 4K quality.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_felt_ground_green.png",
        "Top-down view of lush green felt fabric ground, seamlessly tileable. "
        "Deep emerald and moss green felt with a soft nap texture. Tiny white "
        "flower petals and dew drops scattered sparsely. Garden or meadow "
        "surface made of plush felt material. Flat even lighting, no shadows, "
        "cottagecore aesthetic. Pure surface filling the frame.",
        1024, 1024, 50, 3.5
    ),
    # ── Walls ─────────────────────────────────────────────────────────────────
    (
        TEX_DIR + "/tex_felt_wall_warm.png",
        "Close-up of a cozy warm ivory cream wallpaper, seamlessly tileable. "
        "Warm off-white color with a faint blush pink undertone. Subtle tiny "
        "floral dot pattern — small delicate flowers scattered evenly. "
        "Woven fabric-like surface texture. Cottagecore interior wall aesthetic. "
        "Flat soft even lighting, no shadows, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_felt_wall_sage.png",
        "Close-up of sage green felt wall texture, seamlessly tileable. "
        "Muted earthy sage and mint green color. Soft matte fabric finish "
        "with visible fine felt fiber weave pattern. Herbal cottagecore "
        "kitchen aesthetic. Very subtle darker green texture variation. "
        "Flat even lighting, no shadows, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_felt_wall_lavender.png",
        "Close-up of a soft lavender purple felt wall, seamlessly tileable. "
        "Dreamy pastel purple-violet color like dried lavender flowers. "
        "Subtle matte fabric weave texture visible up close. Gentle slightly "
        "darker purple variation in the pattern. Cozy library room aesthetic. "
        "Flat even lighting, no shadows, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_moonlit_wall.png",
        "Close-up of a deep twilight blue felt wall with embossed crescent "
        "moon and star pattern, seamlessly tileable. Midnight indigo and deep "
        "navy blue fabric. Tiny silver crescent moons and dots embossed into "
        "the surface, creating a subtle raised pattern. Magical night sky "
        "cottagecore aesthetic. Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_forgotten_wall_patchwork.png",
        "Top-down view of a colorful patchwork quilt wall, seamlessly tileable. "
        "Dozens of small fabric patches in pastel pink, lavender, mint, peach, "
        "and cream. Each patch stitched with visible white thread seams. "
        "Tiny embroidered hearts and stars on some patches. Cozy patchwork "
        "cottagecore aesthetic. Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    # ── Ceiling ───────────────────────────────────────────────────────────────
    (
        TEX_DIR + "/tex_ceiling_plaster.png",
        "Top-down view of a cream white plastered ceiling, seamlessly tileable. "
        "Warm ivory off-white color. Very subtle stippled plaster texture, "
        "barely visible. No strong patterns. Smooth cottage interior ceiling "
        "surface with the warmth of candlelight baked in. "
        "Fills the entire frame, pure surface.",
        1024, 1024, 50, 3.5
    ),
    # ── Special surfaces ──────────────────────────────────────────────────────
    (
        TEX_DIR + "/tex_rug_woven.png",
        "Top-down overhead view of a round woven wool rug, seamlessly tileable "
        "as a flat surface texture. Concentric circles of warm pastel colors — "
        "cream center, then rose pink, dusty sage green, warm amber, soft "
        "lavender rings. Handwoven folk art pattern with visible yarn texture. "
        "Cozy cottage floor rug. Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_yarn_bark.png",
        "Close-up of tree bark wrapped in colorful yarn, seamlessly tileable. "
        "Warm grey-brown bark partially covered with wound strands of pink, "
        "yellow, and teal yarn. Magical enchanted forest cottagecore aesthetic. "
        "Visible wood grain between yarn wraps. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_cloud_fluff.png",
        "Close-up of soft white cloud material, seamlessly tileable. "
        "Fluffy cotton-candy white clouds with a very slight blue-tinted shadow "
        "in the valleys. Extremely soft and pillowy appearance, like touching "
        "real clouds. Magical sky world aesthetic. Light airy feel. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_sewing_metal.png",
        "Close-up of polished craft metal surface with sewing needle texture, "
        "seamlessly tileable. Warm silver-grey metal with fine linear striations "
        "running parallel. Copper and warm steel tones. Workshop crafting tool "
        "aesthetic. Reflective but matte, subtle surface details. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_brick_exterior.png",
        "Close-up of cute pastel brick exterior wall, seamlessly tileable. "
        "Small warm terracotta-rose bricks with cream mortar between them. "
        "Slightly weathered and charming. Cottage exterior wall. "
        "Soft cottagecore aesthetic. Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_button_surface.png",
        "Top-down view of a surface covered in colorful decorative buttons, "
        "seamlessly tileable. Many different sizes of round buttons in pastel "
        "pink, blue, cream, yellow, green, and purple. Cute button bog swamp "
        "aesthetic. Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_fabric_curtain.png",
        "Close-up of flowing curtain fabric texture, seamlessly tileable. "
        "Warm cream and blush pink sheer fabric with a subtle floral woven "
        "pattern. Gentle folds in the fabric creating depth. "
        "Cottagecore window curtain aesthetic. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_ui_chalkboard.png",
        "Close-up of a dark green chalkboard surface, seamlessly tileable. "
        "Deep emerald-slate green chalk surface with very subtle texture. "
        "Tiny chalk dust particles visible up close. School or craft workshop "
        "aesthetic. Dark matte flat surface. "
        "Flat even lighting, fills the entire frame.",
        512, 512, 35, 3.5
    ),
    # ── Zone-specific ─────────────────────────────────────────────────────────
    (
        TEX_DIR + "/tex_moonlit_meadow_ground.png",
        "Top-down view of a moonlit meadow ground, seamlessly tileable. "
        "Silver-blue short grass with tiny glowing white moonflowers and "
        "dewdrops that catch moonlight. Deep midnight blue-violet ground tones. "
        "Magical fantasy night meadow. Some tiny silver sparkles. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_threadfall_rock.png",
        "Close-up of fantasy cliffside rock with copper thread veins, "
        "seamlessly tileable. Warm grey stone with flowing orange-copper "
        "metallic thread seams running through it like veins or rivers. "
        "Magical geological material where yarn threads are embedded in rock. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_forgotten_wardrobe_wood.png",
        "Close-up of aged enchanted cedar wood interior, seamlessly tileable. "
        "Warm amber and caramel cedar wood planks with golden magical seams "
        "glowing faintly where boards meet. Ancient but cozy wardrobe interior. "
        "Subtle stitch-like patterns along the grain. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
]

STUFFIE_TEXTURES = [
    (
        TEX_DIR + "/tex_stuffie_deer.png",
        "Top-down overhead view of a kawaii plush stuffed deer toy on a "
        "white background. Warm fawn brown fabric body with cream belly patch. "
        "Tiny felt antlers. Soft cottagecore stuffed animal aesthetic. "
        "Pure flat texture, no shadows, studio lighting.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_wolf.png",
        "Top-down overhead view of a kawaii plush stuffed wolf toy on white. "
        "Cool grey-blue fabric with white fluffy chest. Cute round ears. "
        "Soft plush stuffed animal texture. Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_frog.png",
        "Top-down view of a kawaii plush stuffed frog toy on white background. "
        "Fresh mint green felt body with pale cream belly. Tiny button eyes. "
        "Soft rounded shape. Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_hedgehog.png",
        "Top-down view of a kawaii plush stuffed hedgehog on white background. "
        "Warm brown felt with cream belly. Soft textured spine pattern on back. "
        "Cute round body. Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_raccoon.png",
        "Top-down view of a kawaii plush stuffed raccoon on white background. "
        "Grey and white fabric with striped tail visible. "
        "Cute black mask marking around eyes area. "
        "Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_lamb.png",
        "Top-down view of a kawaii plush stuffed lamb on white background. "
        "Fluffy white wool texture body with tiny curly wool patterns. "
        "Pure white and cream. Extremely soft and cloud-like. "
        "Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_turtle.png",
        "Top-down view of a kawaii plush stuffed turtle on white background. "
        "Sage green felt body with hexagonal shell pattern on back. "
        "Earthy green tones. Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
    (
        TEX_DIR + "/tex_stuffie_mouse.png",
        "Top-down view of a kawaii plush stuffed mouse on white background. "
        "Soft lavender-grey fabric with pink inner ear area. Cream belly. "
        "Tiny round shape. Studio lighting, no shadows.",
        512, 512, 35, 3.5
    ),
]

MATERIAL_TEXTURES = [
    (
        TEX_DIR + "/tex_moonlight_thread.png",
        "Close-up of ethereal moonlight thread material, seamlessly tileable. "
        "Shimmering silver-white threads with a soft inner glow. Gossamer fine "
        "strands catching moonlight. Magical crafting material. "
        "Dark background, the threads glow. Fills the entire frame.",
        512, 512, 40, 3.5
    ),
    (
        TEX_DIR + "/tex_dream_dust.png",
        "Close-up of dream dust material texture, seamlessly tileable. "
        "Swirling soft purple and lavender micro-particles with tiny sparkles. "
        "Dreamy magical powder haze. Soft purple tones with silver glitter. "
        "Dark background, glowing particles. Fills the entire frame.",
        512, 512, 40, 3.5
    ),
    (
        TEX_DIR + "/tex_patchwork_fabric.png",
        "Close-up of colorful patchwork quilt fabric, seamlessly tileable. "
        "Small squares of pastel pink, lavender, mint green, yellow, and cream "
        "fabric stitched together with white thread. Cozy handmade quilt feel. "
        "Flat even lighting, fills the entire frame.",
        1024, 1024, 50, 3.5
    ),
    (
        TEX_DIR + "/tex_copper_metal.png",
        "Close-up of polished copper metal surface, seamlessly tileable. "
        "Warm orange-gold copper with fine linear polish marks. "
        "Smooth reflective copper like a needle or thimble surface. "
        "Flat even studio lighting, fills the entire frame.",
        512, 512, 35, 3.5
    ),
]

ILLUSTRATIONS = [
    (
        UI_DIR + "/illus_moonlit_meadow.png",
        "A wide kawaii storybook illustration of a moonlit silver meadow at night. "
        "Tiny cute stuffed animals explore a meadow of glowing moonflowers. "
        "A full moon glows above. Silver dewdrops glisten on the grass. "
        "Soft pastel watercolor style, children's book illustration. "
        "Warm magical feeling, cozy adventure atmosphere. Wide landscape format.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_threadfall_cliffs.png",
        "A wide kawaii storybook illustration of colorful thread-fall cliffs. "
        "Bright colored threads fall from the sky like glowing waterfalls. "
        "Tiny stuffed animals climb copper-veined rocky cliffs. "
        "Warm sunset colors, orange and gold. "
        "Soft pastel watercolor children's book illustration style. Wide landscape.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_forgotten_wardrobe.png",
        "A wide kawaii storybook illustration of discovering a magical wardrobe. "
        "Tiny stuffed animals peek through a giant old wardrobe door "
        "into a cozy patchwork room inside. Golden warm light from within. "
        "Memory panels on patchwork walls. Wonder and warmth. "
        "Soft pastel watercolor children's book illustration style. Wide landscape.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_felt_flats.png",
        "A wide kawaii storybook illustration of the Felt Flats — a cozy meadow "
        "of soft pastel felt grass. Tiny stuffed animals play outside a cute "
        "cottage. Rolling hills of green felt, flowers, a sunny sky. "
        "Warm pastel palette. Soft watercolor children's book illustration. Wide.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_yarn_forest.png",
        "A wide kawaii storybook illustration of the Yarn Forest. "
        "Trees with trunks made of wound yarn balls, colorful yarn canopies. "
        "Tiny stuffed animals wander through. Pink, yellow, and teal yarn trees. "
        "Magical enchanted forest. Soft watercolor children's book style. Wide.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_button_bog.png",
        "A wide kawaii storybook illustration of the Button Bog. "
        "A whimsical swamp where giant mushroom houses sit on lily pads of buttons. "
        "Colorful buttons floating everywhere. Tiny stuffed animals on a raft. "
        "Warm greens and colorful buttons. Soft watercolor children's book style. Wide.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_cloud_peaks.png",
        "A wide kawaii storybook illustration of Cloud Peaks — a crystal ice palace "
        "in the clouds. Shimmering spires of ice and crystal, blue-white palette. "
        "Fluffy clouds below, stars above. Tiny stuffed animals at the gate. "
        "Cool magical atmosphere. Soft watercolor children's book style. Wide.",
        2048, 1024, 50, 3.5
    ),
    (
        UI_DIR + "/illus_sewing_ruins.png",
        "A wide kawaii storybook illustration of the Sewing Ruins. "
        "Ancient crumbling stone columns with copper needle pillars overgrown. "
        "Vines of thread climbing the ruins. Tiny stuffed animals explore. "
        "Warm sunset atmosphere. Soft watercolor children's book style. Wide.",
        2048, 1024, 50, 3.5
    ),
]

# ──────────────────────────────────────────────────────────────────────────────

def load_pipeline():
    from diffusers import FluxPipeline
    print("Loading FLUX.1-dev pipeline...")
    print(f"Available VRAM: {torch.cuda.mem_get_info()[0] // 1024**3:.1f} GB free")

    pipe = FluxPipeline.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.bfloat16,
    )
    # Sequential CPU offload moves each model to GPU only when needed,
    # then immediately back to CPU — uses minimal VRAM (~2-4 GB peak).
    # Slower than model_cpu_offload but always fits regardless of other GPU users.
    pipe.enable_sequential_cpu_offload()
    torch.cuda.empty_cache()

    print(f"Pipeline loaded. Peak VRAM usage will be ~20-24 GB during denoising.")
    return pipe


def generate_image(pipe, prompt: str, width: int, height: int,
                   steps: int, guidance: float, seed: int = None):
    if seed is None:
        seed = random.randint(0, 2**32 - 1)
    generator = torch.Generator("cpu").manual_seed(seed)

    result = pipe(
        prompt=prompt,
        height=height,
        width=width,
        guidance_scale=guidance,
        num_inference_steps=steps,
        max_sequence_length=512,
        generator=generator,
    )
    return result.images[0], seed


def run_batch(pipe, batch, label: str):
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(UI_DIR, exist_ok=True)
    total = len(batch)

    for i, entry in enumerate(batch, 1):
        out_path, prompt, width, height, steps, guidance = entry
        filename = os.path.basename(out_path)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        print(f"\n[{i}/{total}] {filename} ({width}x{height}) steps={steps} guidance={guidance}")
        print(f"  VRAM free: {torch.cuda.mem_get_info()[0] // 1024**2:.0f} MB")

        t0 = time.time()
        try:
            img, seed = generate_image(pipe, prompt, width, height, steps, guidance)
            img.save(out_path)
            elapsed = time.time() - t0
            size_kb = os.path.getsize(out_path) // 1024
            print(f"  ✓ saved {size_kb} KB  |  seed={seed}  |  {elapsed:.1f}s")
        except Exception as e:
            print(f"  ✗ FAILED: {e}")
        finally:
            torch.cuda.empty_cache()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["rooms", "stuffies", "materials", "illustrations", "all"],
                        default="all", help="Which batch to generate")
    parser.add_argument("--skip-existing", action="store_true",
                        help="Skip files that already exist")
    args = parser.parse_args()

    batches = {
        "rooms":         ROOM_TEXTURES,
        "stuffies":      STUFFIE_TEXTURES,
        "materials":     MATERIAL_TEXTURES,
        "illustrations": ILLUSTRATIONS,
    }

    selected = {}
    if args.only == "all":
        selected = batches
    else:
        selected = {args.only: batches[args.only]}

    if args.skip_existing:
        for key in selected:
            selected[key] = [e for e in selected[key] if not os.path.exists(e[0])]
        total = sum(len(v) for v in selected.values())
        print(f"Skipping existing files. {total} remaining.")

    pipe = load_pipeline()

    for batch_name, batch in selected.items():
        if not batch:
            print(f"\n[{batch_name}] — all files exist, skipping.")
            continue
        print(f"\n{'='*60}")
        print(f"  BATCH: {batch_name.upper()} ({len(batch)} images)")
        print(f"{'='*60}")
        run_batch(pipe, batch, batch_name)

    print("\n\nAll done!")
    print(f"Textures:      {TEX_DIR}")
    print(f"Illustrations: {UI_DIR}")


if __name__ == "__main__":
    main()
