"""Decades of use, painted as maps in panel coordinates:  python wear.py OUT_DIR

Damage follows the layout: paint goes first where hands, boots and cables have been. The Cycles
materials in panel.py read these maps by position, so chips have edges, metal shines and rust does not.
  paint.png   R how far down the paint is gone (0 paint, ~.5 primer, 1 metal)  G scratches  B grime
  stain.png   R rust  G sun fade  B lettering worn away
  glass.png   what is on the windows: dust, hairlines, smears
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L

K = L.SCALE
W, H = L.W * K, L.H * K
rng = np.random.default_rng(1987)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32) / K             # logical pixels
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
PLATES = [(40, 375, 1140, 531), (40, 541, 1140, 689), (40, 699, 1140, 847)]
SCREWS = [(50, 20), (1130, 20), (50, 848), (1130, 848), (50, 366), (1130, 366)]
LOVED = dict(drop=.9, drive=1., tone=.55, space=.8, sustain=.5, mix=.45, chorus=.5, overtones=.4, bowed=.2, touch=.6, whammy=1., echo=.8, echoTime=.6,
             echoRepeats=.45, double=.35, lowpass=.8, warmth=.6, room=.4, wow=.6, vinyl=.35, tape=.3, output=.9, burst=.9, ghost=.5, glue=.7)


def noise(size, seed_shift=0, shape=(H, W)):
    """Smooth random field, about -1..1, with features of `size` logical pixels."""
    s = size * K
    f = max(1, int(s / 6))
    n = gaussian_filter(rng.standard_normal((shape[0] // f + 8, shape[1] // f + 8)).astype(np.float32), s / f / 2.2)
    n = (n - n.mean()) / n.std()
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32) / f + 2
    return map_coordinates(n, [yy, xx], order=1) * .55


def fbm(size, octaves=4, gain=.6):
    a, t = np.zeros((H, W), np.float32), 0
    for o in range(octaves):
        a += noise(size / 2 ** o) * gain ** o
        t += gain ** (2 * o)
    return a / math.sqrt(t)


def rect_edge(x0, y0, x1, y1):
    """Distance to the outline of a rectangle, inside or out."""
    dx, dy = np.maximum(x0 - XX, XX - x1), np.maximum(y0 - YY, YY - y1)
    return np.abs(np.where((dx > 0) & (dy > 0), np.hypot(dx, dy), np.maximum(dx, dy)))


def lines(count, length, width, angle, spread, box=(36, 4, 1144, 862), bunch=1, strength=(.25, 1.)):
    """Hairlines dragged by cables, rings and other gear; bunched ones are scuffs."""
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        a = math.radians(angle + rng.normal() * spread)
        n, bend = rng.uniform(*length), rng.normal() * .004
        for b in range(rng.integers(1, bunch + 1)):
            px, py = x + rng.normal() * 5 * (b > 0), y + rng.normal() * 5 * (b > 0)
            q, pts, aa, m = rng.uniform(*strength), [], a + rng.normal() * .03, n * rng.uniform(.4, 1.)
            for i in range(24):
                pts.append((px * K * 2, py * K * 2))
                px += math.cos(aa) * m / 23
                py += math.sin(aa) * m / 23
                aa += bend * m / 23
            for i in range(23):                                    # fades in and out along its length
                f = q * math.sin(math.pi * (i + .5) / 23) ** .6
                d.line([pts[i], pts[i + 1]], fill=int(255 * f), width=max(1, int(round(rng.uniform(*width) * K * 2 * .5))))
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def build(out):
    os.makedirs(out, exist_ok=True)
    fine, mid, wide = fbm(5, 3, .75), fbm(26, 4, .6), fbm(150, 3, .6)

    # Where the paint takes a beating. bias > ~1 goes through to the metal.
    edge = np.full((H, W), 1e9, np.float32)
    bias = np.zeros((H, W), np.float32)
    for r in PLATES:
        e = rect_edge(*r)
        edge = np.minimum(edge, e)
        bias += .95 * np.exp(-e / 2.2) + .40 * np.exp(-e / 9)
        for cx, cy in ((r[0], r[1]), (r[2], r[1]), (r[0], r[3]), (r[2], r[3])):
            bias += .75 * np.exp(-np.hypot(XX - cx, YY - cy) / 16)
    for x in (36, 1144):
        bias += .8 * np.exp(-np.abs(XX - x) / 3) + .3 * np.exp(-np.abs(XX - x) / 14)
    bias += .7 * np.exp(-(L.H - YY) / 5) + .5 * np.exp(-YY / 4)
    for x, y in SCREWS:
        bias += .85 * np.exp(-((np.hypot(XX - x, YY - y) - 8) / 5) ** 2)
    for id_, _, x, y, *_ in L.KNOBS:                                  # fingers rub beside the knob, not evenly around it
        r, a = np.hypot(XX - x, YY - y), np.arctan2(YY - y, XX - x)
        a0, love = rng.uniform(-.7, .7) + (math.pi if rng.random() < .35 else 0), LOVED[id_]
        bias += love * (.35 + .75 * np.clip(np.cos(a - a0), 0, 1) ** 1.5) * np.exp(-((r - 41) / 9) ** 2) * .95
    for id_, _, x, y, *_ in L.BUTTONS:
        love = .8 if id_ in ("prev", "next", "power", "mode1") else .5
        bias += love * np.exp(-((np.hypot(XX - x, YY - y) - 17) / 5) ** 2) * .8
    x, y, d = L.BIG                                                   # boots
    r = np.hypot((XX - x) * .92, YY - y - 6)
    bias += 1.05 * np.exp(-((r - d * .58) / 12) ** 2) * (.55 + .45 * np.clip((YY - y) / 50, -1, 1))
    for win in (L.HERO, L.METER, L.DISPLAY):
        bias += .45 * np.exp(-rect_edge(win[0] - 11, win[1] - 11, win[0] + win[2] + 11, win[1] + win[3] + 11) / 4)

    # Lettering stays readable: its neighbourhood is spared most of the damage.
    calm = np.ones((H, W), np.float32)
    labels = [(k[2], k[3] + 53, 5.2 * len(k[1]) + 8, 9) for k in L.KNOBS] + [(b[2] + b[5], b[3] + b[6], 5 * len(b[1]) + 8, 9) for b in L.BUTTONS if b[1]]
    labels += [(190, 48, 82, 17), (190, 72, 62, 7), (990, 46, 66, 14), (990, 208, 52, 7), (88, 389, 36, 8), (76, 711, 26, 8), (76, 553, 26, 8), (460, 553, 26, 8), (872, 565, 30, 8)]
    for x, y, w, h in labels:
        calm *= 1 - .72 * np.exp(-np.maximum(0, np.maximum(np.abs(XX - x) - w, np.abs(YY - y) - h)) / 5)

    # Knocks: many small, few big, with ragged outlines.
    knocks = np.zeros((H, W), np.float32)
    ragged_x, ragged_y = noise(4) * 3.4, noise(4) * 3.4
    for _ in range(230):
        if rng.random() < .62:                                        # mostly on edges and corners
            r = PLATES[rng.integers(3)]
            x, y = (rng.uniform(r[0], r[2]), r[1 + 2 * rng.integers(2)]) if rng.random() < .8 else (r[2 * rng.integers(2)], rng.uniform(r[1], r[3]))
            x, y = x + rng.normal() * 2, y + rng.normal() * 2
        else:
            x, y = rng.uniform(38, 1142), rng.uniform(4, L.H - 4)
        s = .8 + 5.5 * rng.random() ** 4 * 1.4
        x0, x1, y0, y1 = [int(v) for v in (max(0, (x - 16) * K), min(W, (x + 16) * K), max(0, (y - 16) * K), min(H, (y + 16) * K))]
        q = np.hypot((XX + ragged_x)[y0:y1, x0:x1] - x, ((YY + ragged_y)[y0:y1, x0:x1] - y) * rng.uniform(.8, 1.5))
        knocks[y0:y1, x0:x1] = np.maximum(knocks[y0:y1, x0:x1], smooth(s + 1.1, s - 1.4, q))

    field = bias * calm + .30 * mid + .26 * fine + .10 * wide
    gone = smooth(.72, 1.10, field)
    cable, ring, scuff, gouge = (lines(170, (40, 330), (.5, .9), 8, 24, strength=(.22, .8)), lines(260, (8, 46), (.5, .9), 60, 50, strength=(.25, .85)),
                                 lines(26, (30, 95), (.5, 1.), 20, 22, bunch=14, strength=(.25, .8)), lines(30, (18, 170), (.9, 1.6), 12, 30, strength=(.7, 1.)))
    boot = lines(16, (24, 70), (.6, 1.2), 62, 16, box=(915, 70, 1065, 200), bunch=12, strength=(.2, .7))
    scratch = np.clip((cable + ring + scuff + boot) * (.45 + .55 * calm) * (.75 + .5 * mid), 0, 1)
    gone = np.clip(np.maximum.reduce([gone, knocks * (.35 + .65 * calm), gouge * .95 * (.3 + .7 * calm)]), 0, 1)

    # Grime settles where nobody wipes: under knob rims, along seams, in corners, at the bottom.
    grime = .20 + .20 * wide + .14 * mid
    for *_, x, y, s, h in [(k[0], k[2], k[3], 0, 0) for k in L.KNOBS]:
        r = np.hypot(XX - x, YY - y)
        grime += .85 * np.exp(-np.maximum(0, r - 32) / 4.5) + .25 * np.exp(-np.maximum(0, r - 32) / 16)
    for *_, x, y in [(b[0], b[2], b[3]) for b in L.BUTTONS] + [("big", L.BIG[0], L.BIG[1])]:
        rr = L.BIG[2] / 2 if (x, y) == L.BIG[:2] else L.BTN_D / 2
        grime += .75 * np.exp(-np.maximum(0, np.hypot(XX - x, YY - y) - rr) / 5)
    grime += .75 * np.exp(-edge / 2.6) + .30 * np.exp(-edge / 12) + .55 * np.exp(-(L.H - YY) / 14) + .45 * np.exp(-np.minimum(XX - 34, 1146 - XX).clip(0) / 8)
    for win in (L.HERO, L.METER, L.DISPLAY):
        grime += .6 * np.exp(-rect_edge(win[0] - 11, win[1] - 11, win[0] + win[2] + 11, win[1] + win[3] + 11) / 5)
    for rx, ry, rr, st in ((1092, 306, 37, .34), (300, 262, 0, 0)):     # somebody put a wet glass down once
        if rr:
            q, a = np.hypot(XX - rx, YY - ry), np.arctan2(YY - ry, XX - rx)
            grime += st * np.exp(-((q - rr) / 1.5) ** 2) * np.clip(.7 + .6 * np.sin(a * 1.3 + 1) + .5 * mid, 0, 1.2) + st * .22 * (q < rr)
    grime = np.clip(grime * (.72 + .45 * mid) - .12 * scratch, 0, 1)

    rust = np.zeros((H, W), np.float32)
    for x, y in SCREWS:
        r = np.hypot(XX - x, YY - y)
        drip = np.exp(-((XX - x - 1.5 * noise(20)) / 3.2) ** 2) * smooth(4, 10, YY - y) * np.exp(-np.maximum(0, YY - y - 6) / rng.uniform(9, 20))
        rust += rng.uniform(.65, 1.) * np.exp(-np.maximum(0, r - 8) / 4.5) + .55 * drip
    rust += gone * smooth(.05, .75, noise(34) + .35 * fine) * .8 + .5 * np.exp(-(L.H - YY) / 6) * smooth(-.1, .7, mid)
    rust = np.clip(rust * (.75 + .6 * fine), 0, 1)

    fade = np.clip(.42 + .34 * (XX / L.W - .5) - .30 * (YY / L.H - .5) + .34 * wide + .14 * mid, 0, 1)
    letters = np.clip(smooth(.28, .95, .62 * fine + .55 * mid + .30 * wide) * .9 + .8 * scratch + .9 * gouge + .7 * knocks, 0, 1)

    rgb = lambda *c: Image.fromarray((np.stack([np.clip(q, 0, 1) for q in c], 2) * 255 + .5).astype(np.uint8))
    rgb(gone, scratch, grime).save(f"{out}/paint.png")
    rgb(rust, fade, letters).save(f"{out}/stain.png")

    # Glass over the main window, drawn by the interface as added light.
    gw, gh = L.HERO[2] * K, L.HERO[3] * K
    g = lines(90, (12, 190), (.45, .7), 15, 40, box=(0, 0, L.W, L.H), strength=(.10, .55))[:gh, :gw] * 1.3
    dust = np.zeros((gh, gw), np.float32)
    for _ in range(520):
        x, y = rng.integers(2, gw - 2), rng.integers(2, gh - 2)
        dust[y, x] = rng.uniform(.3, 1.) ** 2 * 1.5
    dust = gaussian_filter(dust, .9) * 1.5
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    rim = np.minimum.reduce([xx, yy, gw - xx, gh - yy]) / K
    haze = .16 * np.exp(-rim / 16) + .05 * np.clip(noise(70, shape=(gh, gw)) + .2, 0, 1)
    smear = np.clip(noise(9, shape=(gh, gw)) * .5 + .3, 0, 1) * np.exp(-(((xx / K - 395) / 60) ** 2 + ((yy / K - 215) / 34) ** 2)) * .11     # thumb print side
    Image.fromarray((np.clip(g + dust + haze + smear, 0, 1) * 255).astype(np.uint8)).save(f"{out}/glass.png")
    print("bare metal %.1f %%, primer or worse %.1f %%" % (100 * (gone > .6).mean(), 100 * (gone > .3).mean()))


if __name__ == "__main__":
    build(sys.argv[1])
