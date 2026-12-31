# -*- coding: utf-8 -*-
"""Generate all textures for the Yueji reading-room editable 3D model.
All textures are generated procedurally (PIL + numpy); no external images except
a crop of the in-scene heart logo from the source video reference frame.
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'tex')
os.makedirs(OUT, exist_ok=True)
rng = random.Random(20261222)
FONT_DIR = r'C:\Windows\Fonts'


def save(arr, name, mode=None):
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, mode)
    im.save(os.path.join(OUT, name))
    print('wrote', name, im.size)


def tile_noise(h, w, scale, octaves=3, seed=0, persistence=0.5):
    """Simple tileable value-noise via bilinear-upsampled random grids."""
    rs = np.random.RandomState(seed)
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        gh = max(2, int(scale * (2 ** o)))
        gw = gh
        g = rs.rand(gh, gw).astype(np.float32)
        # tileable bilinear upsample
        ys = np.linspace(0, gh, h, endpoint=False)
        xs = np.linspace(0, gw, w, endpoint=False)
        y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
        fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
        y1 = (y0 + 1) % gh; x1 = (x0 + 1) % gw
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]
        c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= persistence
    return out / tot


# ---------------------------------------------------------------- floor wood
def make_floor():
    S = 2048
    TILE_M = 2.4
    NPL = 14                      # planks across (0.17 m each)
    pw = S // NPL
    xs = np.arange(S)
    ys = np.arange(S)
    X, Y = np.meshgrid(xs, ys)
    plank = X // pw
    local_u = (X % pw) / pw
    img = np.zeros((S, S, 3), dtype=np.float32)
    rs = np.random.RandomState(7)
    # low frequency warped grain field
    n1 = tile_noise(S, S, 6, 3, seed=11)
    n2 = tile_noise(S, S, 24, 2, seed=12)
    n3 = tile_noise(S, S, 96, 2, seed=13)
    for p in range(NPL):
        m = (plank == p)
        # per plank base hue
        v = rs.uniform(-1, 1)
        base = np.array([178 + v * 4.5, 136 + v * 3.5, 96 + v * 3.0], dtype=np.float32)
        # grain: long streaks along Y (v) modulated across U
        phase = rs.uniform(0, 6.28)
        freq = rs.uniform(26, 44)
        drift = (n1[:, :] * 2.2)
        streak = np.sin((Y * 2 * math.pi * freq / S) + drift * 6 + phase)
        streak += 0.5 * np.sin((Y * 2 * math.pi * freq * 2.3 / S) + drift * 9 + phase * 2)
        streak = (streak / 1.5) * 0.5 + 0.5
        fine = 0.5 + 0.5 * np.sin((X * 2 * math.pi * 3.1 / S) + n2 * 10 + phase)
        grain = 0.55 * streak + 0.25 * fine + 0.2 * n3
        shade = 0.86 + 0.24 * grain
        # subtle plank edge darkening + gaps
        gap = np.minimum(local_u, 1 - local_u)
        edge = np.clip(gap / 0.045, 0, 1)
        edge = edge * edge * (3 - 2 * edge)
        gapdark = 0.80 + 0.20 * edge
        col = base[None, None, :] * shade[..., None] * gapdark[..., None]
        img[m] = col[m]
    # butt joints: stagger ~ every 1.35m (1150 px) per plank
    rs2 = np.random.RandomState(21)
    for p in range(NPL):
        off = rs2.uniform(0, 1100)
        for k in range(3):
            yj = int((off + k * 1150) % S)
            for yy in range(yj - 2, yj + 3):
                yy %= S
                x0 = p * pw; x1 = (p + 1) * pw
                img[yy, x0:x1, :] *= 0.66
    # large scale variation (planks in a room darken slightly near walls)
    img *= (0.96 + 0.06 * n1[..., None] * 0.5 + 0.03 * n2[..., None] * 0.3)
    save(img, 'floor_wood.png')


# ---------------------------------------------------------------- oak veneer
def make_oak():
    S = 1024
    n1 = tile_noise(S, S, 4, 3, seed=31)
    n2 = tile_noise(S, S, 14, 2, seed=32)
    Y, X = np.mgrid[0:S, 0:S].astype(np.float32)
    # long wavy vertical grain lines
    grain = np.zeros((S, S), dtype=np.float32)
    for i in range(6):
        f = 5 + i * 4 + i * i
        ph = i * 1.7
        wob = np.sin(X * 2 * math.pi * (2 + i * 0.6) / S + i * 1.3) * 1.8 + n1 * 4.0
        grain += np.sin(Y * 2 * math.pi * f / S + wob + ph) / (1 + i * 0.55)
    grain = grain / 2.8 * 0.5 + 0.5
    # fine pores stretched along the grain
    pore = tile_noise(S, S, 90, 1, seed=33)
    pore = np.repeat(pore[:, ::8], 8, axis=1)
    val = 0.90 + 0.095 * (grain - 0.5) + 0.03 * (pore - 0.5) + 0.025 * (n2 - 0.5)
    base = np.array([200, 164, 118], dtype=np.float32)
    img = base[None, None, :] * val[..., None]
    # a few faint darker cathedral streaks
    streak = np.clip((tile_noise(S, S, 160, 1, seed=34) - 0.6) * 5, 0, 1)
    img *= (1 - 0.07 * streak[..., None])
    save(img, 'oak.png')


# ---------------------------------------------------------------- wall paint
def make_wall():
    S = 1024
    n1 = tile_noise(S, S, 4, 3, seed=41)
    n2 = tile_noise(S, S, 64, 2, seed=42)
    val = 0.97 + 0.05 * (n1 - 0.5) + 0.02 * (n2 - 0.5)
    base = np.array([246, 242, 234], dtype=np.float32)
    img = base[None, None, :] * val[..., None]
    save(img, 'wall.png')


# ---------------------------------------------------------------- fabric weave
def make_fabric():
    S = 512
    Y, X = np.mgrid[0:S, 0:S].astype(np.float32)
    weave = (np.sin(X * 2 * math.pi / 8) * np.sin(Y * 2 * math.pi / 8)) * 0.5 + 0.5
    weave = 0.5 + (weave - 0.5) * 0.9
    fuzz = tile_noise(S, S, 64, 2, seed=51)
    h = np.clip(weave * 0.7 + fuzz * 0.3, 0, 1)
    save(np.stack([h, h, h], -1) * 255, 'fabric_weave.png')


# ---------------------------------------------------------------- book spines
def make_books():
    palette = [
        (38, 52, 84), (140, 44, 40), (58, 96, 72), (206, 176, 96), (36, 92, 100),
        (236, 228, 210), (52, 48, 46), (200, 118, 60), (112, 60, 110), (86, 110, 140),
        (170, 190, 160), (222, 210, 180), (88, 36, 48), (48, 74, 110), (214, 198, 150),
        (120, 128, 70), (196, 70, 52), (70, 110, 126), (232, 218, 190), (96, 56, 40),
    ]
    base_font = os.path.join(FONT_DIR, 'msyhbd.ttc')
    for i, c in enumerate(palette):
        W, H = 128, 512
        im = Image.new('RGB', (W, H), c)
        d = ImageDraw.Draw(im)
        # subtle vertical gradient / cloth texture
        for y in range(H):
            k = 0.92 + 0.12 * math.sin(y / 40.0 + i)
            d.line([(0, y), (W, y)], fill=tuple(int(min(255, ch * k)) for ch in c))
        # spine bands
        dark = tuple(int(ch * 0.62) for ch in c)
        light = tuple(min(255, int(ch * 1.35 + 20)) for ch in c)
        d.rectangle([0, 0, W, 18], fill=dark)
        d.rectangle([0, H - 18, W, H], fill=dark)
        d.rectangle([10, 26, W - 10, 31], fill=light)
        d.rectangle([10, H - 46, W - 10, H - 41], fill=light)
        # vertical "title" glyphs
        try:
            f = ImageFont.truetype(base_font, 40)
            chars = '悦读时光心灵之旅生活美学静心'[i % 8: i % 8 + 4]
            for k, ch in enumerate(chars):
                yy = 90 + k * 62
                d.text((W // 2 - 20, yy), ch, font=f, fill=light)
        except Exception:
            pass
        # small label block
        d.rectangle([26, H - 96, W - 26, H - 60], fill=light)
        im.save(os.path.join(OUT, f'book_{i:02d}.png'))
    print('wrote books x', len(palette))


# ---------------------------------------------------------------- leaf sprites
def leaf_shape(draw, cx, cy, length, width, angle, color, rib=None, alpha=255):
    pts = []
    for t in np.linspace(0, 1, 14):
        w = math.sin(math.pi * t) ** 0.8 * width
        pts.append((t * length, w))
    for t in np.linspace(1, 0, 14):
        w = -math.sin(math.pi * t) ** 0.8 * width
        pts.append((t * length, w))
    ca, sa = math.cos(angle), math.sin(angle)
    poly = [(cx + px * ca - py * sa, cy + px * sa + py * ca) for px, py in pts]
    draw.polygon(poly, fill=color + (alpha,) if len(color) == 3 else color)
    if rib:
        p0 = (cx, cy); p1 = (cx + length * ca, cy + length * sa)
        draw.line([p0, p1], fill=rib, width=2)


def make_leaves():
    # compound leaf cluster (several leaves fanning out from a stem)
    S = 512
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rs = random.Random(77)
    # stem
    d.line([(S // 2, S - 10), (S // 2 - 10, S // 2 + 40), (S // 2 - 30, S // 2 - 10)], fill=(86, 108, 58, 255), width=5)
    for k in range(11):
        ang = -math.pi * 0.95 + k * (math.pi * 0.9 / 10) + rs.uniform(-0.12, 0.12)
        ln = rs.uniform(150, 215)
        wd = rs.uniform(26, 38)
        g = rs.randint(60, 105)
        col = (int(52 + rs.randint(0, 26)), g + 26, int(34 + rs.randint(0, 22)))
        ox = S // 2 - 12 + math.sin(ang) * 40
        oy = S // 2 + 20 + rs.uniform(-30, 40)
        leaf_shape(d, ox, oy, ln, wd, ang, col, rib=(int(col[0] * 0.72), int(col[1] * 0.76), int(col[2] * 0.7), 255))
    # soften
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    # boost alpha edge slightly
    im.save(os.path.join(OUT, 'leaf_cluster.png'))

    # single leaf (for grasses / ferns)
    im2 = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(im2)
    leaf_shape(d2, 20, 128, 215, 44, 0, (70, 124, 54), rib=(112, 150, 78, 255))
    im2 = im2.filter(ImageFilter.GaussianBlur(0.5))
    im2.save(os.path.join(OUT, 'leaf_single.png'))

    # fern frond
    im3 = Image.new('RGBA', (256, 512), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(im3)
    d3.line([(128, 505), (128, 20)], fill=(80, 120, 56, 255), width=5)
    for k in range(16):
        yy = 480 - k * 28
        ln = 70 * math.sin(math.pi * (k + 1) / 18) + 14
        for s in (-1, 1):
            leaf_shape(d3, 128, yy, ln, 10, (-0.75 if s > 0 else math.pi + 0.75), (62 + k * 2, 116 + k, 50))
    d3.line([(128, 505), (128, 20)], fill=(86, 128, 60, 255), width=5)
    im3 = im3.filter(ImageFilter.GaussianBlur(0.5))
    im3.save(os.path.join(OUT, 'leaf_fern.png'))


# ---------------------------------------------------------------- outside view
def make_outside():
    W, H = 1280, 960
    n1 = tile_noise(H, W, 6, 4, seed=61)
    n2 = tile_noise(H, W, 24, 3, seed=62)
    ys = np.linspace(0, 1, H)[:, None]
    # sky: soft overcast-blue gradient
    top = np.array([128, 168, 214], dtype=np.float32)
    hor = np.array([224, 232, 236], dtype=np.float32)
    t = np.clip(ys / 0.62, 0, 1) ** 0.8
    sky = top[None, None, :] * (1 - t[..., None]) + hor[None, None, :] * t[..., None]
    sky = sky * (0.92 + 0.12 * (n1[..., None] - 0.5))
    img = sky
    # soft clouds
    cl = np.clip((tile_noise(H, W, 5, 4, seed=63) - 0.52) * 4.5, 0, 1) * np.clip(1 - np.abs(ys - 0.38) * 3.6, 0, 1)
    img = img * (1 - 0.55 * cl[..., None]) + np.array([247, 248, 249], dtype=np.float32) * 0.55 * cl[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # distant building (light beige facade with blue windows)
    bx0, by0, bx1, by1 = 560, 250, 1200, 800
    facade = (216, 208, 196)
    d.rectangle([bx0, by0, bx1, by1], fill=facade)
    d.rectangle([bx0, by0, bx1, by0 + 26], fill=(196, 188, 176))
    # window grid
    for row in range(7):
        for col in range(10):
            wx = bx0 + 40 + col * 76
            wy = by0 + 60 + row * 68
            d.rectangle([wx, wy, wx + 50, wy + 44], fill=(132, 166, 196))
            d.rectangle([wx, wy, wx + 50, wy + 12], fill=(170, 196, 214))
            d.line([(wx + 25, wy), (wx + 25, wy + 44)], fill=(208, 202, 190), width=3)
            d.line([(wx, wy + 22), (wx + 50, wy + 22)], fill=(208, 202, 190), width=3)
    # a second, farther wing
    d.rectangle([1120, 330, 1280, 800], fill=(204, 199, 190))
    for row in range(6):
        for col in range(2):
            wx = 1140 + col * 84
            wy = 380 + row * 70
            d.rectangle([wx, wy, wx + 54, wy + 44], fill=(146, 176, 200))
            d.line([(wx + 27, wy), (wx + 27, wy + 44)], fill=(210, 204, 192), width=3)
    # ground / trees strip
    d.rectangle([0, 790, W, H], fill=(104, 132, 86))
    for k in range(40):
        rx = random.Random(100 + k).randint(-30, W + 30)
        ry = random.Random(200 + k).randint(770, 830)
        rr = random.Random(300 + k).randint(34, 75)
        g = random.Random(400 + k).randint(96, 140)
        d.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=(int(g * 0.72), g, int(g * 0.6)))
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    a = np.array(im).astype(np.float32) * 0.86 + np.array([236, 241, 245], dtype=np.float32) * 0.14
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.save(os.path.join(OUT, 'outside.png'))
    print('wrote outside.png')


# ---------------------------------------------------------------- logo + signs
def make_logo():
    """Purple heart emblem with a white stylised 悦, drawn procedurally."""
    S = 512
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # heart silhouette made of two lobes + a rounded bottom, slightly tapered
    pts = []
    for k in range(240):
        t = k / 240.0 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((S / 2 + x * 12.2, S / 2 - y * 12.2 + 18))
    d.polygon(pts, fill=(96, 36, 116, 255))
    # gradient overlay: lighter top-left
    grad = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for yy in range(S):
        a = int(70 * (1 - yy / S))
        gd.line([(0, yy), (S, yy)], fill=(190, 120, 220, a))
    grad = Image.composite(grad, Image.new('RGBA', (S, S), (0, 0, 0, 0)), im.split()[3])
    im = Image.alpha_composite(im, grad)
    d = ImageDraw.Draw(im)
    # white 悦 glyph, slightly rotated
    try:
        f = ImageFont.truetype(os.path.join(FONT_DIR, 'msyhbd.ttc'), 230)
        ch = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        cd = ImageDraw.Draw(ch)
        bb = cd.textbbox((0, 0), '悦', font=f)
        cd.text(((S - (bb[2] - bb[0])) / 2 - bb[0] + 4, (S - (bb[3] - bb[1])) / 2 - bb[1] + 26), '悦', font=f, fill=(255, 255, 255, 255))
        ch = ch.rotate(-8, resample=Image.BICUBIC, center=(S / 2, S / 2))
        im = Image.alpha_composite(im, ch)
    except Exception as e:
        print('logo font fail', e)
    im.save(os.path.join(OUT, 'logo.png'))
    print('wrote logo.png')


def make_signs():
    # framed calligraphy sign: 每一天都值得被爱
    W, H = 1024, 256
    im = Image.new('RGB', (W, H), (240, 232, 214))
    d = ImageDraw.Draw(im)
    # paper grain
    arr = np.array(im).astype(np.float32)
    n = tile_noise(H, W, 8, 3, seed=71)
    arr *= (0.94 + 0.12 * n[..., None])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 14, W - 14, H - 14], outline=(150, 120, 80), width=4)
    try:
        f = ImageFont.truetype(os.path.join(FONT_DIR, 'simkai.ttf'), 116)
        txt = '每一天都值得被爱'
        bb = d.textbbox((0, 0), txt, font=f)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1] - 6), txt, font=f, fill=(72, 50, 36))
    except Exception as e:
        print('sign font fail', e)
    im.save(os.path.join(OUT, 'sign_reading.png'))
    print('wrote sign_reading.png')


if __name__ == '__main__':
    make_floor()
    make_oak()
    make_wall()
    make_fabric()
    make_books()
    make_leaves()
    make_outside()
    make_logo()
    make_signs()
    print('DONE')
