#!/usr/bin/env python3
"""Synthesises every sound in Mitten Hollow from scratch (no samples, no licences to worry about).
Usage: python3 tools/make_audio.py [music|sfx|all]      needs: numpy scipy soundfile"""
import sys, os, numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt
SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
rng = np.random.default_rng(7)
def f(m): return 440.0 * 2 ** ((m - 69) / 12)
def t_(d): return np.arange(int(d * SR)) / SR
def lp(x, c, o=2): return sosfilt(butter(o, c, 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, c, o=2): return sosfilt(butter(o, c, 'high', fs=SR, output='sos'), x, axis=0)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x, axis=0)
def norm(x, p=0.8): return x / (np.abs(x).max() + 1e-9) * p
def fade(x, a=0.004, b=0.02):
    n, m = int(a * SR), int(b * SR); x = x.copy()
    x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x

# ---------- instruments ----------
def felt(m, d, v=1.0):                       # soft felt piano
    t = t_(d + 1.6); fr = f(m); y = np.zeros_like(t)
    for k, a in enumerate([1, .42, .16, .07, .035, .015], 1):
        inh = k * np.sqrt(1 + 0.0004 * k * k)
        y += a * np.sin(2 * np.pi * fr * inh * t + k) * np.exp(-t * (1.1 + .75 * k) * (fr / 260) ** .35)
    y += lp(rng.normal(size=len(t)), 700) * np.exp(-t * 70) * .10
    y *= np.minimum(1, t / .007); rel = np.clip(1 - (t - d) / 1.2, 0, 1) ** 2
    return y * rel * v * .30
def box(m, d=0, v=1.0):                      # music box / celesta
    t = t_(2.6); fr = f(m)
    y = np.sin(2*np.pi*fr*t) * np.exp(-t*2.3) + .28*np.sin(2*np.pi*fr*3.01*t)*np.exp(-t*6) + .10*np.sin(2*np.pi*fr*6.2*t)*np.exp(-t*14)
    return y * np.minimum(1, t/.002) * np.clip((2.6-t)/.5, 0, 1) * v * .20
def pad(m, d, v=1.0):
    t = t_(d + 1.5); fr = f(m); y = np.zeros_like(t)
    for det in (-.0035, 0, .0041):
        for k in range(1, 6): y += np.sin(2*np.pi*fr*(1+det)*k*t + rng.random()*6.28) / k**1.9
    env = np.minimum(1, t/.9) * np.clip((d + 1.5 - t)/1.5, 0, 1)
    return y * env * v * .030
def bass(m, d, v=1.0):
    t = t_(d + .3); fr = f(m)
    y = np.sin(2*np.pi*fr*t) + .35*np.sin(4*np.pi*fr*t)*np.exp(-t*4) + .12*np.sin(6*np.pi*fr*t)*np.exp(-t*7)
    return y * np.minimum(1, t/.012) * np.exp(-t*1.3) * np.clip((d+.3-t)/.3, 0, 1) * v * .30
def pluck(m, d=0, v=1.0):                    # pizzicato
    t = t_(.7); fr = f(m); y = sum(np.sin(2*np.pi*fr*k*t)/k**1.3*np.exp(-t*(6+3.2*k)) for k in range(1, 8))
    return y * np.minimum(1, t/.003) * v * .22
def flute(m, d, v=1.0):                      # breathy ocarina
    t = t_(d + .12); fr = f(m); vib = 1 + .0045*np.sin(2*np.pi*5.1*t)*np.clip((t-.2)*3, 0, 1)
    ph = 2*np.pi*np.cumsum(fr*vib)/SR
    y = np.sin(ph) + .16*np.sin(2*ph) + .05*np.sin(3*ph) + .05*bp(rng.normal(size=len(t)), fr*.8, min(fr*2.2, 15000))
    return y * np.minimum(1, t/.05) * np.clip((d+.12-t)/.12, 0, 1) * v * .13
def sleigh(v=1.0):
    t = t_(.35); y = sum(np.sin(2*np.pi*q*t + rng.random()*6)*np.exp(-t*(14+i*2)) for i, q in enumerate([4210, 5330, 6480, 7650, 8890]))
    y += hp(rng.normal(size=len(t)), 6000)*np.exp(-t*30)*.5
    return y * np.minimum(1, t/.004) * v * .02
def brush(v=1.0):
    t = t_(.18); return bp(rng.normal(size=len(t)), 1800, 7000)*np.exp(-t*24)*np.minimum(1, t/.006)*v*.10
def thump(v=1.0):
    t = t_(.35); return np.sin(2*np.pi*(48*t + 38*(1-np.exp(-t*26))/26*2))*np.exp(-t*11)*np.minimum(1, t/.004)*v*.34

class Song:
    def __init__(s, beats, bpm, tail=5.0):
        s.spb = 60/bpm; s.n = int(beats*s.spb*SR); s.dry = np.zeros((s.n + int(tail*SR), 2)); s.wet = np.zeros_like(s.dry)
    def put(s, beat, y, pan=0., rev=.3):
        i = int(beat*s.spb*SR) + int(rng.normal()*.0035*SR); i = max(i, 0); y = y[:len(s.dry)-i]
        l, r = np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4); st = np.stack([y*l, y*r], 1)*1.3
        s.dry[i:i+len(y)] += st; s.wet[i:i+len(y)] += st*rev
    def render(s, name, warmth=7500, room=2.6, peak=.72):
        t = t_(room); ir = np.stack([rng.normal(size=len(t)), rng.normal(size=len(t))], 1)*np.exp(-t*(5.2/room))[:, None]
        ir = hp(lp(ir, 4200), 180); ir[:int(.018*SR)] = 0; ir /= np.sqrt((ir**2).sum(0))
        w = np.stack([fftconvolve(s.wet[:, k], ir[:, k])[:len(s.dry)] for k in (0, 1)], 1)
        x = lp(s.dry + w, warmth, 1); y = x[:s.n].copy(); tl = x[s.n:]; y[:len(tl)] += tl      # fold the tail so the loop is seamless
        y = np.tanh(y/np.abs(y).max()*1.25); save(name, norm(y, peak), .5)
def save(name, x, q=.4):
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, name + '.ogg')
    with sf.SoundFile(p, 'w', SR, 1 if x.ndim == 1 else x.shape[1], format='OGG', subtype='VORBIS') as fh:
        for i in range(0, len(x), SR): fh.write(x[i:i+SR])   # libsndfile dislikes giant vorbis writes
    print(f'{name:14s} {len(x)/SR:6.2f}s  rms {np.sqrt((x**2).mean()):.3f}')

def music_day():
    """'First Flakes' - a slow music-box waltz in F."""
    s = Song(48*3, 88)
    ch = {'F': (41, [57, 60, 64, 67]), 'Am': (45, [55, 60, 64, 67]), 'Dm': (38, [57, 60, 65, 64]), 'Bb': (46, [57, 62, 65, 69]),
          'Gm': (43, [58, 62, 65, 69]), 'C': (36, [58, 62, 65, 67]), 'C7': (36, [58, 60, 64, 67]), 'A7': (45, [55, 61, 64, 67]), 'FA': (45, [57, 60, 65, 69]), 'Bbm': (46, [56, 61, 65, 67])}
    A = ['F', 'Am', 'Dm', 'Bb', 'FA', 'Gm', 'C', 'C7']; A2 = ['F', 'Am', 'Dm', 'Bb', 'Gm', 'C7', 'F', 'F']; B = ['Bb', 'C7', 'Am', 'Dm', 'Gm', 'Bbm', 'F', 'C']
    form = A + A2 + B + A2 + B + A
    mA = [(0,72,2),(2,76,1),(3,79,2),(5,76,1),(6,77,1.5),(7.5,76,.5),(8,74,1),(9,74,3),(12,72,2),(14,69,1),(15,70,1),(16,74,1),(17,77,1),(18,79,3),(21,76,2),(23,74,1)]
    mA2 = [(0,72,2),(2,76,1),(3,79,2),(5,84,1),(6,81,1.5),(7.5,79,.5),(8,77,1),(9,74,3),(12,70,1),(13,74,1),(14,77,1),(15,76,2),(17,74,1),(18,72,4)]
    mB = [(0,77,1),(1,81,1),(2,86,1),(3,84,2),(5,82,1),(6,79,2),(8,76,1),(9,77,3),(12,74,1),(13,77,1),(14,82,1),(15,80,2),(17,77,1),(18,76,2),(20,72,1),(21,74,2)]
    for b, name in enumerate(form):
        r, vo = ch[name]; o = b*3; sec = b//8; v = .82 + .18*np.sin(b/48*2*np.pi)
        s.put(o, bass(r, 2.2, .9), 0, .12)
        for k, m in enumerate(vo): s.put(o, pad(m, 3*s.spb, .9 if sec in (2, 4) else .6), (-.5, .5, -.25, .25)[k], .5)
        s.put(o+1, felt(vo[0], .8, .42*v), -.25, .35); s.put(o+1+.02, felt(vo[2], .8, .36*v), -.2, .35)
        s.put(o+2, felt(vo[1], .8, .34*v), -.2, .35); s.put(o+2+.02, felt(vo[3], .8, .30*v), -.15, .35)
        if sec in (1, 3, 4): s.put(o, sleigh(.5), .4, .4); s.put(o+2, sleigh(.28), .4, .4)
        if sec in (3, 4):
            for q in range(6): s.put(o+q*.5, box(vo[(q*3+b) % 4]+24, 0, .22), .5*np.sin(q), .6)
    for sec, mel in enumerate([mA, mA2, mB, mA2, mB, mA]):
        for (bt, m, d) in mel:
            o = sec*24 + bt; v = .75 + .2*rng.random()
            if sec in (0, 1, 3): s.put(o, box(m+12, 0, v*.9), .15, .55); s.put(o, felt(m, d*s.spb, v*.5), .05, .4)
            if sec in (2,): s.put(o, felt(m, d*s.spb, v*.95), .05, .45)
            if sec in (4,): s.put(o, flute(m, d*s.spb*.95, v*.95), .15, .6)
            if sec in (5,): s.put(o, felt(m, d*s.spb, v*.8), .05, .5); s.put(o+.5, box(m+12, 0, v*.25), -.4, .8)
    s.render('music_day')

def music_night():
    """'Lantern Light' - sparse felt piano for the starry hours."""
    s = Song(32*4, 66, 7); prog = [(38,[57,62,65,69,76]),(34,[58,62,65,69,74]),(41,[57,60,65,67,72]),(36,[55,60,64,67,74]),(38,[57,62,65,69,77]),(43,[58,62,65,70,74]),(34,[58,62,65,69,72]),(45,[57,61,64,67,69])]
    mel = [(0,81,3),(3,79,1),(4,77,3),(7,74,1),(8,76,2),(10,77,1),(11,79,1),(12,74,4),(16,81,3),(19,84,1),(20,82,2),(22,81,2),(24,77,2),(26,76,1),(27,74,1),(28,73,2),(30,76,2)]
    for rep in range(4):
        for b, (r, vo) in enumerate(prog):
            o = rep*32 + b*4; s.put(o, bass(r+ (12 if r < 36 else 0), 3.4, .7), 0, .15)
            for k, m in enumerate(vo[:4]): s.put(o, pad(m, 4*s.spb, 1.0), (-.6,.6,-.3,.3)[k], .7)
            for q, k in enumerate([0, 1, 2, 3, 4, 3, 2, 1]): s.put(o+q*.5, felt(vo[k], .9, .34+.08*(q == 0)), -.3+.12*k, .5)
        for (bt, m, d) in mel:
            o = rep*32+bt; v = .7+.2*rng.random()
            if rep in (1, 3): s.put(o, felt(m, d*s.spb, v*.8), .1, .6)
            if rep == 2: s.put(o, flute(m-0, d*s.spb, v*.8), .1, .8)
            if rep in (2, 3) and d >= 2: s.put(o+1, box(m+12, 0, v*.35), .5, .9)
            if rep == 0 and bt % 8 == 0: s.put(o, box(m+12, 0, v*.5), .3, .9)
    s.render('music_night', 6000, 3.6)

def music_fight():
    """'Mitten Mischief' - bouncy pizzicato for snowball fights."""
    s = Song(32*4, 126, 3); C = {'G':(43,[59,62,67]),'Em':(40,[59,64,67]),'C':(36,[60,64,67]),'D':(38,[57,62,66]),'Bm':(47,[59,62,66]),'Am':(45,[57,60,64]),'B7':(47,[57,63,66])}
    form = ['G','Em','C','D','G','Em','Am','D', 'G','Em','C','D','Em','C','D','G', 'C','D','Bm','Em','Am','D','G','B7', 'Em','C','G','D','Am','C','D','D']
    A = [(0,71,.5),(.5,74,.5),(1,79,1),(2,78,.5),(2.5,76,.5),(3,74,1),(4,76,.5),(4.5,79,.5),(5,83,1),(6,81,.5),(6.5,79,.5),(7,76,1),(8,72,.5),(8.5,76,.5),(9,79,.5),(9.5,76,.5),(10,81,1),(11,79,1),(12,78,.5),(12.5,76,.5),(13,74,.5),(13.5,76,.5),(14,74,2)]
    A2 = A[:12] + [(8,72,.5),(8.5,76,.5),(9,79,1),(10,78,.5),(10.5,79,.5),(11,81,1),(12,83,.5),(12.5,81,.5),(13,78,.5),(13.5,74,.5),(14,79,2)]
    B = [(0,84,1),(1,79,.5),(1.5,76,.5),(2,79,2),(4,81,1),(5,78,.5),(5.5,74,.5),(6,78,2),(8,78,.5),(8.5,79,.5),(9,78,.5),(9.5,74,.5),(10,71,2),(12,76,.5),(12.5,78,.5),(13,79,1),(14,83,2)]
    for b, nm in enumerate(form):
        r, vo = C[nm]; o = b*4; s.put(o, bass(r, .45, .9), 0, .06); s.put(o+2, bass(r+7 if r < 43 else r-5, .4, .75), 0, .06)
        for q in (1, 3): [s.put(o+q, pluck(m, 0, .55), -.3+.2*k, .2) for k, m in enumerate(vo)]
        for q in (1.5, 3.5): s.put(o+q, pluck(vo[1]+12, 0, .3), .35, .25)
        s.put(o, thump(.7), 0, .03); s.put(o+2, thump(.5), 0, .03)
        for q in range(8): s.put(o+q*.5, sleigh(.75 if q % 2 == 0 else .4), .45, .15)
        for q in (1, 3): s.put(o+q, brush(1.), -.3, .12)
    for sec, mel in enumerate([A, B, A, A2, B, A2, A, A2] if False else [A, A2, A, A2, B, B, A, A2]):
        for (bt, m, d) in mel:
            o = sec*16+bt; v = .8+.2*rng.random()
            if sec in (0, 1, 6, 7): s.put(o, pluck(m+12, 0, v*.8), .1, .25); s.put(o, box(m+12, 0, v*.45), .2, .3)
            if sec >= 2: s.put(o, flute(m, d*s.spb*.8, v*.95), .1, .25)
    s.render('music_fight', 9000, 1.3)

# ---------- sound effects ----------
def crunch(d, dens, lo, hi, seed):           # snow = many tiny grain collapses + a soft compress
    r = np.random.default_rng(seed); n = int(d*SR); y = np.zeros(n)
    for _ in range(int(dens*d)):
        i = int(n*r.beta(1.5, 2.6)); L = int(SR*r.uniform(.0012, .005)); g = r.normal(size=L)*np.exp(-np.linspace(0, 5, L)); e = min(n-i, L); y[i:i+e] += g[:e]*r.uniform(.2, 1)
    t = t_(d)[:n]; env = np.minimum(1, t/.02)*np.exp(-t*(3.4/d))
    return bp(y, lo, hi) + .5*bp(r.normal(size=n), lo*.6, hi*.45)*env*.5
def poof(d, seed, low=1.0):
    r = np.random.default_rng(seed); t = t_(d); x = r.normal(size=len(t))
    y = lp(x, 900)*np.exp(-t*22)*1.3*low + bp(x, 900, 5200)*np.exp(-t*15)*.55 + crunch(d, 900, 700, 6500, seed)*np.exp(-t*9)*.5
    y += np.sin(2*np.pi*(95*t - 60*t*t))*np.exp(-t*30)*.5*low
    return fade(y, .002, .05)
def voice(notes, seed=0, bright=1.0):        # wordless little "hehe" / "oh!" voices from two gentle formants
    out = []
    for (m0, m1, d, vow, gap) in notes:
        t = t_(d); k = t/d; fr = f(m0 + (m1-m0)*k)*(1+.012*np.sin(2*np.pi*6.5*t)); ph = 2*np.pi*np.cumsum(fr)/SR
        F = {'a':(850,1500),'e':(560,2100),'i':(380,2600),'o':(520,980),'u':(380,900)}[vow]
        y = np.zeros_like(t)
        for h in range(1, 16):
            q = fr*h; a = sum(np.exp(-((q-c)/(150+.09*c))**2)*w for c, w in zip(F, (1, .5*bright))); y += np.sin(ph*h)*(a+.05/h)/h**.35
        y += .05*bp(np.random.default_rng(seed).normal(size=len(t)), 1500, 6000)
        env = np.sin(np.pi*np.clip(k, 0, 1)**.6)**.8; out += [y*env, np.zeros(int(gap*SR))]
    return lp(np.concatenate(out), 5200)
def loopify(x, xf=.6):
    n = int(xf*SR); a = x[:-n].copy(); w = np.linspace(0, 1, n); w = w[:, None] if x.ndim > 1 else w
    a[:n] = a[:n]*np.sqrt(w) + x[-n:]*np.sqrt(1-w); return a
def sfx():
    for i in range(5): save(f'step{i}', norm(fade(crunch(.21, 1500, 500, 5200, 20+i)), .5))
    for i in range(3): save(f'hit{i}', norm(poof(.42, 40+i), .8))
    save('splat_far', norm(lp(poof(.4, 50), 2500), .55)); save('crumble', norm(poof(.9, 60, 1.4)[:int(.9*SR)] + crunch(.9, 2200, 300, 4500, 61)*.8, .8))
    save('pack', norm(fade(crunch(.34, 2300, 600, 4600, 70)), .5)); save('scoop', norm(fade(crunch(.3, 1300, 400, 3600, 71)), .45))
    t = t_(.34); x = rng.normal(size=len(t)); w = np.exp(-((t-.10)/.065)**2); save('throw', norm(fade(bp(x, 500, 2400)*w + bp(x, 1800, 6000)*w*w*.4), .42))
    t = t_(1.6); save('snowfall_tree', norm(fade(crunch(1.6, 1500, 300, 3800, 80)*np.exp(-t*1.5) + lp(rng.normal(size=len(t)), 500)*np.exp(-t*6)*.5, .02, .4), .6))
    b = np.zeros(int(2.6*SR)); t = t_(2.6)
    for k, a, d in [(1, 1, 1.6), (2.0, .6, 2.2), (2.76, .5, 3), (5.4, .25, 5), (8.1, .1, 8)]: b += a*np.sin(2*np.pi*784*k*t)*np.exp(-t*d)
    save('bell', norm(fade(b, .001, .3), .55))
    def seq(ns, gap, inst, L): 
        y = np.zeros(int(L*SR))
        for i, m in enumerate(ns): g = inst(m, .3); o = int(i*gap*SR); e = min(len(y)-o, len(g)); y[o:o+e] += g[:e]
        return y
    save('point', norm(fade(seq([79, 86], .07, box, 1.0), .001, .3), .45)); save('ouch', norm(fade(seq([74, 70], .09, box, .9), .001, .3), .35))
    save('pickup', norm(fade(seq([77, 81, 84, 89], .075, box, 1.7), .001, .5), .5)); save('done', norm(fade(seq([72, 76, 79, 84, 88], .11, box, 2.4), .001, .6), .55))
    save('win', norm(fade(seq([67, 71, 74, 79, 78, 79, 83, 86], .13, box, 3.0) + .6*seq([55, 59, 62, 67, 66, 67, 71, 74], .13, pluck, 3.0), .001, .6), .6))
    save('click', norm(fade(box(84, 0, 1)[:int(.16*SR)], .001, .08), .3)); save('hover', norm(fade(box(91, 0, 1)[:int(.07*SR)], .001, .04), .12)); save('count', norm(fade(box(79)[:int(.5*SR)], .001, .2), .45)); save('go', norm(fade(seq([84, 88, 91], .02, box, 1.2), .001, .4), .55))
    save('hehe0', norm(voice([(74,72,.10,'e',.05),(75,72,.10,'e',.05),(73,69,.13,'e',.02)], 1), .4)); save('hehe1', norm(voice([(77,75,.09,'i',.05),(78,75,.09,'i',.05),(77,74,.09,'i',.05),(75,71,.12,'i',.02)], 2), .36)); save('hehe2', norm(voice([(70,69,.11,'a',.06),(71,68,.11,'a',.06),(69,64,.15,'a',.02)], 3), .4))
    save('oof0', norm(voice([(74,66,.20,'o',.02)], 4), .4)); save('oof1', norm(voice([(78,70,.17,'u',.02)], 5), .38)); save('yay', norm(voice([(70,78,.16,'e',.0),(78,76,.32,'a',.02)], 6), .42)); save('hum', norm(voice([(69,72,.16,'u',.03),(72,71,.22,'o',.02)], 7, .5), .32))
    for i, (m, w) in enumerate([((71, 69), 'a'), ((72, 73), 'e'), ((69, 70), 'o'), ((74, 72), 'i'), ((70, 67), 'u'), ((73, 71), 'a')]): save(f'say{i}', norm(voice([(*m, .095, w, .015)], 20+i, .7), .26))      # one murmured syllable each
    # the cat: a purr is a small thump some 26 times a second, a little lower breathing in than out; a chirp; a meow that opens and closes
    n = 4; t = t_(n); br = .5 + .5*np.sin(2*np.pi*t/2); rate = 25 + 3*np.round(br); ph = np.cumsum(rate)/SR; saw = ph % 1; thump = np.exp(-saw*9)
    y = lp(rng.normal(size=len(t)), 420)*thump*2.2 + np.sin(2*np.pi*74*t)*thump*.5 + bp(rng.normal(size=len(t)), 300, 1400)*thump*.35; save('purr', norm(loopify(y*(.55 + .45*np.abs(np.sin(np.pi*t/1))**.5), .4), .34))
    def mew(d, pitch, f1, f2, am=0.0):
        t = t_(d); k = t/d; fr = np.interp(k, *pitch); ph = 2*np.pi*np.cumsum(fr)/SR; a1 = np.interp(k, *f1); a2 = np.interp(k, *f2); y = np.zeros_like(t)
        for h in range(1, 14): q = fr*h; y += np.sin(ph*h)*(np.exp(-((q-a1)/260)**2) + .6*np.exp(-((q-a2)/380)**2) + .04/h)/h**.3
        return fade(lp(y*np.sin(np.pi*np.clip(k, 0, 1)**.55)**.9*(1 - am*(.5 + .5*np.sin(2*np.pi*27*t))), 6000), .01, .05)
    save('mrrp', norm(mew(.30, ([0, .6, 1], [430, 560, 760]), ([0, 1], [500, 800]), ([0, 1], [1500, 2300]), .75), .34))
    save('meow', norm(mew(.72, ([0, .25, .6, 1], [560, 760, 700, 470]), ([0, .35, .7, 1], [420, 950, 850, 420]), ([0, .35, .7, 1], [2400, 1900, 1400, 900])), .36))
    t = t_(.17); g = np.exp(-((t-.05)/.04)**2); y = sum(np.sin(2*np.pi*np.cumsum(430*(1+.35*np.exp(-t*20)))/SR*h)/h**.9 for h in range(1, 9))
    save('bark', norm(fade(bp(y + rng.normal(size=len(t))*.35, 350, 2300)*g, .003, .03), .4))
    y = np.concatenate([bp(rng.normal(size=int(.13*SR)), 900, 3000)*np.hanning(int(.13*SR))*(1 if i % 2 == 0 else .6) if j == 0 else np.zeros(int(.07*SR)) for i in range(5) for j in (0, 1)]); save('pant', norm(y, .16))
    t = t_(.55); y = bp(rng.normal(size=len(t)), 700, 3200)*np.exp(-((t-.2)/.13)**2)*(1+.6*np.sin(2*np.pi*31*t)); save('sip', norm(np.concatenate([fade(y), voice([(67,64,.38,'a',.05)], 9, .4)*.35]), .3))
    # loops
    n = 9; t = t_(n); st = lambda a, b: np.stack([bp(rng.normal(size=len(t)), a, b) for _ in (0, 1)], 1)
    g = (.6 + .28*np.sin(2*np.pi*t/4.1) + .12*np.sin(2*np.pi*t/1.7))[:, None]; save('wind', norm(loopify(st(140, 620)*g + st(500, 1300)*g**3*.22, 1.5), .4))
    y = st(80, 420)*.35
    for _ in range(150):
        i = rng.integers(0, len(t)-3000); L = int(rng.integers(60, 900)); p = rng.random(); g2 = rng.normal(size=L)*np.exp(-np.linspace(0, 7, L))*rng.pareto(2.6)*.8; y[i:i+L, 0] += g2*(1-p); y[i:i+L, 1] += g2*p
    save('fire', norm(np.tanh(loopify(lp(hp(y, 90), 6500), .8)*1.6), .5))
    t = t_(4); s1 = bp(rng.normal(size=len(t)), 300, 2600)*(.8+.2*np.sin(2*np.pi*t*3.2)) + .4*crunch(4, 800, 800, 5000, 90); save('slide', norm(loopify(s1, .5), .45))
    s2 = bp(rng.normal(size=len(t)), 2400, 6800)*(.55+.45*np.abs(np.sin(2*np.pi*t*1.0))**2); save('skate', norm(loopify(s2, .5), .22)); s3 = crunch(4, 2600, 260, 3000, 91) + .3*lp(rng.normal(size=len(t)), 300); save('roll', norm(loopify(s3, .5), .45))
w = sys.argv[1] if len(sys.argv) > 1 else 'all'
jobs = {'day': music_day, 'night': music_night, 'fight': music_fight, 'sfx': sfx}
for k, fn in jobs.items():
    if w in ('all', k): fn()
