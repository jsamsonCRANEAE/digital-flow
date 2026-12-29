"""Turns the small lit pictures from pixel.py into pixel art: dark outlines, a fixed set of colours, dots for the in-between shades, then the words.
python pixel_look.py PICTURES MAPS OUTDIR [scale] [first last step]   One PNG a frame, each drawn pixel scale x scale big, so 270 wide x 8 = 2160.
The words use the watch's own letters (firmware/core/font.h) and the numbers come from the battery model (engineer.mjs)."""
import sys, re, json, math, pathlib, subprocess
import numpy as np
from PIL import Image
import pixel as P
HERE = pathlib.Path(__file__).parent; W, H = 270, 480
# ---------- colours: the watch's own, plus a dark room ----------
hexes = lambda s: np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], float)
ROOM = hexes('07090e 0b0f16 10161f 17202b'); BODY = hexes('2a2724 47423c 6b645a 8f877a b3aa9a d2c9b8 ece5d6'); HOT = hexes('4a1608 8c2a0c d4470f f7692a ffa368'); AMBER = hexes('4c300a 8f5d12 cf8d1e f2b840 ffe08f')
STEEL = hexes('1a1f28 2f3743 4d5866 77838f a4aeb6 d3dade f6f8f7'); BOARD = hexes('111a2b 1a2a42 27405f 3b5d80 5e86a6'); PAL = np.vstack([ROOM, BODY, HOT, AMBER, STEEL, BOARD]); INK, PAPER, ORANGE, GOLD, SLATE, NIGHT = (tuple(int(v) for v in hexes(h)[0]) for h in ('0b0f16', 'ece5d6', 'f7692a', 'f2b840', '4d5866', '07090e'))
def lab(c):                                                                           # OKLab: equal steps look equal
    c = np.asarray(c, float) / 255; c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92); m = np.cbrt(c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]])); return m @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]])
def table(pal, n=40): g = np.linspace(0, 255, n); q = lab(np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3)); p = lab(pal); w = np.array([1, 1.5, 1.5]); return np.stack([((q - c) ** 2 * w).sum(1) for c in p]).argmin(0).reshape(n, n, n).astype(np.uint8)
ALLOF = [PAL, np.vstack([ROOM[:1], BODY]), np.vstack([ROOM[:2], STEEL]), BODY, np.vstack([ROOM[:2], BOARD, AMBER[1:4], STEEL[4:6]]), np.vstack([BODY[:1], AMBER[:4]])]; LUTS = [table(p) for p in ALLOF]      # everything, putty parts, bare metal, the screen, the board, the amber corner of the screen
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .46875; DOTS = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
def to_palette(rgb, kind, spread=30):
    q = tuple(np.clip(np.rint((rgb + DOTS[..., None] * spread) / 255 * 39), 0, 39).astype(int).transpose(2, 0, 1)); out = np.zeros_like(rgb)
    for k, (pal, lut) in enumerate(zip(ALLOF, LUTS)): m = kind == k; out[m] = pal[lut[q]][m]
    return out
# ---------- letters ----------
rows = re.findall(r'\{((?:0x[0-9A-Fa-f]{2},?){7})\}', (HERE.parent / 'firmware/core/font.h').read_text()); FONT = {chr(32 + i): [int(x, 16) for x in r.strip(',').split(',')] for i, r in enumerate(rows)}
FONT |= {'\u00b5': [0, 17, 17, 17, 19, 29, 16], ',': [0, 0, 0, 0, 4, 4, 8]}
assert len(rows) == 64 and FONT['A'][0] == 0x0E
def text(a, s, x, y, c, k=1, shade=None):
    x0 = x
    for ch in s.upper() if '\u00b5' not in s else s:
        for j, r in enumerate(FONT[ch]):
            for i in range(5):
                if r >> (4 - i) & 1:
                    if shade: a[y + j * k + k:y + j * k + 2 * k, x + i * k + k:x + i * k + 2 * k] = shade
        x += 6 * k
    x = x0
    for ch in s.upper() if '\u00b5' not in s else s:
        for j, r in enumerate(FONT[ch]):
            for i in range(5):
                if r >> (4 - i) & 1: a[max(0, y + j * k):y + j * k + k, max(0, x + i * k):max(0, x + i * k + k)] = c
        x += 6 * k
def wide(s, k=1): return len(s) * 6 * k - k
def box(a, x, y, w, h, line=None, fill=None):
    if fill is not None: a[y:y + h, x:x + w] = fill
    if line is not None: a[y, x:x + w] = a[y + h - 1, x:x + w] = line; a[y:y + h, x] = a[y:y + h, x + w - 1] = line
def ray(a, x0, y0, x1, y1, c):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
        if 0 <= x < W and 0 <= y < H: a[y, x] = c
# ---------- the true numbers ----------
def power():
    js = "import {run} from './engineer.mjs'; const r = run().r; console.log(JSON.stringify({l: r.lines, m: r.months}))"; d = json.loads(subprocess.run(['node', '--input-type=module', '-e', js], cwd=HERE.parent, capture_output=True, text=True, check=True).stdout); L = d['l']
    return dict(ink=L['Drawing the display'] + L['Display supply'], chip=L['Chip asleep'] + L['Chip awake'], move=L['Motion sensor'], all=sum(L.values()), months=d['m'])
U = power(); ALL = round(U['all']); assert 34 <= U['months'] <= 40, U                 # the clip says three years: stop if the model no longer does
say = lambda v: f'{v:.0f} \u00b5A'
# start, end, number, question, answer, current, parts to light up, tags (what, words, label offset)
STEPS = [(P.INK - .1, P.CHIP - .85, 1, 'WHAT SHOWS THE TIME?', 'E-INK. IT HOLDS WITH NO POWER', U['ink'], ('display', 'display_picture'), [('display', 'E-INK', (22, 58))]),
         (P.CHIP - .1, P.MOVE - .5, 2, 'WHAT COUNTS THE TIME?', 'A CHIP, ASLEEP NEARLY ALL DAY', U['chip'], ('pcb_U1', 'pcb_Y1'), [('chip', 'CHIP', (40, -44)), ('crystal', 'CRYSTAL', (-72, -56))]),
         (P.MOVE - .1, P.CELL - .55, 3, 'WHAT MAKES IT REDRAW?', 'YOU DO. LIFT YOUR WRIST', U['move'], ('pcb_U3',), [('motion', 'MOTION SENSOR', (14, 70))]),
         (P.CELL - .1, P.SHUT + .1, 4, 'WHAT FEEDS IT ALL?', f'ONE COIN. {ALL} \u00b5A ON AVERAGE', U['all'], ('coin_cell',), [('cell', 'CR2450', (52, -48))])]
rng = np.random.default_rng(7); DUST = np.stack([rng.uniform(0, W, 110), rng.uniform(0, H, 110), rng.uniform(.25, 1, 110)], 1)
yy, xx = np.mgrid[0:H, 0:W]; GLOW = np.clip(1 - np.hypot((xx - W / 2) / 190, (yy - H * .54) / 250), 0, 1)
def speed(t): return 1.0 if t < P.APART or t > P.DONE else .22                        # dust: lively while the watch is whole, slow while it is explained
DRIFT = np.cumsum([speed(f / P.FPS) for f in range(round(P.END * P.FPS) + 1)])

def frame(f, pics, maps):
    t = f / P.FPS; im = np.asarray(Image.open(pics / f'{f:04d}.png').convert('RGBA'), float); z = np.load(maps / f'{f:04d}.npz'); part, far, up = z['part'], z['far'], z['up'].astype(float); ids = json.loads((maps / 'ids.json').read_text()); at = json.loads((maps / f'{f:04d}.json').read_text())
    step = next((s for s in STEPS if s[0] <= t < s[1]), None); on = part > 0; rgb, al = im[..., :3], im[..., 3:] / 255
    # ---- each part gets its own tone, so a black chip on a black board can still be read ----
    pcb = np.isin(part, [ids['board']]); chips = np.isin(part, [v for k, v in ids.items() if k.startswith('pcb_')]); dark = rgb.max(2) < 95
    lum = rgb @ [.3, .55, .15]; tint = pcb & (rgb[..., 0] - rgb[..., 2] < 26); rgb = np.where(tint[..., None], np.stack([lum * .62 + 12, lum * 1.02 + 20, lum * 1.5 + 34], -1), rgb); black = chips & dark; rgb = np.where(black[..., None], rgb * 1.15 + 14, rgb)
    has = lambda *n: np.isin(part, [ids[k] for k in n if k in ids]); kind = np.zeros((H, W), int); kind[has('bonded_body', 'panel', 'porthole', 'mask', 'strap_12', 'strap_6')] = 1; kind[has('coin_cell', 'screws', 'seal_inner', 'knob_post', 'spring_bars', 'pcb_M1', 'motor_wires', 'pcb_BT1', 'pcb_BT2')] = 2; kind[has('display', 'display_picture')] = 3; kind[pcb] = 4; kind[(kind == 3) & (rgb[..., 0] - rgb[..., 2] > 42)] = 5
    rgb = 255 * np.clip(rgb / 255, 0, 1) ** .92; rgb = np.clip((rgb - 118) * 1.12 + 122, 0, 255); warm = kind == 1; rgb = np.where(warm[..., None], np.clip((rgb - 150) * 1.55 + 158, 0, 255), rgb); metal = kind == 2; rgb = np.where(metal[..., None], np.clip((rgb - 70) * 1.35 + 96, 0, 255), rgb)
    glass = np.isin(kind, (3, 5)); rgb = np.where(glass[..., None], np.clip(rgb * 1.22 + 6, 0, 255), rgb)
    if step:
        focus = np.isin(part, [ids[n] for n in step[6]]); age = t - step[0]; blink = age > .75 or int(age * 10) % 2 == 0
        if step[2] in (2, 3) and blink: v = np.clip(lum[..., None] / 70, .55, 1.25); rgb = np.where(focus[..., None], np.array([247, 105, 42]) * v, rgb); kind[focus] = 0
    else: focus = np.zeros_like(on); blink = False
    d = P.pose(t)[0][P.KEYS.index('display')]
    if d > .7 and t > P.CHIP - .95: behind = np.isin(part, [ids['display'], ids['display_picture']]); rgb = np.where(behind[..., None], rgb * max(.26, 1 - .74 * P.smooth((t - P.CHIP + .95) / .7)), rgb)
    if P.INK - .7 < t < P.CHIP: under = pcb | chips | np.isin(part, [ids['flex']]); k = 1 - .5 * P.smooth((t - P.INK + .7) / .7) * (1 - P.smooth((t - P.CHIP + .85) / .6)); rgb = np.where(under[..., None], rgb * k, rgb)
    # ---- lines: dark where one part passes in front of another, pale along top edges ----
    edge = np.zeros((H, W), bool); lift = np.zeros((H, W), bool)
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
        q, r = np.roll(part, s, ax), np.roll(far, s, ax); edge |= (q != part) & (r < far - .012) & (q > 0) | on & (q == part) & (r < far - .30)
        if ax == 0 and s == 1: lift |= on & (np.roll(up, s, 0) < up - .30) & (q == part)
    rgb = np.where((edge & on)[..., None], rgb * .30, np.where(lift[..., None], np.minimum(255, rgb * 1.25 + 16), rgb)); rim = edge & ~on
    a = np.where(on[..., None], 1, al); back = ROOM[1] + (ROOM[3] - ROOM[1]) * (GLOW ** 1.4)[..., None]; out = to_palette(rgb * a + back * (1 - a), kind)
    sky = ~on & (al[..., 0] < .1); out[sky] = np.where((GLOW ** 1.3 + DOTS * .36)[..., None] > .62, ROOM[2], np.where((GLOW ** 1.3 + DOTS * .36)[..., None] > .22, ROOM[1], ROOM[0]))[sky]
    for x, y, k in DUST:
        v = speed(t); Y0 = int((y - DRIFT[f] * k * 1.6) % H); X0 = int((x + 5 * math.sin(f / 70 + x)) % W)
        for j in range(3 if v > .5 and k > .6 else 1):
            if Y0 + j < H and sky[Y0 + j, X0]: out[Y0 + j, X0] = STEEL[3] if k > .75 else STEEL[2] if k > .5 else STEEL[1]
    out[rim] = NIGHT
    if step and blink:
        g = np.zeros((H, W), bool)
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)): g |= np.roll(focus, s, ax)
        out[g & ~focus] = GOLD
    a = np.rint(out).astype(np.uint8)
    # ---- the words ----
    live = t < P.APART or t >= P.DONE - .15; now = step[5] if step else U['all'] if live else 0; L = [(8, 78), (90, 90), (184, 78)]
    box(a, 8, 12, 78, 15, SLATE, NIGHT); text(a, 'AVG', 12, 16, SLATE); s = say(now) if now else '--'; text(a, s, 83 - wide(s), 16, PAPER)
    box(a, 90, 12, 90, 15, SLATE, NIGHT)
    done = sum(round(s[5]) for s in STEPS[:3] if step and s[2] < step[2]); lit = round(now)
    for i in range(ALL): x = 93 + round(i * 84 / ALL); h = 9; c = ORANGE if (step and step[2] < 4 and done <= i < done + lit) else GOLD if (live or step and step[2] == 4 and i < (t - step[0]) * 16) or i < done else (31, 40, 52); a[15 + 9 - h:24, x:x + 3] = c
    box(a, 184, 12, 78, 15, SLATE, NIGHT); text(a, 'PART', 188, 16, SLATE); s = 'WHOLE' if live else f'{step[2]}/4' if step else '...'; text(a, s, 259 - wide(s), 16, PAPER)
    for x, y, dx, dy in ((8, 34, 1, 1), (261, 34, -1, 1), (8, 466, 1, -1), (261, 466, -1, -1)):
        for i in range(7): a[y, x + dx * i] = SLATE; a[y + dy * i, x] = SLATE
    s = 'A DESIGN MODEL. NOT BUILT YET.'; box(a, (W - wide(s)) // 2 - 4, 459, wide(s) + 8, 13, None, NIGHT); text(a, s, (W - wide(s)) // 2, 462, (118, 130, 145))
    def card(lines, t0, small=None):
        n = int((t - t0) * 26); w = max(wide(s, 2) for s, _ in lines) + 20; h = len(lines) * 19 + 13 + (13 if small else 0); x, y = (W - w) // 2, 46; box(a, x + 3, y + 3, w, h, None, (143, 93, 18)); box(a, x, y, w, h, None, PAPER)
        for i, (s, c) in enumerate(lines): text(a, s[:max(0, n)], (W - wide(s, 2)) // 2, y + 9 + i * 19, c, 2); n -= len(s)
        if small and n > 0: text(a, small[:n * 2], (W - wide(small)) // 2, y + 9 + len(lines) * 19, BODY[2].astype(np.uint8))
    if P.CARD <= t < P.APART: card([('ONE COIN CELL.', INK), ('3 YEARS.', (212, 71, 15)), ('HOW?', INK)], P.CARD)
    if t >= P.DONE + .1: card([('3 YEARS', (212, 71, 15)), ('ON ONE COIN', INK)], P.DONE + .1, f'BY OUR MODEL: {U["months"]:.0f} MONTHS')
    if P.APART + .1 <= t < P.INK - .25: s = 'TAKING IT APART...'; n = int((t - P.APART - .1) * 24); box(a, (W - wide(s)) // 2 - 6, 46, wide(s) + 12, 13, None, GOLD); text(a, s[:n], (W - wide(s)) // 2, 49, INK)
    if step:
        q = step[3]; age = t - step[0]; w = wide(q) + 26; x = (W - w) // 2; y = 46; box(a, x, y, 15, 15, None, ORANGE); text(a, str(step[2]), x + 5, y + 4, INK); box(a, x + 16, y, w - 16, 15, PAPER, NIGHT); text(a, q[:int(age * 40)], x + 21, y + 4, PAPER)
        n = int((age - .6) * 32); s = step[4]
        if n > 0: box(a, (W - wide(s)) // 2 - 4, 65, wide(s) + 8, 13, None, NIGHT); text(a, s[:n], (W - wide(s)) // 2, 68, GOLD)
        for i, (k, word, (dx, dy)) in enumerate(step[7]):
            x, y, seen = at[k]; g = age - .45 - i * .35
            if g < 0 or not seen: continue
            x, y = round(x), round(y); lx, ly = x + dx, y + dy; lx = min(W - 12 - wide(word) - 6, max(10, lx)); ly = min(440, max(84, ly)); u = min(1, g / .2); tx = lx + (wide(word) + 6) // 2; ty = ly if dy > 0 else ly + 12
            ray(a, x, y, round(x + (tx - x) * u), round(y + (ty - y) * u), GOLD); box(a, x - 1, y - 1, 3, 3, None, GOLD); a[min(H - 1, max(0, y)), min(W - 1, max(0, x))] = INK
            if u >= 1: box(a, lx, ly, wide(word) + 7, 13, GOLD, NIGHT); text(a, word, lx + 4, ly + 3, PAPER)
    return a

def job(q):
    f, pics, maps, out, k = q; o = out / f'{f:04d}.png'; a = frame(f, pics, maps); Image.fromarray(a.repeat(k, 0).repeat(k, 1)).save(o, compress_level=1); return f
if __name__ == '__main__':
    from multiprocessing import Pool
    pics, maps, out = (pathlib.Path(p) for p in sys.argv[1:4]); r = [int(v) for v in sys.argv[4:]]; k = r[0] if r else 8; first, last, step = (r[1:] + [0, round(P.END * P.FPS) - 1, 1][len(r[1:]):]); out.mkdir(parents=True, exist_ok=True); todo = [(f, pics, maps, out, k) for f in range(first, last + 1, step) if (pics / f'{f:04d}.png').exists() and (maps / f'{f:04d}.npz').exists()]
    with Pool(3) as p: n = len(p.map(job, todo, chunksize=4))
    print(n, 'frames', {k: round(v, 1) for k, v in U.items()})
