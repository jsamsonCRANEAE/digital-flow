"""Makes the picture maps used by Blender and by Unreal. All tile except the clock face and the board."""
import pathlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as blur, zoom
HERE = pathlib.Path(__file__).parent; T = HERE / 'out' / 'tex'; T.mkdir(parents=True, exist_ok=True)
F = lambda w, s: ImageFont.truetype(str(HERE / 'fonts' / f'BarlowSC-{w}.ttf'), s)
rnd = np.random.default_rng(7)
save = lambda n, a: Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)).save(T / n)
def noise(n, s, sy=None): a = blur(rnd.standard_normal((n, n)), (sy or s, s), mode='wrap'); return (a - a.mean()) / a.std()
def normal(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; l = np.sqrt(gx ** 2 + gy ** 2 + 1); return np.dstack([-gx / l * .5 + .5, gy / l * .5 + .5, .5 / l + .5])

def scratches(n, count, lmin, lmax, width, lean=None, spread=np.pi):
    im = Image.new('L', (n, n)); d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rnd.random(2) * n; a = rnd.random() * np.pi if lean is None else lean + rnd.normal() * spread; L = lmin + (lmax - lmin) * rnd.random() ** 3; c = rnd.normal() * .5; pts = [(x, y)]
        for _ in range(10): a += c / 10; x += np.cos(a) * L / 10; y += np.sin(a) * L / 10; pts.append((x, y))
        v = int(60 + 195 * rnd.random() ** 2)
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                q = [(p + ox, r + oy) for p, r in pts]
                if max(p for p, _ in q) > 0 and min(p for p, _ in q) < n and max(r for _, r in q) > 0 and min(r for _, r in q) < n: d.line(q, fill=v, width=width)
    return np.asarray(im, float) / 255

def steel(n=2048):                                             # covers 20 x 20 mm: bead-blasted, even and quiet, with a few honest marks
    grain = noise(n, 1.1) * .45 + noise(n, 2.4) * .40 + noise(n, 6) * .18; mid = blur(scratches(n, 16, 60, 420, 3, .1, .9), 1.1, mode='wrap'); fine = blur(scratches(n, 90, 30, 300, 1), .6, mode='wrap'); cloud = noise(n, 300)
    h = grain * .16 - mid * .8 - fine * .3; save('steel_normal.png', normal(h, .55)); save('steel_height.png', np.clip(.6 + h * .16, 0, 1)); save('steel_roughness.png', np.clip(.43 + .008 * cloud + .012 * grain - .10 * np.clip(fine + mid, 0, 1), .2, .7))
    v = (1 + .010 * cloud + .014 * grain)[..., None]; m = np.clip(fine * .25 + mid * .7, 0, 1)[..., None]; col = np.array([.500, .500, .497]) * v; save('steel_color.png', np.clip(col * (1 - m * .4) + .74 * m * .4, 0, 1) ** (1 / 2.2))

GLYPHS = {k: v.split() for k, v in {'0': '01110 10001 10001 10001 10001 10001 01110', '1': '00100 01100 00100 00100 00100 00100 01110', '2': '01110 10001 00001 00110 01000 10000 11111', '3': '01110 10001 00001 00110 00001 10001 01110', '4': '00010 00110 01010 10010 11111 00010 00010', '5': '11111 10000 11110 00001 00001 10001 01110', '6': '01110 10000 10000 11110 10001 10001 01110', '7': '11111 00001 00010 00100 00100 00100 00100', '8': '01110 10001 10001 01110 10001 10001 01110', '9': '01110 10001 10001 01111 00001 00001 01110',
    'M': '10001 11011 10101 10101 10001 10001 10001', 'O': '01110 10001 10001 10001 10001 10001 01110', 'N': '10001 11001 10101 10011 10001 10001 10001', 'D': '11110 10001 10001 10001 10001 10001 11110', 'E': '11111 10000 10000 11110 10000 10000 11111', 'C': '01110 10001 10000 10000 10000 10001 01110'}.items()}      # plain 5 x 7 dots

def matrix(d, text, x, y, p, rad=None, ghost=False, fill=0):
    for i, ch in enumerate(text):
        for r_, row in enumerate(GLYPHS[ch]):
            for c, v in enumerate(row):
                cx, cy = x + (i * 6 + c) * p, y + r_ * p
                if v == '1': d.rectangle((cx, cy, cx + p - 1, cy + p - 1), fill=fill) if rad is None else d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=fill)
                elif ghost: d.point((cx, cy), fill=fill)

def face():                                                    # the real thing: 200 x 200 dots, one bit each
    im = Image.new('1', (200, 200), 1); d = ImageDraw.Draw(im)
    matrix(d, '10', 13, 14, 11, 4.6, True); matrix(d, '09', 13, 113, 11, 4.6, True)                       # hours over minutes, unlit dots just showing
    d.line((132, 6, 132, 193), fill=0); d.line((132, 112, 194, 112), fill=0); d.line((132, 164, 194, 164), fill=0)
    matrix(d, 'MON', 140, 9, 3); matrix(d, '28', 140, 39, 5); matrix(d, 'DEC', 140, 83, 3)
    for i in range(24):                                         # one dot an hour
        cx, cy = 143 + (i % 6) * 9.4, 121 + (i // 6) * 11; d.ellipse((cx - 3.3, cy - 3.3, cx + 3.3, cy + 3.3), fill=0 if i < 10 else 1, outline=0)
    d.rectangle((139, 174, 190, 189), outline=0); d.rectangle((191, 178, 193, 185), fill=0)
    for i in range(8): d.rectangle((142 + i * 6, 177, 145 + i * 6, 186), fill=0)
    im.save(T / 'face_200x200.png'); a = np.asarray(im, float); k = 10; b = zoom(a, k, order=0); g = rnd.standard_normal(b.shape); grain = blur(g, 1.6) * 3.2 + blur(g, .7) * 1.2; b = blur(b, 1.1)
    yy, xx = np.mgrid[0:200 * k, 0:200 * k]; gap = ((xx % k == 0) | (yy % k == 0)) * .035; lin = .032 + b * (.46 - .032); lin = lin * (1 + .03 * grain) - gap * b * .35; save('face_color.png', np.clip(lin[..., None] * np.array([1.0, .99, .955]), 0, 1) ** (1 / 2.2))

def mask():                                                    # black print under the glass, 34.7 x 38.7 mm. The hole shows the centre 32.4 mm square, 3 mm above the middle
    k = 60; W, H = int(34.7 * k), int(38.7 * k); im = Image.new('RGB', (W, H), (9, 9, 10)); d = ImageDraw.Draw(im); X = lambda x: (x + 17.35) * k; Yy = lambda y: (19.35 - y) * k; f = F(500, int(1.32 * k)); c = (196, 196, 192); top, bot, L, R = 3 + 14.88, 3 - 14.88, -13.5, 13.5
    d.text((X(L), Yy(top)), 'NO RADIO', font=f, fill=c, anchor='lm'); d.text((X(R), Yy(top)), 'NO CHARGER', font=f, fill=c, anchor='rm'); d.text((X(L), Yy(bot)), 'E-INK 200×200', font=f, fill=c, anchor='lm'); d.text((X(R), Yy(bot)), 'TURN TO SET', font=f, fill=(255, 92, 30), anchor='rm')
    d.ellipse((X(0) - .52 * k, Yy(top) - .52 * k, X(0) + .52 * k, Yy(top) + .52 * k), outline=c, width=5); d.ellipse((X(0) - .2 * k, Yy(top) - .2 * k, X(0) + .2 * k, Yy(top) + .2 * k), fill=(60, 14, 8)); im.save(T / 'mask_color.png')

def board(n=60):                                               # drawn as you see it through the clear back; the underside is mirrored when applied
    W, H = int(32 * n), int(36.3 * n)
    def sheet(back):
        im = Image.new('RGB', (W, H), (11, 11, 12)); d = ImageDraw.Draw(im); m = -1 if back else 1; X = lambda x: (m * x + 16) * n; Yy = lambda y: (18.7 - y) * n; ink = (214, 214, 208); dim = (40, 40, 43); org = (255, 84, 20)
        for i in range(39):
            for j in range(44):
                x, y = -15.2 + i * .8, -17 + j * .8
                if (x * x + (y - 5) ** 2) ** .5 > 14.6 or not back: d.ellipse((X(x) - .11 * n, Yy(y) - .11 * n, X(x) + .11 * n, Yy(y) + .11 * n), fill=dim)
        box = lambda x, y, w, l, t, dy=0, col=ink: (d.rectangle((min(X(x - w / 2), X(x + w / 2)), Yy(y + l / 2), max(X(x - w / 2), X(x + w / 2)), Yy(y - l / 2)), outline=col, width=5, fill=(11, 11, 12)), d.text((X(x), Yy(y + dy)), t, font=F(500, int(1.25 * n)), fill=col, anchor='mm') if t else None)
        if back:
            for i in range(60):
                a = i * np.pi / 30; r0, r1 = 12.95, 13.55 if i % 5 else 14.2; d.line((X(r0 * np.sin(a)), Yy(5 + r0 * np.cos(a)), X(r1 * np.sin(a)), Yy(5 + r1 * np.cos(a))), fill=org if i == 0 else ink, width=5 if i % 5 else 9)
            box(-10.2, -12.6, 8.2, 8.2, ''); box(4.2, -12.4, 14.4, 5, ''); box(13.6, -11.4, 3.9, 3.9, ''); box(14, -7.6, 2.9, 2.9, ''); box(12.6, -15.9, 2.7, 2.7, '', col=org)
            d.text((X(-11.2), Yy(-7.7)), 'STM32U031', font=F(500, int(1.2 * n)), fill=ink, anchor='rm' if m < 0 else 'lm'); d.text((X(4.2), Yy(-15.7)), 'DISPLAY', font=F(500, int(1.2 * n)), fill=ink, anchor='mm'); d.text((X(10.7), Yy(-16.4)), 'KNOB', font=F(500, int(1.2 * n)), fill=org, anchor='lm')
        else:
            matrix(d, '0001', X(-13.4), Yy(-3.2), .8 * n, .27 * n, fill=ink); d.text((X(-13.6), Yy(-12.4)), 'E-INK WATCH', font=F(600, int(3.1 * n)), fill=ink, anchor='lm'); d.text((X(-13.6), Yy(-15.4)), 'REV A', font=F(500, int(1.9 * n)), fill=org, anchor='lm')
        return im
    im = Image.new('RGB', (2 * W, H)); im.paste(sheet(False), (0, 0)); im.paste(sheet(True), (W, 0)); im.save(T / 'board_color.png')      # left half: top. Right half: underside

def cell(n=60):                                                # the coin cell's face, 24.5 mm across, already the right way round for the clear back
    W = int(24.5 * n); a = np.full((W, W), .60) + rnd.standard_normal((W, W)) * .006; im = Image.fromarray((np.dstack([a, a, a * .99]) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); c = (52, 52, 54); m = W / 2
    d.text((m, m - 5.6 * n), '+', font=F(500, int(5 * n)), fill=c, anchor='mm'); d.text((m, m - 1.4 * n), 'CR2450', font=F(600, int(3.3 * n)), fill=c, anchor='mm'); d.text((m, m + 1.5 * n), 'LITHIUM 3 V', font=F(500, int(1.7 * n)), fill=c, anchor='mm')
    d.rounded_rectangle((m - 7.6 * n, m + 3.9 * n, m + 7.6 * n, m + 7.4 * n), .5 * n, outline=c, width=6); d.text((m, m + 4.95 * n), 'WARNING: KEEP AWAY', font=F(600, int(1.35 * n)), fill=c, anchor='mm'); d.text((m, m + 6.4 * n), 'FROM CHILDREN', font=F(600, int(1.35 * n)), fill=c, anchor='mm'); im.save(T / 'cell_color.png')

def plaster(n=2048):                                           # covers 120 x 120 mm: a calm, slightly uneven backdrop
    h = noise(n, 60) * .5 + noise(n, 18) * .25 + noise(n, 3) * .16 + noise(n, 1.0) * .12; save('plaster_height.png', np.clip(.5 + h * .13, 0, 1)); v = (1 + .018 * noise(n, 160) + .010 * noise(n, 2))[..., None]
    save('plaster_color.png', np.clip(np.array([.600, .597, .585]) * v, 0, 1) ** (1 / 2.2)); save('plaster_roughness.png', np.clip(.72 + .05 * noise(n, 40), .5, .95))

if __name__ == '__main__':
    import sys
    for f in (sys.argv[1:] or ['steel', 'face', 'mask', 'board', 'cell', 'plaster']): globals()[f]()
