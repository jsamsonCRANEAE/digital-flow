#!/usr/bin/env python3
"""Synthesises every sound in Mitten Hollow from scratch (no samples, no licences to worry about).
Usage: python3 tools/make_audio.py [day|night|fight|lane|waltz|lullaby|sfx|more|cues|all]      needs: numpy scipy soundfile"""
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

def tune_lane():
    """'Lantern Lane' - a little shuffle for looking in shop windows."""
    s = Song(32*4, 104, 4); C = {'F':(41,[57,60,65,69]),'Dm':(38,[57,62,65,69]),'Bb':(46,[58,62,65,70]),'C7':(36,[58,60,64,67]),'Gm':(43,[58,62,67,70]),'Am':(45,[57,60,64,69]),'D7':(38,[54,60,62,66]),'G7':(43,[53,59,62,65])}
    form = ['F','Dm','Gm','C7','F','Dm','Gm','C7', 'F','Dm','Gm','C7','Am','D7','Gm','C7', 'Bb','C7','Am','Dm','Bb','G7','C7','C7', 'F','Dm','Gm','C7','Am','D7','Gm','F']
    A = [(0,72,1),(1,69,.67),(1.67,72,.33),(2,77,1.5),(4,76,.67),(4.67,74,.33),(5,72,1),(6,69,1.5),(8,70,.67),(8.67,74,.33),(9,79,1),(10,77,.67),(10.67,74,.33),(11,70,1),(12,72,.67),(12.67,70,.33),(13,67,1),(14,64,1.5)]
    A2 = A[:12] + [(12,72,.67),(12.67,74,.33),(13,76,1),(14,77,1.6)]
    B = [(0,74,1),(1,77,.67),(1.67,74,.33),(2,70,1.5),(4,72,1),(5,76,.67),(5.67,72,.33),(6,67,1.5),(8,69,1),(9,72,1),(10,76,1),(11,74,.67),(11.67,72,.33),(12,74,1),(13,69,1),(14,65,1.5)]
    B2 = [(0,74,1),(1,77,1),(2,82,1.5),(4,81,.67),(4.67,79,.33),(5,77,1),(6,74,1.5),(8,76,.67),(8.67,77,.33),(9,79,1),(10,76,1),(11,72,1),(12,79,1),(13,82,.67),(13.67,79,.33),(14,76,1),(15,72,.9)]
    for b, nm in enumerate(form):
        r, vo = C[nm]; o = b*4; s.put(o, bass(r, .5, .85), 0, .08); s.put(o+2, bass(r+7 if r < 43 else r-5, .45, .7), 0, .08)
        for q in (1, 3):
            for k, m in enumerate(vo[1:]): s.put(o+q, pluck(m, 0, .42), -.35+.2*k, .25)
        for q in (1.67, 3.67): s.put(o+q, felt(vo[2], .25, .22), .3, .3)
        for q in range(4): s.put(o+q, sleigh(.55 if q % 2 else .3), .45, .2); s.put(o+q+.67, sleigh(.2), .45, .2)
        for q in (1, 3): s.put(o+q, brush(.7), -.3, .15)
        if b >= 16 and b < 24:
            for k, m in enumerate(vo): s.put(o, pad(m, 4*s.spb, .5), (-.5,.5,-.25,.25)[k], .5)
    for sec, mel in enumerate([A, A2, A, A2, B, B2, A, A2]):
        for (bt, m, d) in mel:
            o = sec*16+bt; v = .8+.2*rng.random()
            if sec in (0, 1): s.put(o, box(m+12, 0, v*.95), .15, .4); s.put(o, felt(m, d*s.spb*.7, v*.35), .05, .3)
            if sec in (2, 3, 6, 7): s.put(o, flute(m, d*s.spb*.85, v*.95), .12, .35)
            if sec in (6, 7): s.put(o, box(m+12, 0, v*.5), -.2, .5)
            if sec in (4, 5): s.put(o, felt(m, d*s.spb*.9, v*.85), .05, .4); s.put(o, box(m+12, 0, v*.35), .3, .5)
    s.render('tune_lane', 8200, 1.6)

def tune_waltz():
    """'Skater's Waltz' - round and round, in D."""
    s = Song(48*3, 138, 4); C = {'D':(38,[57,62,66]),'A7':(45,[55,61,64]),'Bm':(47,[59,62,66]),'G':(43,[59,62,67]),'Em':(40,[59,64,67]),'F#m':(42,[57,61,66]),'E7':(40,[56,62,64])}
    form = ['D','D','A7','A7','A7','A7','D','D', 'D','D','G','G','Em','A7','D','D', 'Bm','Bm','F#m','F#m','G','G','E7','A7', 'D','D','A7','A7','A7','A7','D','D', 'Bm','F#m','G','D','Em','E7','A7','A7', 'D','D','G','G','Em','A7','D','D']
    A = [(0,78,2),(2,79,1),(3,81,3),(6,79,2),(8,78,1),(9,76,3),(12,79,2),(14,81,1),(15,83,3),(18,81,2),(20,79,1),(21,78,3)]
    A2 = [(0,78,2),(2,81,1),(3,86,3),(6,83,2),(8,81,1),(9,79,3),(12,76,1),(13,79,1),(14,83,1),(15,81,1),(16,79,1),(17,76,1),(18,74,5)]
    B = [(0,74,1),(1,78,1),(2,83,1),(3,81,2),(5,78,1),(6,73,1),(7,78,1),(8,81,1),(9,78,3),(12,83,2),(14,81,1),(15,79,2),(17,76,1),(18,80,2),(20,83,1),(21,81,3)]
    for b, nm in enumerate(form):
        r, vo = C[nm]; o = b*3; s.put(o, bass(r, .5, .95), 0, .1)
        for q in (1, 2):
            for k, m in enumerate(vo): s.put(o+q, pluck(m, 0, .42), -.3+.25*k, .3)
        if b % 2 == 0: s.put(o, sleigh(.5), .4, .3)
        if b//8 in (2, 4, 5):
            for k, m in enumerate(vo): s.put(o, pad(m, 3*s.spb, .8), (-.5,.5,0)[k], .5)
    for sec, mel in enumerate([A, A2, B, A, B, A2]):
        for (bt, m, d) in mel:
            o = sec*24+bt; v = .8+.2*rng.random()
            if sec in (0, 1, 5): s.put(o, box(m+12, 0, v), .1, .5); s.put(o, felt(m, d*s.spb*.8, v*.4), 0, .4)
            if sec in (2, 3, 5): s.put(o, flute(m, d*s.spb*.95, v*.9), .15, .5)
            if sec == 4: s.put(o, felt(m, d*s.spb, v*.9), 0, .45); s.put(o, felt(m+12, d*s.spb, v*.3), .3, .5)
    s.render('tune_waltz', 8000, 2.2)

def tune_lullaby():
    """'Star's Lullaby' - slow, and mostly stars. In G flat, because it is late."""
    s = Song(32*3, 72, 7); C = [(42,[58,61,66,70]),(39,[58,61,63,70]),(47,[59,63,66,70]),(37,[56,59,61,65])]
    form = [0,0,1,1,2,2,3,3, 0,0,1,1,2,3,0,0, 2,2,0,0,1,1,3,3, 0,0,1,1,2,3,0,0]
    A = [(0,73,3),(3,70,2),(5,68,1),(6,66,3),(9,70,3),(12,71,2),(14,70,1),(15,68,3),(18,65,2),(20,66,1),(21,68,3)]; A2 = [(0,73,3),(3,70,2),(5,73,1),(6,78,3),(9,75,3),(12,71,2),(14,73,1),(15,68,3),(18,66,6)]
    B = [(0,75,2),(2,78,1),(3,83,3),(6,82,2),(8,78,1),(9,73,3),(12,75,2),(14,78,1),(15,82,3),(18,80,5)]
    for b, i in enumerate(form):
        r, vo = C[i]; o = b*3; s.put(o, bass(r, 2.4, .6), 0, .2)
        for k, m in enumerate(vo): s.put(o, pad(m, 3*s.spb, .9), (-.6,.6,-.3,.3)[k], .7)
        for q, k in enumerate([0, 2, 3, 1, 3, 2]): s.put(o+q*.5, felt(vo[k], .8, .26), -.3+.15*k, .5)
        if b % 2 == 0: s.put(o+1.5, box(vo[3]+24, 0, .22), .6, .9); s.put(o+2, box(vo[2]+24, 0, .16), .5, .9)
    for sec, mel in enumerate([A, A2, B, A2]):
        for (bt, m, d) in mel: o = sec*24+bt; v = .7+.2*rng.random(); s.put(o, box(m+12, 0, v*.8), .15, .8); s.put(o, felt(m, d*s.spb, v*(.35 if sec < 2 else .6)), 0, .5)
    s.render('tune_lullaby', 6200, 3.6)

def tune_sleigh():
    """'One Horse Open Sleigh' by James Lord Pierpont, 1857, which everybody calls Jingle Bells. Our own setting, for four reindeer and a music box."""
    s = Song(48*4, 104, 4); C = {'F':(41,[57,60,65,69]),'Bb':(46,[58,62,65,70]),'C7':(36,[58,60,64,67]),'Gm':(43,[58,62,67,70]),'G7':(43,[59,62,65,71]),'Dm':(38,[57,62,65,69]),'F2':(45,[57,60,65,69])}
    V = ['F','F','F2','Bb','Gm','C7','C7','F','F','F','F2','Bb','Gm','C7','C7','F']; R = ['F','F2','F','Dm','Bb','F','G7','C7','F','F2','F','Dm','Bb','F2','C7','F']
    a = lambda o, *n: [(o+i, m, 1) for i, m in enumerate(n)]
    ver = a(0,60,69,67,65)+[(4,60,3),(7,60,.5),(7.5,60,.5)]+a(8,60,69,67,65)+[(12,62,3.6)]+a(16,62,70,69,67)+[(20,64,3.6)]+a(24,72,72,70,67)+[(28,69,3.6)]
    ver += a(32,60,69,67,65)+[(36,60,3.6)]+a(40,60,69,67,65)+[(44,62,3),(47,62,.9)]+a(48,62,70,69,67)+a(52,72,72,72,72)+a(56,74,72,70,67)+[(60,65,2),(62,72,1.6)]
    ref = [(0,69,1),(1,69,1),(2,69,1.8),(4,69,1),(5,69,1),(6,69,1.8),(8,69,1),(9,72,1),(10,65,1.5),(11.5,67,.5),(12,69,3.6)]+[(16,70,1),(17,70,1),(18,70,1.5),(19.5,70,.5),(20,70,1),(21,69,1),(22,69,1),(23,69,.5),(23.5,69,.5),(24,69,1),(25,67,1),(26,67,1),(27,69,1),(28,67,2),(30,72,1.8)]
    ref2 = [q for q in ref if q[0] < 24]+[(24,72,1),(25,72,1),(26,70,1),(27,67,1),(28,65,3.4)]      # the same again, with another ending
    form = R + V + R
    for b, nm in enumerate(form):
        r, vo = C[nm]; o = b*4; mid = 16 <= b < 32; s.put(o, bass(r, .55, .8), 0, .08); s.put(o+2, bass(r+7 if r < 43 else r-5, .45, .62), 0, .08)
        for q in (1, 3):
            for k, m in enumerate(vo[1:]): s.put(o+q, pluck(m, 0, .36), -.35+.2*k, .25)
        for q in range(8): s.put(o+q*.5, sleigh((.62 if q % 4 == 0 else .42) if q % 2 == 0 else .24), .4 if q % 2 else -.4, .25)      # they trot all the way through
        if mid:
            for k, m in enumerate(vo): s.put(o, pad(m, 4*s.spb, .5), (-.5,.5,-.25,.25)[k], .5)
        else:
            for q in (1, 3): s.put(o+q, brush(.55), -.3, .15)
    for st, mel, how in ((0, ref, 'box'), (32, ref2, 'box'), (64, ver, 'flute'), (128, ref, 'both'), (160, ref2, 'both')):
        for (bt, m, d) in mel:
            o = st+bt; v = .8+.2*rng.random()
            if how in ('box', 'both'): s.put(o, box(m+12, 0, v*.9), .15, .45); s.put(o, felt(m, d*s.spb*.8, v*.40), .05, .35)
            if how in ('flute', 'both'): s.put(o, flute(m if how == 'flute' else m, d*s.spb*.9, v*(.95 if how == 'flute' else .55)), -.12, .4)
            if how == 'both' and d >= 1: s.put(o+.02, box(m+(8 if m in (69, 64, 62) else 9), 0, v*.28), -.3, .5)
    s.render('tune_sleigh', 8400, 1.8)

def dragon(): # wings, a small opinion, and a warm sneeze
    r = np.random.default_rng(41); t = t_(.42); y = bp(r.normal(size=len(t)), 90, 900)*np.exp(-((t-.13)/.075)**2) + .35*bp(r.normal(size=len(t)), 700, 2600)*np.exp(-((t-.10)/.045)**2); save('flap', norm(fade(y, .01, .12), .5))
    t = t_(.62); f0 = np.interp(t, [0, .10, .32, .62], [210, 300, 255, 150]); ph = 2*np.pi*np.cumsum(f0*(1+.05*np.sin(2*np.pi*27*t)))/SR; rattle = .62 + .38*np.sign(np.sin(2*np.pi*31*t))*np.minimum(1, t/.1); y = sum(np.sin(ph*h)/h**1.1 for h in range(1, 12))*rattle
    y = bp(y, 260, 2400) + .3*bp(r.normal(size=len(t)), 900, 3200)*.4; save('chirr', norm(fade(y*np.minimum(1, t/.03)*np.interp(t, [0, .45, .62], [1, .8, 0]), .005, .06), .42))
    t = t_(.85); n = r.normal(size=len(t)); y = lp(n, 700)*1.6*np.interp(t, [0, .05, .4, .85], [0, 1, .5, 0]) + .5*bp(n, 700, 3000)*np.interp(t, [0, .03, .25, .85], [0, 1, .3, 0]) + .25*bp(r.normal(size=len(t))*(r.random(len(t)) > .996)*9, 1500, 6000); save('whoof', norm(fade(np.tanh(y*1.2), .004, .15), .55))

def home(): # a door, boards, cushions, a cookie
    r = np.random.default_rng(77); t = t_(.75); y = lp(r.normal(size=len(t)), 420)*np.exp(-((t-.05)/.02)**2)*2.2 + .5*np.sin(2*np.pi*np.interp(t, [0, .2, .5], [170, 260, 205])*t)*bp(r.normal(size=len(t)), 200, 900)*np.exp(-((t-.26)/.10)**2)*2 + lp(r.normal(size=len(t)), 300)*np.exp(-((t-.56)/.03)**2)*2.6; save('door', norm(fade(y, .003, .1), .5))
    for i in range(3): t = t_(.20); y = sum(np.sin(2*np.pi*q*t+r.random()*6)*np.exp(-t*(26+k*9))*a for k, (q, a) in enumerate([(118+i*9, 1), (205+i*13, .55), (361+i*17, .25)])) + .35*lp(r.normal(size=len(t)), 900)*np.exp(-t*60); save('board%d' % i, norm(fade(y, .002, .05), .4))
    t = t_(.45); y = lp(r.normal(size=len(t)), 520)*np.interp(t, [0, .04, .16, .45], [0, 1, .45, 0]) + .3*bp(r.normal(size=len(t)), 500, 1700)*np.interp(t, [0, .05, .2, .45], [0, .8, .2, 0]); save('cushion', norm(fade(y, .004, .1), .34))
    t = t_(.42); y = np.zeros(len(t))
    for q in (0, .07, .13, .22, .29): y += bp(r.normal(size=len(t)), 900, 5200)*np.exp(-((t-q-.015)/.011)**2)*(1-q)
    save('crunch', norm(fade(y, .002, .06), .4))

def little(): # one small voice for each
    r = np.random.default_rng(91)
    def peep(name, d, f, wob=0, n=1, gap=.12, nz=.1, h=3):
        L = d*n + gap*(n-1) + .05; y = np.zeros(int(L*SR))
        for i in range(n):
            t = t_(d); fr = np.interp(t/d, *f)*(1+wob*np.sin(2*np.pi*32*t)); ph = 2*np.pi*np.cumsum(fr)/SR; g = sum(np.sin(ph*k)/k**1.6 for k in range(1, h+1)) + nz*bp(r.normal(size=len(t)), 1200, 6000); g *= np.sin(np.pi*np.minimum(1, t/d))**.6; o = int(i*(d+gap)*SR); y[o:o+len(g)] += g*(1-.18*i)
        save('peep_'+name, norm(fade(y, .003, .02), .34))
    peep('bunny', .07, ([0, .5, 1], [900, 1300, 1000]), 0, 2, .05, .5, 2); peep('fox', .13, ([0, .3, 1], [620, 980, 560]), .03, 2, .09, .25, 5); peep('penguin', .20, ([0, .25, 1], [330, 470, 300]), .10, 2, .07, .2, 9)
    peep('hedgehog', .06, ([0, .5, 1], [420, 560, 380]), .05, 4, .05, 1.6, 3); peep('duckling', .09, ([0, .3, 1], [2100, 3100, 2300]), .02, 3, .07, .05, 2); peep('panda', .16, ([0, .4, 1], [760, 1180, 820]), .08, 2, .06, .2, 4)

def lift(): # the big wheel turning under its roof: a low hum, and the rope running over something that could use oil
    r = np.random.default_rng(77); d = 3.0; t = t_(d); hum = sum(np.sin(2*np.pi*f*t + .6*np.sin(2*np.pi*.7*t))/k for k, f in enumerate([58, 87, 116, 174], 1)); clack = np.zeros(len(t))
    for k in range(9): o = int((.1 + k*.33)*SR); q = t_(.05); clack[o:o+len(q)] += np.exp(-q*110)*np.sin(2*np.pi*(420 if k % 3 else 510)*q)*.5
    squeak = np.sin(2*np.pi*(1250 + 90*np.sin(2*np.pi*.33*t))*t)*np.maximum(0, np.sin(2*np.pi*.33*t))**6*.05; save('liftwheel', norm(fade(hum*.5 + clack + squeak + bp(r.normal(size=len(t)), 120, 700)*.25, .3, .5), .35))

def naughty(): # a tin whistle that tells on you, a roof full of snow coming down, and little birds round your head
    r = np.random.default_rng(52); y = np.zeros(int(.62*SR))
    for k, (o, f, d) in enumerate([(0, 1180, .13), (.16, 1180, .13), (.32, 1570, .26)]):
        t = t_(d); q = np.sin(2*np.pi*(f*t + 9*np.sin(2*np.pi*31*t)/31)) + .25*np.sin(4*np.pi*f*t) + .12*bp(r.normal(size=len(t)), f*.8, f*1.3); a = int(o*SR); y[a:a+len(t)] += fade(q*np.minimum(1, t/.012), .004, .05)
    save('tattle', norm(fade(y, .002, .05), .36))
    t = t_(1.5); n = r.normal(size=len(t)); y = np.sin(2*np.pi*(62*t - 16*t*t))*np.exp(-t*5)*1.3 + lp(n, 420)*3.2*np.interp(t, [0, .02, .3, 1.5], [0, 1, .45, 0]) + .35*bp(n, 900, 5200)*np.interp(t, [0, .03, .5, 1.5], [0, 1, .35, 0]); save('whump', norm(fade(np.tanh(y*1.1), .003, .4), .7))
    y = np.zeros(int(2.1*SR))
    for k in range(13): o = int((.02 + k*.145)*SR); f = [2093, 2637, 2349, 3136][k % 4]*(1 - .018*k); t = t_(.20); q = np.sin(2*np.pi*(f*t + 60*np.sin(2*np.pi*14*t)/14))*np.exp(-t*15); y[o:o+len(t)] += q*(1 - k/17)
    save('dizzy', norm(fade(y, .004, .2), .26))

def cameras(): # every shutter sounds like itself: cloth, a mirror, a leaf, a big mirror, and a motor that pushes the picture out
    r = np.random.default_rng(64)
    def hit(y, at, f, d, v, n=.5, lo=300, hi=6000): # something small and hard meets something else
        t = t_(d); q = (np.sin(2*np.pi*f*t)*.6 + np.sin(2*np.pi*f*2.37*t)*.3)*np.exp(-t*34) + n*bp(r.normal(size=len(t)), lo, hi)*np.exp(-t*60); a = int(at*SR); y[a:a+len(t)] += q*v
    y = np.zeros(int(.30*SR)); hit(y, .004, 900, .10, .35, .8, 900, 5200); t = t_(.05); y[int(.018*SR):int(.018*SR)+len(t)] += bp(r.normal(size=len(t)), 700, 3600)*np.hanning(len(t))*.35; hit(y, .060, 640, .10, .30, .7, 600, 4200); save('cam_soft', norm(fade(y, .002, .06), .30))
    y = np.zeros(int(.38*SR)); hit(y, .004, 300, .16, .9, 1.0, 200, 3800); hit(y, .045, 1500, .08, .4, .8, 1200, 7000); hit(y, .105, 260, .18, .8, .9, 180, 3200); save('cam_slr', norm(fade(y, .002, .08), .50))
    y = np.zeros(int(.16*SR)); hit(y, .004, 2300, .05, .5, .7, 2000, 8000); hit(y, .022, 1700, .05, .35, .5, 1500, 7000); save('cam_leaf', norm(fade(y, .002, .04), .26))
    y = np.zeros(int(.55*SR)); hit(y, .004, 150, .28, 1.0, .8, 120, 1600); hit(y, .035, 420, .16, .6, .9, 300, 3000); hit(y, .125, 120, .30, .7, .7, 100, 1400); save('cam_big', norm(fade(y, .002, .12), .60))
    y = np.zeros(int(.46*SR))
    for k in range(9): hit(y, .02 + k*.036, 1300 + 60*(k % 3), .04, .25 + .02*k, .8, 1500, 7000)
    hit(y, .37, 700, .08, .5, .7, 600, 4000); save('cam_wind', norm(fade(y, .002, .05), .26))
    t = t_(1.35); f = 118 + 26*np.minimum(1, t/.12) - 30*np.maximum(0, (t - 1.15)/.2); ph = 2*np.pi*np.cumsum(f)/SR; y = (np.sin(ph) + .6*np.sin(2*ph + .4) + .45*np.sin(5*ph) + .3*np.sin(9*ph + 1))*(.8 + .2*np.sin(2*np.pi*23*t)) + .5*bp(r.normal(size=len(t)), 900, 4200); save('cam_motor', norm(fade(y*np.minimum(1, t/.03), .01, .12), .30))
    y = np.zeros(int(.22*SR)); t = t_(.14); y[:len(t)] += bp(r.normal(size=len(t)), 400, 2600)*np.hanning(len(t))*.5; hit(y, .12, 1100, .06, .25, .6, 900, 5000); save('cam_up', norm(fade(y, .004, .05), .22))

def more(): # bells on a sled, a unicorn, and somebody who would rather not be seen
    t = t_(.9); r = np.random.default_rng(5); y = sum(np.sin(2*np.pi*q*t + r.random()*6)*np.exp(-t*(7+i*1.6))*a for i, (q, a) in enumerate([(2110, .7), (2790, 1), (3340, .8), (4210, .6), (5330, .4), (6480, .25)]))
    y = y*(1 - .55*np.exp(-((t-.06)/.02)**2)) + .7*np.roll(y, int(.11*SR))*(t > .11) + .4*np.roll(y, int(.21*SR))*(t > .21); save('jingle', norm(fade(y, .002, .2), .34))
    def seq(ns, gap, L, v=1.0):
        y = np.zeros(int(L*SR))
        for i, m in enumerate(ns): g = box(m, 0, v*(1-.04*i)); o = int(i*gap*SR); e = min(len(y)-o, len(g)); y[o:o+e] += g[:e]
        return y
    save('shimmer', norm(fade(seq([84, 88, 91, 95, 98, 100, 103, 107], .055, 2.2) + .5*seq([72, 79, 84], .16, 2.2), .001, .7), .38))
    def horse(d, hz, trem, dep, f1, f2, seed): # a throat that flutters
        t = t_(d); k = t/d; fr = np.interp(k, *hz)*(1 + .05*np.sin(2*np.pi*trem*t)); ph = 2*np.pi*np.cumsum(fr)/SR; y = np.zeros_like(t)
        for h in range(1, 16): q = fr*h; y += np.sin(ph*h)*(np.exp(-((q-f1)/330)**2) + .6*np.exp(-((q-f2)/520)**2) + .05/h)/h**.25
        y += .16*bp(np.random.default_rng(seed).normal(size=len(t)), 700, 3800)
        return fade(lp(y*np.sin(np.pi*np.clip(k, 0, 1)**.5)**.8*(1 - dep*(.5 + .5*np.sin(2*np.pi*trem*t))), 5200), .01, .08)
    save('nicker', norm(horse(.75, ([0, .3, 1], [300, 350, 250]), 21, .85, 700, 1500, 3), .34)); save('whinny', norm(horse(1.35, ([0, .18, .45, 1], [520, 900, 780, 380]), 13, .6, 1000, 2100, 4), .36))
    t = t_(.55); save('snort', norm(fade(bp(np.random.default_rng(6).normal(size=len(t)), 260, 2400)*np.exp(-((t-.16)/.12)**2)*(.6 + .4*np.sin(2*np.pi*34*t)), .005, .1), .26))
    for i in range(3): save(f'hoof{i}', norm(fade(crunch(.17, 1300, 380, 3600, 130+i) + .5*lp(np.random.default_rng(140+i).normal(size=int(.17*SR)), 240)*np.exp(-t_(.17)*34)*6, .001, .03), .46))
    save('hoho', norm(voice([(52, 49, .20, 'o', .07), (51, 48, .20, 'o', .07), (50, 45, .34, 'o', .03)], 12, .5), .34)); save('shh', norm(fade(bp(np.random.default_rng(8).normal(size=int(.7*SR)), 2200, 7200)*np.sin(np.pi*np.linspace(0, 1, int(.7*SR))**.6), .02, .1), .16))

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
def cues(): # five things to know with your eyes closed, and a mug that rattles
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR))
    d = .44; t = t_(d); k = t/d; hz = 430*(2.6**k)*(1 + .02*np.sin(2*np.pi*19*t)); ph = 2*np.pi*np.cumsum(hz)/SR; x = N(200, d)      # a snowball on its way: a flutter that climbs
    y = (bp(x, 350, 900)*(1-k) + bp(x, 700, 1900)*k)*2.0 + .8*np.sin(ph) + .25*np.sin(2*ph); save('coming', norm(fade(y*(.35+.65*k)*(.62+.38*np.sin(2*np.pi*19*t)), .012, .05), .5))
    d = .62; t = t_(d); y = bp(N(201, d), 380, 1500)*(np.exp(-t*60) + .7*np.exp(-np.abs(t-.022)*90)*(t > .022))*1.6      # caught: two mittens clap, and a strum
    for i, m in enumerate([72, 76, 79, 84]): g = pluck(m, 0, 1.0); o = int((.03+.022*i)*SR); e = min(len(y)-o, len(g)); y[o:o+e] += 1.5*g[:e]
    save('caught', norm(fade(y, .001, .15), .62))
    def reed(m, d, v=1.0): t = t_(d); q = f(m)*(1+.01*np.sin(2*np.pi*6*t)); ph = 2*np.pi*np.cumsum(q)/SR; return sum(np.sin(ph*h)/h**.75 for h in (1, 3, 4, 5, 7))*np.minimum(1, t/.008)*np.clip((d-t)/.03, 0, 1)*v
    y = np.zeros(int(.85*SR))
    for i, (m, l) in enumerate([(62, .085), (61, .085), (60, .085), (56, .22)]): g = reed(m, l); o = int(.135*i*SR); y[o:o+len(g)] += g      # a thief: on tiptoe, downstairs
    save('thief', norm(fade(lp(y, 2600), .001, .1), .6))
    t = t_(.34); g = sum(a*np.sin(2*np.pi*q*t)*np.exp(-t*r) for q, a, r in [(1240, 1, 13), (1870, .8, 16), (3310, .35, 30), (4720, .15, 40)]); y = g.copy(); o = int(.075*SR); y[o:] += .6*g[:-o]; save('clink', norm(fade(y, .001, .08), .6))
    def horn(m, d): t = t_(d); q = f(m)*(1 - .03*np.exp(-t*30)); ph = 2*np.pi*np.cumsum(q)/SR; b = np.minimum(1, t/.09); return sum(np.sin(ph*h)*b**(h*.5)/h**.8 for h in range(1, 9))*np.minimum(1, t/.03)*np.clip((d-t)/.12, 0, 1)
    y = np.zeros(int(1.35*SR)); a, b = horn(55, .34), horn(62, .85); y[:len(a)] += a; o = int(.32*SR); y[o:o+len(b)] += b; save('wave', norm(fade(lp(y, 2200), .001, .2), .6))      # here they come: somebody blows a horn
    t = t_(.32); y = sum(a*np.sin(2*np.pi*q*t)*np.exp(-t*r) for q, a, r in [(1319, 1, 11), (1979, .55, 15), (2637, .3, 22)]); save('gold', norm(fade(y, .001, .1), .5))      # now!
def seaside(): # everybody who lives by the sea, something that falls in, and the sea itself
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR))
    def throat(d, pitch, f1, f2, rough=0.0, rate=24.0, seed=300, air=.08, width=(190, 320)): # a voice: a pitch that moves, two places in the throat where it rings, and how much it creaks
        t = t_(d); k = t/d; fr = np.interp(k, *pitch); ph = 2*np.pi*np.cumsum(fr)/SR; a1 = np.interp(k, *f1); a2 = np.interp(k, *f2); y = np.zeros_like(t)
        for h in range(1, 26): q = fr*h; y += np.sin(ph*h + h*h*.7)*(np.exp(-((q-a1)/width[0])**2) + .5*np.exp(-((q-a2)/width[1])**2) + .03/h)/h**.25*(q < 9000)
        y *= 1 - rough*(.5 + .5*np.sign(np.sin(2*np.pi*np.cumsum(rate*(1+.25*np.sin(2*np.pi*3.1*t)))/SR)))*.9; return lp(y + air*bp(N(seed, d)[:len(t)], 400, 3200), 7000)
    d = .62; t = t_(d); g = np.minimum(1, t/.04)*np.exp(-np.maximum(t-.30, 0)*11)*(.55+.45*np.exp(-((t-.13)/.11)**2))      # somebody lay comfortably
    save('seal', norm(fade(throat(d, ([0, .25, 1], [118, 132, 84]), ([0, .3, 1], [330, 480, 300]), ([0, 1], [1050, 800]), .55, 31, 301, .25)*g, .006, .08), .5))
    y = np.zeros(int(.46*SR))
    for o, l, a, b in [(0, .15, 1500, 2350), (.19, .20, 1700, 2700)]: t = t_(l); k = t/l; hz = a + (b-a)*np.sin(np.pi*k**.7); ph = 2*np.pi*np.cumsum(hz)/SR; g = (np.sin(ph) + .35*np.sin(2*ph) + .1*np.sin(3*ph))*np.sin(np.pi*k)**.7; i = int(o*SR); y[i:i+len(g)] += g
    save('otter', norm(fade(y, .002, .03), .34))
    d = .85; t = t_(d); g = np.sin(np.pi*np.clip(t/d, 0, 1)**.7)**.6
    save('puffin', norm(fade(throat(d, ([0, .35, .7, 1], [150, 205, 190, 120]), ([0, .4, 1], [420, 720, 380]), ([0, .4, 1], [1000, 1350, 900]), .75, 27, 302, .12)*g, .01, .1), .42))
    y = np.zeros(int(1.7*SR))
    for i, (o, l, top) in enumerate([(0, .42, 1180), (.48, .46, 1120), (1.0, .55, 1010)]): g = throat(l, ([0, .12, .5, 1], [top*.72, top, top*.86, top*.55]), ([0, .2, 1], [1500, 2300, 1300]), ([0, 1], [3300, 2800]), .18, 60, 303+i, .05, (700, 900)); t = t_(l); g *= np.minimum(1, t/.02)*np.clip((l-t)/.18, 0, 1); k = int(o*SR); y[k:k+len(g)] += g*[1, .9, .75][i]
    save('gull', norm(fade(y, .004, .15), .42))
    y = np.zeros(int(.16*SR))
    for o, q in [(0, 2900), (.07, 3500)]: t = t_(.07); g = (np.sin(2*np.pi*q*t) + .6*np.sin(2*np.pi*q*1.53*t) + .8*hp(N(306, .07), 2500))*np.exp(-t*130); i = int(o*SR); y[i:i+len(g)] += g
    save('crab', norm(fade(y, .0005, .02), .3))
    d = .78; t = t_(d); k = t/d; hz = 5200 + 4200*np.sin(np.pi*k**1.4)**2 + 1800*k; y = np.sin(2*np.pi*np.cumsum(hz)/SR)*np.sin(np.pi*k)**.6*.8; i = 0
    while i < len(t): c = hp(N(307+i % 7, .004), 3000)*np.exp(-np.linspace(0, 6, int(.004*SR))); e = min(len(y)-i, len(c)); y[i:i+e] += .55*c[:e]*(1-k[i])**.5; i += int((.030 - .018*k[i])*SR)
    save('dolphin', norm(fade(lp(y, 12000), .004, .08), .26))
    d = 2.9; t = t_(d); g = np.minimum(1, t/.05)*np.exp(-t*1.5) + .42*np.exp(-((t-1.75)/.42)**2); x = N(308, d); y = bp(x, 90, 620)*g*1.5 + bp(x, 620, 2600)*g**1.7*.5 + .35*np.sin(2*np.pi*np.cumsum(62 - 9*t/d)/SR)*g      # out, and after a while in again
    save('whale', norm(fade(y, .01, .4), .6))
    d = .8; t = t_(d); y = bp(N(309, d), 250, 1700)*np.exp(-t*13)*np.minimum(1, t/.012)*1.2; hz = 210 + 430*np.clip((t-.06)/.10, 0, 1)**1.6; y += 1.3*np.sin(2*np.pi*np.cumsum(hz)/SR)*np.exp(-((t-.11)/.045)**2); r = np.random.default_rng(310)
    for _ in range(11): o = r.uniform(.16, .62); q = r.uniform(900, 2600); i = int(o*SR); u = t_(.06); g = np.sin(2*np.pi*np.cumsum(q*(1+6*u))/SR)*np.exp(-u*75)*r.uniform(.08, .28)*(1.1-o); y[i:i+len(g)] += g[:len(y)-i]
    save('splash', norm(fade(y, .001, .1), .62))
    n = 14.0; t = t_(n); r = np.random.default_rng(311); y = np.zeros((len(t), 2)); low = np.stack([lp(r.normal(size=len(t)), 260) for _ in (0, 1)], 1)*.55      # waves: each comes, breaks, runs out over the sand, and is gone before you have counted to five
    for o, v, p in [(.3, 1, .35), (3.5, .75, .7), (6.6, 1.1, .5), (9.9, .85, .25), (12.4, .7, .6)]:
        u = (t-o) % n; g = np.clip(u/1.1, 0, 1)**2*np.exp(-np.maximum(u-1.1, 0)*1.25)*v; hiss = np.clip(u/1.5, 0, 1)**3*np.exp(-np.maximum(u-1.5, 0)*.85)*v
        for c in (0, 1): y[:, c] += (bp(r.normal(size=len(t)), 160, 1100)*g*1.2 + bp(r.normal(size=len(t)), 1500, 6200)*hiss*.42)*(1-p if c == 0 else p)
    save('waves', norm(loopify(y + low*.5, 1.5), .42))
def rails(): # steam, iron, and a stamp on a ticket
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR))
    d = .46; t = t_(d); x = N(320, d); save('train_chuff', norm(fade((bp(x, 140, 900)*1.6 + bp(x, 900, 3800)*.5)*np.minimum(1, t/.018)*np.exp(-t*9.5) + .5*np.sin(2*np.pi*74*t)*np.exp(-t*16), .002, .08), .6))
    y = np.zeros(int(.34*SR))
    for o, v in [(0, 1), (.13, .8)]: u = t_(.2); g = (sum(a*np.sin(2*np.pi*q*u)*np.exp(-u*r) for q, a, r in [(310, 1, 32), (742, .5, 44), (1630, .22, 60)]) + .9*lp(N(321, .2), 900)*np.exp(-u*60))*v; i = int(o*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('train_clack', norm(fade(y, .001, .05), .5))
    def steam(d, chord, seed): # three pipes of brass that take a moment to speak, with the steam that makes them
        t = t_(d); e = np.clip(t/.16, 0, 1)**1.5*np.clip((d-t)/.28, 0, 1)**.8; bend = 1 - .055*np.exp(-t*9) - .03*np.clip((t-d+.3)/.3, 0, 1); y = np.zeros_like(t)
        for m, a in chord: ph = 2*np.pi*np.cumsum(f(m)*bend*(1+.0035*np.sin(2*np.pi*5.3*t+m)))/SR; y += a*(np.sin(ph) + .34*np.sin(2*ph) + .16*np.sin(3*ph) + .05*np.sin(5*ph))
        x = N(seed, d)[:len(t)]; return (y*.5 + bp(x, 700, 5200)*.24)*e + bp(x, 1200, 6000)*.10*np.clip((d-t)/.5, 0, 1)*np.minimum(1, t/.03)
    chord = [(67, 1), (70, .85), (74, .75), (79, .4)]; y = np.zeros(int(2.5*SR)); g = steam(.55, chord, 322); y[:len(g)] += g; g = steam(1.55, chord, 323); i = int(.72*SR); y[i:i+len(g)] += g
    save('whistle', norm(fade(y, .004, .2), .5)); save('whistle_short', norm(fade(steam(.5, chord, 324), .004, .1), .45))
    d = 2.6; t = t_(d); k = t/d; x = N(325, d); hz = 1650*(1-.28*k)*(1+.004*np.sin(2*np.pi*11*t)); y = .16*np.sin(2*np.pi*np.cumsum(hz)/SR)*np.sin(np.pi*np.clip(k*1.5, 0, 1))**2 + bp(x, 500, 2600)*.3*(1-k) + bp(x, 1400, 7000)*.55*np.exp(-np.maximum(t-1.45, 0)*3.2)*np.clip((t-1.3)/.12, 0, 1)
    save('train_brake', norm(fade(y, .05, .3), .42))
    d = .28; t = t_(d); y = lp(N(326, d), 1300)*np.exp(-t*48)*1.3 + .8*np.sin(2*np.pi*135*t)*np.exp(-t*38); i = int(.11*SR); y[i:] += .5*(np.sin(2*np.pi*2350*t)*np.exp(-t*70))[:len(y)-i]; save('stamp', norm(fade(y, .001, .05), .5))
def kitchen(): # knives and spoons, a pan, a pot, an oven door, and everybody chewing
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR))
    def ring_(d, parts): t = t_(d); return sum(a*np.sin(2*np.pi*q*t)*np.exp(-t*r) for q, a, r in parts)
    d = .2; t = t_(d); save('chop', norm(fade(bp(N(340, d), 250, 1700)*np.exp(-t*75)*1.4 + ring_(d, [(196, 1, 34), (455, .5, 48), (1180, .18, 90)]) + hp(N(341, d), 4000)*np.exp(-t*260)*.5, .0005, .03), .55))
    d = .26; t = t_(d); save('slice', norm(fade(bp(N(342, d), 1600, 7000)*np.exp(-((t-.09)/.055)**2) + .5*ring_(d, [(240, 1, 60)])*(t > .17), .004, .04), .32))
    d = .22; t = t_(d); save('peel', norm(fade(bp(N(343, d), 2200, 8000)*np.exp(-((t-.08)/.05)**2)*(1 + .5*np.sin(2*np.pi*90*t)), .004, .04), .28))
    def spit(d, rate, seed, lo=1800, hi=11000): # fat and water do not agree: a bed of hiss, and hundreds of tiny pops
        r = np.random.default_rng(seed); t = t_(d); y = bp(r.normal(size=len(t)), lo, hi)*.28
        for _ in range(int(rate*d)): i = r.integers(0, len(t)-900); L = int(r.integers(40, 420)); y[i:i+L] += r.normal(size=L)*np.exp(-np.linspace(0, 7, L))*min(r.pareto(2.2)*.55, 3.0)
        return lp(hp(y, 700), 12000)
    d = .62; t = t_(d); save('sizzle', norm(fade(np.tanh(spit(d, 190, 344)*1.3)*np.exp(-t*3.2), .006, .25), .42))
    y = np.zeros(int(.36*SR)); t = t_(.36)
    for o, q in [(.0, 340), (.10, 520)]: u = t_(.2); hz = q*(1 + 1.1*np.clip(u/.09, 0, 1)**1.5); g = np.sin(2*np.pi*np.cumsum(hz)/SR)*np.exp(-((u-.05)/.035)**2); i = int(o*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('drop_in', norm(fade(y + .5*bp(N(345, .36), 300, 1500)*np.exp(-t*40), .001, .05), .45))
    d = .5; y = np.zeros(int(d*SR)); r = np.random.default_rng(346)
    for _ in range(7): o = r.uniform(0, .36); q = r.uniform(170, 420); u = t_(.12); g = np.sin(2*np.pi*np.cumsum(q*(1+2.2*(u/.08)**1.4))/SR)*np.exp(-((u-.035)/.022)**2)*r.uniform(.4, 1); i = int(o*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('bubble', norm(fade(lp(y, 2400), .002, .05), .36))
    d = .5; t = t_(d); save('stir', norm(fade(bp(N(347, d), 260, 1500)*np.exp(-((t-.2)/.12)**2) + .45*ring_(d, [(410, 1, 22), (890, .4, 30)])*np.exp(-((t-.03)/.05)**2), .006, .1), .32))
    d = .34; t = t_(d); save('knead', norm(fade(lp(N(348, d), 520)*np.exp(-((t-.10)/.07)**2)*1.4 + np.sin(2*np.pi*np.cumsum(105 - 60*t)/SR)*np.exp(-t*17)*.7, .006, .06), .5))
    r = np.random.default_rng(349); d = .32; t = t_(d); y = np.zeros(len(t))
    for _ in range(46): i = r.integers(0, int(.2*SR)); L = int(r.integers(30, 120)); y[i:i+L] += r.normal(size=L)*np.exp(-np.linspace(0, 6, L))*r.uniform(.2, 1)
    save('pinch', norm(fade(hp(y, 2600), .001, .05), .18))
    d = .9; t = t_(d); r = np.random.default_rng(350); y = bp(r.normal(size=len(t)), 420, 2400)*.5*np.sin(np.pi*np.clip(t/d, 0, 1))**.5
    for _ in range(38): o = r.uniform(.03, .74); q = r.uniform(420, 980)*(1+.5*o); u = t_(.07); g = np.sin(2*np.pi*np.cumsum(q*(1+3*u))/SR)*np.exp(-u*60)*r.uniform(.15, .5); i = int(o*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('pour', norm(fade(y, .02, .15), .36))
    d = .5; t = t_(d); r = np.random.default_rng(351); y = np.zeros(len(t))
    for _ in range(90): i = r.integers(0, int(.42*SR)); L = int(r.integers(60, 500)); y[i:i+L] += r.normal(size=L)*np.exp(-np.linspace(0, 6, L))*r.uniform(.1, 1)*(.3+.7*np.sin(np.pi*i/(.42*SR)))
    save('wrap', norm(fade(bp(y, 1100, 7500), .002, .06), .28))
    d = .34; t = t_(d); save('turn', norm(fade(ring_(d, [(1480, 1, 24), (2230, .5, 32), (3900, .2, 50)])*.6 + bp(N(352, d), 1500, 6000)*np.exp(-((t-.05)/.03)**2)*.8, .001, .06), .3))
    d = .5; save('plate', norm(fade(ring_(d, [(1046, 1, 13), (2690, .55, 18), (4380, .2, 26)]) + lp(N(353, d), 800)*np.exp(-t_(d)*70)*.8, .0005, .1), .36))
    r = np.random.default_rng(354); d = .5; t = t_(d); y = np.zeros(len(t))
    for _ in range(26): i = r.integers(0, int(.34*SR)); L = int(r.integers(120, 700)); y[i:i+L] += r.normal(size=L)*np.exp(-np.linspace(0, 7, L))*r.uniform(.2, .9)
    save('flakes', norm(fade(bp(y, 500, 4200), .002, .06), .3))
    d = .62; t = t_(d); hz = 300 + 190*np.sin(np.pi*np.clip(t/.34, 0, 1)); y = .18*np.sin(2*np.pi*np.cumsum(hz)/SR)*(t < .36)*np.sin(np.pi*np.clip(t/.36, 0, 1)); i = int(.36*SR); g = ring_(d, [(146, 1, 13), (388, .6, 20), (910, .3, 30), (2100, .12, 46)]) + lp(N(355, d), 700)*np.exp(-t*50); y[i:] += g[:len(y)-i]; save('oven', norm(fade(y, .004, .08), .46))
    d = .6; save('iron', norm(fade(ring_(d, [(262, 1, 9), (697, .7, 12), (1390, .45, 16), (2480, .22, 24)]) + bp(N(356, d), 600, 3000)*np.exp(-t_(d)*90), .0005, .12), .42))
    d = 4.2; t = t_(d); y = sum(a*np.sin(2*np.pi*q*t*(1+.0008*np.sin(2*np.pi*4.3*t)) + q)*np.exp(-t*r)*np.minimum(1, t/b) for q, a, r, b in [(139, 1, .8, .02), (221, .8, 1.0, .05), (332, .55, 1.2, .12), (489, .38, 1.5, .2), (731, .22, 1.9, .25), (1113, .10, 2.6, .3)]); save('gong', norm(fade(y + lp(N(357, d), 500)*np.exp(-t*60)*1.2, .001, 1.0), .6))      # dinner!
    y = np.zeros(int(.62*SR)); r = np.random.default_rng(358)
    for o, v in [(0, 1), (.2, .75), (.39, .6)]: u = t_(.15); g = (bp(r.normal(size=len(u)), 500, 3600)*np.exp(-((u-.03)/.022)**2) + lp(r.normal(size=len(u)), 420)*np.exp(-((u-.05)/.035)**2)*1.1)*v; i = int(o*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('munch', norm(fade(y, .003, .05), .36))
    t = t_(.3); y = np.concatenate([fade(bp(N(359, .3), 800, 3400)*np.exp(-((t-.13)/.08)**2)*(1+.5*np.sin(2*np.pi*29*t))), voice([(64,69,.20,'u',.0),(69,67,.34,'a',.02)], 30, .6)*.9]); save('taste', norm(y, .32))      # slurp, and: mmh!
def underfoot(): # what you walk on when it is not snow, and what hangs about in a harbour
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR))
    for i in range(3):
        d = .17; t = t_(d); q = [1, 1.09, .93][i]; r = np.random.default_rng(370+i)
        save(f'stone{i}', norm(fade(lp(N(373+i, d), 900*q)*np.exp(-t*62)*1.3 + bp(N(376+i, d), 1300*q, 4200)*(np.exp(-t*120)*.5 + .22*np.exp(-((t-.055)/.018)**2)), .001, .04), .42))
        d = .24; t = t_(d); save(f'plank{i}', norm(fade(sum(a*np.sin(2*np.pi*hz*q*t)*np.exp(-t*k) for hz, a, k in [(118, 1, 24), (236, .5, 30), (415, .28, 42)]) + lp(N(379+i, d), 700)*np.exp(-t*55), .001, .06), .44))
        d = .3; t = t_(d); y = bp(N(382+i, d), 500, 3000*q)*np.exp(-((t-.08)/.06)**2)*.8 + bp(N(385+i, d), 2500, 7000)*np.exp(-((t-.12)/.07)**2)*.3; save(f'sand{i}', norm(fade(y, .012, .08), .3))
        d = .26; t = t_(d); y = np.zeros(len(t))
        for _ in range(34): k = r.integers(0, int(.15*SR)); L = int(r.integers(80, 420)); y[k:k+L] += r.normal(size=L)*np.exp(-np.linspace(0, 5, L))*r.uniform(.2, 1)
        save(f'grass{i}', norm(fade(bp(y, 900, 6000) + lp(N(388+i, d), 380)*np.exp(-t*34)*1.5, .004, .06), .3))
        d = .34; t = t_(d); y = np.zeros(len(t)) # dry leaves, and a puddle
        for _ in range(70): k = r.integers(0, int(.24*SR)); L = int(r.integers(20, 260)); y[k:k+L] += r.normal(size=L)*np.exp(-np.linspace(0, 6, L))*r.pareto(2.4)*.5
        save(f'leaf{i}', norm(fade(np.tanh(bp(y, 1300, 9000)*1.4) + .25*bp(N(398+i, d), 1800, 7000)*np.exp(-((t-.12)/.08)**2), .003, .08), .32))
        y = lp(N(401+i, d), 700)*np.exp(-t*26) + bp(N(404+i, d), 900, 4200)*np.exp(-((t-.05)/.04)**2)*.5
        for _ in range(6): o = r.uniform(.05, .24); hz = r.uniform(700, 1700); u = t_(.06); g = np.sin(2*np.pi*np.cumsum(hz*(1+7*u))/SR)*np.exp(-u*70)*r.uniform(.15, .45); k = int(o*SR); y[k:k+len(g)] += g[:len(y)-k]
        save(f'wet{i}', norm(fade(y, .002, .08), .4))
        d = .26; t = t_(d); hz = [980, 1240, 1430][i]; save(f'drip{i}', norm(fade(np.sin(2*np.pi*np.cumsum(hz*(1+1.6*np.clip(t/.05, 0, 1)**2))/SR)*np.exp(-((t-.03)/.02)**2) + .35*np.sin(2*np.pi*hz*2.7*t)*np.exp(-t*60)*(t > .03), .002, .06), .26)) # from the eaves into a puddle
        d = .36; t = t_(d); y = np.zeros(len(t)) # a ball of hay or leaves comes apart
        for _ in range(95): k = int(abs(r.normal(0, .055))*SR); L = int(r.integers(40, 380)); k = min(k, len(t)-L-1); y[k:k+L] += r.normal(size=L)*np.exp(-np.linspace(0, 5, L))*r.uniform(.2, 1)
        save(f'rustle{i}', norm(fade(bp(y, 700, 6500) + lp(N(407+i, d), 300)*np.exp(-t*24)*1.6, .002, .1), .5))
    n = 7.0; t = t_(n); y = np.zeros((len(t), 2)); r = np.random.default_rng(410) # crickets: each rubs three or four times, rests, and never quite keeps time with the others
    for c in range(5):
        hz = r.uniform(3900, 4700); every = r.uniform(.52, .78); p = r.uniform(.1, .9); v = r.uniform(.35, 1); o = r.uniform(0, every)
        while o < n - .2:
            for k in range(3 + c % 2): u = t_(.026); g = np.sin(2*np.pi*hz*u)*np.sin(np.pi*u/.026)**1.5*v; i = int((o + k*.036)*SR); y[i:i+len(g), 0] += g*(1-p); y[i:i+len(g), 1] += g*p
            o += every*r.uniform(.94, 1.07)
    save('crickets', norm(loopify(y, .4), .2))
    def creak(d, lo, hi, seed, v=1.0): # wood or rope under load: it sticks and lets go, some eighty times a second
        t = t_(d); k = t/d; rate = lo + (hi-lo)*np.sin(np.pi*k); ph = np.cumsum(rate)/SR; saw = ph % 1; r = np.random.default_rng(seed); x = np.exp(-saw*7)*(1+.3*lp(r.normal(size=len(t)), 30)*8)
        return (bp(x, 320, 900) + .7*bp(x, 1100, 2300))*np.sin(np.pi*k)**1.2*v
    save('creak', norm(fade(np.concatenate([creak(.34, 52, 96, 391), np.zeros(int(.05*SR)), creak(.26, 84, 60, 392, .6)]), .01, .05), .3))
    d = .24; t = t_(d); save('knock', norm(fade(sum(a*np.sin(2*np.pi*hz*t)*np.exp(-t*k) for hz, a, k in [(172, 1, 26), (391, .6, 34), (845, .25, 55)]) + lp(N(393, d), 1200)*np.exp(-t*110), .0008, .05), .48))
    d = 1.3; t = t_(d); k = t/d; x = N(394, d); save('whoosh', norm(fade(bp(x, 300, 1500)*(1-k)*.8 + bp(x, 900, 4200)*k*.9 + .25*bp(x, 120, 300), .15, .25)*np.sin(np.pi*np.clip(k, 0, 1))**.6, .34))
    n = 11.0; t = t_(n); y = np.zeros((len(t), 2)); r = np.random.default_rng(395) # ropes against masts: a thin, uneven tinkling
    for _ in range(46):
        o = r.uniform(0, n); hz = r.choice([1870, 2210, 2530, 3120]); u = t_(.5); g = (np.sin(2*np.pi*hz*u) + .4*np.sin(2*np.pi*hz*2.41*u))*np.exp(-u*r.uniform(9, 18))*r.uniform(.15, 1)**2; i = int(o*SR); p = r.uniform(.2, .8); e = min(len(t)-i, len(g)); y[i:i+e, 0] += g[:e]*(1-p); y[i:i+e, 1] += g[:e]*p
    save('rigging', norm(loopify(y, .8), .22))
    d = 3.4; t = t_(d); seq = [(0, 50), (.7, 53), (1.25, 55), (1.8, 53), (2.3, 50)]; hz = np.full(len(t), float(f(50))) # a walrus, humming to himself
    for o, m in seq: hz[int(o*SR):] = f(m)
    hz = lp(np.concatenate([np.full(SR, hz[0]), hz]), 7)[SR:]*(1+.011*np.sin(2*np.pi*4.6*t)); ph = 2*np.pi*np.cumsum(hz)/SR; y = sum(np.sin(ph*h)*a for h, a in [(1, 1), (2, .5), (3, .22), (4, .1)]); g = np.minimum(1, t/.12)*np.clip((d-t)/.5, 0, 1)*(.8+.2*np.cos(2*np.pi*t/.6))
    save('walrus', norm(fade(lp(y*g, 900) + bp(N(396, d), 200, 700)*g*.06, .01, .2), .4))
def grocery(): # a bell on a spring, a till with keys, paper, a wire through cheese, and everybody murmuring
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR)); r = np.random.default_rng(460)
    def ring_(d, parts): t = t_(d); return sum(a*np.sin(2*np.pi*q*t)*np.exp(-t*k) for q, a, k in parts)
    y = np.zeros(int(1.3*SR))
    for o, v in [(0, 1), (.11, .75), (.20, .6), (.31, .45), (.40, .3), (.52, .2)]: g = ring_(.7, [(2093, 1, 7), (3322, .5, 10), (5274, .25, 15), (1318, .2, 9)])*v; i = int(o*SR); e = min(len(y)-i, len(g)); y[i:i+e] += g[:e]
    save('shopbell', norm(fade(y, .0005, .3), .34))
    y = np.zeros(int(1.25*SR))
    for k, o in enumerate([0, .13, .27]): u = t_(.1); g = (lp(N(461+k, .1), 2200)*np.exp(-u*90) + .5*np.sin(2*np.pi*310*u)*np.exp(-u*70)); i = int(o*SR); y[i:i+len(g)] += g
    g = ring_(.75, [(2637, 1, 6), (5284, .3, 10)]); i = int(.42*SR); y[i:i+len(g)] += .5*g; u = t_(.4); g = (bp(N(465, .4), 300, 1600)*np.exp(-((u-.10)/.07)**2) + ring_(.4, [(160, 1, 22), (420, .5, 30)])*(u > .18)*.9); i = int(.52*SR); y[i:i+len(g)] += g
    save('till', norm(fade(y, .0005, .1), .42))
    d = .7; t = t_(d); save('scale', norm(fade(ring_(d, [(880, 1, 9), (1420, .5, 13), (2210, .25, 18)])*(1+.4*np.sin(2*np.pi*7*t)*np.exp(-t*4)) + lp(N(466, d), 700)*np.exp(-t*60), .0008, .15), .32))
    d = .85; t = t_(d); y = np.zeros(len(t))
    for _ in range(150): k = r.integers(0, int(.72*SR)); L = int(r.integers(50, 600)); y[k:k+L] += r.normal(size=L)*np.exp(-np.linspace(0, 6, L))*r.uniform(.1, 1)*(.25+.75*abs(np.sin(2*np.pi*1.7*k/SR)))
    for o in (.16, .46): u = t_(.14); g = lp(N(467+int(o*100), .14), 420)*np.exp(-u*40)*1.8; i = int(o*SR); y[i:i+len(g)] += g
    save('bagfill', norm(fade(bp(y, 180, 8000), .004, .1), .34))
    d = .9; t = t_(d); y = bp(N(470, d), 300, 1900)*np.exp(-((t-.34)/.2)**2)*.6
    for _ in range(26): o = r.uniform(.1, .62); q = r.uniform(260, 640); u = t_(.1); g = np.sin(2*np.pi*np.cumsum(q*(1+2.4*u/.1))/SR)*np.exp(-((u-.03)/.02)**2)*r.uniform(.15, .5); i = int(o*SR); y[i:i+len(g)] += g[:len(y)-i]
    i = int(.70*SR); g = ring_(.2, [(1380, .5, 26), (2480, .25, 34)]); y[i:i+len(g)] += g[:len(y)-i]*.5; save('serve', norm(fade(lp(y, 3200), .01, .1), .36))
    d = .6; t = t_(d); y = (bp(N(471, d), 900, 3800)*.3 + .5*np.sin(2*np.pi*np.cumsum(520-240*t/d)/SR))*np.sin(np.pi*np.clip(t/.44, 0, 1))**.7*(t < .44); i = int(.43*SR); g = ring_(.16, [(190, 1, 32), (430, .4, 44)]); y[i:i+len(g)] += g[:len(y)-i]*1.2; save('wire', norm(fade(y, .01, .05), .3))
    d = 2.1; t = t_(d); save('mist', norm(fade(hp(N(472, d), 2600)*np.minimum(1, t/.25)*np.clip((d-t)/.7, 0, 1)*(.8+.2*np.sin(2*np.pi*11*t)), .05, .3), .14))
    n = 4.6; t = t_(n); w_ = .6+.4*np.sin(2*np.pi*3.1*t)**2; y = bp(N(473, n), 90, 520)*w_ + .10*np.sin(2*np.pi*np.cumsum(1150+90*np.sin(2*np.pi*.9*t))/SR)*np.maximum(0, np.sin(2*np.pi*1.3*t))**6
    for k in range(int(n/.19)): u = t_(.05); g = lp(N(474+k, .05), 1500)*np.exp(-u*110)*r.uniform(.3, .9); i = int((k*.19+r.uniform(0, .03))*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('trolley', norm(loopify(y, .5), .34))
    n = 15.0; t = t_(n); y = np.zeros((len(t), 2)) # a few people saying nothing you could write down
    for who in range(6):
        base = [60, 64, 55, 67, 58, 62][who]; p = r.uniform(.15, .85); o = r.uniform(0, 2.5)
        while o < n - 2.2:
            k = int(r.integers(3, 8)); notes = [(base+r.uniform(-2, 2), base+r.uniform(-3, 2), r.uniform(.08, .17), r.choice(list('aeiou')), r.uniform(.01, .05)) for _ in range(k)]; g = lp(voice(notes, 480+who, .5), 1500); i = int(o*SR); e = min(len(t)-i, len(g)); v = r.uniform(.35, 1); y[i:i+e, 0] += g[:e]*v*(1-p); y[i:i+e, 1] += g[:e]*v*p; o += len(g)/SR + r.uniform(.5, 3.2)
    y += np.stack([bp(r.normal(size=len(t)), 120, 700) for _ in (0, 1)], 1)*.012; save('murmur', norm(loopify(y, 1.2), .26))
def hearth(): # a log goes on the fire, and a gate goes by
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR)); r = np.random.default_rng(450)
    d = 1.1; t = t_(d); y = bp(N(451, d), 1800, 8000)*np.minimum(1, t/.05)*np.exp(-t*3.4)*.6
    for _ in range(40): k = int(r.uniform(.02, .85)*SR); L = int(r.integers(40, 500)); y[k:k+L] += (r.normal(size=L)*np.exp(-np.linspace(0, 7, L))*min(r.pareto(2.0)*.5, 2.2))[:len(y)-k]
    save('hiss', norm(fade(lp(y, 9000), .01, .25), .4))
    d = .12; t = t_(d); save('tick', norm(fade(np.sin(2*np.pi*1760*t)*np.exp(-t*55) + .4*np.sin(2*np.pi*3520*t)*np.exp(-t*90), .0006, .03), .32))
def angling(): # a hole in the ice, a rod, a reel, and somebody at the other end
    N = lambda seed, d: np.random.default_rng(seed).normal(size=int(d*SR))
    r = np.random.default_rng(420)
    for i in range(2): # half a turn of the auger: it shaves, and squeaks a little
        d = .46; t = t_(d); y = np.zeros(len(t))
        for _ in range(150): k = r.integers(0, int(.38*SR)); L = int(r.integers(60, 700)); y[k:k+L] += r.normal(size=L)*np.exp(-np.linspace(0, 6, L))*r.uniform(.1, 1)*np.sin(np.pi*k/(.38*SR))
        save(f'auger{i}', norm(fade(bp(y, 380, 5200) + .10*np.sin(2*np.pi*np.cumsum(1480+260*np.sin(2*np.pi*3.1*t+i))/SR)*np.sin(np.pi*t/d)**3, .02, .08), .42))
    d = .34; t = t_(d); hz = 260 + 760*np.clip((t-.02)/.075, 0, 1)**1.7; save('plop', norm(fade(np.sin(2*np.pi*np.cumsum(hz)/SR)*np.exp(-((t-.055)/.032)**2) + .35*bp(N(421, d), 600, 3000)*np.exp(-t*60), .001, .08), .42))
    d = .09; t = t_(d); save('nibble', norm(fade(np.sin(2*np.pi*410*t)*np.exp(-t*70) + .5*np.sin(2*np.pi*930*t)*np.exp(-t*110), .001, .02), .3))
    d = .07; t = t_(d); save('ratchet', norm(fade(hp(N(422, d), 2200)*np.exp(-t*190) + .6*np.sin(2*np.pi*2650*t)*np.exp(-t*120) + .3*np.sin(2*np.pi*640*t)*np.exp(-t*90), .0004, .01), .26))
    y = np.zeros(int(.115*SR))
    for k in range(6): u = t_(.03); g = (np.sin(2*np.pi*3150*u) + .5*np.sin(2*np.pi*4700*u) + .5*hp(N(423+k, .03), 2500))*np.exp(-u*170); i = int(k*.0155*SR); y[i:i+len(g)] += g[:len(y)-i]*(1 - .07*k)
    save('dragtick', norm(fade(y, .0005, .02), .3)) # zrrt: a few of these in a row, and the reel sings
    d = .3; t = t_(d); save('snap', norm(fade(hp(N(430, d), 1500)*np.exp(-t*150)*1.2 + np.sin(2*np.pi*np.cumsum(1900*np.exp(-t*16)+240)/SR)*np.exp(-t*17)*.5, .0003, .08), .5))
    d = .34; t = t_(d); k = t/d; x = N(431, d); save('swish', norm(fade(bp(x, 500, 1700)*np.exp(-((k-.42)/.2)**2) + .8*bp(x, 1700, 6500)*np.exp(-((k-.5)/.13)**2), .02, .06), .36))
    d = .42; t = t_(d); y = np.zeros(len(t))
    for _ in range(60): k = r.integers(0, int(.3*SR)); L = int(r.integers(100, 900)); y[k:k+L] += r.normal(size=L)*np.exp(-np.linspace(0, 5, L))*r.uniform(.1, .8)
    save('ladle', norm(fade(bp(y, 300, 2600) + .6*lp(N(432, d), 600)*np.exp(-((t-.1)/.06)**2), .004, .08), .4))
    d = .4; t = t_(d); y = (sum(a*np.sin(2*np.pi*q*t)*np.exp(-t*k) for q, a, k in [(128, 1, 20), (274, .6, 27), (610, .25, 40)]) + lp(N(433, d), 1100)*np.exp(-t*80)); i = int(.11*SR); z = y.copy(); z[i:] += .35*y[:len(y)-i]; save('lid', norm(fade(z, .0008, .08), .5))
    d = .5; t = t_(d); y = np.zeros(len(t))
    for k, v in [(0, 1), (.085, .8), (.18, .9), (.3, .5)]: u = t_(.12); g = (lp(N(434+int(k*100), .12), 900)*np.exp(-u*55) + bp(N(440+int(k*100), .12), 900, 4200)*np.exp(-u*95)*.7)*v; i = int(k*SR); y[i:i+len(g)] += g[:len(y)-i]
    save('flap', norm(fade(y, .001, .06), .46))
w = sys.argv[1] if len(sys.argv) > 1 else 'all'
jobs = {'day': music_day, 'night': music_night, 'fight': music_fight, 'sfx': sfx, 'seaside': seaside, 'rails': rails, 'kitchen': kitchen, 'underfoot': underfoot, 'angling': angling, 'hearth': hearth, 'grocery': grocery, 'lane': tune_lane, 'waltz': tune_waltz, 'lullaby': tune_lullaby, 'sleigh': tune_sleigh, 'dragon': dragon, 'home': home, 'little': little, 'lift': lift, 'naughty': naughty, 'cameras': cameras, 'more': more, 'cues': cues}
for k, fn in jobs.items():
    if w in ('all', k): fn()
