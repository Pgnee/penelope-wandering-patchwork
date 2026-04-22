#!/usr/bin/env python3
"""
Penelope illustrated asset factory — procedural PNGs (Pillow drawing primitives).

These are NOT “cinematic” or photoreal: they are fast, consistent placeholders.
For film / premium illustration quality, export replacements from ComfyUI (orsimilar) into the same filenames — see docs/comfyui/LOCAL_GOLD_STANDARD.md.

Run: python tools/generate_penelope_art.py
Then: Godot --path godot --import

Creates:
- 12 UNIQUE cottage backgrounds (one per upgrade tier) — 1280×720
- 4 Penelope character poses — 1280×1280 RGBA
- One prop sprite per decor id in godot/data/catalog.json — 512×512
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "godot" / "textures"
CATALOG = ROOT / "godot" / "data" / "catalog.json"
MAX_COTTAGE_LEVEL = 12
PET_SIZE = 1280
PROP_SIZE = 512


def _lerp_rgb(a: tuple, b: tuple, t: float) -> tuple:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _ellipse(d, xy, fill=None, outline=None, width=1):
    d.ellipse(xy, fill=fill, outline=outline, width=width)


def _diamond(d, cx: float, cy: float, r: float, fill):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill)


def _soft_gradient_wall(im: Image.Image, top: tuple, bottom: tuple, warmth: float) -> None:
    px = im.load()
    w, h = im.size
    tw = tuple(min(255, int(c * (1 + warmth * 0.04))) for c in top[:3]) + (255,)
    bw = tuple(min(255, int(c * (1 + warmth * 0.02))) for c in bottom[:3]) + (255,)
    for y in range(h):
        t = y / float(max(1, h - 1))
        base = _lerp_rgb(tw[:3], bw[:3], t * 0.92)
        for x in range(w):
            wave = 0.97 + 0.03 * math.sin(x * 0.02 + y * 0.01)
            c = tuple(min(255, int(v * wave)) for v in base)
            px[x, y] = c + (255,)


def draw_cottage_room(level: int, w: int, h: int) -> Image.Image:
    """Every level adds new visible goodies — cumulative cozy evolution."""
    warmth = (level - 1) * 0.035
    top = (248, 225, 238)
    bottom = (228, 188, 212)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    _soft_gradient_wall(im, top, bottom, warmth)
    dr = ImageDraw.Draw(im)

    # Subtle wallpaper diamonds (richer at high level)
    if level >= 4:
        step = 48 - min(level, 12)
        a = 25 + level * 3
        for yy in range(0, int(h * 0.5), step):
            for xx in range(0, w, step):
                off = (yy // step % 2) * (step // 2)
                _diamond(dr, float(xx + off), float(yy + step // 2), 6.0, (255, 255, 255, min(40, a)))

    wh = int(h * (0.36 - min(level, 8) * 0.008))
    cream = _lerp_rgb((242, 224, 200), (255, 235, 220), warmth)
    dr.rectangle([0, h - wh, w, h], fill=cream + (255,), outline=(190, 155, 130, 255), width=2)
    if level >= 10:
        dr.rectangle([0, h - wh, w, h - wh + 14], fill=(240, 210, 190, 180))

    # Crown molding (super special top tiers)
    if level >= 11:
        for xx in range(0, w, 24):
            dr.rectangle([xx, h - wh - 10, xx + 12, h - wh], fill=(255, 230, 210, 255))

    fh = int(h * (0.2 + min(level, 10) * 0.008))
    y0 = h - fh
    for i in range(-60, w + 100, 44):
        shade = 125 + (i * 7) % 35 + level * 2
        gloss = 1.0 + 0.04 * (level - 1)
        col = (
            min(255, int(shade * gloss)),
            min(255, int(shade * 0.76 * gloss)),
            min(255, int(shade * 0.58 * gloss)),
            255,
        )
        dr.polygon([(i, y0), (i + 48, y0), (i + 40, h), (i - 8, h)], fill=col)

    # Round window — grows slightly with upgrades
    wr = 85 + min(level, 8) * 4
    wx, wy = int(w * 0.62), int(h * 0.16)
    sky_inner = (200 + level * 4, 228 + level * 2, 248, 255)
    dr.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], fill=(165, 205, 235, 255), outline=(240, 200, 215, 255), width=5)
    dr.ellipse(
        [wx - wr + 14, wy - wr + 14, wx + wr - 14, wy + wr - 14],
        fill=sky_inner,
    )
    # Sun rays
    if level >= 5:
        for ang in range(0, 360, 30):
            rad = math.radians(ang)
            x2 = wx + int(60 * math.cos(rad))
            y2 = wy + int(60 * math.sin(rad))
            dr.line([(wx, wy), (x2, y2)], fill=(255, 255, 230, 40 + level * 3), width=3)

    curtain = (238 - level, 160 + level * 2, 185 + level, 245)
    dr.polygon(
        [(wx - wr - 35, wy - wr - 25), (wx - wr - 8, h // 2), (wx - wr + 28, h // 2), (wx - wr + 6, wy - wr - 8)],
        fill=curtain,
    )
    dr.polygon(
        [(wx + wr + 35, wy - wr - 25), (wx + wr + 8, h // 2), (wx + wr - 28, h // 2), (wx + wr - 6, wy - wr - 8)],
        fill=curtain,
    )

    if level >= 12:
        for xx, yy in [(wx - 30, wy - 40), (wx + 20, wy - 35)]:
            _diamond(dr, float(xx), float(yy), 10.0, (255, 220, 100, 200))

    # Shelf + treats
    dr.rectangle([int(w * 0.06), int(h * 0.30), int(w * 0.44), int(h * 0.345)], fill=(150, 110, 85, 255), outline=(80, 55, 40, 255), width=2)
    _ellipse(dr, [int(w * 0.09), int(h * 0.20), int(w * 0.17), int(h * 0.28)], fill=(255, 245, 235, 255), outline=(200, 160, 140, 255), width=2)
    if level >= 2:
        _ellipse(dr, [int(w * 0.20), int(h * 0.21), int(w * 0.30), int(h * 0.31)], fill=(110, 175, 115, 255), outline=(50, 100, 55, 255), width=2)
    if level >= 6:
        dr.polygon([(int(w * 0.32), int(h * 0.32)), (int(w * 0.40), int(h * 0.32)), (int(w * 0.38), int(h * 0.36)), (int(w * 0.30), int(h * 0.36))], fill=(255, 230, 200, 255))

    # Floor rug (lvl1+)
    if level >= 1:
        _ellipse(dr, [int(w * 0.28), int(h * 0.62), int(w * 0.72), int(h * 0.92)], fill=(240, 195, 215, 230), outline=(220, 130, 160, 255), width=3)
    if level >= 7:
        for i in range(5):
            ax = int(w * (0.35 + i * 0.07))
            _ellipse(dr, [ax, int(h * 0.75), ax + 25, int(h * 0.82)], fill=(255, 250, 255, 100), outline=None)

    # Cushion corner
    if level >= 2:
        _ellipse(dr, [int(w * 0.04), int(h * 0.50), int(w * 0.16), int(h * 0.60)], fill=(230, 160, 185, 255), outline=(180, 90, 120, 255), width=2)
        _ellipse(dr, [int(w * 0.11), int(h * 0.46), int(w * 0.24), int(h * 0.56)], fill=(205, 175, 240, 255), outline=(130, 90, 170, 255), width=2)

    # Big plant
    if level >= 3:
        dr.rectangle([int(w * 0.74), int(h * 0.50), int(w * 0.82), int(h * 0.58)], fill=(220, 130, 150, 255), outline=(160, 70, 90, 255), width=2)
        _ellipse(dr, [int(w * 0.70), int(h * 0.35), int(w * 0.86), int(h * 0.52)], fill=(85, 155, 90, 255), outline=(40, 90, 45, 255), width=2)

    # Lamp
    if level >= 4:
        dr.rectangle([int(w * 0.88), int(h * 0.36), int(w * 0.902), int(h * 0.72)], fill=(115, 85, 65, 255))
        dr.polygon(
            [(int(w * 0.82), int(h * 0.36)), (int(w * 0.98), int(h * 0.36)), (int(w * 0.94), int(h * 0.47)), (int(w * 0.86), int(h * 0.47))],
            fill=(255, 190, 210, 255),
            outline=(200, 110, 140, 255),
            width=2,
        )
        _ellipse(dr, [int(w * 0.84), int(h * 0.28), int(w * 0.96), int(h * 0.38)], fill=(255, 250, 220, 120))

    # Window seat
    if level >= 5:
        dr.rectangle([int(w * 0.52), int(h * 0.48), int(w * 0.68), int(h * 0.56)], fill=(255, 228, 235, 255), outline=(200, 140, 160, 255), width=2)

    # Bunting
    if level >= 6:
        for i in range(14):
            bx = int(w * (0.05 + 0.065 * i))
            by = int(h * 0.05)
            col = [(255, 180, 200), (200, 220, 255), (255, 240, 200), (220, 200, 255)][i % 4]
            dr.polygon([(bx, by), (bx + 20, by), (bx + 10, by + 22)], fill=col + (255,))

    # Toy chest
    if level >= 7:
        dr.rounded_rectangle([int(w * 0.05), int(h * 0.58), int(w * 0.22), int(h * 0.72)], radius=8, fill=(190, 130, 100, 255), outline=(120, 70, 50, 255), width=3)
        dr.text((int(w * 0.08), int(h * 0.62)), "★", fill=(255, 230, 200, 255))

    # Bookshelf
    if level >= 8:
        dr.rectangle([int(w * 0.05), int(h * 0.14), int(w * 0.20), int(h * 0.28)], fill=(120, 85, 65, 255), outline=(70, 45, 35, 255), width=2)
        for row in range(3):
            for col in range(4):
                hue = (row * 4 + col + level) % 5
                cols = [(200, 100, 120), (120, 140, 200), (200, 180, 120), (160, 200, 160), (180, 140, 200)]
                c = cols[hue] + (255,)
                dr.rectangle(
                    [int(w * 0.06 + col * 32), int(h * 0.15 + row * 38), int(w * 0.06 + col * 32 + 28), int(h * 0.15 + row * 38 + 34)],
                    fill=c,
                )

    # Canopy
    if level >= 9:
        dr.pieslice([int(w * 0.35), int(h * 0.08), int(w * 0.65), int(h * 0.28)], 180, 360, fill=(255, 215, 235, 200), outline=(230, 150, 180, 255), width=2)

    # Cake table
    if level >= 10:
        dr.rectangle([int(w * 0.42), int(h * 0.54), int(w * 0.50), int(h * 0.62)], fill=(160, 120, 90, 255))
        _ellipse(dr, [int(w * 0.40), int(h * 0.46), int(w * 0.52), int(h * 0.56)], fill=(255, 230, 245, 255), outline=(240, 160, 190, 255), width=2)
        _ellipse(dr, [int(w * 0.43), int(h * 0.42), int(w * 0.49), int(h * 0.48)], fill=(255, 100, 160, 255))

    # Hanging crystals
    if level >= 11:
        for i in range(8):
            cx = int(w * (0.2 + 0.08 * i))
            cy = int(h * 0.10 + (i % 3) * 6)
            _diamond(dr, float(cx), float(cy), 8.0, (230, 250, 255, 220))
            dr.line([(cx, cy + 8), (cx, cy + 28)], fill=(255, 255, 255, 180), width=2)

    # Fairy lights — more every level
    nlights = 8 + level * 3
    random.seed(level * 9973)
    for i in range(nlights):
        lx = int(w * (0.05 + 0.9 * (i / max(1, nlights - 1))))
        ly = int(h * 0.05 + 10 * math.sin(i * 1.1) + level)
        glow = (255, 245 - level, 200 + min(level * 4, 40), 255)
        _ellipse(dr, [lx - 5, ly - 5, lx + 5, ly + 5], fill=glow)

    # Ambient sparkles
    random.seed(level * 4049)
    for _ in range(15 + level * 5):
        sx = random.randint(20, w - 20)
        sy = random.randint(20, int(h * 0.55))
        _diamond(dr, float(sx), float(sy), float(3 + random.randint(0, 4)), (255, 255, 255,40 + level * 8))

    # Vignette (lighter for magical high levels)
    vig = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vg = ImageDraw.Draw(vig)
    depth = 35 - min(level, 10)
    for i in range(depth):
        a = int((22 - level * 0.4) * (i / float(depth)) ** 2)
        vg.rectangle([i, i, w - i, h - i], outline=(60, 40, 70, max(0, a)), width=1)
    im = Image.alpha_composite(im, vig)
    im = im.filter(ImageFilter.GaussianBlur(radius=0.35))
    return im


def draw_teddy_rich(size: int, pose: str) -> Image.Image:
    """Softer, more 'illustrated' plush — gift-ready."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx, cy = size // 2, int(size * 0.54)
    fur = (145, 118, 100, 255)
    fur_hi = (175, 150, 130, 120)
    fur_dark = (95, 72, 60, 255)
    bow = (235, 145, 175, 255)
    bow_hi = (255, 200, 220, 180)
    blush = (255, 175, 195, 110)

    _ellipse(dr, [cx - 110, cy + 125, cx + 110, cy + 158], fill=(55, 35, 45, 55))
    _ellipse(dr, [cx - 92, cy + 18, cx + 92, cy + 138], fill=fur, outline=fur_dark, width=4)
    _ellipse(dr, [cx - 78, cy + 28, cx + 78, cy + 120], fill=fur_hi)

    _ellipse(dr, [cx - 78, cy - 115, cx + 78, cy + 22], fill=fur, outline=fur_dark, width=4)
    _ellipse(dr, [cx - 55, cy - 95, cx + 55, cy + 5], fill=fur_hi)

    ear_y = -102
    ear_dy = 28 if pose == "sad" else 10
    _ellipse(dr, [cx - 98, cy + ear_y, cx - 40, cy + ear_y + 58 + ear_dy], fill=fur, outline=fur_dark, width=3)
    _ellipse(dr, [cx + 40, cy + ear_y, cx + 98, cy + ear_y + 58 + ear_dy], fill=fur, outline=fur_dark, width=3)
    _ellipse(dr, [cx - 88, cy + ear_y + 14, cx - 52, cy + ear_y + 46 + ear_dy], fill=(200, 155, 170, 255))
    _ellipse(dr, [cx + 52, cy + ear_y + 14, cx + 88, cy + ear_y + 46 + ear_dy], fill=(200, 155, 170, 255))

    _ellipse(dr, [cx - 42, cy - 12, cx + 42, cy + 40], fill=(210, 175, 160, 255), outline=fur_dark, width=2)

    if pose == "happy":
        dr.arc([cx - 58, cy - 52, cx - 20, cy - 20], 200, 340, fill=(35, 25, 22, 255), width=5)
        dr.arc([cx + 20, cy - 52, cx + 58, cy - 20], 200, 340, fill=(35, 25, 22, 255), width=5)
        _ellipse(dr, [cx - 58, cy - 2, cx - 28, cy + 22], fill=blush)
        _ellipse(dr, [cx + 28, cy - 2, cx + 58, cy + 22], fill=blush)
    elif pose == "sad":
        _ellipse(dr, [cx - 50, cy - 40, cx - 28, cy - 22], fill=(38, 30, 45, 255))
        _ellipse(dr, [cx + 28, cy - 40, cx + 50, cy - 22], fill=(38, 30, 45, 255))
        dr.line([cx + 62, cy + 8, cx + 95, cy + 38], fill=(220, 130, 160, 230), width=4)
        dr.line([cx + 95, cy + 8, cx + 62, cy + 38], fill=(220, 130, 160, 230), width=4)
    else:
        _ellipse(dr, [cx - 52, cy - 44, cx - 24, cy - 16], fill=(28, 20, 18, 255))
        _ellipse(dr, [cx + 24, cy - 44, cx + 52, cy - 16], fill=(28, 20, 18, 255))
        _ellipse(dr, [cx - 46, cy - 38, cx - 32, cy - 26], fill=(255, 255, 255, 220))
        _ellipse(dr, [cx + 32, cy - 38, cx + 46, cy - 26], fill=(255, 255, 255, 220))

    my = cy + 6
    dr.polygon([(cx, my - 10), (cx - 12, my + 8), (cx + 12, my + 8)], outline=(55, 35, 30, 255), width=3)
    dr.line([(cx, my + 8), (cx, my + 26)], fill=(55, 35, 30, 255), width=3)

    if pose == "happy":
        dr.arc([cx - 38, cy + 10, cx + 38, cy + 52], 200, 340, fill=(90, 50, 65, 255), width=4)
    elif pose == "sad":
        dr.arc([cx - 32, cy + 38, cx + 32, cy + 68], 20, 160, fill=(90, 50, 65, 255), width=4)
    else:
        dr.arc([cx - 34, cy + 20, cx + 34, cy + 55], 200, 340, fill=(90, 50, 65, 255), width=4)

    bx, by = cx + 62, cy - 88
    _ellipse(dr, [bx - 38, by - 20, bx - 4, by + 24], fill=bow, outline=(200, 90, 130, 255), width=2)
    _ellipse(dr, [bx + 4, by - 20, bx + 38, by + 24], fill=bow, outline=(200, 90, 130, 255), width=2)
    _ellipse(dr, [bx - 14, by - 10, bx + 14, by + 14], fill=(200, 90, 130, 255))
    _ellipse(dr, [bx - 25, by - 5, bx - 8, by + 10], fill=bow_hi)

    _ellipse(dr, [cx - 125, cy + 28, cx - 52, cy + 92], fill=fur, outline=fur_dark, width=3)
    _ellipse(dr, [cx + 52, cy + 28, cx + 125, cy + 92], fill=fur, outline=fur_dark, width=3)

    if pose == "interact":
        _ellipse(dr, [cx - 58, cy - 98, cx - 28, cy - 68], fill=blush)
        _ellipse(dr, [cx + 28, cy - 98, cx + 58, cy - 68], fill=blush)
        for hx, hy in [(-115, -138), (115, -132), (0, -162)]:
            hcx, hcy = cx + hx, cy + hy
            dr.polygon(
                [(hcx, hcy + 8), (hcx - 12, hcy - 4), (hcx, hcy - 14), (hcx + 12, hcy - 4)],
                fill=(255, 130, 175, 240),
                outline=(220, 80, 130, 255),
            )

    for sx, sy in [(-70, -150), (50, -165), (-15, -175)]:
        _diamond(dr, float(cx + sx), float(cy + sy), 8.0, (255, 255, 255, 200))

    im = im.filter(ImageFilter.GaussianBlur(radius=0.45))
    return im


def _blank_prop() -> Image.Image:
    return Image.new("RGBA", (PROP_SIZE, PROP_SIZE), (0, 0, 0, 0))


def draw_prop_for_id(pid: str) -> Image.Image:
    s = PROP_SIZE
    im = _blank_prop()
    dr = ImageDraw.Draw(im)
    cx, cy = s // 2, s // 2

    def rug(fill_col, outline_col):
        _ellipse(dr, [40, 100, s - 40, s - 30], fill=fill_col, outline=outline_col, width=4)

    if pid == "rug_woven":
        rug((240, 195, 215, 250), (220, 120, 150, 255))
    elif pid == "rug_starburst":
        rug((235, 210, 255, 250), (180, 100, 200, 255))
        for ang in range(0, 360, 20):
            rad = math.radians(ang)
            dr.line([(cx, cy + 40), (cx +120 * math.cos(rad), cy + 40 + 120 * math.sin(rad))], fill=(255, 255, 255, 90), width=2)
    elif pid == "rug_cloud":
        rug((230, 240, 255, 250), (150, 180, 220, 255))
        for ox in (-40, 0, 40):
            _ellipse(dr, [cx + ox - 35, cy + 20, cx + ox + 35, cy + 70], fill=(255, 255, 255, 200))
    elif pid.startswith("plant"):
        dr.rectangle([cx - 40, cy + 80, cx + 40, cy + 200], fill=(220, 130, 155, 255), outline=(160, 70, 95, 255), width=3)
        if pid == "plant_kawaii":
            dr.arc([cx - 25, cy + 95, cx + 25, cy + 125], 0, 180, fill=(255, 100, 130, 255), width=4)
        for i, ox in enumerate(range(-70, 80, 35)):
            _ellipse(dr, [cx + ox - 25, cy - 60 + i * 5, cx + ox + 35, cy + 40 + i * 5], fill=(80 + i * 15, 160 - i * 8, 90, 255), outline=(40, 90, 50, 255), width=2)
    elif pid.startswith("lamp"):
        dr.rectangle([cx - 12, cy - 20, cx + 12, cy + 180], fill=(120, 90, 70, 255))
        shade = (255, 200, 220, 255) if "rose" in pid else ((220, 240, 255, 255) if "crystal" in pid else (255, 255, 200, 255))
        dr.polygon([(cx - 90, cy - 30), (cx + 90, cy - 30), (cx + 70, cy + 40), (cx - 70, cy + 40)], fill=shade, outline=(160, 100, 130, 255), width=2)
        _ellipse(dr, [cx - 40, cy - 70, cx + 40, cy - 35], fill=(255, 250, 230, 140))
        if "firefly" in pid:
            for fx in range(-50, 60, 25):
                _ellipse(dr, [cx + fx, cy + 20, cx + fx + 8, cy + 28], fill=(255, 255, 120, 255))
    elif pid.startswith("frame"):
        dr.rectangle([60, 60, s - 60, s - 60], fill=(245, 190, 210, 255), outline=(180, 90, 120, 255), width=10)
        dr.rectangle([100, 100, s - 100, s - 100], fill=(255, 250, 252, 255))
        if "stars" in pid:
            for i in range(6):
                ang = i * math.tau / 6.0
                _diamond(dr, float(cx + 55 * math.cos(ang)), float(cy + 55 * math.sin(ang)), 12.0, (255, 220, 240, 255))
        elif "hearts" in pid:
            for hx in (-50, 0, 50):
                dr.polygon([(cx + hx, cy + 20), (cx + hx - 20, cy - 10), (cx + hx, cy - 30), (cx + hx + 20, cy - 10)], fill=(255, 150, 180, 255))
        else:
            for x0 in range(120, s - 120, 40):
                dr.line([(x0, 120), (x0, s - 120)], fill=(255, 200, 220, 200), width=6)
    elif pid.startswith("cushion"):
        if "unicorn" in pid:
            _ellipse(dr, [80, 120, s - 80, s - 40], fill=(240, 210, 255, 255), outline=(160, 100, 200, 255), width=3)
            dr.polygon([(cx, cy - 80), (cx - 30, cy - 40), (cx + 30, cy - 40)], fill=(255, 200, 230, 255))
        elif "macaron" in pid:
            for i, col in enumerate([(255, 200, 220), (220, 255, 220), (220, 220, 255)]):
                _ellipse(dr, [60 + i * 45, 140 + i * 12, 160 + i * 45, 220 + i * 12], fill=col + (255,), outline=(150, 120, 130, 255), width=2)
        else:
            _ellipse(dr, [70, 140, 200, 260], fill=(230, 170, 200, 255), outline=(180, 100, 140, 255), width=3)
            _ellipse(dr, [180, 120, 380, 240], fill=(200, 180, 240, 255), outline=(130, 100, 180, 255), width=3)
    elif pid == "clock_wall_sweet":
        _ellipse(dr, [cx - 100, cy - 100, cx + 100, cy + 100], fill=(255, 245, 235, 255), outline=(220, 160, 170, 255), width=6)
        dr.line([(cx, cy), (cx, cy - 60)], fill=(90, 60, 70, 255), width=4)
        dr.line([(cx, cy), (cx + 45, cy)], fill=(90, 60, 70, 255), width=3)
    elif pid == "mirror_bow":
        _ellipse(dr, [cx - 90, cy - 110, cx + 90, cy + 90], fill=(230, 245, 255, 255), outline=(255, 180, 200, 255), width=8)
        dr.polygon([(cx - 40, cy - 130), (cx + 40, cy - 130), (cx, cy - 90)], fill=(255, 160, 190, 255))
    elif pid == "yarn_basket":
        dr.pieslice([cx - 100, cy - 40, cx + 100, cy + 120], 0, 180, fill=(180, 120, 80, 255), outline=(100, 60, 40, 255), width=3)
        for i in range(12):
            ang = i * 0.5
            dr.line(
                [(cx + int(30 * math.cos(ang)), cy + int(30 * math.sin(ang))), (cx + int(50 * math.cos(ang)), cy + int(50 * math.sin(ang)))],
                fill=(255, 200, 220, 255),
                width=3,
            )
    elif pid == "tea_set_porcelain":
        for px, py in [(cx - 60, cy + 40), (cx, cy + 20), (cx + 60, cy + 40)]:
            _ellipse(dr, [px - 25, py - 30, px + 25, py + 30], fill=(255, 255, 255, 255), outline=(220, 200, 210, 255), width=2)
        dr.ellipse([cx - 80, cy + 50, cx + 80, cy + 90], fill=(255, 250, 245, 255), outline=(200, 170, 160, 255), width=3)
    elif pid == "cake_platter":
        dr.rectangle([cx - 90, cy + 60, cx + 90, cy + 80], fill=(230, 230, 240, 255))
        _ellipse(dr, [cx - 70, cy - 20, cx + 70, cy + 60], fill=(255, 230, 245, 255), outline=(240, 150, 180, 255), width=3)
        _ellipse(dr, [cx - 50, cy - 50, cx + 50, cy + 10], fill=(255, 120, 160, 255))
        for i in range(5):
            _ellipse(dr, [cx - 40 + i * 18, cy - 70, cx - 22 + i * 18, cy - 52], fill=(255, 255, 200, 255))
    elif pid == "music_box_bunny":
        dr.rounded_rectangle([cx - 100, cy - 40, cx + 100, cy + 80], radius=12, fill=(255, 225, 240, 255), outline=(200, 130, 170, 255), width=4)
        _ellipse(dr, [cx - 35, cy - 90, cx + 35, cy - 30], fill=(255, 245, 250, 255), outline=(200, 160, 180, 255), width=2)
        _ellipse(dr, [cx - 50, cy - 100, cx - 20, cy - 70], fill=(255, 245, 250, 255))
        _ellipse(dr, [cx + 20, cy - 100, cx + 50, cy - 70], fill=(255, 245, 250, 255))
    elif pid == "toy_train":
        for i, col in enumerate([(255, 100, 100), (100, 200, 255), (255, 220, 100)]):
            dr.rounded_rectangle([cx - 120 + i * 75, cy + 20, cx - 60 + i * 75, cy + 70], radius=6, fill=col + (255,), outline=(80, 60, 60, 255), width=2)
        dr.line([(cx - 130, cy + 85), (cx + 130, cy + 85)], fill=(80, 60, 50, 255), width=4)
    elif pid == "dollhouse_mini":
        dr.polygon([(cx, cy - 120), (cx - 100, cy - 20), (cx + 100, cy - 20)], fill=(255, 180, 190, 255), outline=(200, 100, 120, 255), width=3)
        dr.rectangle([cx - 90, cy - 20, cx + 90, cy + 100], fill=(255, 235, 220, 255), outline=(180, 120, 100, 255), width=3)
        dr.rectangle([cx - 25, cy + 10, cx + 25, cy + 70], fill=(200, 230, 255, 255), outline=(120, 140, 180, 255), width=2)
    elif pid == "bunting_shelf":
        dr.rectangle([40, cy + 40, s - 40, cy + 60], fill=(160, 110, 80, 255))
        for i in range(10):
            bx = 50 + i * 42
            col = [(255, 180, 200), (200, 220, 255), (255, 240, 200)][i % 3]
            dr.polygon([(bx, cy + 20), (bx + 22, cy + 20), (bx + 11, cy + 45)], fill=col + (255,))
    elif pid == "sparkle_mobile":
        dr.line([(cx, cy - 120), (cx, cy - 40)], fill=(200, 200, 220, 255), width=3)
        for ang in range(0, 360, 45):
            rad = math.radians(ang)
            sx = cx + int(80 * math.cos(rad))
            sy = cy + int(80 * math.sin(rad)) - 40
            _diamond(dr, float(sx), float(sy), 14.0, (255, 250, 200, 230))
    else:
        _ellipse(dr, [40, 40, s - 40, s - 40], fill=(255, 220, 235, 200), outline=(230, 150, 180, 255), width=3)

    return im


def _nudge_frames(base_path: Path, stem: str, n_frames: int) -> None:
    """Duplicate base PNG into _02.._n with tiny vertical offsets for idle loops."""
    if n_frames < 2:
        return
    im0 = Image.open(base_path).convert("RGBA")
    shifts = [2, -2, 1, -1, 3]
    for i in range(1, n_frames):
        dy = shifts[(i - 1) % len(shifts)]
        out = ImageChops.offset(im0, 0, dy)
        fn = f"char_penelope_{stem}_{i + 1:02d}.png"
        out.save(OUT / fn, "PNG", optimize=True)
        print("wrote", fn)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    IDLE_FRAMES = 3
    for mood in ("idle", "happy", "sad"):
        fn1 = f"char_penelope_{mood}_01.png"
        draw_teddy_rich(PET_SIZE, mood).save(OUT / fn1, "PNG", optimize=True)
        print("wrote", fn1)
        _nudge_frames(OUT / fn1, mood, IDLE_FRAMES)

    fn = "char_penelope_interact_01.png"
    draw_teddy_rich(PET_SIZE, "interact").save(OUT / fn, "PNG", optimize=True)
    print("wrote", fn)

    for lv in range(1, MAX_COTTAGE_LEVEL + 1):
        fn = f"bg_cottage_lvl{lv:02d}_day.png"
        draw_cottage_room(lv, 1280, 720).save(OUT / fn, "PNG", optimize=True)
        print("wrote", fn)

    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    for item in data.get("decor", []):
        pid = item["id"]
        fn = f"prop_{pid}_01.png"
        draw_prop_for_id(pid).save(OUT / fn, "PNG", optimize=True)
        print("wrote", fn)

    print("Done:", MAX_COTTAGE_LEVEL, "rooms + props. Run Godot --import.")


if __name__ == "__main__":
    main()
