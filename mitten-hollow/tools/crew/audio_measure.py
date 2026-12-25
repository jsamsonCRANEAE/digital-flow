#!/usr/bin/env python3
"""Measures every sound file of the game: loudness (ITU-R BS.1770-4), true peak, start, loop seam, DC, spectrum.
Usage: python3 tools/crew/audio_measure.py            table of all files
       python3 tools/crew/audio_measure.py --selftest check the loudness meter on signals whose answer is known
       python3 tools/crew/audio_measure.py --cues     are the sounds that tell something loud enough over the music, and different enough from each other?
       python3 tools/crew/audio_measure.py --scenes <folder> [folder]   what audio_scene recorded there"""
import sys, os, glob, json, numpy as np, soundfile as sf
from scipy.signal import lfilter, resample_poly, stft
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'audio')

def kweight(x, fs):
    """The two filters of BS.1770 worked out for any sample rate (same design as the 48 kHz table in the standard)."""
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    K = np.tan(np.pi*f0/fs); Vh = 10**(G/20); Vb = Vh**0.4996667741545416; a0 = 1+K/Q+K*K
    b = np.array([Vh+Vb*K/Q+K*K, 2*(K*K-Vh), Vh-Vb*K/Q+K*K])/a0; a = np.array([1, 2*(K*K-1)/a0, (1-K/Q+K*K)/a0])
    f1, Q1 = 38.13547087602444, 0.5003270373238773; K = np.tan(np.pi*f1/fs); d = 1+K/Q1+K*K
    b2 = np.array([1., -2., 1.]); a2 = np.array([1, 2*(K*K-1)/d, (1-K/Q1+K*K)/d])
    return lfilter(b2, a2, lfilter(b, a, x, axis=0), axis=0)
def blocks(x, fs, win=.4, hop=.1):
    z = kweight(x, fs)**2; n = int(win*fs); h = int(hop*fs)
    if len(z) < n: z = np.concatenate([z, np.zeros((n-len(z), z.shape[1]))])
    c = np.concatenate([np.zeros((1, z.shape[1])), np.cumsum(z, 0)]); i = np.arange(0, len(z)-n+1, h)
    return ((c[i+n]-c[i])/n).sum(1)               # L and R both weigh 1.0
def lufs(p): return -0.691+10*np.log10(np.maximum(p, 1e-12))
def two(x): x = x[:, None] if x.ndim == 1 else x; return np.repeat(x, 2, 1) if x.shape[1] == 1 else x   # a mono file comes out of both speakers
def integrated(x, fs):
    p = blocks(two(x), fs); p = p[lufs(p) > -70]
    if not len(p): return -99.
    g = lufs(p.mean())-10; return float(lufs(p[lufs(p) > g].mean()))
def loudest(x, fs, win=.4):
    x = two(x); pad = np.zeros((int(win*fs), 2)); return float(lufs(blocks(np.concatenate([pad, x, pad]), fs, win, .01).max()))
def truepeak(x): return float(20*np.log10(np.abs(resample_poly(two(x), 8, 1, axis=0)).max()+1e-12))

def selftest():
    fs = 48000; t = np.arange(20*fs)/fs; s = np.sin(2*np.pi*997*t); ok = True
    def say(n, got, want, tol):
        nonlocal ok; good = abs(got-want) <= tol; ok &= good; print(f"  {'pass' if good else 'FAIL'} {n}: {got:.2f} (should be {want:.2f})")
    say('997 Hz, 0 dBFS, one channel (BS.1770: -3.01)', float(lufs(blocks(s[:, None], fs).mean())), -3.01, .05)
    say('stereo 1 kHz at -23 dBFS (EBU 3341 case 1: -23)', integrated(np.stack([np.sin(2*np.pi*1000*t)]*2, 1)*10**(-23/20), fs), -23, .1)
    st = lambda d, db: np.stack([np.sin(2*np.pi*1000*np.arange(int(d*fs))/fs)]*2, 1)*10**(db/20)
    say('EBU 3341 case 3: -36, -23, -36', integrated(np.concatenate([st(10, -36), st(60, -23), st(10, -36)]), fs), -23, .1)
    say('EBU 3341 case 4: -72, -36, -23, -36, -72', integrated(np.concatenate([st(10, -72), st(10, -36), st(60, -23), st(10, -36), st(10, -72)]), fs), -23, .1)
    say('EBU 3341 case 5: -26, -20, -26', integrated(np.concatenate([st(20, -26), st(20.1, -20), st(20, -26)]), fs), -23, .1)
    q = np.sin(2*np.pi*fs/4*t+np.pi/4); say('true peak of a quarter-rate sine whose samples only reach -3', truepeak(q[:fs]*.5), -6.02, .3)
    say('same tone at 44.1 kHz', integrated(np.stack([np.sin(2*np.pi*1000*np.arange(20*44100)/44100)]*2, 1)*10**(-23/20), 44100), -23, .1); return ok

BANDS = [(20, 120, 'sub'), (120, 400, 'low'), (400, 2000, 'mid'), (2000, 6000, 'high'), (6000, 20000, 'air')]
def measure(path):
    x, fs = sf.read(path, always_2d=True); m = x.mean(1); pk = np.abs(x).max()+1e-9; e = np.abs(x).max(1); n = os.path.basename(path)[:-4]
    env = np.sqrt(np.convolve(m**2, np.ones(int(.002*fs))/int(.002*fs), 'same')); top = env.max()+1e-9
    f, _, Z = stft(m, fs, nperseg=2048); P = (np.abs(Z)**2).mean(1); tot = P.sum()+1e-20
    r = dict(name=n, ch=x.shape[1], sec=len(x)/fs, I=integrated(x, fs), M=loudest(x, fs), tp=truepeak(x), dc=float(20*np.log10(abs(m.mean())+1e-9)),
        first=float(np.argmax(env > top*.1)/fs*1000), half=float(np.argmax(env > top*.5)/fs*1000), peak=float(np.argmax(env)/fs*1000),      # ms until a tenth, half and all of its strength
        x0=float(np.abs(x[0]).max()/pk), x1=float(np.abs(x[-1]).max()/pk), tail=float(len(x)/fs-(len(e)-np.argmax(e[::-1] > pk*.01))/fs),
        cen=float((f*P).sum()/tot), crest=float(20*np.log10(pk/np.sqrt((x**2).mean()))))
    for a, b, k in BANDS: r[k] = float(100*P[(f >= a) & (f < b)].sum()/tot)
    j = np.concatenate([x[-2048:], x[:2048]]).mean(1); d = np.abs(np.diff(j)); r['seam'] = float(d[2047]/(np.percentile(d, 99)+1e-9)); w = int(.05*fs)      # the step across the seam against the steps around it
    a, b = np.sqrt((x[-w:]**2).mean()), np.sqrt((x[:w]**2).mean()); r['seam_db'] = float(20*np.log10((b+1e-9)/(a+1e-9))); return r

def shape(x, fs=44100, floor=-36):
    """What it sounds like in two pictures: 18 bands from 150 to 8000 Hz, and how it comes and goes in 25 ms steps."""
    f, _, Z = stft(x, fs, nperseg=1024, noverlap=768); P = np.abs(Z)**2; e = np.geomspace(150, 8000, 19); B = np.array([P[(f >= a) & (f < b)].sum(0)+1e-14 for a, b in zip(e, e[1:])])
    b = 10*np.log10(B.mean(1)/B.mean(1).max()); n = int(.025*fs); y = np.concatenate([x, np.zeros(2*fs)])[:int(1.2*fs)//n*n].reshape(-1, n); t = 10*np.log10((y**2).mean(1)/(y**2).mean(1).max()+1e-9); return np.maximum(b, floor), np.maximum(t, floor)
def apart(a, b): return float(np.hypot(np.sqrt(((a[0]-b[0])**2).mean()), np.sqrt(((a[1]-b[1])**2).mean())))
def cues():
    """Loudness as the game plays them (default sliders). New ones against each other and against what they could be taken for."""
    rd = lambda n: sf.read(os.path.join(D, n+'.ogg'), always_2d=True)[0].mean(1); ok = True
    def play(n, db, p=1.): x = rd(n); return np.interp(np.arange(int(len(x)/p))*p, np.arange(len(x)), x)*10**(db/20)
    e = [300*2**(i/3) for i in range(9)]      # third octaves from 300 to 1900 Hz
    def thirds(x): f, _, Z = stft(x, 44100, nperseg=2048, noverlap=1536); P = np.abs(Z)**2; return np.array([P[(f >= a) & (f < b)].sum(0) for a, b in zip(e, e[1:])])
    m = np.percentile(thirds(rd('music_fight')*.525), 90, axis=1); flat = -3-.92; near = .75+1.94-.75-3.01-.92      # near: 4 m from the eye, played at 0
    new = {'coming': play('coming', 1+2+3.5-.56-3.01-.92-.0), 'caught': play('caught', near+1.25), 'thief': play('thief', -2+flat), 'clink': play('clink', 1+2-4.1-1.6-3.01-.92), 'wave': play('wave', -2+flat), 'gold': play('gold', -4+flat)}
    old = {'pickup': play('pickup', 0), 'point': play('point', 0), 'ouch': play('ouch', 0), 'go': play('go', 0), 'count': play('count', 0), 'pack': play('pack', 0), 'throw': play('throw', 0), 'hit1': play('hit1', 0), 'step0': play('step0', 0), 'shimmer': play('shimmer', 0), 'bell': play('bell', 0)}
    same = max(apart(shape(rd(a)), shape(rd(b))) for a, b in [('hit0', 'hit1'), ('hit1', 'hit2'), ('step0', 'step1'), ('step2', 'step3'), ('hoof0', 'hoof2')]); S = {k: shape(v) for k, v in {**old, **new}.items()}
    print(f"  two takes of the same sound are up to {same:.1f} dB apart")
    for k, x in new.items():
        over = 10*np.log10(thirds(np.concatenate([np.zeros(2048), x, np.zeros(2048)])).max(1)/m).max(); d = sorted((apart(S[k], S[o]), o) for o in S if o != k)[0]; good = over >= 6 and d[0] > 1.5*same; ok &= good
        print(f"  {'pass' if good else 'FAIL'}  {k:7s} {loudest(x, 44100):6.1f} LUFS, {over:+5.1f} dB over the loud parts of the fight music between 300 and 1900 Hz; nearest other sound: {d[1]}, {d[0]:.1f} dB apart")
    return ok

if __name__ == '__main__':
    if '--selftest' in sys.argv: sys.exit(0 if selftest() else 1)
    if '--cues' in sys.argv: sys.exit(0 if cues() else 1)
    if '--scenes' in sys.argv:
        for d in sys.argv[sys.argv.index('--scenes')+1:]:
            for p in sorted(glob.glob(os.path.join(d, '*_out.f32'))):
                o = []
                for k in ('music', 'sound', 'sum', 'out'): x = np.fromfile(p[:-7]+k+'.f32', '<f4').reshape(-1, 2); o.append(f"{k} {integrated(x, 44100):6.1f} LUFS, peak {20*np.log10(np.abs(x).max()+1e-9):5.1f}")
                e = np.abs(np.fromfile(p[:-7]+'sum.f32', '<f4').reshape(-1, 2)).max(1); w = e[:len(e)//441*441].reshape(-1, 441).max(1); print(f"{os.path.basename(d):8s} {os.path.basename(p)[:-8]:9s} {len(e)/44100:4.0f} s  "+'  '.join(o)+f"  limiter busy {100*(w > 10**(-.8/20)).mean():.2f}%")
        sys.exit(0)
    R = [measure(p) for p in sorted(glob.glob(os.path.join(D, '*.ogg')))]
    if '--json' in sys.argv: json.dump(R, open(sys.argv[sys.argv.index('--json')+1], 'w'), indent=0)
    print(f"{'name':14s} ch   sec     I     M400  tpeak    dc  10%ms 50%ms  pk ms  x0   x1  tail  seam seamdB  Hz    sub low mid high air")
    for r in R: print(f"{r['name']:14s} {r['ch']} {r['sec']:6.2f} {r['I']:6.1f} {r['M']:6.1f} {r['tp']:6.1f} {r['dc']:5.0f} {r['first']:5.0f} {r['half']:5.0f} {r['peak']:6.0f} {r['x0']:.2f} {r['x1']:.2f} {r['tail']:5.2f} {r['seam']:5.1f} {r['seam_db']:5.1f} {r['cen']:6.0f} {r['sub']:4.0f}{r['low']:4.0f}{r['mid']:4.0f}{r['high']:4.0f}{r['air']:4.0f}")
