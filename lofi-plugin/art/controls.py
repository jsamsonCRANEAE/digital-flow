"""Knob, button, foot-switch and VU-meter film strips, lit exactly like the panel."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from common import *
import layout as L

U = 0.01   # one logical pixel in Blender units


def cell_scene(cell, spp=48):
    s = reset(cell * L.SCALE, cell * L.SCALE, spp, transparent=True)
    panel_lights()
    camera((0, 0, 10), (0, 0, 0), ortho=cell * U)
    g = box(0, 0, -0.05, 20, 20, 0.1, mat("g", "#2a2230", rough=0.6))
    g.is_shadow_catcher = True
    return s


def knob(style):
    r = L.KNOB_D * U / 2
    root = bpy.data.objects.new("root", None)
    link(root)
    parts = []
    if style == 0:      # machined aluminium cap on a knurled black skirt
        black = mat("skirt", "#141216", rough=0.38, Coat_Weight=0.25)
        alu = mat("alu", "#d9cfc4", metal=1.0, rough=0.24, Anisotropic=0.75)
        flute = lambda t, i, rr: rr * (1 - 0.030 * (0.5 + 0.5 * math.cos(44 * t))) if 1 <= i <= 3 else rr
        parts.append(lathe([(r, 0.0), (r * 1.0, 0.02), (r * 0.97, 0.15), (r * 0.94, 0.19), (r * 0.90, 0.21), (r * 0.80, 0.215)], black, 352, flute))
        parts.append(lathe([(r * 0.80, 0.20), (r * 0.80, 0.30), (r * 0.775, 0.325), (r * 0.74, 0.333), (r * 0.70, 0.328), (r * 0.10, 0.318), (0, 0.318)], alu, 192))
        ptr = mat("ptr", "#ff7a2c", rough=0.35, emit=("#ff6a1c", 1.1))
        parts.append(box(0, r * 0.56, 0.326, 0.030, r * 0.40, 0.018, ptr, 0.006))
        parts.append(box(0, r * 0.88, 0.205, 0.026, r * 0.15, 0.02, ptr, 0.004))
    else:               # fluted bakelite "cassette deck" knob with a cream line
        bake = mat("bake", "#cdb48c", rough=0.34, Coat_Weight=0.5, Coat_Roughness=0.10, Subsurface_Weight=0.10)
        cream = mat("cream", "#7a1f10", rough=0.4)
        gold = mat("gold", "#b9823f", metal=1.0, rough=0.28, Anisotropic=0.6)
        flute = lambda t, i, rr: rr * (1 - 0.055 * max(0.0, math.cos(12 * t)) ** 3) if 1 <= i <= 5 else rr
        parts.append(lathe([(r, 0.0), (r, 0.03), (r * 0.96, 0.05), (r * 0.86, 0.07), (r * 0.80, 0.27), (r * 0.76, 0.31), (r * 0.70, 0.328)], bake, 288, flute))
        parts.append(lathe([(r * 0.70, 0.328), (r * 0.66, 0.334), (r * 0.60, 0.33), (r * 0.15, 0.312), (0, 0.310)], bake, 160))
        parts.append(lathe([(r * 0.71, 0.322), (r * 0.71, 0.338), (r * 0.655, 0.340), (r * 0.655, 0.322)], gold, 160))
        parts.append(box(0, r * 0.40, 0.332, 0.026, r * 0.46, 0.014, cream, 0.004))
        parts.append(box(0, r * 0.90, 0.075, 0.026, r * 0.16, 0.02, cream, 0.004))
    for p in parts:
        p.parent = root
    return root


def render_knob(style, out, frames):
    cell_scene(L.KNOB_CELL)
    root = knob(style)
    for i in frames:
        a = -135 + 270 * i / (L.KNOB_FRAMES - 1)
        root.rotation_euler = (0, 0, -math.radians(a))
        render(f"{out}/knob{style}_{i:03d}.png")


def bezel(r, m, z=0.05, w=0.035):
    return lathe([(r + w, 0), (r + w, z * 0.6), (r + w * 0.7, z), (r + w * 0.25, z), (r, z * 0.7), (r, 0)], m, 128)


def render_button(big, lit, out, frames):
    cell, d, n = (L.BIG_CELL, L.BIG[2], L.BIG_FRAMES) if big else (L.BTN_CELL, L.BTN_D, L.BTN_FRAMES)
    cell_scene(cell)
    r = d * U / 2
    chrome = mat("chrome", "#e8e2dc", metal=1.0, rough=0.14)
    hot, deep = ("#ff2a08", "#6a1408") if big else ("#ff7410", "#6b3410")
    lens = mat("lens", hot if lit else deep, rough=0.16, Coat_Weight=0.8, Coat_Roughness=0.05,
               emit=(hot, 0.95 if big else 1.15) if lit else None)
    k = 1.7 if big else 1.0
    bezel(r * 0.86, chrome, 0.06 * k, r * 0.14)
    cyl(0, 0, 0.0, 0.012, r * 0.85, mat("well", "#0a080a", rough=0.6))
    root = bpy.data.objects.new("root", None)
    link(root)
    if big:
        cap = lathe([(r * 0.80, 0.0), (r * 0.80, 0.21), (r * 0.775, 0.245), (r * 0.72, 0.262), (r * 0.45, 0.285), (0, 0.295)], lens, 160)
        ring = lathe([(r * 0.60, 0.268), (r * 0.60, 0.288), (r * 0.56, 0.292), (r * 0.56, 0.270)], chrome, 160)
        parts = [cap, ring]
    else:
        parts = [lathe([(r * 0.80, 0.0), (r * 0.80, 0.085), (r * 0.74, 0.105), (r * 0.45, 0.118), (0, 0.122)], lens, 96)]
    for p in parts:
        p.parent = root
    if lit:
        point((0, 0, 0.55 if big else 0.22), 0.9 if big else 0.06, hot, 0.08)
    travel = 0.13 if big else 0.055
    for i in frames:
        t = i / (n - 1)
        root.location = (0, 0, -travel * (t * t * (3 - 2 * t)))
        render(f"{out}/{'big' if big else 'btn'}{int(lit)}_{i:03d}.png")


def render_meter(out, frames):
    x, y, w, h = L.METER
    reset(w * L.SCALE, h * L.SCALE, 72)
    world_color((0.5, 0.45, 0.55), 0.10)
    camera((0, 0, 10), (0, 0, 0), ortho=w * U)
    ww, hh = w * U, h * U
    face = mat("face", "#f3dcae", rough=0.75, emit=("#ffcf86", 0.30))
    ink, red = mat("ink", "#2a1a14", rough=0.8), mat("red", "#c1301a", rough=0.8)
    box(0, 0, -0.40, ww * 1.2, hh * 1.2, 0.02, face)
    # warm lamps hidden at the top corners, like a real backlit movement
    for sx in (-1, 1):
        area((sx * ww * 0.36, hh * 0.44, 0.02), (sx * ww * 0.10, -hh * 0.2, -0.4), 0.35, 5.0, "#ffb45e")
    area((-3.5, 4.5, 6), (0, 0, 0), 3, 210, "#ffe9d2")
    piv = Vector((0, -hh * 0.66, 0))
    rad = hh * 0.86
    ang = lambda t: math.radians(50 - 100 * t)
    pt = lambda t, q, z=-0.385: (piv.x - math.sin(ang(t)) * q, piv.y + math.cos(ang(t)) * q, z)
    db = [(-20, "20"), (-10, "10"), (-7, "7"), (-5, "5"), (-3, "3"), (-2, None), (-1, "1"), (0, "0"), (1, None), (2, "2"), (3, "3")]
    pos = lambda d: (10 ** (d / 20) - 0.1) / (10 ** (3 / 20) - 0.1) * 0.93 + 0.035
    zero = pos(0)
    tube([pt(t / 60 * zero, rad) for t in range(61)], 0.006, ink, res=2)
    tube([pt(zero + (1 - zero) * t / 30, rad) for t in range(31)], 0.016, red, res=2)
    for d, lab in db:
        t = pos(d)
        m = red if d >= 0 else ink
        tube([pt(t, rad), pt(t, rad + 0.09)], 0.006, m, res=2)
        if lab:
            q = pt(t, rad + 0.17)
            o = text(lab, q[0], q[1], -0.385, 0.105, m)
            o.rotation_euler = (0, 0, ang(t))
    text("VU", 0, -hh * 0.10, -0.385, 0.25, ink)
    text("OUTPUT LEVEL", 0, -hh * 0.27, -0.385, 0.065, ink, bold=False, spacing=1.3)
    root = bpy.data.objects.new("needle", None)
    link(root)
    root.location = (piv.x, piv.y, -0.24)
    n = tube([(0, 0, 0), (0, rad + 0.07, 0)], 0.0065, mat("needle", "#120b0b", rough=0.4), res=3)
    n.parent = root
    hub = mat("hub", "#17110f", rough=0.35, Coat_Weight=0.5)
    cyl(0, -hh * 0.56, -0.30, -0.12, 0.34, hub, 0.05)
    fr = mat("frame", "#0d0a0d", rough=0.45)
    for (cx, cy, sx, sy) in [(0, hh * .53, ww * 1.1, hh * .08), (0, -hh * .53, ww * 1.1, hh * .08), (ww * .505, 0, ww * .03, hh * 1.1), (-ww * .505, 0, ww * .03, hh * 1.1)]:
        box(cx, cy, -0.2, sx, sy, 0.42, fr, 0.01)
    for i in frames:
        t = i / (L.METER_FRAMES - 1) * 1.02 - 0.02
        root.rotation_euler = (0, 0, ang(t))
        render(f"{out}/meter_{i:03d}.png")


if __name__ == "__main__":
    out, what = sys.argv[1], sys.argv[2]
    prev = len(sys.argv) > 3
    os.makedirs(out, exist_ok=True)
    pick = lambda n: [0, n // 2, n - 1] if prev else range(n)
    if what in ("knobs", "all"):
        for st in (0, 1): render_knob(st, out, pick(L.KNOB_FRAMES))
    if what in ("buttons", "all"):
        for b in (0, 1):
            for lit in (0, 1): render_button(b, lit, out, pick(L.BIG_FRAMES if b else L.BTN_FRAMES))
    if what in ("meter", "all"):
        render_meter(out, pick(L.METER_FRAMES))
