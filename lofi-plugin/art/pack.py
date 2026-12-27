"""Turn rendered PNG frames into one asset pack:  python pack.py FRAMES_DIR OUT.pak FONT [FONT_BOLD]

Colour is stored as JPEG and transparency as a separate greyscale JPEG, which keeps
~600 photoreal frames small enough to live inside the plugin binary.
"""
import io, os, struct, sys
import numpy as np
from PIL import Image, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L

src, out = sys.argv[1], sys.argv[2]
files = {}


def jpg(im, q):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True, subsampling=0 if q >= 90 else 2)
    return b.getvalue()


def grade(im, s):
    return ImageEnhance.Color(im.convert("RGB")).enhance(s)


def strip(names, cols, radius, sat):
    """Sheet of transparent cells. Alpha fades to nothing at the cell edge so no shadow is cut square."""
    ims = [Image.open(f"{src}/{n}.png").convert("RGBA") for n in names]
    c = ims[0].width
    rows = (len(ims) + cols - 1) // cols
    rgb, al = Image.new("RGB", (c * cols, c * rows), (24, 20, 26)), Image.new("L", (c * cols, c * rows))
    y, x = np.mgrid[0:c, 0:c]
    d = np.hypot(x - c / 2 + .5, y - c / 2 + .5) / (c / 2)
    t = np.clip((0.99 - d) / (0.99 - radius), 0, 1)
    fade = t * t * (3 - 2 * t)
    for i, im in enumerate(ims):
        a = np.asarray(im).astype(np.float32)
        base = np.median(a[:3, :, 3])                   # flat ambient veil of the shadow catcher
        A = np.clip((a[..., 3] - base) / (255 - base), 0, 1) * np.where(d < radius, 1, fade)
        s = sat[i] if isinstance(sat, (list, tuple)) else sat
        col = np.asarray(grade(im, s)).copy()
        col[A < 0.02] = (24, 20, 26)
        p = ((i % cols) * c, (i // cols) * c)
        rgb.paste(Image.fromarray(col), p)
        al.paste(Image.fromarray((A * 255 + .5).astype(np.uint8)), p)
    return jpg(rgb, 91), jpg(al, 90)


def have(n):
    return os.path.exists(f"{src}/{n}.png")


files["panel.jpg"] = jpg(grade(Image.open(f"{src}/panel.png"), 1.10), 92)
files["glass.jpg"] = jpg(Image.open(f"{src}/glass.png").convert("L"), 88)      # scratches and dust, added as light over the main window
for st in range(len(L.KNOB_SHEETS)):
    files[f"knob{st}.jpg"], files[f"knob{st}.a.jpg"] = strip([f"knob{st}_{i:03d}" for i in range(L.KNOB_FRAMES)], 16, L.KNOB_D / L.KNOB_CELL * 1.06, 1.2)
for name, n, d, cell in (("btn", L.BTN_FRAMES, L.BTN_D, L.BTN_CELL), ("big", L.BIG_FRAMES, L.BIG[2], L.BIG_CELL)):
    files[f"{name}.jpg"], files[f"{name}.a.jpg"] = strip([f"{name}{lit}_{i:03d}" for lit in (0, 1) for i in range(n)], n, d / cell * 1.08, [1.2] * n + [1.75] * n)
for i in range(L.METER_FRAMES):
    files[f"meter_{i:03d}.jpg"] = jpg(grade(Image.open(f"{src}/meter_{i:03d}.png"), 1.08), 86)
for h, (n, _) in L.HEROES.items():
    for i in list(range(n)) + ([n] if have(f"{h}_{n:03d}") else []):
        nm = f"{h}_{i:03d}"
        if have(nm):
            files[nm + ".jpg"] = jpg(grade(Image.open(f"{src}/{nm}.png"), 1.10), 84)
        elif not have(f"{h}_000"):
            files[nm + ".jpg"] = jpg(Image.new("RGB", L.HERO_PX, (30, 24, 34)), 50)

# fonts: subset to what the interface draws
from fontTools import subset, ttLib
for key, path in zip(("font.ttf", "bold.ttf"), sys.argv[3:5]):
    f = ttLib.TTFont(path)
    o = subset.Options()
    o.layout_features = ["kern"]
    o.hinting = False
    s = subset.Subsetter(o)
    s.populate(unicodes=list(range(32, 127)) + [0xB7, 0x2013, 0x2014, 0x2022, 0x25B2, 0x25BC, 0x2019])
    s.subset(f)
    b = io.BytesIO()
    f.save(b)
    files[key] = b.getvalue()

names = sorted(files)
off = 8 + 40 * len(names)
head, body = b"LPAK" + struct.pack("<I", len(names)), b""
for n in names:
    d = files[n]
    pad = -(off + len(body)) % 16
    body += b"\0" * pad
    head += n.encode().ljust(32, b"\0") + struct.pack("<II", off + len(body), len(d))
    body += d
open(out, "wb").write(head + body)
tot = {}
for n in names:
    k = n.split("_")[0].split(".")[0]
    tot[k] = tot.get(k, 0) + len(files[n])
print(f"{len(names)} files, {(len(head) + len(body)) / 2**20:.1f} MB:", {k: f"{v / 2**20:.2f}" for k, v in tot.items()})
