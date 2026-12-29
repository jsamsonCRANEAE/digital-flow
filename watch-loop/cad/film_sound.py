"""Sound for the self-building clip, made from nothing but sums, so there is no licence to clear. python film_sound.py out.wav
Times come from film.py, so every click lands on its part."""
import sys, types, wave
import numpy as np
for m in ('bpy', 'bmesh', 'mathutils'):                                               # film.py needs Blender; its numbers do not
    if m not in sys.modules: sys.modules[m] = types.SimpleNamespace(Vector=None, Matrix=None, Euler=None)
import film as F
SR = 48000; n = int((F.END + 1 / F.FPS) * SR); mix = np.zeros((n, 2)); rng = np.random.default_rng(4)
def put(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); s = sig[:max(0, n - i)] * gain; mix[i:i + len(s), 0] += s * np.sqrt((1 - pan) / 2); mix[i:i + len(s), 1] += s * np.sqrt((1 + pan) / 2)
T = lambda d: np.arange(int(d * SR)) / SR
def band(x, lo, hi): f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 6) * 1 / (1 + (q / hi) ** 6); return np.fft.irfft(f, len(x))
def hit(modes, d=.35, noise=.5, lo=900, hi=9000, thump=0.0):                           # a struck thing: a few ringing notes, a scrape of noise, maybe some weight
    t = T(d); s = sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / k) for f, a, k, p in modes); s += noise * band(rng.normal(size=len(t)), lo, hi) * np.exp(-t / .006); s += thump * np.sin(2 * np.pi * (95 * t + 25 * (1 - np.exp(-t / .02)) * .3)) * np.exp(-t / .045); return s * np.minimum(1, t / .0004)
steel = hit([(1850, .40, .035, 0), (3120, .28, .025, 1), (4870, .18, .016, 2), (7300, .08, .010, 0)], thump=.8); soft = hit([(620, .25, .018, 0), (1400, .10, .010, 1)], noise=.35, hi=3500, thump=.35)
glass = hit([(3900, .30, .030, 0), (6100, .20, .022, 1), (8800, .10, .012, 0)], noise=.35, lo=2500, hi=12000); coin = hit([(4300, .32, .13, 0), (6950, .22, .10, 1), (9900, .10, .06, 2), (2100, .12, .04, 0)], d=.7, noise=.4, thump=.25); tick = hit([(5200, .25, .010, 0), (7800, .15, .007, 1)], d=.08, noise=.35, lo=3000, hi=12000)
rubber = hit([(260, .5, .028, 0), (430, .2, .018, 1)], noise=.15, hi=1800, thump=.5); clack = hit([(1250, .35, .022, 0), (2300, .25, .016, 1), (3900, .10, .010, 0)], noise=.55, thump=.7)
def whoosh(d, lo, hi, peak=.55): t = T(d); u = t / d; e = np.where(u < peak, (u / peak) ** 2, ((1 - u) / (1 - peak)) ** 1.6); return band(rng.normal(size=len(t)), lo, hi) * e
def ratchet(d, turns=3, per=9):                                                        # the driver: quick little ticks that speed up, then the screw bites
    s = np.zeros(int((d + .15) * SR)); k = turns * per
    for i in range(k): j = int((i / k) ** .85 * d * SR); q = tick * (.35 + .3 * i / k); s[j:j + len(q)] += q[:len(s) - j]
    t = T(d); w = .10 * np.sin(2 * np.pi * np.cumsum(210 + 160 * t / d) / SR) * np.sin(np.pi * t / d); s[:len(w)] += w; return s
sound = dict(front=(clack, .9), frame=(steel, .7), body=(steel, .8), lugs=(clack, 1.1), window=(glass, .6), display=(glass, .45), cushion=(soft, .5), board=(clack, .6), ring=(soft, .6), cell=(coin, .8), seal=(steel, .55), oring=(rubber, .7), back=(clack, .8))
for i, (t, k) in enumerate(F.clicks): s, a = sound[k]; pan = .25 * (-1) ** i; put(whoosh(.42, 500, 4200, .7), t - .46, .10, -pan); put(s, t - .012, a, pan * .5)
for i in range(6):
    t = F.TURN + i * F.PER; put(tick, F.DROP + i * .07 + .33, .55, .4 * (-1) ** i); put(ratchet(F.PER * .72), t, .9, .3 * (-1) ** i); put(clack, t + F.PER * .72, .40)
put(whoosh(.95, 150, 1800, .5), F.FLIP[0], .55); put(clack, F.FLIP[1] - .03, .9); put(rubber, F.FLIP[1] - .03, .7)
put(clack, F.KNOB + .40, .6, .2); put(tick, F.KSCREW + .28, .5, .2); put(ratchet(.42), F.KTURN, .9, .2); put(clack, F.KTURN + .42, .5, .2)
for k, p in ((0, -.3), (.14, .3)): put(whoosh(.45, 300, 2400, .75), F.STRAPS + k, .25, p); put(rubber, F.STRAPS + k + .40, .6, p); put(tick, F.STRAPS + k + .42, .6, p)
for k in (.10, .34): put(soft, F.WAKE + k, .22)
def buzz(d): t = T(d); return np.sin(2 * np.pi * 235 * t) * (1 + .3 * np.sin(2 * np.pi * 470 * t)) * np.minimum(1, np.minimum(t / .02, (d - t) / .05)).clip(0)          # the watch's own small motor
for k in (.62, .90): put(buzz(.17), F.WAKE + k, .30)
room = np.zeros(int(.22 * SR)); room[0] = 1; tail = rng.normal(size=len(room)) * np.exp(-np.arange(len(room)) / SR / .05) * .012; room += band(tail, 200, 5000)
wet = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c], 2 * n) * np.fft.rfft(np.roll(room, c * 40), 2 * n), 2 * n)[:n] for c in (0, 1)], 1); wet += band(rng.normal(size=n), 80, 900)[:, None] * .0012
wet = np.tanh(wet / np.abs(wet).max() * 1.6) / np.tanh(1.6) * .89; wet[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))[:, None]
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((wet * 32767).astype('<i2').tobytes())
e = np.abs(wet).max(1); hop = SR // 24; loud = [round(i / 24, 2) for i in range(1, n // hop - 1) if e[i * hop:(i + 1) * hop].max() > .28 and e[i * hop:(i + 1) * hop].max() > 1.6 * e[(i - 1) * hop:i * hop].max()]; print('seconds', round(n / SR, 2), 'peak', round(float(e.max()), 3), 'hits heard at', loud)
