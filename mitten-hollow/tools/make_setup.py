#!/usr/bin/env python3
"""Knits the pictures of the installer: tools/setup/side.bmp (164 x 314, first and last page) and tools/setup/head.bmp (150 x 57, the other pages).
The same stitches, mittens and dusk as the icon: see make_icon.py. needs: numpy pillow"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import make_icon as K
OUT = os.path.join(K.R, 'tools', 'setup'); S = 4      # drawn four times as large


def band(cols, rows):
    """A border as on the title: roses on cream between rows of red."""
    m = np.full((rows, cols), 2); a = (rows - 13) // 2; m[a:a + 13] = 1; m[a - 1, ::2] = 1; m[a + 13, 1::2] = 1
    for i in range(cols // 14 + 2):
        x = 6 + i * 14
        for y in range(-4, 5):
            for d in range(-4, 5):
                far, near = max(abs(d), abs(y)), min(abs(d), abs(y))
                if 1 <= near <= 2 and 1 <= far - near <= 2 and x + d < cols: m[a + 6 + y, x + d] = 2
        for d in (-1, 0, 1):
            if x + 7 + d < cols: m[a + 6, x + 7 + d] = 2
            if x + 7 < cols: m[a + 6 + d, x + 7] = 2
    return m


def dusk(w, h, u):
    q = np.linspace(0, 1, h)[:, None]; stops = np.array([(58, 44, 116), (128, 80, 156), (218, 136, 168), (255, 194, 146)]) / 255; s = np.clip(q * 1.02, 0, 1) * 3; i = np.clip(s.astype(int), 0, 2); f = s - i; f = f * f * (3 - 2 * f)
    a = Image.fromarray((np.repeat((stops[i[:, 0]] * (1 - f) + stops[i[:, 0] + 1] * f)[:, None], w, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(a); rng = np.random.default_rng(7)
    for _ in range(w * h // (u * u * 150)):
        x, y = int(rng.integers(0, w // u)) * u, int(rng.integers(0, h // u)) * u; d.rectangle((x, y, x + u - 1, y + u - 1), fill=(255, 246, 250))
    return a


def hang(bg, x, y, tall, tilt, flip):
    m = K.big(); w = K.wool(m, tall / (m.shape[0] * K.RH), 3); w = w.transpose(Image.FLIP_TOP_BOTTOM); w = w.transpose(Image.FLIP_LEFT_RIGHT) if flip else w      # by the cuff, fingers down
    w = w.rotate(tilt, expand=True, resample=Image.BICUBIC); a = w.getchannel('A'); at = (x - w.width // 2, y); edge = Image.new('L', bg.size); edge.paste(a, at)
    bg.paste((34, 16, 52), (0, 0), edge.filter(ImageFilter.GaussianBlur(7)).point(lambda p: int(p * 0.55))); bg.paste((44, 20, 56), (0, 0), edge.filter(ImageFilter.MaxFilter(7))); bg.paste(w, at, w)


def side():
    W, H, u = 164 * S, 314 * S, 2 * S; bg = dusk(W, H, u); d = ImageDraw.Draw(bg); rng = np.random.default_rng(3)
    for far, col, snow, base in ((1.0, (92, 70, 132), (150, 120, 170), 206), (1.5, (46, 58, 88), (214, 206, 232), 222)): # pines, further and nearer
        for x in range(-6, 172, int(17 * far)):
            n = int(rng.integers(6, 10)); cx = x + int(rng.integers(-3, 4))
            for k in range(n):
                w = int((1 + k * 0.9) * 2 * far) // 2 * 2; y = base - (n - k) * int(4 * far); d.rectangle(((cx - w) * S, y * S, (cx + w) * S - 1, (y + int(4 * far)) * S - 1), fill=col)
                if (k + x) % 3 == 0: d.rectangle(((cx - w) * S, y * S, (cx - w // 3) * S - 1, (y + 2) * S - 1), fill=snow)
            d.rectangle(((cx - 10 * far) * S, base * S, (cx + 10 * far) * S, H), fill=(232, 226, 244))
    for x in range(0, W, u): y = (218 + int(3 * np.sin(x / W * 6)) // 2 * 2) * S; d.rectangle((x, y, x + u - 1, H), fill=(238, 233, 248))
    line = [(x, (40 + 9 * (1 - (x / W * 2 - 1) ** 2)) * S) for x in range(0, W + u, u)]; d.line(line, fill=(52, 30, 58), width=S + 2)
    hang(bg, 50 * S, 44 * S, 118 * S, -5, False); hang(bg, 114 * S, 45 * S, 118 * S, 6, True)
    for x in (42, 60, 104, 122): d.rectangle((x * S, 40 * S, (x + 3) * S, 54 * S), fill=(214, 170, 118), outline=(84, 54, 60), width=S // 2)
    f = ImageFont.truetype(os.path.join(K.R, 'fonts', 'Jersey15.ttf'), 46 * S)
    for i, t in enumerate(('Mitten', 'Hollow')): d.text((82 * S, (188 + i * 34) * S), t, font=f, fill=(250, 240, 219), anchor='mm', stroke_width=3 * S, stroke_fill=(60, 26, 62))
    knit = K.wool(band(28, 17), 6.0 * S, 3).convert('RGB').crop((3 * S, 8 * S, 167 * S, 76 * S)); bg.paste(knit, (0, 250 * S)); d.rectangle((0, 249 * S, W, 250 * S), fill=(60, 26, 62))
    return bg.resize((164, 314), Image.LANCZOS)


def head():
    W, H = 150 * S, 57 * S; bg = Image.new('RGB', (W, H), (178, 52, 54)); bg.paste(K.wool(band(42, 21), 3.75 * S, 3).convert('RGB').crop((3 * S, 4 * S, 153 * S, 61 * S)), (0, 0)); d = ImageDraw.Draw(bg); d.rectangle((0, H - 2 * S, W, H), fill=(60, 26, 62)); return bg.resize((150, 57), Image.LANCZOS)


if __name__ == '__main__':
    for n, im in (('side', side()), ('head', head())): im.convert('RGB').save(os.path.join(OUT, n + '.bmp'))
