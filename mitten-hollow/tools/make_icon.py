#!/usr/bin/env python3
"""Knits icon.png and icon.ico: one of the mittens from the title, held up against the evening sky. needs: numpy pillow
Big sizes show every stitch. Small ones get a simpler chart with fewer, larger stitches, the smallest are set by hand, pixel by pixel."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CREAM, RED, WINE = (250, 240, 219), (178, 52, 54), (126, 32, 44)
RH, SLOPE = 0.82, 0.62      # the same stitch as in shaders/knit.gdshader


def rose(m, cx, cy, a, v):
    for y in range(-2 * a, 2 * a + 1):
        for x in range(-2 * a, 2 * a + 1):
            far, near = max(abs(x), abs(y)), min(abs(x), abs(y))
            if 1 <= near <= a and 1 <= far - near <= a: m[cy + y, cx + x] = v


def big():
    """The chart of the title's mitten (scripts/knit.gd), fingers up. 1 wool, 2 pattern, 3 stripes in the cuff"""
    m = np.zeros((41, 25), int)
    for y in range(41):
        half = 7 if y < 10 else (8 if y < 32 else 8 - (y - 32))
        if half < 0: continue
        m[y, 9 - half:9 + half + 1] = 3 if y in (2, 3, 6, 7) else 1
    for y in range(13, 29): m[y, (17 if y < 21 else 19):17 + min(y - 12, 5) - max(0, y - 27) + 1] = 1
    m[11, 1:18:2] = 2; m[12, 1:18] = 2; rose(m, 9, 21, 3, 2)
    for x, y in ((9, 30), (9, 32), (8, 31), (10, 31), (9, 35), (2, 14), (16, 14), (2, 28), (16, 28)): m[y, x] = 2
    for y in range(18, 27, 2): m[y, 20 if y < 21 else 21] = 2
    return m[::-1]


def middle():
    m = np.zeros((26, 17), int)
    for y in range(26):
        half = 5 if y < 6 else (6 if y < 20 else 6 - (y - 19))
        m[y, 6 - half:6 + half + 1] = 3 if y in (2, 3) else 1
    for y in range(8, 18): m[y, (12 if y < 13 else 13):12 + min(y - 7, 4) - max(0, y - 16) + 1] = 1
    m[7, 0:13:2] = 2; rose(m, 6, 13, 2, 2); m[20, 6] = m[22, 6] = 2
    return m[::-1]


def wool(m, sw, ss=4):
    """A knitted piece as a picture: every cell of the chart is one V of twisted thread."""
    H, W = m.shape; rh = sw * RH; h, w = int((H + 1) * rh * ss), int(W * sw * ss); Y, X = np.mgrid[0:h, 0:w] / ss
    u = X / sw; fx = u % 1 - 0.5; hx = abs(fx) * 2; v = Y / rh - (1 - hx) * SLOPE; row = np.floor(v).astype(int); t = v - row
    ok = (row >= 0) & (row < H); c = m[np.clip(row, 0, H - 1), np.clip(u.astype(int), 0, W - 1)]; ok &= c > 0
    ht = lambda t, x: np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) * np.clip(np.sin(np.pi * (np.clip(x, 0, 1) * 0.86 + 0.09)), 0, 1) ** 0.55
    e = 0.04; dt = (ht(np.clip(t + e, 0, 1), hx) - ht(np.clip(t - e, 0, 1), hx)) / (2 * e); dh = (ht(t, hx + e) - ht(t, hx - e)) / (2 * e)
    nx, ny = -(dh * 0.84 + dt * SLOPE * 0.6) * np.sign(fx), -dt * 0.55; n = np.sqrt(nx ** 2 + ny ** 2 + 0.81)
    lit = np.clip((nx * -0.40 + ny * -0.62 + 0.9 * 0.68) / n, 0, 1); ply = 0.93 + 0.05 * (1 + np.sin((t * 2.2 + hx * 2.6) * 2 * np.pi))
    k = ((0.40 + 0.86 * lit) * (0.46 + 0.54 * ht(t, hx)) * ply)[..., None]; pal = np.array([(0, 0, 0), CREAM, RED, WINE]) / 255
    rng = np.random.default_rng(4); base = pal[c] * (1 + 0.03 * rng.normal(0, 1, (H, W))[np.clip(row, 0, H - 1), np.clip(u.astype(int), 0, W - 1)])[..., None]
    o = np.clip(base * (np.array([0.62, 0.52, 0.84]) * (1 - np.clip(k, 0, 1)) * 0.55 + np.array([1.06, 1.0, 0.94]) * k), 0, 1)
    return Image.fromarray((np.dstack([o, ok]) * 255).astype(np.uint8), 'RGBA').resize((w // ss, h // ss), Image.LANCZOS)


def sky(n, r, look):
    """The background: dusk as on the title, or a piece of red knitting."""
    if look == 'wool':
        g = np.full((int(n / (n / 26) / RH) + 3, 28), 2); a = wool(g, n / 26).crop((n // 26, n // 26, n // 26 + n, n // 26 + n)); a = Image.blend(a.convert('RGB'), Image.new('RGB', (n, n), (70, 16, 34)), 0.22)
    else:
        q = np.linspace(0, 1, n)[:, None]; stops = np.array([(66, 48, 122), (138, 84, 158), (222, 138, 168), (255, 190, 140)]) / 255; s = np.clip(q * 1.05, 0, 1) * 3; i = np.clip(s.astype(int), 0, 2); f = s - i
        a = Image.fromarray((np.repeat((stops[i[:, 0]] * (1 - f) + stops[i[:, 0] + 1] * f)[:, None], n, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(a); rng = np.random.default_rng(11); u = max(1, n // 64)
        for _ in range(26):
            x, y = rng.integers(0, n // u, 2) * u; z = u * int(rng.integers(1, 3)); d.rectangle((x, y, x + z - 1, y + z - 1), fill=(255, 244, 250))
        for x in range(0, n, u): y = n - (n // 7 + int(n * 0.025 * np.sin(x / n * 5.0 + 0.6)) + int(n * 0.012 * np.sin(x / n * 17))) // u * u; d.rectangle((x, y, x + u - 1, n), fill=(236, 232, 248)); d.rectangle((x, y + u * 2, x + u - 1, n), fill=(206, 200, 232))
    mask = Image.new('L', (n * 4, n * 4), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, n * 4 - 1, n * 4 - 1), r * 4, fill=255); a = a.convert('RGBA'); a.putalpha(mask.resize((n, n), Image.LANCZOS)); return a


def knitted(n, chart, look, tilt=9):
    m = chart(); N = n * 2; sw = N * 0.86 / (m.shape[0] * RH); w = wool(m, sw, 3); gain = {256: 1.10, 128: 1.24, 64: 1.34, 48: 1.40}.get(n, 1.2)      # the smaller, the more the shadows between the stitches would grey it
    w = Image.merge('RGBA', [b.point(lambda p, g=g: min(255, int(p * gain * g))) for b, g in zip(w.split()[:3], (1.0, 0.985, 0.955))] + [w.getchannel('A')]); w = w.rotate(tilt, expand=True, resample=Image.BICUBIC); bg = sky(N, int(N * 0.21), look)
    at = (int((N - w.width) / 2 + N * 0.02), int((N - w.height) / 2)); a = w.getchannel('A'); shade = Image.new('RGBA', (N, N)); big_a = Image.new('L', (N, N)); big_a.paste(a, (at[0], at[1] + int(N * 0.022))); keep = bg.getchannel('A')
    dark = Image.new('RGBA', (N, N), (34, 16, 52, 255)); edge = Image.new('L', (N, N)); edge.paste(a, at); edge = edge.filter(ImageFilter.MaxFilter(max(3, N // 90 * 2 + 1)))
    bg.paste(dark, (0, 0), big_a.filter(ImageFilter.GaussianBlur(N * 0.022)).point(lambda p: int(p * 0.6))); bg.paste(dark, (0, 0), edge.point(lambda p: int(p * 0.85))); bg.paste(w, at, w); bg.putalpha(keep); return bg.resize((n, n), Image.LANCZOS)


TINY = {  # . sky  o edge  w wool  r red  c cuff
    32: '''
................................
................................
.............ooo................
............owwwo...............
...........owwwwwo..............
..........owwwrwwwo.............
.........owwwwwwwwwo............
........owwwwrwrwwwwo...........
.......owwwwwwrwwwwwwo..........
.......owwwwwwwwwwwwwo..ooo.....
.......owwwwrwwwrwwwwo.owwwo....
.......owwwrrwwwrrwwwoowwwwwo...
.......owwwwrrwrrwwwwoowwwwwo...
.......owwwwwrwrwwwwwoowwwwwo...
.......owwwwwwwwwwwwwowwwwwwo...
.......owwwwwrwrwwwwwwwwwwwo....
.......owwwwrrwrrwwwwwwwwwwo....
.......owwwrrwwwrrwwwwwwwwo.....
.......owwwwrwwwrwwwwwwwwo......
.......owwwwwwwwwwwwwwwwo.......
.......owwwwwwwwwwwwwwwo........
.......orwrwrwrwrwrwrwo.........
.......orrrrrrrrrrrrro..........
........owwwwwwwwwwwo...........
........occccccccccco...........
........owwwwwwwwwwwo...........
........occccccccccco...........
........owwwwwwwwwwwo...........
.........ooooooooooo............
................................
................................
................................''',
    16: '''
................
......ooo.......
.....owwwo......
....owwwwwo.....
....owwrwwo.oo..
....owrwrwoowwo.
....owwrwwoowwo.
....owrwrwwwwwo.
....owwrwwwwwo..
....owwwwwwwo...
....orrrrrro....
....owwwwwwo....
....occcccco....
....owwwwwwo....
.....oooooo.....
................'''}


def tiny(n, look):
    s = 32 if n >= 24 else 16; rows = TINY[s].strip().split('\n'); bg = sky(s * 4, int(s * 4 * 0.20), look).resize((s, s), Image.BOX); col = {'o': (52, 24, 58), 'w': CREAM, 'r': (200, 50, 54), 'c': (150, 36, 48)}; px = bg.load()
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in col: px[x, y] = col[c] + (px[x, y][3],)
    return bg if n == s else bg.resize((n, n), Image.LANCZOS)


def size(n, look='dusk'): return tiny(n, look) if n <= 32 else knitted(n, middle if n <= 64 else big, look)


if __name__ == '__main__':
    if len(sys.argv) > 1:      # a sheet to look at
        s = Image.new('RGB', (1120, 620), (58, 58, 66)); ImageDraw.Draw(s).rectangle((0, 310, 1120, 620), fill=(232, 234, 240))
        for j, look in enumerate(('dusk', 'wool')):
            x = 10
            for n in (256, 128, 64, 48, 32, 24, 16): im = size(n, look); s.paste(im, (x, 20 + j * 310), im); x += n + 14
            for n in (32, 16): im = size(n, look).resize((n * (5 if n == 32 else 8), n * (5 if n == 32 else 8)), Image.NEAREST); s.paste(im, (x, 20 + j * 310), im); x += im.width + 14
        s.save(sys.argv[1]); sys.exit()
    all_ = [size(n) for n in (256, 128, 64, 48, 32, 24, 16)]; all_[0].save(os.path.join(R, 'icon.png')); all_[0].save(os.path.join(R, 'icon.ico'), sizes=[i.size for i in all_], append_images=all_[1:])
