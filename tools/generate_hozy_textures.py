"""
Generate export-safe Hozy texture variants for authored Blender assets.

These textures are simple local derivations of the repo's base fabric and wood
maps so Blender can export direct image-backed glTF materials without relying
on node graphs that may collapse during export.

Run:
  python3 /home/p/PenelopeGame/tools/generate_hozy_textures.py
"""

from __future__ import annotations

import os
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter


ROOT = Path("/home/p/PenelopeGame")
ASSET_DIR = ROOT / "threejs" / "assets"
OUT_DIR = ASSET_DIR / "generated"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def hex_rgb(value: int) -> tuple[int, int, int]:
    return ((value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF)


def multiply_tint(base_name: str, out_name: str, color_hex: int, contrast: float = 1.0, brightness: float = 1.0) -> None:
    src = Image.open(ASSET_DIR / base_name).convert("RGBA")
    if contrast != 1.0:
        src = ImageEnhance.Contrast(src).enhance(contrast)
    if brightness != 1.0:
        src = ImageEnhance.Brightness(src).enhance(brightness)
    tint = Image.new("RGBA", src.size, (*hex_rgb(color_hex), 255))
    out = ImageChops.multiply(src, tint)
    out.save(OUT_DIR / out_name)


def make_soft_wood(name: str, base_hex: int, grain_hex: int, accent_hex: int) -> None:
    size = 1024
    base = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(base, "RGBA")
    grain = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grain, "RGBA")
    for x in range(size):
        wave = math.sin(x / 36.0) * 4.0 + math.sin(x / 93.0) * 2.0
        alpha = int(10 + 8 * (0.5 + 0.5 * math.sin(x / 23.0)))
        tone = (
            min(255, hex_rgb(grain_hex)[0] + int(5 * math.sin(x / 63.0))),
            min(255, hex_rgb(grain_hex)[1] + int(4 * math.sin(x / 49.0))),
            min(255, hex_rgb(grain_hex)[2] + int(3 * math.sin(x / 57.0))),
            alpha,
        )
        gdraw.line((x + wave, 0, x - wave, size), fill=tone, width=1)
    for i in range(6):
        cx = int((i + 0.4) * size / 8.0)
        cy = int(((i * 151) % 700) + 120)
        knot = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        kdraw = ImageDraw.Draw(knot, "RGBA")
        for ring in range(5):
            inset = ring * 8
            kdraw.ellipse(
                (cx - 48 + inset, cy - 18 + inset // 2, cx + 48 - inset, cy + 18 - inset // 2),
                outline=(*hex_rgb(accent_hex), 10 - ring * 2),
                width=1,
            )
        knot = knot.filter(ImageFilter.GaussianBlur(3))
        grain = Image.alpha_composite(grain, knot)
    base = Image.alpha_composite(base, grain.filter(ImageFilter.GaussianBlur(1.0)))
    glow = Image.new("RGBA", (size, size), (*hex_rgb(accent_hex), 8))
    base = Image.blend(base, glow, 0.025)
    base.save(OUT_DIR / name)


def make_painted_panel(name: str, base_hex: int, accent_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(0, size, 8):
        alpha = 5 + ((y // 8) % 4)
        draw.line((0, y, size, y), fill=(255, 255, 255, alpha), width=1)
    for x in range(0, size, 26):
        alpha = 2 + ((x // 26) % 4)
        draw.line((x, 0, x, size), fill=(*hex_rgb(accent_hex), alpha), width=1)
    undergrain = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    udraw = ImageDraw.Draw(undergrain, "RGBA")
    for x in range(size):
        alpha = 3 + int(3 * (0.5 + 0.5 * math.sin(x / 41.0)))
        udraw.line((x, 0, x, size), fill=(*hex_rgb(accent_hex), alpha), width=1)
    img = Image.alpha_composite(img, undergrain.filter(ImageFilter.GaussianBlur(1.4)))
    img.save(OUT_DIR / name)


def make_soft_quilt(name: str, base_hex: int, stitch_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    cell = 112
    for y in range(-cell, size + cell, cell):
        draw.line((0, y, size, y + size), fill=(*hex_rgb(stitch_hex), 50), width=4)
        draw.line((0, y + size, size, y), fill=(*hex_rgb(stitch_hex), 50), width=4)
    puff = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(puff, "RGBA")
    for y in range(0, size + cell, cell):
        for x in range(0, size + cell, cell):
            pdraw.ellipse((x - 30, y - 30, x + cell - 82, y + cell - 82), fill=(255, 255, 255, 10))
    img = Image.alpha_composite(img, puff.filter(ImageFilter.GaussianBlur(10)))
    img.save(OUT_DIR / name)


def make_sheer(name: str, base_hex: int, stripe_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 160))
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, size, 44):
        alpha = 34 if (x // 44) % 2 == 0 else 20
        draw.rectangle([x, 0, x + 18, size], fill=(*hex_rgb(stripe_hex), alpha))
    for y in range(0, size, 96):
        draw.line((0, y, size, y), fill=(255, 255, 255, 14), width=2)
    img.save(OUT_DIR / name)


def make_bow_print(name: str, base_hex: int, accent_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    spacing = 170
    for oy in range(58, size, spacing):
        for ox in range(56, size, spacing):
            draw.ellipse((ox + 36, oy + 48, ox + 64, oy + 76), fill=(*hex_rgb(accent_hex), 190))
            draw.polygon([(ox, oy + 62), (ox + 38, oy + 40), (ox + 42, oy + 84)], fill=(*hex_rgb(accent_hex), 185))
            draw.polygon([(ox + 100, oy + 62), (ox + 60, oy + 40), (ox + 58, oy + 84)], fill=(*hex_rgb(accent_hex), 185))
            draw.ellipse((ox + 18, oy + 22, ox + 24, oy + 28), fill=(255, 255, 255, 40))
    img.save(OUT_DIR / name)


def make_wallpaper(name: str, base_hex: int, stripe_hex: int, motif_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel = 174
    for x in range(0, size + panel, panel):
        draw.rectangle((x, 0, x + 4, size), fill=(*hex_rgb(stripe_hex), 8))
        draw.rectangle((x + 12, 0, x + 13, size), fill=(255, 255, 255, 7))
        draw.rectangle((x + 66, 0, x + 67, size), fill=(*hex_rgb(stripe_hex), 3))
    for y in range(0, size, 32):
        draw.line((0, y, size, y), fill=(255, 255, 255, 2), width=1)
    for oy in range(112, size, 196):
        for ox in range(panel // 2, size, panel):
            draw.ellipse((ox - 2, oy - 2, ox + 2, oy + 2), fill=(*hex_rgb(motif_hex), 10))
            draw.line((ox, oy - 8, ox, oy + 8), fill=(*hex_rgb(motif_hex), 5), width=1)
            draw.line((ox - 8, oy, ox + 8, oy), fill=(*hex_rgb(motif_hex), 5), width=1)
    glaze = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    gdraw = ImageDraw.Draw(glaze, "RGBA")
    for y in range(0, size, 44):
        gdraw.rectangle((0, y, size, y + 10), fill=(255, 255, 255, 2))
    img = Image.alpha_composite(img, glaze.filter(ImageFilter.GaussianBlur(0.8)))
    img = img.filter(ImageFilter.GaussianBlur(0.25))
    img.save(OUT_DIR / name)


def make_wallpaper_rose_lattice(name: str, base_hex: int, stripe_hex: int, rose_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel = 176
    for x in range(0, size + panel, panel):
        draw.rectangle((x, 0, x + 4, size), fill=(*hex_rgb(stripe_hex), 8))
        draw.rectangle((x + panel - 10, 0, x + panel - 7, size), fill=(*hex_rgb(stripe_hex), 8))
    for x in range(-120, size + 120, 180):
        draw.line((x, 0, x + 180, size), fill=(*hex_rgb(stripe_hex), 6), width=1)
        draw.line((x + 180, 0, x, size), fill=(*hex_rgb(stripe_hex), 6), width=1)
    for oy in range(104, size, 176):
        for ox in range(88, size, 176):
            draw.ellipse((ox - 6, oy - 6, ox + 6, oy + 6), fill=(*hex_rgb(rose_hex), 14))
            draw.ellipse((ox - 16, oy - 16, ox + 16, oy + 16), outline=(*hex_rgb(rose_hex), 8), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.24))
    img.save(OUT_DIR / name)


def make_wallpaper_moonlace(name: str, base_hex: int, stripe_hex: int, star_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel = 176
    for x in range(0, size, panel):
        draw.rectangle((x, 0, x + 4, size), fill=(*hex_rgb(stripe_hex), 8))
        draw.rectangle((x + 16, 0, x + 18, size), fill=(255, 255, 255, 7))
    for oy in range(112, size, 184):
        for ox in range(panel // 2, size, panel):
            draw.arc((ox - 10, oy - 10, ox + 10, oy + 10), start=48, end=318, fill=(*hex_rgb(star_hex), 12), width=1)
            for px, py in ((0, -16), (14, 8), (-14, 10)):
                draw.ellipse((ox + px - 2, oy + py - 2, ox + px + 2, oy + py + 2), fill=(*hex_rgb(star_hex), 12))
    img = img.filter(ImageFilter.GaussianBlur(0.2))
    img.save(OUT_DIR / name)


def make_wallpaper_royal_stripe(name: str, base_hex: int, stripe_hex: int, accent_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel = 176
    for x in range(0, size, panel):
        draw.rectangle((x, 0, x + 6, size), fill=(*hex_rgb(stripe_hex), 12))
        draw.rectangle((x + 14, 0, x + 16, size), fill=(255, 255, 255, 8))
        draw.rectangle((x + 54, 0, x + 56, size), fill=(*hex_rgb(accent_hex), 6))
        draw.rectangle((x + 118, 0, x + 119, size), fill=(255, 255, 255, 5))
    for oy in range(126, size, 192):
        for ox in range(panel // 2, size, panel):
            draw.rounded_rectangle((ox - 16, oy - 6, ox + 16, oy + 6), radius=6, outline=(*hex_rgb(accent_hex), 9), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.14))
    img.save(OUT_DIR / name)


def make_wallpaper_blossom_panel(name: str, base_hex: int, panel_hex: int, blossom_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel_w = 180
    for x in range(0, size, panel_w):
        draw.rectangle((x, 0, x + 4, size), fill=(*hex_rgb(panel_hex), 16))
        draw.rectangle((x + 10, 0, x + 12, size), fill=(255, 255, 255, 7))
        draw.rectangle((x + panel_w - 8, 0, x + panel_w - 4, size), fill=(*hex_rgb(panel_hex), 11))
        draw.rectangle((x + panel_w - 16, 0, x + panel_w - 14, size), fill=(255, 255, 255, 6))
    for oy in range(126, size, 224):
        for ox in range(panel_w // 2, size, panel_w):
            draw.line((ox - 18, oy + 18, ox - 2, oy - 4), fill=(*hex_rgb(panel_hex), 9), width=1)
            draw.line((ox + 18, oy + 18, ox + 2, oy - 4), fill=(*hex_rgb(panel_hex), 9), width=1)
            for px, py in ((-11, 2), (-4, -5), (4, -5), (11, 2)):
                draw.ellipse((ox + px - 4, oy + py - 6, ox + px + 4, oy + py + 6), fill=(*hex_rgb(blossom_hex), 10))
            draw.ellipse((ox - 3, oy - 3, ox + 3, oy + 3), fill=(255, 247, 240, 16))
    satin = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    sdraw = ImageDraw.Draw(satin, "RGBA")
    for y in range(0, size, 26):
        sdraw.line((0, y, size, y), fill=(255, 255, 255, 2), width=1)
    img = Image.alpha_composite(img, satin.filter(ImageFilter.GaussianBlur(0.9)))
    img = img.filter(ImageFilter.GaussianBlur(0.18))
    img.save(OUT_DIR / name)


def make_wallpaper_crown_bloom(name: str, base_hex: int, stripe_hex: int, crown_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, size, 148):
        draw.rectangle((x, 0, x + 5, size), fill=(*hex_rgb(stripe_hex), 10))
        draw.rectangle((x + 20, 0, x + 22, size), fill=(255, 255, 255, 8))
    for oy in range(118, size, 192):
        for ox in range(84, size, 148):
            draw.polygon(
                [(ox - 14, oy + 8), (ox - 6, oy - 10), (ox, oy + 2), (ox + 7, oy - 14), (ox + 14, oy + 8)],
                outline=(*hex_rgb(crown_hex), 11),
                fill=None,
            )
            draw.ellipse((ox - 4, oy + 12, ox + 4, oy + 20), fill=(*hex_rgb(crown_hex), 12))
            for petal in range(4):
                ang = petal * (math.pi / 2.0) + math.pi / 4.0
                px = ox + math.cos(ang) * 24
                py = oy + 16 + math.sin(ang) * 24
                draw.ellipse((px - 5, py - 10, px + 5, py + 10), fill=(*hex_rgb(crown_hex), 7))
    img = img.filter(ImageFilter.GaussianBlur(0.2))
    img.save(OUT_DIR / name)


def make_wallpaper_pearl_stripe(name: str, base_hex: int, stripe_hex: int, pearl_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel = 184
    for x in range(0, size, panel):
        draw.rectangle((x, 0, x + 4, size), fill=(*hex_rgb(stripe_hex), 8))
        draw.rectangle((x + 14, 0, x + 15, size), fill=(255, 255, 255, 8))
        draw.rectangle((x + 64, 0, x + 65, size), fill=(*hex_rgb(stripe_hex), 2))
    for oy in range(128, size, 230):
        for ox in range(panel // 2, size, panel):
            draw.ellipse((ox - 2, oy - 2, ox + 2, oy + 2), fill=(*hex_rgb(pearl_hex), 9))
            draw.ellipse((ox - 7, oy - 7, ox + 7, oy + 7), outline=(255, 255, 255, 5), width=1)
    satin = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    sdraw = ImageDraw.Draw(satin, "RGBA")
    for y in range(0, size, 42):
        sdraw.rectangle((0, y, size, y + 8), fill=(255, 255, 255, 2))
    img = Image.alpha_composite(img, satin.filter(ImageFilter.GaussianBlur(0.8)))
    img = img.filter(ImageFilter.GaussianBlur(0.12))
    img.save(OUT_DIR / name)


def make_wallpaper_bow_parlor(name: str, base_hex: int, stripe_hex: int, bow_hex: int) -> None:
    size = 1024
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    panel = 188
    for x in range(0, size, panel):
        draw.rectangle((x, 0, x + 4, size), fill=(*hex_rgb(stripe_hex), 7))
        draw.rectangle((x + 12, 0, x + 13, size), fill=(255, 255, 255, 6))
    for oy in range(136, size, 236):
        for ox in range(panel // 2, size, panel):
            draw.ellipse((ox - 6, oy - 4, ox - 1, oy + 4), fill=(*hex_rgb(bow_hex), 7))
            draw.ellipse((ox + 1, oy - 4, ox + 6, oy + 4), fill=(*hex_rgb(bow_hex), 7))
            draw.rectangle((ox - 1, oy - 3, ox + 1, oy + 3), fill=(*hex_rgb(bow_hex), 9))
            draw.line((ox, oy + 3, ox - 4, oy + 10), fill=(*hex_rgb(bow_hex), 5), width=1)
            draw.line((ox, oy + 3, ox + 4, oy + 10), fill=(*hex_rgb(bow_hex), 5), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.14))
    img.save(OUT_DIR / name)


def make_floor_planks(name: str, base_hex: int, seam_hex: int, highlight_hex: int) -> None:
    width, height = 2048, 1024
    img = Image.new("RGBA", (width, height), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    plank_heights = [168, 182, 174, 190, 164, 146]
    y = 0
    plank_index = 0
    while y < height:
        plank_h = plank_heights[plank_index % len(plank_heights)]
        draw.rectangle((0, y, width, min(height, y + plank_h)), fill=(*hex_rgb(base_hex), 255))
        for x in range(width):
            alpha = 11 + int(7 * (0.5 + 0.5 * math.sin((x + y) / 61.0)))
            draw.line((x, y, x, min(height, y + plank_h)), fill=(*hex_rgb(seam_hex), alpha), width=1)
        draw.line((0, y, width, y), fill=(*hex_rgb(seam_hex), 36), width=3)
        draw.line((0, min(height - 1, y + plank_h - 1), width, min(height - 1, y + plank_h - 1)), fill=(*hex_rgb(highlight_hex), 14), width=1)
        plank_index += 1
        y += plank_h
    img = img.filter(ImageFilter.GaussianBlur(0.25))
    img.save(OUT_DIR / name)


def make_rug_medallion(name: str, base_hex: int, medallion_hex: int, border_hex: int) -> None:
    size = 2048
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((96, 132, size - 96, size - 132), radius=136, outline=(*hex_rgb(border_hex), 92), width=18)
    draw.rounded_rectangle((146, 182, size - 146, size - 182), radius=118, outline=(255, 247, 238, 68), width=7)
    draw.rounded_rectangle((220, 252, size - 220, size - 252), radius=92, outline=(*hex_rgb(border_hex), 12), width=2)
    center = size // 2
    draw.rounded_rectangle((348, 356, size - 348, size - 356), radius=64, fill=(255, 231, 238, 14))
    for rx, ry, alpha, width in ((336, 212, 60, 10), (232, 148, 42, 7), (126, 82, 24, 4)):
        draw.ellipse((center - rx, center - ry, center + rx, center + ry), outline=(*hex_rgb(medallion_hex), alpha), width=width)
    draw.ellipse((center - 88, center - 60, center + 88, center + 60), fill=(*hex_rgb(medallion_hex), 12))
    corner_offsets = ((324, 332), (size - 324, 332), (324, size - 332), (size - 324, size - 332))
    for ox, oy in corner_offsets:
        draw.arc((ox - 44, oy - 44, ox + 44, oy + 44), start=42, end=318, fill=(*hex_rgb(border_hex), 16), width=3)
        draw.ellipse((ox - 5, oy - 5, ox + 5, oy + 5), fill=(255, 248, 236, 14))
    weave = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    wdraw = ImageDraw.Draw(weave, "RGBA")
    for y in range(0, size, 18):
        alpha = 8 if (y // 14) % 2 == 0 else 4
        wdraw.line((0, y, size, y), fill=(255, 245, 235, alpha), width=1)
    for x in range(0, size, 22):
        alpha = 6 if (x // 18) % 2 == 0 else 3
        wdraw.line((x, 0, x, size), fill=(*hex_rgb(border_hex), alpha), width=1)
    nap = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    ndraw = ImageDraw.Draw(nap, "RGBA")
    for y in range(0, size, 86):
        ndraw.rectangle((0, y, size, y + 24), fill=(255, 244, 234, 6))
    img = Image.alpha_composite(img, weave.filter(ImageFilter.GaussianBlur(0.6)))
    img = Image.alpha_composite(img, nap.filter(ImageFilter.GaussianBlur(4.2)))
    img = img.filter(ImageFilter.GaussianBlur(0.28))
    img.save(OUT_DIR / name)


def make_rug_velvet_oval(name: str, base_hex: int, field_hex: int, border_hex: int) -> None:
    size = 2048
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((88, 120, size - 88, size - 120), radius=148, fill=(*hex_rgb(base_hex), 255), outline=(*hex_rgb(border_hex), 110), width=20)
    draw.rounded_rectangle((146, 176, size - 146, size - 176), radius=124, outline=(255, 244, 238, 54), width=6)
    draw.ellipse((260, 290, size - 260, size - 290), fill=(*hex_rgb(field_hex), 245), outline=(*hex_rgb(border_hex), 34), width=6)
    draw.ellipse((390, 420, size - 390, size - 420), outline=(255, 232, 241, 54), width=7)
    sheen = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(sheen, "RGBA")
    for y in range(0, size, 44):
        sdraw.rectangle((0, y, size, y + 14), fill=(255, 232, 241, 4))
    img = Image.alpha_composite(img, sheen.filter(ImageFilter.GaussianBlur(6.0)))
    img = img.filter(ImageFilter.GaussianBlur(0.22))
    img.save(OUT_DIR / name)


def make_rug_pearl_lattice(name: str, base_hex: int, lattice_hex: int, border_hex: int) -> None:
    size = 2048
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((90, 124, size - 90, size - 124), radius=142, outline=(*hex_rgb(border_hex), 96), width=18)
    draw.rounded_rectangle((150, 184, size - 150, size - 184), radius=122, outline=(255, 248, 244, 68), width=7)
    for x in range(-size, size * 2, 206):
        draw.line((x, 0, x + size, size), fill=(*hex_rgb(lattice_hex), 14), width=3)
        draw.line((x, size, x + size, 0), fill=(*hex_rgb(lattice_hex), 14), width=3)
    for oy in range(184, size, 256):
        for ox in range(186, size, 256):
            draw.ellipse((ox - 7, oy - 7, ox + 7, oy + 7), fill=(255, 249, 246, 14))
            draw.ellipse((ox - 17, oy - 17, ox + 17, oy + 17), outline=(*hex_rgb(lattice_hex), 10), width=2)
    img = img.filter(ImageFilter.GaussianBlur(0.2))
    img.save(OUT_DIR / name)


def make_rug_princess_parlor(name: str, base_hex: int, field_hex: int, accent_hex: int) -> None:
    size = 2048
    img = Image.new("RGBA", (size, size), (*hex_rgb(base_hex), 255))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((82, 114, size - 82, size - 114), radius=152, outline=(*hex_rgb(accent_hex), 112), width=22)
    draw.rounded_rectangle((142, 174, size - 142, size - 174), radius=126, outline=(255, 243, 238, 76), width=8)
    draw.rounded_rectangle((238, 268, size - 238, size - 268), radius=98, fill=(*hex_rgb(field_hex), 245), outline=(*hex_rgb(accent_hex), 40), width=7)
    center = size // 2
    for rx, ry, alpha, width in ((370, 240, 44, 10), (262, 164, 34, 7), (150, 92, 20, 4)):
        draw.ellipse((center - rx, center - ry, center + rx, center + ry), outline=(*hex_rgb(accent_hex), alpha), width=width)
    for ox, oy in ((326, 330), (size - 326, 330), (326, size - 330), (size - 326, size - 330)):
        draw.arc((ox - 56, oy - 56, ox + 56, oy + 56), start=44, end=316, fill=(*hex_rgb(accent_hex), 26), width=4)
        draw.ellipse((ox - 6, oy - 6, ox + 6, oy + 6), fill=(255, 244, 240, 18))
    satin = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    sdraw = ImageDraw.Draw(satin, "RGBA")
    for y in range(0, size, 72):
        sdraw.rectangle((0, y, size, y + 18), fill=(255, 236, 243, 5))
    img = Image.alpha_composite(img, satin.filter(ImageFilter.GaussianBlur(5.4)))
    img = img.filter(ImageFilter.GaussianBlur(0.26))
    img.save(OUT_DIR / name)


def main() -> None:
    multiply_tint("plush_fabric_hd.png", "plush_bear.png", 0xD89A62, contrast=1.05)
    multiply_tint("plush_fabric_hd.png", "plush_bunny.png", 0xF8DFEE, brightness=1.05)
    multiply_tint("plush_fabric_hd.png", "plush_cat.png", 0xD5C7F0)
    multiply_tint("plush_fabric_hd.png", "plush_fox.png", 0xE9A05E, contrast=1.06)
    multiply_tint("plush_fabric_hd.png", "plush_dragon.png", 0xA7DCCB, contrast=1.08)
    multiply_tint("plush_fabric_hd.png", "plush_unicorn.png", 0xFFF2FB, brightness=1.08)
    multiply_tint("plush_fabric_hd.png", "plush_belly_cream.png", 0xFFF1E6, brightness=1.08)
    make_soft_wood("wood_dark.png", 0x6A3F29, 0x4C2818, 0x9B6A47)
    make_soft_wood("wood_mid.png", 0xA56F4A, 0x7A4B31, 0xC48A61)
    make_soft_wood("wood_cream.png", 0xE8D5C4, 0xD0B3A0, 0xF5ECE3)
    make_painted_panel("painted_blush.png", 0xF4D9E0, 0xD7AEB9)
    make_painted_panel("painted_cream.png", 0xF8F0E8, 0xD9C9BA)
    make_sheer("sheer_pink.png", 0xFFD6EA, 0xFFEFF8)
    make_bow_print("bow_print.png", 0xF6D7E7, 0xF08AB6)
    make_soft_quilt("quilt_soft_pink.png", 0xF4D3DE, 0xD89EB0)
    make_wallpaper("wallpaper_princess.png", 0xFBF3EC, 0xE4D5C9, 0xC89EB1)
    make_wallpaper_rose_lattice("wallpaper_rose_lattice.png", 0xFAF0E8, 0xE7D2C8, 0xD9A3B3)
    make_wallpaper_moonlace("wallpaper_moonlace.png", 0xF5F0EA, 0xDCCFC4, 0xC9B0CF)
    make_wallpaper_royal_stripe("wallpaper_royal_stripe.png", 0xF8EFE7, 0xE1D2C6, 0xCFAE97)
    make_wallpaper_blossom_panel("wallpaper_blossom_panel.png", 0xFBF3EC, 0xDFCCBF, 0xD3A7B5)
    make_wallpaper_crown_bloom("wallpaper_crown_bloom.png", 0xF8EDE7, 0xE2CFC1, 0xD7B18D)
    make_wallpaper_pearl_stripe("wallpaper_pearl_stripe.png", 0xFBF4EE, 0xE2D4C8, 0xE6D7DB)
    make_wallpaper_bow_parlor("wallpaper_bow_parlor.png", 0xFAF0EA, 0xE7D5CA, 0xD4A2B2)
    make_floor_planks("floor_planks.png", 0xBF946E, 0x9B7559, 0xE4C5A8)
    make_rug_medallion("rug_medallion.png", 0xC27A91, 0xF8E5EC, 0xE4D2AA)
    make_rug_medallion("rug_starter_woven.png", 0xE9D8E0, 0xF9EEF2, 0xBCA0AD)
    make_rug_medallion("rug_rose_medallion.png", 0xD59AAE, 0xFFF1F5, 0xCDB79A)
    make_rug_velvet_oval("rug_velvet_oval.png", 0x644055, 0x7D566D, 0x2E1A26)
    make_rug_pearl_lattice("rug_pearl_lattice.png", 0xF6EEF2, 0xD8C3CF, 0x927F8A)
    make_rug_princess_parlor("rug_princess_parlor.png", 0x775063, 0xFAE6EE, 0xA66B83)
    print(f"[OK] Generated Hozy textures in {OUT_DIR}")


if __name__ == "__main__":
    main()
