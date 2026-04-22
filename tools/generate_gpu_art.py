#!/usr/bin/env python3
"""
GPU batch art for Penelope — SDXL-Turbo (diffusers) on CUDA.

Requires: PyTorch nightly + CUDA 12.8+ for RTX 50-series (sm_120), or any CUDA GPU
supported by your torch build. Install (example):

  python -m pip install --pre torch torchvision --index-url https://download.pytorch.org/whl/nightly/cu128
  python -m pip install diffusers transformers accelerate

Run (full batch):
  python tools/generate_gpu_art.py

Split across two GPUs (two terminals, same repo):
  python tools/generate_gpu_art.py --device cuda:0 --only-bg --only-char
  python tools/generate_gpu_art.py --device cuda:1 --only-props

Matting on GPU 1 while GPU 0 generates (after PNGs exist):
  $env:CUDA_VISIBLE_DEVICES="1"
  python tools/postprocess_prop_cutouts.py

Then:
  Godot --path godot --headless --import
 (or your local Godot_v4.2.2-stable_win64.exe path)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
from diffusers import AutoPipelineForText2Image
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "godot" / "textures"
CATALOG = ROOT / "godot" / "data" / "catalog.json"
MODEL_ID = "stabilityai/sdxl-turbo"

MAX_COTTAGE_LEVEL = 12
STEPS = 2
GUIDANCE = 0.0

# Keep under ~60 tokens so CLIP does not truncate (SDXL still uses OpenCLIP for longer text).
STYLE = "storybook illustration, soft light, pastel pink cream, watercolor, cozy cute"
NEG = "blurry, ugly, deformed, watermark, text, logo, lowres, harsh, scary"


def _resize(im: Image.Image, w: int, h: int) -> Image.Image:
    return im.convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)


def _resize_square(im: Image.Image, side: int) -> Image.Image:
    return _resize(im, side, side)


def _room_prompt(level: int) -> str:
    base = "wide cottage bedroom interior, wood floor, window daylight, cute decor"
    tiers: list[str] = []
    if level >= 1:
        tiers.append("large oval pink area rug")
    if level >= 2:
        tiers.append("stack of plush cushions")
    if level >= 3:
        tiers.append("kawaii potted plant on shelf")
    if level >= 4:
        tiers.append("rose gold bedside lamp")
    if level >= 5:
        tiers.append("window seat with pillows")
    if level >= 6:
        tiers.append("colorful party bunting across ceiling")
    if level >= 7:
        tiers.append("toy chest with star emblem")
    if level >= 8:
        tiers.append("tall bookshelf with pastel book spines")
    if level >= 9:
        tiers.append("sheer canopy over sleeping nook")
    if level >= 10:
        tiers.append("small table with tiered celebration cake")
    if level >= 11:
        tiers.append("hanging crystal prisms catching light")
    if level >= 12:
        tiers.append("fairy string lights everywhere diamond sparkles luxury cute")
    extra = ", ".join(tiers) if tiers else "minimal cozy room"
    return f"{base}, {extra}, upgrade {level}, {STYLE}"


def _char_prompt(pose: str, frame_hint: str = "") -> str:
    # Isolated subject; run tools/postprocess_prop_cutouts.py after for rembg alpha.
    core = (
        "cute teddy bear girl Penelope plush toy, brown fur, pink bow, button eyes, full body, "
        "flat white background, no room, no floor, single subject, centered, "
    )
    poses = {
        "idle": "calm friendly standing slight smile",
        "happy": "joyful laughing sparkling eyes arms up cute bounce",
        "sad": "adorable sad frown tiny tear shiny eyes slumped ears",
        "interact": "squeezed in hug eyes closed bliss cute squish",
    }
    hint = f", {frame_hint}" if frame_hint else ""
    return f"{core}{poses.get(pose, poses['idle'])}{hint}, {STYLE}"


def _prop_prompt(name: str) -> str:
    # Isolated subject; postprocess with tools/postprocess_prop_cutouts.py (rembg) for alpha.
    return (
        f"{name} only, one object, centered, flat white background, no room, no floor, "
        f"no furniture, soft shadow under object, product photo, {STYLE}"
    )


# Subtle pose nudges per idle frame (keep tokens short).
_CHAR_FRAME_HINTS: dict[str, list[str]] = {
    "idle": ["", "slight head tilt", "tiny lean to side"],
    "happy": ["", "arms slightly higher", "one foot lifted cute"],
    "sad": ["", "ears lower", "looking down slightly"],
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", default="cuda:0", help="torch device, e.g. cuda:0 or cuda:1")
    parser.add_argument("--skip-bg", action="store_true")
    parser.add_argument("--skip-char", action="store_true")
    parser.add_argument("--skip-props", action="store_true")
    parser.add_argument("--only-bg", action="store_true", help="Only generate cottage backgrounds")
    parser.add_argument("--only-char", action="store_true", help="Only generate Penelope character PNGs")
    parser.add_argument("--only-props", action="store_true", help="Only generate catalog props")
    parser.add_argument(
        "--idle-frames",
        type=int,
        default=3,
        metavar="N",
        help="Loop frames per idle mood (idle / happy / sad); interact stays single frame",
    )
    parser.add_argument(
        "--base-seed",
        type=int,
        default=9200,
        help="Base seed; each output adds a stable offset",
    )
    parser.add_argument(
        "--char-gen-size",
        type=int,
        default=1024,
        choices=(1024, 1216),
        help="Square SDXL generation size (VRAM-friendly 1024 or sharper 1216)",
    )
    parser.add_argument(
        "--char-out-size",
        type=int,
        default=1280,
        help="Output PNG size after LANCZOS resize",
    )
    parser.add_argument(
        "--char-steps",
        type=int,
        default=2,
        help="Inference steps for character passes only (Turbo is usually 1–4)",
    )
    parser.add_argument(
        "--bg-steps",
        type=int,
        default=None,
        help="Inference steps for backgrounds (default: same as global STEPS)",
    )
    parser.add_argument(
        "--prop-steps",
        type=int,
        default=None,
        help="Inference steps for props (default: same as global STEPS)",
    )
    args = parser.parse_args()

    if not torch.cuda.is_available():
        print("ERROR: CUDA not available. Install PyTorch with CUDA (see docstring).", file=sys.stderr)
        sys.exit(1)

    only = sum(bool(x) for x in (args.only_bg, args.only_char, args.only_props))
    if only > 1:
        print("ERROR: use at most one of --only-bg, --only-char, --only-props", file=sys.stderr)
        sys.exit(1)

    if args.only_bg:
        do_bg, do_char, do_props = True, False, False
    elif args.only_char:
        do_bg, do_char, do_props = False, True, False
    elif args.only_props:
        do_bg, do_char, do_props = False, False, True
    else:
        do_bg = not args.skip_bg
        do_char = not args.skip_char
        do_props = not args.skip_props

    bg_steps = args.bg_steps if args.bg_steps is not None else STEPS
    prop_steps = args.prop_steps if args.prop_steps is not None else STEPS

    OUT.mkdir(parents=True, exist_ok=True)

    print("Loading", MODEL_ID, "on", args.device, "...")
    pipe = AutoPipelineForText2Image.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.float16,
        variant="fp16",
    )
    pipe.to(args.device)
    pipe.set_progress_bar_config(disable=False)

    def gen(w: int, h: int, prompt: str, seed: int, steps: int) -> Image.Image:
        g = torch.Generator(device=args.device).manual_seed(seed)
        out = pipe(
            prompt=prompt,
            negative_prompt=NEG,
            width=w,
            height=h,
            num_inference_steps=steps,
            guidance_scale=GUIDANCE,
            generator=g,
        ).images[0]
        return out

    if do_bg:
        print("--- Backgrounds (1024x576 -> 1280x720) ---")
        for lv in range(1, MAX_COTTAGE_LEVEL + 1):
            fn = f"bg_cottage_lvl{lv:02d}_day.png"
            p = _room_prompt(lv)
            im = gen(1024, 576, p, 8100 + lv, bg_steps)
            _resize(im, 1280, 720).save(OUT / fn, "PNG", optimize=True)
            print("wrote", fn)

    if do_char:
        n_idle = max(1, min(8, args.idle_frames))
        cg = args.char_gen_size
        co = args.char_out_size
        print(f"--- Penelope ({cg}x{cg} -> {co}x{co}), {n_idle} frames/mood, steps={args.char_steps} ---")
        moods = ["idle", "happy", "sad"]
        for mi, mood in enumerate(moods):
            hints = _CHAR_FRAME_HINTS.get(mood, [""] * n_idle)
            while len(hints) < n_idle:
                hints.append("")
            for fi in range(n_idle):
                fn = f"char_penelope_{mood}_{fi + 1:02d}.png"
                h = hints[fi] if fi < len(hints) else ""
                seed = args.base_seed + mi * 100 + fi * 17
                im = gen(cg, cg, _char_prompt(mood, h), seed, args.char_steps)
                _resize_square(im, co).save(OUT / fn, "PNG", optimize=True)
                print("wrote", fn)
        fn_i = "char_penelope_interact_01.png"
        im = gen(cg, cg, _char_prompt("interact"), args.base_seed + 500, args.char_steps)
        _resize_square(im, co).save(OUT / fn_i, "PNG", optimize=True)
        print("wrote", fn_i)

    if do_props:
        print("--- Props (512x512) ---")
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        for i, item in enumerate(data.get("decor", [])):
            pid = item["id"]
            name = str(item.get("name", pid))
            fn = f"prop_{pid}_01.png"
            im = gen(512, 512, _prop_prompt(name), 12000 + i * 17, prop_steps)
            im.convert("RGBA").save(OUT / fn, "PNG", optimize=True)
            print("wrote", fn)

    print("Done. Run cutouts: python tools/postprocess_prop_cutouts.py")
    print("Then Godot import on your project folder.")


if __name__ == "__main__":
    main()
