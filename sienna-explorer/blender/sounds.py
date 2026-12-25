"""The workshop sounds of the page (web/js/sound.js) as WAV files for Unreal: the same recipes, computed once. write(folder) -> {name: seconds}"""
import wave
from pathlib import Path
import numpy as np

RATE = 44100
TIME = dict(turn=.4, impact=.42, spin=.4, pry=.3, squeeze=.36, strike=.46, cut=.34, pull=.5, heavy=1.1, hand=.1, drain=.8, drop=.15, set=.15, click=.1)
LOOPS = ('turn', 'impact', 'spin', 'cut', 'heavy')                                       # these fill their time, so they also come in a short version


def band(x, f, q, low=False):
    """Web Audio's band-pass (or low-pass) filter"""
    w = 2 * np.pi * f / RATE
    a = np.sin(w) / (2 * q)
    b0, b1, b2 = ((1 - np.cos(w)) / 2, 1 - np.cos(w), (1 - np.cos(w)) / 2) if low else (a, 0, -a)
    a0, a1, a2 = 1 + a, -2 * np.cos(w), 1 - a
    out, x1, x2, y1, y2 = np.zeros(len(x)), 0., 0., 0., 0.
    for i, v in enumerate(x.tolist()):
        y = (b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0
        out[i] = y
        x1, x2, y1, y2 = v, x1, y, y1
    return out


class Track:
    def __init__(self, sec, seed):
        self.x, self.r = np.zeros(int((sec + .45) * RATE)), np.random.default_rng(seed)

    def add(self, at, y):
        i = int(at * RATE)
        n = min(len(y), len(self.x) - i)
        self.x[i:i + n] += y[:n]

    def hit(self, at, f=2400, q=3, len_=.04, vol=.3, ring=0, rv=.1, rl=.12):
        """A short burst of filtered noise, with an optional ringing tone"""
        t = np.arange(int((len_ + .02) * RATE)) / RATE
        self.add(at, band(self.r.uniform(-1, 1, len(t)), f, q) * vol * (.0008 / vol) ** np.minimum(1, t / len_))
        if ring:
            t = np.arange(int((rl + .02) * RATE)) / RATE
            self.add(at, 2 / np.pi * np.arcsin(np.sin(2 * np.pi * ring * t)) * rv * (.0006 / rv) ** np.minimum(1, t / rl))

    def hum(self, at, len_, f0, f1, vol):
        t = np.arange(int(len_ * RATE)) / RATE
        p = f0 * t + (f1 - f0) * t * t / (2 * len_)
        self.add(at, band(2 * (p % 1) - 1, 1400, 1, True) * vol * np.clip(np.minimum(t / .05, (len_ - t) / .06), 0, 1))


def make(k, d, seed):
    s = Track(d, seed)
    R, steps = s.r.random, lambda a, b, c: np.arange(a, b, c)
    if k == 'impact':
        s.hum(0, d, 140, 260, .05)
        for t in steps(.02, d - .02, .042):
            s.hit(t, 1900, 2, .03, .34, 900 + R() * 120, .05, .05)
    elif k == 'turn':
        for t in steps(0, d, .034):
            if t % .3 > .13 or d < .25:
                s.hit(t, 4200, 8, .014, .22)
    elif k == 'spin':
        for t in steps(0, d, .09):
            s.hit(t, 900, 1.5, .05, .05)
    elif k == 'pry':
        s.hit(.12, 1500, 2, .05, .5), s.hit(.13, 420, 2, .07, .4)
    elif k == 'squeeze':
        s.hit(.02, 3000, 5, .03, .15), s.hit(.2, 2200, 4, .04, .25)
    elif k == 'strike':
        s.hit(d * .55, 1300, 1.4, .09, .7, 640, .2, .35)
    elif k == 'cut':
        s.hum(0, d, 420, 520, .05)
        for t in steps(0, d, .02):
            s.hit(t, 5200, 1, .03, .10)
    elif k == 'pull':
        s.hit(.1, 500, 1, .2, .2)
    elif k == 'heavy':
        s.hum(0, d, 70, 84, .08)
        for t in steps(0, d, .22):
            s.hit(t, 700, 3, .05, .12)
    elif k == 'drain':
        for t in steps(0, d, .05):
            s.hit(t, 500 + R() * 700, 4, .08, .09)
    elif k == 'hand':
        s.hit(.05, 2600, 3, .025, .2)
    elif k == 'drop':
        s.hit(0, 6000, 6, .02, .12, 3300 + R() * 900, .03, .10)
    elif k == 'set':
        s.hit(0, 260, 1.2, .10, .5), s.hit(.02, 1100, 2, .05, .2)
    elif k == 'click':
        s.hit(0, 3400, 9, .02, .5), s.hit(.03, 2100, 7, .02, .35)
    end = np.nonzero(np.abs(s.x) > 4e-4)[0].max() + 200
    return s.x[:end]


def write(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for i, (k, d) in enumerate(TIME.items()):
        for end, sec in (('', d), ('_short', d * .42)) if k in LOOPS else (('', d),):
            x = make(k, sec, i)
            with wave.open(str(folder / f'{k}{end}.wav'), 'wb') as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
                w.writeframes((np.clip(x * 1.6, -1, 1) * 32767).astype('<i2').tobytes())
            out[k + end] = round(len(x) / RATE, 3)
    return out


if __name__ == '__main__':
    print(write('/tmp/sounds'))
