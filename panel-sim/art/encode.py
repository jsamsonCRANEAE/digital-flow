"""Rendered frames to the films and stills DryRun loads. Needs ffmpeg and Pillow. Films go to ../public/quiet, stills to ../src/quiet/img."""
import math, os, subprocess, sys, tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('ART_OUT', os.path.join(HERE, 'out'))
FILM, STILL = os.path.join(HERE, '../public/quiet'), os.path.join(HERE, '../src/quiet/img'); FPS = 24


def breath():
    """61 poses from empty to full, played at one breath in ten seconds: 4 s in, 6 s out, eased at both ends."""
    for i in range(10 * FPS):
        t = i / FPS; x = t / 4 if t < 4 else 1 - (t - 4) / 6
        yield round(60 * (0.5 - 0.5 * math.cos(math.pi * x)))


ORDER = {
    'breath': (61, breath),
    'switch': (61, lambda: (round(i * 60 / 71) for i in range(72))),   # three seconds, eased in the scene itself
    'current': (96, lambda: range(96)),                                # a four second loop
    'mend': (110, lambda: range(110)),
}
STILLS = {'breath': ('breath', 60), 'switch_open': ('switch', 0), 'switch_shut': ('switch', 60), 'current': ('current', 40), 'mend': ('mend', 109)}


def film(name):
    n, order = ORDER[name]; src = os.path.join(OUT, name); have = [os.path.join(src, f'{i:04d}.png') for i in range(n)]
    gone = [p for p in have if not os.path.exists(p)]
    if gone: return print(f'{name}: {len(gone)} of {n} frames are missing, skipped')
    with tempfile.TemporaryDirectory() as d:
        for k, i in enumerate(order()): os.symlink(have[i], os.path.join(d, f'{k:04d}.png'))
        # A trace of film grain keeps the wide, soft gradients from banding in 8 bits.
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(d, '%04d.png'), '-vf', 'noise=alls=2:allf=t', '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-an', os.path.join(FILM, name + '.mp4')], check=True)
    print(name, os.path.getsize(os.path.join(FILM, name + '.mp4')) // 1024, 'KB')


def jpg(im, name, width, q):
    im = im.convert('RGB'); im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS) if width != im.width else im
    p = os.path.join(STILL, name + '.jpg'); im.save(p, quality=q, optimize=True, progressive=True); print(name, os.path.getsize(p) // 1024, 'KB')


if __name__ == '__main__':
    os.makedirs(FILM, exist_ok=True); os.makedirs(STILL, exist_ok=True); want = sys.argv[1:] or [*ORDER, 'skin']
    for n in ORDER:
        if n in want: film(n)
    for out, (n, i) in STILLS.items():
        p = os.path.join(OUT, n, f'{i:04d}.png')
        if n in want and os.path.exists(p): jpg(Image.open(p), out, 800, 72)
    if 'skin' in want:
        for n, w, q in [('room', 1024, 74), ('sand', 512, 66), ('sand_n', 512, 74), ('ring', 1024, 60), ('ring_n', 1024, 70)]: jpg(Image.open(os.path.join(OUT, 'skin', n + '.png')), n, w, q)
