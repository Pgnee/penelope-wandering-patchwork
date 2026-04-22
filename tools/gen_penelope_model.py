"""
gen_penelope_model.py
Generates Penelope — a golden-thread chibi bear stuffie — and exports as GLB.
Reuses the bear build logic with a distinct golden colour palette.
Blender 5.x compatible.
"""
import bpy
import math
import sys
import os

# Import the bear builder from the same tools directory
sys.path.insert(0, os.path.dirname(__file__))
from gen_bear_model import build_bear, export_glb

OUTPUT_PATH = "/home/p/PenelopeGame/godot/models/char_penelope.glb"

# Golden thread colour (warm gold, still plush-textured)
COLOR_GOLDEN = (0.95, 0.82, 0.45, 1.0)

if __name__ == "__main__":
    build_bear(body_color=COLOR_GOLDEN, name="Penelope")
    export_glb(OUTPUT_PATH)
    print("Done — Penelope exported.")
