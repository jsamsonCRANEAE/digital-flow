"""Procedural tonewood textures. Tileable, 0.25 mm per pixel: 1024 x 2048 px = 256 x 512 mm.

u runs across the grain, v along it, so one image serves the Cycles renders and the real-time app.
Usage: python textures.py <out_dir>
"""
import sys, os
import numpy as np
from PIL import Image

W, H, MM = 1024, 2048, 0.25


def noise(rng, lu, lv, sharp=1.0):
    """Tileable gaussian noise with correlation length lu, lv in mm. Unit variance."""
    fu = np.fft.fftfreq(W, MM)[None, :]
    fv = np.fft.fftfreq(H, MM)[:, None]
    amp = np.exp(-((fu * lu) ** 2 + (fv * lv) ** 2) * np.pi ** 2 / 2 * sharp)
    n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((H, W))) * amp).real
    return (n - n.mean()) / (n.std() + 1e-9)


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def wood(seed, early, late, ring=1.6, late_sharp=3.0, contrast=0.6, warp=0.8, warp_len=260, tone=0.04,
         fibre=0.035, pore=0.0, pore_len=3.0, pore_dark=0.35, silk=0.0, silk_len=1.2, curl=0.0, curl_len=9.0,
         streak=0.0, streak_col='1c100b', streak_w=3.0, ring_var=0.35, interlock=0.0):
    rng = np.random.default_rng(seed)
    u = np.arange(W)[None, :] * MM
    n_rings = max(1, round(W * MM / ring))
    var = noise(rng, 14, 4000)                       # ring spacing drifts across the board, not along it
    phase = u / (W * MM) * n_rings + ring_var * var + warp / ring * noise(rng, 40, warp_len) * 0.5
    t = phase % 1.0
    # earlywood fades slowly into latewood, which stops abruptly: the signature of a softwood ring
    lw = t ** late_sharp * (1 - np.clip((t - 0.93) / 0.07, 0, 1))
    lw *= np.clip(1 + 0.25 * noise(rng, 5, 900), 0.3, 1.6)
    e, l = hexrgb(early), hexrgb(late)
    img = e + (l - e) * (contrast * lw)[..., None]
    lum = 1 + tone * noise(rng, 30, 220) + fibre * noise(rng, 0.45, 14) + fibre * 0.6 * noise(rng, 0.3, 3)
    if silk:                                         # medullary ray fleck on a quartersawn face
        s = np.clip(noise(rng, silk_len * 2.6, silk_len) - 1.0, 0, 3)
        lum += silk * s
    if curl:                                         # curly figure: bands across the grain
        c = np.sin(2 * np.pi * (np.arange(H)[:, None] * MM / curl_len + 0.55 * noise(rng, 26, 34)))
        lum += curl * c * np.clip(1 + 0.45 * noise(rng, 30, 40), 0.1, 2)
    if interlock:                                    # ribbon stripe
        lum += interlock * np.tanh(1.4 * noise(rng, 5, 420))
    if streak:                                       # ink lines
        s = noise(rng, streak_w, 520) + 0.55 * noise(rng, streak_w / 3, 380)
        m = np.clip((s - (1.25 - streak)) * 1.6, 0, 1)[..., None]
        img = img * (1 - 0.8 * m) + hexrgb(streak_col) * 0.8 * m
    if pore:
        p = noise(rng, 0.42, pore_len)
        th = np.quantile(p, 1 - pore)
        lum -= pore_dark * np.clip((p - th) * 1.8, 0, 1)
    return np.clip(img * lum[..., None], 0, 1)


# Colour and structure follow heartwood descriptions; ring spacing in mm.
WOODS = {
    'sitka':      dict(seed=1, early='e6c9a0', late='b98a5a', ring=1.5, contrast=.75, silk=.05, silk_len=1.6),
    'engelmann':  dict(seed=2, early='efdcb9', late='cba878', ring=1.2, contrast=.55, silk=.035),
    'adirondack': dict(seed=3, early='ead0a4', late='b9854f', ring=2.4, contrast=.8, late_sharp=4, silk=.03),
    'norway':     dict(seed=4, early='eedab4', late='c39a66', ring=1.15, contrast=.65, silk=.055),
    'ezo':        dict(seed=5, early='ecd6b2', late='c49d6e', ring=1.05, contrast=.55, silk=.04),
    'cedar':      dict(seed=6, early='b9794c', late='6f3d22', ring=1.3, contrast=.8, tone=.06),
    'rosewood':   dict(seed=7, early='6f4030', late='3f2219', ring=5, contrast=.7, late_sharp=1.4, tone=.08, pore=.05, pore_dark=.5, streak=.35, streak_w=4, warp=3),
    'brazilian':  dict(seed=8, early='85492c', late='45220f', ring=7, contrast=.8, late_sharp=1.3, tone=.1, pore=.04, pore_dark=.5, streak=.62, streak_w=3, warp=7, streak_col='160b07'),
    'mahogany':   dict(seed=9, early='a4623e', late='85472a', ring=9, contrast=.5, late_sharp=1.2, pore=.06, pore_dark=.3, interlock=.06, tone=.06),
    'sapele':     dict(seed=10, early='94512f', late='6c3520', ring=6, contrast=.5, pore=.05, interlock=.16, tone=.05),
    'maple':      dict(seed=11, early='ecd5af', late='cda877', ring=5, contrast=.35, late_sharp=6, curl=.13, curl_len=8, silk=.05, silk_len=.6, warp=3),
    'koa':        dict(seed=12, early='a96b35', late='6f3d1c', ring=8, contrast=.7, late_sharp=1.3, curl=.12, curl_len=13, pore=.04, streak=.12, warp=6),
    'walnut':     dict(seed=13, early='7b573c', late='4a3020', ring=6, contrast=.7, late_sharp=1.5, pore=.045, pore_dark=.45, warp=6, tone=.08),
    'blackwood':  dict(seed=14, early='33241f', late='17100e', ring=6, contrast=.8, late_sharp=1.4, tone=.12, pore=.02, streak=.4, streak_col='0a0706'),
    'ebony':      dict(seed=15, early='211a18', late='120e0d', ring=6, contrast=.6, tone=.12, pore=.015, pore_dark=.25),
    'cedrela':    dict(seed=16, early='b3714a', late='8a4d30', ring=6, contrast=.6, late_sharp=1.5, pore=.05, pore_dark=.3),
    'kiri':       dict(seed=17, early='d3b994', late='a88a66', ring=6, contrast=.7, late_sharp=3.5, pore=.05, pore_dark=.22, warp=4),
    'keyaki':     dict(seed=18, early='b98350', late='7a4a26', ring=4.5, contrast=.8, late_sharp=1.6, pore=.06, pore_dark=.4, warp=9, silk=.04),
    'hinoki':     dict(seed=19, early='e9c79c', late='cf9d6c', ring=2.2, contrast=.55, warp=2),
    'oak':        dict(seed=20, early='c9a273', late='9a7346', ring=3, contrast=.6, pore=.07, pore_dark=.35, silk=.09, silk_len=3),
    'sugi_dark':  dict(seed=21, early='6b4a33', late='38241a', ring=3.2, contrast=.85, warp=5, late_sharp=2.4),
}

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for k, p in WOODS.items():
        im = Image.fromarray((wood(**p) * 255).astype('uint8'))
        im.resize((768, 1536), Image.LANCZOS).save(f'{out}/{k}.jpg', quality=84, optimize=True)
        print(k, os.path.getsize(f'{out}/{k}.jpg') // 1024, 'KB')
