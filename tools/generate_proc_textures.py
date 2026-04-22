"""
Procedural texture generator for PenelopeGame.
Pure PIL — no AI, no anime faces, always correct.
Generates 1024x1024 tileable textures for all room surfaces.
"""
import math, random, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

TEX_DIR = "/home/p/PenelopeGame/godot/textures/3d"
UI_DIR  = "/home/p/PenelopeGame/godot/textures/ui"
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(UI_DIR, exist_ok=True)

SIZE = 1024
rng = random.Random(42)  # fixed seed for reproducibility


# ── Helpers ──────────────────────────────────────────────────────────────────

def lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def noise_layer(img, amount=8):
    """Add subtle grain to break up flat fills."""
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            n = rng.randint(-amount, amount)
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, r + n)),
                         max(0, min(255, g + n)),
                         max(0, min(255, b + n)))
    return img


def soft_blur(img, r=1.2):
    return img.filter(ImageFilter.GaussianBlur(radius=r))


def tile_safe(img):
    """Make the texture tileable by blending edges."""
    w, h = img.size
    blend = int(w * 0.08)
    arr = img.copy()
    # Horizontal wrap
    for x in range(blend):
        t = x / blend
        for y in range(h):
            c1 = img.getpixel((x, y))
            c2 = img.getpixel((w - blend + x, y))
            arr.putpixel((x, y), lerp_color(c2, c1, t))
            arr.putpixel((w - blend + x, y), lerp_color(c1, c2, t))
    # Vertical wrap
    for y in range(blend):
        t = y / blend
        for x in range(w):
            c1 = arr.getpixel((x, y))
            c2 = arr.getpixel((x, h - blend + y))
            arr.putpixel((x, y), lerp_color(c2, c1, t))
            arr.putpixel((x, h - blend + y), lerp_color(c1, c2, t))
    return arr


# ── Texture generators ───────────────────────────────────────────────────────

def make_wood_floor(path):
    """Warm honey-oak hardwood planks — rich grain, knot details, varnish sheen."""
    img = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(img)

    plank_colors = [
        (192, 140, 78), (202, 152, 88), (180, 132, 72),
        (208, 158, 92), (186, 136, 76), (198, 145, 82),
        (175, 128, 68),
    ]

    y = 0
    plank_idx = 0
    while y < SIZE:
        ph = rng.randint(SIZE // 10, SIZE // 7)   # taller planks = more visible grain
        x = -(plank_idx % 3) * (SIZE // 6)        # 3-way stagger
        while x < SIZE:
            pw = rng.randint(SIZE // 6, SIZE // 3)
            col = plank_colors[(plank_idx + x // (SIZE // 6)) % len(plank_colors)]
            v = rng.randint(-16, 16)
            pc = (max(0, min(255, col[0] + v)),
                  max(0, min(255, col[1] + v)),
                  max(0, min(255, col[2] + v)))
            draw.rectangle([x, y, x + pw - 2, y + ph - 1], fill=pc)

            # ── Rich wood grain — more lines, more curve variation ──
            n_grain = rng.randint(5, 9)
            for gi in range(n_grain):
                t = (gi + 1) / (n_grain + 1)
                gy = y + int(ph * t) + rng.randint(-2, 2)
                # Grain gets darker toward edges of plank
                depth = 0.12 + 0.10 * abs(t - 0.5) * 2 + rng.random() * 0.06
                gc = lerp_color(pc, (65, 40, 15), depth)
                # Wavy lines with slight bend
                pts = []
                for xi in range(x, min(x + pw + 1, SIZE), 8):
                    wave = rng.randint(-3, 3)
                    pts.append((xi, gy + wave))
                if len(pts) >= 2:
                    draw.line(pts, fill=gc, width=1)

            # ── Occasional knot ──
            if rng.random() < 0.12:
                kx = x + rng.randint(pw // 5, pw * 4 // 5)
                ky = y + rng.randint(ph // 4, ph * 3 // 4)
                kr = rng.randint(5, 12)
                kc = lerp_color(pc, (55, 32, 10), 0.45)
                draw.ellipse([kx - kr, ky - kr // 2,
                               kx + kr, ky + kr // 2], fill=kc, outline=kc)
                # Ring around knot
                draw.ellipse([kx - kr - 3, ky - kr // 2 - 2,
                               kx + kr + 3, ky + kr // 2 + 2],
                              outline=lerp_color(pc, (80, 50, 20), 0.22))

            # ── Edge highlight — varnish sheen on leading edge ──
            sheen_c = lerp_color(pc, (255, 230, 180), 0.10)
            draw.line([(x, y), (x + pw - 2, y)], fill=sheen_c, width=1)

            x += pw
        # Plank gap — slightly recessed dark line
        draw.rectangle([0, y + ph - 1, SIZE - 1, y + ph], fill=(72, 48, 22))
        # Subtle bottom-of-plank shadow
        shadow_c = lerp_color((188, 138, 82), (55, 35, 12), 0.15)
        draw.rectangle([0, y + ph - 3, SIZE - 1, y + ph - 1], fill=shadow_c)
        y += ph
        plank_idx += 1

    img = soft_blur(img, 0.7)
    img = noise_layer(img, 8)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_wallpaper_dots(path, bg_color, dot_color, dot_size=6, spacing=36):
    """Cream/ivory wallpaper with tiny scattered dots — cozy cottagecore."""
    img = Image.new("RGB", (SIZE, SIZE), bg_color)
    draw = ImageDraw.Draw(img)

    # Place dots in a slightly irregular grid
    for gy in range(0, SIZE + spacing, spacing):
        for gx in range(0, SIZE + spacing, spacing):
            # Offset every other row
            ox = (spacing // 2) if (gy // spacing) % 2 else 0
            x = gx + ox + rng.randint(-4, 4)
            y = gy + rng.randint(-4, 4)
            r = dot_size + rng.randint(-1, 2)
            # Occasionally use a slightly different shape
            if rng.random() < 0.3:
                # Small flower (5 petals approximated)
                for angle in range(0, 360, 72):
                    rad = math.radians(angle)
                    px = int(x + math.cos(rad) * r * 0.7)
                    py = int(y + math.sin(rad) * r * 0.7)
                    draw.ellipse([px - r // 2, py - r // 2, px + r // 2, py + r // 2],
                                 fill=dot_color)
            else:
                draw.ellipse([x - r, y - r, x + r, y + r], fill=dot_color)

    img = soft_blur(img, 0.5)
    img = noise_layer(img, 5)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_botanical_wall(path, bg=(238, 229, 212), leaf=(145, 165, 120),
                        flower=(210, 150, 145), stem=(110, 130, 90)):
    """Cottagecore botanical wallpaper — delicate leaf sprigs + small flowers."""
    img = Image.new("RGB", (SIZE, SIZE), bg)
    draw = ImageDraw.Draw(img)

    spacing = 56
    for gy in range(0, SIZE + spacing, spacing):
        for gx in range(0, SIZE + spacing, spacing):
            # Offset every other column
            oy = (spacing // 2) if (gx // spacing) % 2 else 0
            cx = gx + oy + rng.randint(-6, 6)
            cy = gy + rng.randint(-6, 6)

            # ── Stem ──
            st_len = rng.randint(18, 28)
            st_ang = rng.uniform(-0.3, 0.3)
            ex = cx + int(math.cos(st_ang + math.pi * 0.5) * st_len)
            ey = cy - st_len
            stem_col = (stem[0] + rng.randint(-8, 8),
                        stem[1] + rng.randint(-6, 6),
                        stem[2] + rng.randint(-6, 6))
            draw.line([(cx, cy), (ex, ey)], fill=stem_col, width=1)

            # ── Leaf pairs along stem ──
            for li in range(rng.randint(2, 4)):
                t = (li + 1) / 5.0
                lx = int(cx + (ex - cx) * t)
                ly = int(cy + (ey - cy) * t)
                lsize = rng.randint(5, 11)
                for side in [-1, 1]:
                    la = st_ang + side * rng.uniform(0.6, 1.1)
                    l1x = lx + int(math.cos(la) * lsize)
                    l1y = ly + int(math.sin(la) * lsize)
                    l2x = lx + int(math.cos(la) * lsize * 0.4)
                    l2y = ly + int(math.sin(la) * lsize * 0.4)
                    lc = (leaf[0] + rng.randint(-12, 12),
                          leaf[1] + rng.randint(-10, 10),
                          leaf[2] + rng.randint(-8, 8))
                    draw.ellipse([l1x - lsize // 3, l1y - lsize // 4,
                                   l1x + lsize // 3, l1y + lsize // 4], fill=lc)
                    # Tiny leaf vein
                    draw.line([(l2x, l2y), (l1x, l1y)], fill=stem_col, width=1)

            # ── Flower at tip ──
            fc = (flower[0] + rng.randint(-15, 15),
                  flower[1] + rng.randint(-12, 12),
                  flower[2] + rng.randint(-10, 10))
            fr = rng.randint(4, 7)
            # 5 petals
            for angle_deg in range(0, 360, 72):
                pa = math.radians(angle_deg + rng.randint(-10, 10))
                px = ex + int(math.cos(pa) * fr * 0.8)
                py = ey + int(math.sin(pa) * fr * 0.8)
                draw.ellipse([px - fr // 2, py - fr // 2,
                               px + fr // 2, py + fr // 2], fill=fc)
            # Centre yellow dot
            yc = (220 + rng.randint(-10, 10), 195 + rng.randint(-8, 8), 100)
            draw.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=yc)

    img = soft_blur(img, 0.5)
    img = noise_layer(img, 5)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_felt_wall(path, base_color, weave=True):
    """Matte felt fabric texture — soft, fine fiber weave visible."""
    img = Image.new("RGB", (SIZE, SIZE), base_color)
    draw = ImageDraw.Draw(img)

    if weave:
        # Horizontal fiber lines (very subtle)
        for y in range(0, SIZE, 3):
            v = rng.randint(-6, 6)
            c = lerp_color(base_color, (255, 255, 255), 0.04 + rng.random() * 0.04)
            draw.line([(0, y), (SIZE, y + rng.randint(-1, 1))], fill=c, width=1)
        # Vertical fiber lines (even more subtle)
        for x in range(0, SIZE, 5):
            c = lerp_color(base_color, (0, 0, 0), 0.03 + rng.random() * 0.03)
            draw.line([(x, 0), (x + rng.randint(-1, 1), SIZE)], fill=c, width=1)

    img = soft_blur(img, 0.4)
    img = noise_layer(img, 7)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_ceiling_plaster(path):
    """Warm cream plaster ceiling — very subtle stippled texture."""
    base = (242, 236, 222)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Stipple: random tiny spots
    for _ in range(SIZE * SIZE // 80):
        x = rng.randint(0, SIZE - 1)
        y = rng.randint(0, SIZE - 1)
        r = rng.randint(0, 2)
        t = rng.random() * 0.08
        c = lerp_color(base, (180, 172, 155), t)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c)

    img = soft_blur(img, 0.6)
    img = noise_layer(img, 4)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_rug(path):
    """Round woven rug viewed from above — concentric rings."""
    img = Image.new("RGB", (SIZE, SIZE), (220, 200, 175))
    draw = ImageDraw.Draw(img)
    cx, cy = SIZE // 2, SIZE // 2

    ring_colors = [
        (220, 200, 175),  # cream
        (195, 145, 120),  # rose pink
        (138, 155, 120),  # dusty sage
        (196, 158, 100),  # warm amber
        (168, 148, 185),  # lavender
        (220, 200, 175),  # cream again
        (195, 145, 120),
        (138, 155, 120),
    ]
    max_r = SIZE // 2 - 10
    ring_width = max_r // len(ring_colors)

    for i, col in enumerate(reversed(ring_colors)):
        r = max_r - i * ring_width
        # Draw yarn texture suggestion — slightly wavy outer ring
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        # Fine yarn lines within ring
        if i > 0:
            for angle in range(0, 360, 6):
                rad = math.radians(angle)
                lx = int(cx + math.cos(rad) * (r + 2))
                ly = int(cy + math.sin(rad) * (r + 2))
                lc = lerp_color(col, (80, 60, 40), 0.12)
                draw.point((lx, ly), fill=lc)

    # Corner fill (outside circle) with base linen color
    # Already filled with base color from Image.new

    img = soft_blur(img, 0.7)
    img = noise_layer(img, 8)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_brick(path):
    """Cute pastel terracotta-rose cottage brick exterior."""
    img = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(img)

    # Mortar background (cream)
    img.paste((210, 195, 175), [0, 0, SIZE, SIZE])

    brick_h = SIZE // 12
    brick_w = SIZE // 5
    mortar = 4

    brick_colors = [
        (195, 140, 115), (205, 148, 122), (188, 132, 108),
        (198, 143, 118), (202, 146, 120),
    ]

    for row in range(14):
        y = row * brick_h
        offset = (brick_w // 2) if row % 2 else 0
        x = -offset
        while x < SIZE + brick_w:
            bw = brick_w + rng.randint(-8, 8)
            col = brick_colors[rng.randint(0, len(brick_colors) - 1)]
            v = rng.randint(-10, 10)
            bc = (max(0, min(255, col[0] + v)),
                  max(0, min(255, col[1] + v)),
                  max(0, min(255, col[2] + v)))
            draw.rectangle([x + mortar, y + mortar, x + bw - mortar, y + brick_h - mortar],
                           fill=bc)
            # Subtle highlight top edge
            hl = lerp_color(bc, (255, 255, 255), 0.15)
            draw.line([(x + mortar, y + mortar), (x + bw - mortar, y + mortar)], fill=hl)
            x += bw

    img = soft_blur(img, 0.6)
    img = noise_layer(img, 9)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_button_surface(path):
    """Surface covered in colorful decorative buttons — flat top-down view."""
    img = Image.new("RGB", (SIZE, SIZE), (235, 225, 210))
    draw = ImageDraw.Draw(img)

    button_colors = [
        (220, 160, 170), (160, 195, 220), (215, 195, 155),
        (175, 210, 175), (195, 170, 215), (240, 200, 160),
        (180, 180, 220), (215, 170, 165),
    ]

    for _ in range(120):
        x = rng.randint(20, SIZE - 20)
        y = rng.randint(20, SIZE - 20)
        r = rng.randint(12, 35)
        col = button_colors[rng.randint(0, len(button_colors) - 1)]
        # Button rim
        rim = lerp_color(col, (50, 40, 30), 0.25)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=rim)
        # Button face (slightly inset)
        ir = r - 3
        draw.ellipse([x - ir, y - ir, x + ir, y + ir], fill=col)
        # Highlight
        hl = lerp_color(col, (255, 255, 255), 0.35)
        draw.ellipse([x - ir // 2, y - ir - 2, x + ir // 2, y - ir + 4], fill=hl)
        # Button holes
        hole_col = lerp_color(col, (30, 25, 20), 0.5)
        hr = max(2, r // 5)
        draw.ellipse([x - hr * 2, y - hr, x - hr, y + hr], fill=hole_col)
        draw.ellipse([x + hr, y - hr, x + hr * 2, y + hr], fill=hole_col)

    img = soft_blur(img, 0.5)
    img = noise_layer(img, 5)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_curtain(path):
    """Flowing curtain fabric — warm cream blush pink sheer with folds."""
    base = (240, 225, 210)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Vertical fold lines (light and shadow)
    fold_w = SIZE // 8
    for i in range(9):
        x_center = i * fold_w + fold_w // 2
        # Shadow side
        for dx in range(fold_w // 2):
            t = math.sin(math.pi * dx / (fold_w // 2))
            shade = lerp_color(base, (180, 155, 140), t * 0.18)
            draw.line([(x_center - dx, 0), (x_center - dx + rng.randint(-3, 3), SIZE)],
                      fill=shade)
        # Highlight side
        for dx in range(fold_w // 2):
            t = math.sin(math.pi * dx / (fold_w // 2))
            hi = lerp_color(base, (255, 250, 245), t * 0.12)
            draw.line([(x_center + dx, 0), (x_center + dx + rng.randint(-2, 2), SIZE)],
                      fill=hi)

    # Subtle floral pattern hints
    for _ in range(80):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        r = rng.randint(2, 8)
        c = lerp_color(base, (200, 160, 155), 0.2 + rng.random() * 0.15)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c)

    img = soft_blur(img, 1.0)
    img = noise_layer(img, 5)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_yarn_bark(path):
    """Tree bark wrapped in colorful yarn strands."""
    base = (110, 88, 65)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Bark texture — vertical streaks
    for x in range(0, SIZE, 4):
        v = rng.randint(-15, 15)
        bc = (max(0, min(255, base[0] + v)),
              max(0, min(255, base[1] + v)),
              max(0, min(255, base[2] + v)))
        draw.line([(x, 0), (x + rng.randint(-3, 3), SIZE)], fill=bc, width=3)

    # Yarn strands — horizontal bands of color
    yarn_colors = [
        (215, 150, 160), (220, 205, 130), (130, 195, 200), (175, 145, 205),
        (215, 175, 130), (145, 200, 165),
    ]
    for _ in range(25):
        y = rng.randint(0, SIZE)
        col = yarn_colors[rng.randint(0, len(yarn_colors) - 1)]
        thickness = rng.randint(4, 14)
        # Slightly wavy line
        pts = []
        for x in range(0, SIZE + 10, 8):
            pts.append((x, y + rng.randint(-4, 4)))
        for i in range(len(pts) - 1):
            draw.line([pts[i], pts[i + 1]], fill=col, width=thickness)

    img = soft_blur(img, 0.8)
    img = noise_layer(img, 10)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_patchwork(path):
    """Patchwork quilt — squares of pastel fabrics with white thread seams."""
    img = Image.new("RGB", (SIZE, SIZE), (240, 235, 225))
    draw = ImageDraw.Draw(img)

    patch_colors = [
        (220, 175, 185), (185, 205, 215), (200, 220, 200),
        (225, 210, 185), (200, 190, 220), (215, 200, 175),
        (215, 185, 195), (190, 215, 205),
    ]
    patch_size = SIZE // 8

    for row in range(9):
        for col in range(9):
            x = col * patch_size
            y = row * patch_size
            c = patch_colors[(row * 8 + col) % len(patch_colors)]
            v = rng.randint(-12, 12)
            pc = (max(0, min(255, c[0] + v)),
                  max(0, min(255, c[1] + v)),
                  max(0, min(255, c[2] + v)))
            # Fill patch
            draw.rectangle([x + 2, y + 2, x + patch_size - 3, y + patch_size - 3],
                           fill=pc)
            # Small fabric texture (diagonal lines)
            for di in range(0, patch_size - 4, 8):
                lc = lerp_color(pc, (80, 60, 50), 0.08)
                draw.line([(x + 2 + di, y + 2), (x + 2, y + 2 + di)], fill=lc)
            # Seam thread lines (white)
            draw.line([(x, y), (x + patch_size, y)], fill=(255, 252, 248), width=2)
            draw.line([(x, y), (x, y + patch_size)], fill=(255, 252, 248), width=2)
            # Tiny cross stitch at corners
            for cx2, cy2 in [(x + patch_size // 2, y), (x, y + patch_size // 2)]:
                draw.line([(cx2 - 3, cy2 - 3), (cx2 + 3, cy2 + 3)],
                          fill=(200, 190, 180), width=1)
                draw.line([(cx2 + 3, cy2 - 3), (cx2 - 3, cy2 + 3)],
                          fill=(200, 190, 180), width=1)

    img = soft_blur(img, 0.5)
    img = noise_layer(img, 5)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_moonlit_wall(path):
    """Deep midnight blue felt with embossed moon and star pattern."""
    base = (32, 35, 72)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Felt texture
    for y in range(0, SIZE, 3):
        v = rng.randint(-4, 4)
        c = lerp_color(base, (60, 65, 115), 0.08 + rng.random() * 0.06)
        draw.line([(0, y), (SIZE, y + rng.randint(-1, 1))], fill=c, width=1)

    # Moon symbols (crescent suggestion)
    for _ in range(12):
        x = rng.randint(40, SIZE - 40)
        y = rng.randint(40, SIZE - 40)
        r = rng.randint(18, 32)
        c = (100, 108, 175)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c)
        # Cutout for crescent
        draw.ellipse([x, y - r + 4, x + r + 4, y + r - 4], fill=base)

    # Star dots
    for _ in range(200):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        r = rng.choice([1, 1, 1, 2, 3])
        c = (190, 200, 240) if r > 1 else (140, 148, 200)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c)

    img = soft_blur(img, 0.5)
    img = noise_layer(img, 6)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_moonlit_ground(path):
    """Moonlit meadow ground from above — silver-blue grass with moonflowers."""
    base = (45, 55, 80)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Short grass blades (upward strokes but it's top-down so horizontal tufts)
    for _ in range(SIZE * 3):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        c = lerp_color(base, (85, 105, 140), rng.random())
        l = rng.randint(3, 12)
        draw.line([(x, y), (x + rng.randint(-l, l), y + rng.randint(-l, l))], fill=c, width=1)

    # Moonflowers (white blooms)
    for _ in range(60):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        r = rng.randint(4, 10)
        for petal in range(6):
            angle = math.radians(petal * 60 + rng.randint(-10, 10))
            px2 = int(x + math.cos(angle) * r * 1.4)
            py2 = int(y + math.sin(angle) * r * 1.4)
            draw.ellipse([px2 - r // 2, py2 - r // 2, px2 + r // 2, py2 + r // 2],
                         fill=(210, 225, 240))
        # Center
        draw.ellipse([x - r // 3, y - r // 3, x + r // 3, y + r // 3],
                     fill=(240, 240, 200))

    # Dewdrops
    for _ in range(80):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(180, 200, 230, 200))

    img = soft_blur(img, 0.6)
    img = noise_layer(img, 8)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_threadfall_rock(path):
    """Fantasy cliffside rock with copper thread veins."""
    base = (95, 90, 85)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Rock texture — layered horizontal bands
    for y in range(0, SIZE, rng.randint(8, 20)):
        v = rng.randint(-20, 20)
        c = (max(0, min(255, base[0] + v)),
             max(0, min(255, base[1] + v)),
             max(0, min(255, base[2] + v)))
        h = rng.randint(6, 18)
        draw.rectangle([0, y, SIZE, y + h], fill=c)

    # Crack lines
    for _ in range(15):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        l = rng.randint(30, 120)
        pts = [(x, y)]
        cx2, cy2 = x, y
        for _ in range(l // 10):
            cx2 += rng.randint(-15, 15)
            cy2 += rng.randint(-15, 15)
            pts.append((cx2, cy2))
        draw.line(pts, fill=(60, 55, 50), width=2)

    # Copper thread veins (glowing orange seams)
    for _ in range(20):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        pts = [(x, y)]
        cx2, cy2 = x, y
        for _ in range(8):
            cx2 += rng.randint(-20, 20)
            cy2 += rng.randint(-20, 20)
            pts.append((cx2, cy2))
        draw.line(pts, fill=(195, 108, 42), width=3)
        draw.line(pts, fill=(240, 165, 65), width=1)

    img = soft_blur(img, 0.8)
    img = noise_layer(img, 12)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_wardrobe_wood(path):
    """Aged enchanted cedar with golden glowing magical seams."""
    base = (155, 115, 75)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Cedar plank boards (vertical)
    plank_w = SIZE // 6
    for i in range(7):
        x = i * plank_w
        v = rng.randint(-15, 15)
        c = (max(0, min(255, base[0] + v)),
             max(0, min(255, base[1] + v)),
             max(0, min(255, base[2] + v)))
        draw.rectangle([x, 0, x + plank_w - 3, SIZE], fill=c)
        # Wood grain
        for gi in range(4):
            gx = x + plank_w // 4 * gi + rng.randint(-3, 3)
            gc = lerp_color(c, (80, 50, 25), 0.18)
            draw.line([(gx, 0), (gx + rng.randint(-8, 8), SIZE)], fill=gc, width=1)
        # Seam (dark)
        draw.rectangle([x + plank_w - 3, 0, x + plank_w - 1, SIZE], fill=(75, 52, 30))
        # Golden magical glow in seam
        draw.rectangle([x + plank_w - 2, 0, x + plank_w - 2, SIZE], fill=(220, 185, 75))

    img = soft_blur(img, 0.7)
    img = noise_layer(img, 8)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_felt_ground_green(path):
    """Lush green felt ground with tiny white flowers."""
    base = (72, 115, 72)
    img = Image.new("RGB", (SIZE, SIZE), base)
    draw = ImageDraw.Draw(img)

    # Felt weave
    for y in range(0, SIZE, 3):
        v = rng.randint(-8, 8)
        c = lerp_color(base, (50, 90, 50), rng.random() * 0.3)
        draw.line([(0, y), (SIZE, y + rng.randint(-1, 1))], fill=c, width=1)
    for x in range(0, SIZE, 5):
        c = lerp_color(base, (40, 80, 40), rng.random() * 0.2)
        draw.line([(x, 0), (x + rng.randint(-1, 1), SIZE)], fill=c, width=1)

    # Tiny white flowers
    for _ in range(120):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        r = rng.randint(3, 7)
        for p in range(5):
            angle = math.radians(p * 72 + rng.randint(-8, 8))
            px2 = int(x + math.cos(angle) * r * 1.3)
            py2 = int(y + math.sin(angle) * r * 1.3)
            draw.ellipse([px2 - r // 2, py2 - r // 2, px2 + r // 2, py2 + r // 2],
                         fill=(240, 242, 235))
        draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(240, 220, 130))

    img = soft_blur(img, 0.5)
    img = noise_layer(img, 7)
    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


def make_sewing_metal(path):
    """Brushed steel/silver surface with needle scratch lines — workshop walls."""
    img = Image.new("RGB", (SIZE, SIZE), (185, 188, 195))
    px = img.load()
    draw = ImageDraw.Draw(img)

    # Base: slightly varying grey tones for brushed metal look
    for y in range(SIZE):
        base = 178 + int(14 * math.sin(y * 0.031))
        for x in range(SIZE):
            v = base + rng.randint(-6, 6)
            img.putpixel((x, y), (v, v + 2, v + 5))

    # Horizontal brush scratches (very fine, many)
    for _ in range(900):
        y = rng.randint(0, SIZE - 1)
        x0 = rng.randint(0, SIZE // 2)
        length = rng.randint(40, 280)
        bright = rng.choice([-12, -8, 8, 14])
        for dx in range(length):
            xp = (x0 + dx) % SIZE
            r, g, b = img.getpixel((xp, y))
            img.putpixel((xp, y), (
                max(0, min(255, r + bright)),
                max(0, min(255, g + bright)),
                max(0, min(255, b + bright)),
            ))

    # Scattered needle silhouettes — thin silver lines at angles
    for _ in range(18):
        x0 = rng.randint(50, SIZE - 50)
        y0 = rng.randint(50, SIZE - 50)
        length = rng.randint(90, 200)
        angle = rng.choice([math.pi * 0.08, math.pi * 0.15, math.pi * 0.92])
        x1 = int(x0 + math.cos(angle) * length)
        y1 = int(y0 + math.sin(angle) * length)
        draw.line([(x0, y0), (x1, y1)], fill=(220, 222, 228), width=2)
        draw.line([(x0 - 1, y0), (x1 - 1, y1)], fill=(155, 158, 165), width=1)

    # Small rivet dots
    for _ in range(24):
        rx = rng.randint(30, SIZE - 30)
        ry = rng.randint(30, SIZE - 30)
        draw.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=(160, 162, 170))
        draw.ellipse([rx - 3, ry - 3, rx + 3, ry + 3], fill=(210, 212, 220))
        draw.ellipse([rx - 1, ry - 2, rx + 1, ry - 1], fill=(235, 238, 244))

    img = tile_safe(img)
    img.save(path)
    print(f"  ✓ {os.path.basename(path)}")


# ── Run all ──────────────────────────────────────────────────────────────────

print("Generating procedural textures...")

make_wood_floor(f"{TEX_DIR}/tex_wood_floor_warm.png")

# Wallpapers — botanical for warm, sage/lavender felt for others
make_botanical_wall(
    f"{TEX_DIR}/tex_felt_wall_warm.png",
    bg=(238, 229, 212),
    leaf=(148, 170, 118),
    flower=(212, 148, 148),
    stem=(108, 132, 88),
)
make_felt_wall(
    f"{TEX_DIR}/tex_felt_wall_sage.png",
    base_color=(138, 158, 128),
)
make_felt_wall(
    f"{TEX_DIR}/tex_felt_wall_lavender.png",
    base_color=(168, 155, 195),
)

make_ceiling_plaster(f"{TEX_DIR}/tex_ceiling_plaster.png")
make_rug(f"{TEX_DIR}/tex_rug_woven.png")
make_felt_ground_green(f"{TEX_DIR}/tex_felt_ground_green.png")
make_brick(f"{TEX_DIR}/tex_brick_exterior.png")
make_button_surface(f"{TEX_DIR}/tex_button_surface.png")
make_curtain(f"{TEX_DIR}/tex_fabric_curtain.png")
make_yarn_bark(f"{TEX_DIR}/tex_yarn_bark.png")
make_patchwork(f"{TEX_DIR}/tex_patchwork_fabric.png")
make_moonlit_wall(f"{TEX_DIR}/tex_moonlit_wall.png")
make_moonlit_ground(f"{TEX_DIR}/tex_moonlit_meadow_ground.png")
make_patchwork(f"{TEX_DIR}/tex_forgotten_wall_patchwork.png")
make_threadfall_rock(f"{TEX_DIR}/tex_threadfall_rock.png")
make_wardrobe_wood(f"{TEX_DIR}/tex_forgotten_wardrobe_wood.png")
make_sewing_metal(f"{TEX_DIR}/tex_sewing_metal.png")

print("\nDone! All textures are face-free and properly tileable.")
