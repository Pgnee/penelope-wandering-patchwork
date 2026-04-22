#!/usr/bin/env python3
"""
Remove baked-in backgrounds (rembg → RGBA) for props and Penelope character PNGs.

Run after generate_gpu_art.py (or on existing assets):
  python tools/postprocess_prop_cutouts.py

GPU matting (second card): install onnxruntime-gpu + rembg, then e.g.:
  $env:CUDA_VISIBLE_DEVICES="1"
  python tools/postprocess_prop_cutouts.py

Then re-import in Godot on your project.

Requires: pip install "rembg[cpu]" OR pip install "rembg[gpu]" with CUDA onnxruntime.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTURES = ROOT / "godot" / "textures"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="List files only")
    parser.add_argument(
        "--props-only",
        action="store_true",
        help="Only process prop_*.png",
    )
    parser.add_argument(
        "--chars-only",
        action="store_true",
        help="Only process char_penelope_*.png",
    )
    args = parser.parse_args()

    if args.props_only and args.chars_only:
        print("ERROR: use at most one of --props-only, --chars-only", file=sys.stderr)
        sys.exit(1)

    try:
        from rembg import remove
    except ImportError:
        print('Install rembg: python -m pip install "rembg[cpu]" or "rembg[gpu]"', file=sys.stderr)
        sys.exit(1)

    if args.props_only:
        globs = ["prop_*.png"]
    elif args.chars_only:
        globs = ["char_penelope_*.png"]
    else:
        globs = ["prop_*.png", "char_penelope_*.png"]

    paths: list[Path] = []
    for g in globs:
        paths.extend(sorted(TEXTURES.glob(g)))
    paths = sorted({p.resolve() for p in paths})

    if not paths:
        print("No matching PNG in", TEXTURES)
        sys.exit(0)

    cuda = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    if cuda != "":
        print("CUDA_VISIBLE_DEVICES=", cuda, "(onnxruntime may use this GPU for rembg)", sep="")

    for p in paths:
        if args.dry_run:
            print("would process", p.name)
            continue
        from PIL import Image

        im = Image.open(p).convert("RGBA")
        out = remove(im)
        out.save(p, "PNG", optimize=True)
        print("cutout", p.name)

    if not args.dry_run:
        print("Done:", len(paths), "files. Re-import in Godot.")


if __name__ == "__main__":
    main()
