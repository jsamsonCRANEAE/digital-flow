"""Knob, button, foot-switch and VU-meter film strips, lit exactly like the panel."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from common import *
import layout as L

U = 0.01   # one logical pixel in Blender units


def cell_scene(cell, spp=36):
    s = reset(cell * L.SCALE, cell * L.SCALE, spp, transparent=True)
    panel_lights()
    camera((0, 0, 10), (0, 0, 0), ortho=cell * U)
    g = box(0, 0, -0.05, 20, 20, 0.1, mat("g", "#2a2230", rough=0.6))
    g.is_shadow_catcher = True
    return s


def old_plastic(name, colour, worn, seed, rough=.42, dust="#6e6050", **kw):
    """Moulded plastic: shiny where hands polished it, dust in the flutes, pale where the edges rubbed through."""
    m = mat(name, colour, rough=rough, **kw)
    n = Nodes(m)
    e = n.math("MULTIPLY", n.edges(.022), n.step(n.noise(5, 4, offset=seed), .34, .60), True)
    dirt = n.math("MULTIPLY", n.step(n.corners(.10), .13, .52), n.step(n.noise(4, 4, offset=seed + 7), .18, .55), True)
    nick = n.step(n.noise(17, 3, offset=seed + 3), .70, .74)
    c = n.mix(n.step(n.noise(2.4, 4, offset=seed + 11), .38, .66), colour, n.mix(.32, colour, worn))
    c = n.mix(n.math("MULTIPLY", n.math("MAXIMUM", e, nick), .80), c, worn)
    c = n.mix(n.math("MULTIPLY", dirt, .78), c, dust)
    n.set(Base_Color=c, Roughness=n.lerp(dirt, n.lerp(e, rough, .30), .95), Normal=n.bump(n.math("ADD", n.math("MULTIPLY", nick, -1.0), n.math("MULTIPLY", n.noise(60, 3, offset=seed), .2)), .45, .008))
    return m, n, c


def old_metal(name, colour, seed, tarnish="#4d3b2a", rough=.26, amount=1.0, **kw):
    """Spun metal with fine turning marks, random scratches, tarnish and dirt at the rim."""
    m = mat(name, colour, metal=1.0, rough=rough, **kw)
    n = Nodes(m)
    hair = 0.0
    for k in range(5):                                            # a few directions, never square to each other
        hair = n.math("MAXIMUM", hair, n.step(n.noise(5 + k, 2, (1, 46, 1), offset=seed * 3 + 5 * k, turn=.35 + .67 * k + seed), .655 + .012 * k, .70 + .012 * k))
    spots = n.step(n.noise(11, 5, offset=seed + 8), .60, .74)
    cloud = n.step(n.noise(3.2, 4, offset=seed + 2), .40, .72)
    dirt = n.math("MULTIPLY", n.step(n.corners(.09), .18, .62), .9)
    t = n.math("MULTIPLY", n.math("MAXIMUM", spots, n.math("MULTIPLY", cloud, .42)), amount, True)
    c = n.mix(n.math("MULTIPLY", hair, .60), n.mix(t, colour, tarnish), "#2c2622")
    c = n.mix(dirt, c, "#19110b")
    n.set(Base_Color=c, Metallic=n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("MAXIMUM", dirt, spots), .75)), Roughness=n.lerp(n.math("MAXIMUM", t, dirt), n.lerp(hair, rough, .5), .70),
          Normal=n.bump(n.math("ADD", n.math("MULTIPLY", hair, -1.0), n.math("MULTIPLY", spots, -.6)), .5, .008))
    return m


def old_paint_line(name, colour, under, seed, emit=0.0):
    """A pointer line with part of its paint gone."""
    m = mat(name, colour, rough=.5)
    n = Nodes(m)
    off = n.step(n.noise(13, 4, offset=seed + 5), .57, .63)
    n.set(Base_Color=n.mix(off, colour, under), Roughness=n.lerp(off, .45, .8))
    if emit:
        n.set(Emission_Color=n.mix(off, colour, "#000000"), Emission_Strength=emit)
    return m


def knob(style, wear=0):
    r = L.KNOB_D * U / 2
    seed = 1.3 + 3.7 * wear
    root = bpy.data.objects.new("root", None)
    link(root)
    parts = []
    if style == 0:      # machined aluminium cap on a knurled black skirt
        black, *_ = old_plastic("skirt", "#17140f", "#7b7268", seed, .40)
        alu = old_metal("alu", "#cfc5b8", seed, Anisotropic=0.55)
        flute = lambda t, i, rr: rr * (1 - 0.030 * (0.5 + 0.5 * math.cos(44 * t))) if 1 <= i <= 3 else rr
        parts.append(lathe([(r, 0.0), (r * 1.0, 0.02), (r * 0.97, 0.15), (r * 0.94, 0.19), (r * 0.90, 0.21), (r * 0.80, 0.215)], black, 352, flute))
        parts.append(lathe([(r * 0.80, 0.20), (r * 0.80, 0.30), (r * 0.775, 0.325), (r * 0.74, 0.333), (r * 0.70, 0.328), (r * 0.10, 0.318), (0, 0.318)], alu, 192))
        ptr = old_paint_line("ptr", "#f47a34", "#2a1c14", seed, .85)
        parts.append(box(0, r * 0.56, 0.326, 0.030, r * 0.40, 0.018, ptr, 0.006))
        parts.append(box(0, r * 0.88, 0.205, 0.026, r * 0.15, 0.02, ptr, 0.004))
    else:               # fluted bakelite "cassette deck" knob, yellowed and crazed
        bake, n, c = old_plastic("bake", "#b08f5c", "#dcc898", seed, .36, dust="#3b2a18", Coat_Weight=0.22, Coat_Roughness=0.25, Subsurface_Weight=0.08)
        v = n.new("TexVoronoi", feature="DISTANCE_TO_EDGE")
        mp = n.new("Mapping")
        mp.inputs["Location"].default_value = (seed, seed * 2, 0)
        bent = n.new("VectorMath", operation="ADD")                # wandering cracks, not honeycomb
        n.put(bent.inputs[0], n.new("TexCoord").outputs["Object"])
        n.put(bent.inputs[1], n.math("MULTIPLY", n.noise(9, 4, offset=seed), .13))
        n.put(mp.inputs[0], bent.outputs[0])
        n.put(v.inputs["Vector"], mp.outputs[0])
        v.inputs["Scale"].default_value = 11
        crack = n.math("MULTIPLY", n.step(v.outputs["Distance"], .022, .004), n.step(n.noise(3, 3, offset=seed + 1), .50, .62), True)
        n.set(Base_Color=n.mix(n.math("MULTIPLY", crack, .85), c, "#22140a"))
        cream = old_paint_line("cream", "#7a1f10", "#9c8258", seed)
        gold = old_metal("gold", "#a5773d", seed + 2, tarnish="#33402c", rough=.32, Anisotropic=0.4)
        flute = lambda t, i, rr: rr * (1 - 0.055 * max(0.0, math.cos(12 * t)) ** 3) if 1 <= i <= 5 else rr
        parts.append(lathe([(r, 0.0), (r, 0.03), (r * 0.96, 0.05), (r * 0.86, 0.07), (r * 0.80, 0.27), (r * 0.76, 0.31), (r * 0.70, 0.328)], bake, 288, flute))
        parts.append(lathe([(r * 0.70, 0.328), (r * 0.66, 0.334), (r * 0.60, 0.33), (r * 0.15, 0.312), (0, 0.310)], bake, 160))
        parts.append(lathe([(r * 0.71, 0.322), (r * 0.71, 0.338), (r * 0.655, 0.340), (r * 0.655, 0.322)], gold, 160))
        parts.append(box(0, r * 0.40, 0.332, 0.026, r * 0.46, 0.014, cream, 0.004))
        parts.append(box(0, r * 0.90, 0.075, 0.026, r * 0.16, 0.02, cream, 0.004))
    for p in parts:
        p.parent = root
    return root


def render_knob(sheet, out, frames):
    style, wear = L.KNOB_SHEETS[sheet]
    cell_scene(L.KNOB_CELL)
    root = knob(style, wear)
    for i in frames:
        a = -135 + 270 * i / (L.KNOB_FRAMES - 1)
        root.rotation_euler = (0, 0, -math.radians(a))
        render(f"{out}/knob{sheet}_{i:03d}.png")


def bezel(r, m, z=0.05, w=0.035):
    return lathe([(r + w, 0), (r + w, z * 0.6), (r + w * 0.7, z), (r + w * 0.25, z), (r, z * 0.7), (r, 0)], m, 128)


def render_button(big, lit, out, frames):
    cell, d, n = (L.BIG_CELL, L.BIG[2], L.BIG_FRAMES) if big else (L.BTN_CELL, L.BTN_D, L.BTN_FRAMES)
    cell_scene(cell)
    r = d * U / 2
    chrome = old_metal("chrome", "#d8d0c6", 2.0 if big else 5.0, tarnish="#6a3a1c", rough=0.20)
    hot, deep = ("#ff2a08", "#6a1408") if big else ("#ff7410", "#6b3410")
    lens = mat("lens", hot if lit else deep, rough=0.16, Coat_Weight=0.8, Coat_Roughness=0.05,
               emit=(hot, 0.95 if big else 1.15) if lit else None)
    q = Nodes(lens)                                               # scuffed by boots and thumbs, dirty round the rim
    hair = 0.0
    for a in (.3, 1.05, 1.5, 2.4):
        hair = q.math("MAXIMUM", hair, q.step(q.noise(4, 2, (1, 38, 1), offset=9 * a, turn=a), .65, .70))
    scuff = q.math("MULTIPLY", q.step(q.noise(6, 5, offset=4), .50, .72), .6)
    dirt = q.math("MULTIPLY", q.step(q.corners(.10), .15, .60), .9)
    marks = q.math("MAXIMUM", hair, scuff)
    base = hot if lit else deep
    q.set(Base_Color=q.mix(dirt, q.mix(q.math("MULTIPLY", marks, .30), base, "#d9a890"), "#140b07"), Roughness=q.lerp(marks, .20, .62), Coat_Weight=q.lerp(marks, .7, .1),
          Normal=q.bump(q.math("MULTIPLY", hair, -1.0), .5, .008))
    if lit:
        q.set(Emission_Color=q.mix(q.math("MAXIMUM", dirt, q.math("MAXIMUM", q.math("MULTIPLY", scuff, .60), q.math("MULTIPLY", hair, .70))), hot, "#3a0a00"))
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
    face = mat("face", "#f3dcae", rough=0.8)
    q = Nodes(face)                                               # paper: yellowed, foxed, once damp along the bottom
    tide = q.new("SeparateXYZ")
    q.put(tide.inputs[0], q.new("NewGeometry").outputs["Position"])
    level = q.math("ADD", tide.outputs[1], q.math("MULTIPLY", q.noise(1.6, 4, space="World"), .75))
    damp = q.step(level, -hh * .02, -hh * .10)
    line = q.math("MULTIPLY", damp, q.step(level, -hh * .22, -hh * .06), True)
    fox = q.math("MULTIPLY", q.step(q.noise(7, 4, space="World", offset=2), .60, .72), .55)
    c = q.mix(q.step(q.noise(1.1, 5, space="World", offset=6), .35, .75), "#ecd09a", "#c79c5c")
    c = q.mix(q.math("MULTIPLY", damp, .22), c, "#8d6430")
    c = q.mix(q.math("ADD", q.math("MULTIPLY", line, .42), fox, True), c, "#6d4318")
    q.set(Base_Color=c, Emission_Color=q.mix(.55, c, "#ffb85e"), Emission_Strength=.26)
    ink, red = mat("ink", "#33211a", rough=0.85), mat("red", "#a83a22", rough=0.85)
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
    shard, shards = map(int, os.environ.get("LOFI_SHARD", "0/1").split("/"))      # small frames: run several of these side by side
    pick = lambda n: [0, n // 2, n - 1] if prev else range(shard, n, shards)
    if what in ("knobs", "all"):
        for sheet in range(len(L.KNOB_SHEETS)): render_knob(sheet, out, pick(L.KNOB_FRAMES))
    if what in ("buttons", "all"):
        for b in (0, 1):
            for lit in (0, 1): render_button(b, lit, out, pick(L.BIG_FRAMES if b else L.BTN_FRAMES))
    if what in ("meter", "all"):
        render_meter(out, pick(L.METER_FRAMES))
