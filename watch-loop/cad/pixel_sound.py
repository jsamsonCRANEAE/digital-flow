"""Sound for the pixel-art clip: an old games console made of sums, so there is no licence to clear. python pixel_sound.py out.wav
Two square waves, one triangle, one noise. The times come from pixel.py, so every blip lands on what it belongs to."""
import sys, wave
import numpy as np
import pixel as P
SR = 48000; n = round(P.END * SR); mix = np.zeros((n, 2)); rng = np.random.default_rng(5)
T = lambda d: np.arange(int(d * SR)) / SR
def put(sig, t, gain=1.0, pan=0.0):
    i = max(0, int(t * SR)); s = sig[:max(0, n - i)] * gain; mix[i:i + len(s), 0] += s * np.sqrt((1 - pan) / 2); mix[i:i + len(s), 1] += s * np.sqrt((1 + pan) / 2)
def env(d, a=.003, r=.03): t = T(d); return np.minimum(1, t / a) * np.minimum(1, np.maximum(0, d - t) / r)
def square(f, d, duty=.5, k=3.0):                                                     # built from whole harmonics below 10 kHz, so it never whistles
    t = T(d); f = np.broadcast_to(np.asarray(f, float), t.shape); ph = np.cumsum(f) / SR; top = f.max(); s = sum(2 / (h * np.pi) * np.sin(np.pi * h * duty) * np.cos(2 * np.pi * h * ph) for h in range(1, max(2, int(10000 / top)))); return s * np.exp(-t * k) * env(d)
def tri(f, d, k=2.0): t = T(d); return sum((-1) ** i / (2 * i + 1) ** 2 * np.sin(2 * np.pi * (2 * i + 1) * f * t) for i in range(6)) * .81 * np.exp(-t * k) * env(d)
def hiss(d, rate, k=8.0, rise=False):                                                 # noise held for a few samples, like the old chips did
    t = T(d); r = np.broadcast_to(np.asarray(rate, float), t.shape); idx = np.floor(np.cumsum(r) / SR).astype(int); v = rng.choice([-1.0, 1.0], idx.max() + 1)[idx]; return v * (np.exp(-t * k) if not rise else (t / d) ** 2) * env(d)
def add(*q): a = np.zeros(max(map(len, q))); [np.add.at(a, slice(0, len(v)), v) for v in q]; return a
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
blip = square(hz(84), .028, .25, 30); tick = hiss(.02, 9000, 160); thud = add(tri(70, .16, 18), hiss(.06, 1800, 60) * .4); snap = add(hiss(.05, 7000, 70), square(hz(72), .05, .5, 40) * .5)

# ---- the tune: slow minor chords under the explaining, a bright one when the watch is whole again ----
BEAT = 60 / 112; chords = [(45, 52, 57, 60, 64), (41, 48, 53, 57, 60), (48, 55, 60, 64, 67), (43, 50, 55, 59, 62)]
b = 0
while b * BEAT < P.DONE - .02:
    t = b * BEAT; c = chords[(b // 4) % 4]; whole = t < P.APART
    if b % 2 == 0: put(tri(hz(c[0] + 12), BEAT * 1.5, 3.2), t, .15)
    for j in range(4):                                                                # an arpeggio, quieter while there is something to read
        m = c[1 + (j + b) % 4] + 12; put(square(hz(m), BEAT / 4 * .9, .25, 9), t + j * BEAT / 4, .15 if whole else .085, (-.35, .35)[j % 2])
    put(hiss(.03, 8000, 110), t + BEAT / 2, .09 if whole else .05, .2); b += 1
for i, m in enumerate((60, 64, 67, 72, 76, 79)): put(square(hz(m), .5, .25, 5), P.DONE + i * .07, .16, (-.3, .3)[i % 2])
for m, p in ((48, 0), (55, -.2), (64, .2), (72, 0)): put((tri if m < 50 else lambda f, d, k: square(f, d, .5, k))(hz(m), 1.5, 1.8), P.DONE + .42, .30 if m < 50 else .09, p)

# ---- typing, one blip a letter ----
def typed(t0, letters, rate, gain=.07, start=0):
    for i in range(0, letters, 2): put(blip, t0 + (start + i) / rate, gain, .15 * (-1) ** (i // 2))
typed(P.CARD, 26, 26, .09); typed(P.APART + .1, 18, 24); typed(P.DONE + .1, 18, 26, .06)
for t0, q, a in ((P.INK - .1, 20, 29), (P.CHIP - .1, 21, 30), (P.MOVE - .1, 21, 23), (P.CELL - .1, 18, 28)): put(square(np.r_[np.full(int(.05 * SR), hz(76)), np.full(int(.09 * SR), hz(83))], .14, .5, 8), t0, .15); typed(t0, q, 40, .05); typed(t0 + .6, a, 32, .05)

# ---- what the parts do ----
def sweep(d, a, z): return hiss(d, np.linspace(a, z, int(d * SR)), 0, True)
put(sweep(.35, 900, 6000), P.APART - .30, .16)
for i in range(12): put(snap, P.APART + .06 + i * .085, .20 - i * .006, .5 * (-1) ** i)
put(sweep(.55, 5000, 700)[::-1], P.INK - .72, .13); put(sweep(.80, 600, 3800), P.CHIP - .95, .15); put(thud, P.CHIP - .05, .30); put(sweep(.45, 900, 2600), P.MOVE - .5, .09); put(sweep(.55, 2600, 800), P.CELL - .6, .11)
for z, d in ((0, .16), (.16, .14), (.30, .16)): put(hiss(d, 2600 if z != .16 else 4200, 14), P.FLASH + z, .16)                 # the display redraws
put(square(hz(88), .22, .5, 12), P.FLASH + .46, .12)
for i in (0, .14): put(square(np.linspace(hz(69), hz(81), int(.11 * SR)), .11, .25, 6), P.MOVE + .95 + i, .13, .2)                 # the wrist comes up
put(square(np.linspace(hz(84), hz(48), int(.22 * SR)), .22, .25, 2), P.LAND - .24, .10); put(thud, P.LAND, .75); put(snap, P.LAND + .005, .35)
for i in range(18): put(tick, P.CELL - .1 + (i + 1) / 16, .20, .3); put(square(hz(60 + i), .03, .5, 40), P.CELL - .1 + (i + 1) / 16, .05, .3)     # the meter fills
put(sweep(.5, 700, 5000), P.SHUT + .1, .13)
for i in range(9): put(snap, P.SHUT + .42 + i * .07, .22, .4 * (-1) ** i)
put(thud, P.SHUT + 1.08, .6); put(sweep(.7, 700, 3200), P.SHUT + 1.15, .13); put(thud, P.DONE - .02, .55)

echo = np.zeros_like(mix); d = int(BEAT * .75 * SR); echo[d:] = mix[:-d, ::-1] * .16; mix += echo                              # one soft echo, the other way round
mix = np.tanh(mix / np.abs(mix).max() * 1.7) / np.tanh(1.7) * .84; f = int(.35 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('seconds', round(n / SR, 2), 'peak', round(float(np.abs(mix).max()), 3))
