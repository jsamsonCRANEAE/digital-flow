"""Hero-window animations.  python heroes.py OUT SCENE [frame,frame,...] [spp]

Every loop is built from functions that are periodic over its frame count, so the
last frame flows into the first.  "level" scenes run from silent to full signal.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import random
import layout as L

TAU = 2 * math.pi


def keep(o, parent):
    o.parent = parent
    return o


def empty(loc=(0, 0, 0)):
    e = link(bpy.data.objects.new("e", None))
    e.location = loc
    return e


# ------------------------------------------------------------------ age
def hairs(n, scale, seed, lo=.655, angles=(.3, .95, 1.6, 2.3, 2.9), thin=46, space="World"):
    """Fine scratches in a few directions that are never square to each other."""
    h = 0.0
    for i, a in enumerate(angles):
        one = n.step(n.noise(scale * (1 + .17 * i), 2, (1, thin, 1), offset=seed + 5 * i, turn=a, space=space), lo + .01 * i, lo + .045 + .01 * i)
        here = n.step(n.noise(scale * .33, 3, offset=seed + 9 * i + 2, space=space), .46, .64)          # in patches, the way things get dragged
        h = n.math("MAXIMUM", h, n.math("MULTIPLY", one, here))
    return h


def aged(name, colour, worn, seed, k=1.0, metal=0.0, rough=.4, patina=.35, scratch=.6, dirt=.8, dust="#4a3a28", edge=.8, bev=.05,
         spots=0.0, spot="#5a2a12", space="World", reach=.35, **kw):
    """A surface with years on it. k is its scale: bigger is finer. Returns the material, its nodes and its colour."""
    m = mat(name, colour, metal=metal, rough=rough, **kw)
    n = Nodes(m)
    hair = hairs(n, 1.6 * k, seed, space=space)
    e = n.math("MULTIPLY", n.edges(bev), n.step(n.noise(1.6 * k, 5, offset=seed + 1, space=space), .32, .58), True)
    grime = n.math("MULTIPLY", n.step(n.corners(reach), .10, .55), n.step(n.noise(1.3 * k, 4, offset=seed + 7, space=space), .15, .55), True)
    cloud = n.step(n.noise(.55 * k, 5, offset=seed + 3, space=space), .36, .68)
    pit = n.math("MULTIPLY", n.step(n.noise(5 * k, 5, offset=seed + 11, space=space), .60, .70), n.step(n.noise(.8 * k, 3, offset=seed + 13, space=space), .62 - .3 * spots, .74 - .3 * spots), True) if spots else 0.0
    c = n.mix(n.math("MULTIPLY", cloud, patina), colour, worn)
    c = n.mix(n.math("MULTIPLY", hair, scratch), c, worn if not metal else "#3a322b")
    c = n.mix(n.math("MULTIPLY", e, edge), c, worn)
    c = n.mix(n.math("MULTIPLY", grime, dirt), c, dust)
    if spots:
        c = n.mix(pit, c, n.mix(n.noise(9 * k, 4, offset=seed, space=space), "#2a1208", spot))
    ro = n.lerp(grime, n.lerp(n.math("MULTIPLY", cloud, .7), n.lerp(hair, rough, min(1, rough + .28)), min(1, rough + .22)), .92)
    n.set(Base_Color=c, Roughness=n.lerp(pit, ro, .95) if spots else ro,
          Normal=n.bump(n.math("ADD", n.math("MULTIPLY", hair, -.7), n.math("MULTIPLY", n.noise(9 * k, 4, offset=seed + 2, space=space), .30)), .45, .02))
    if metal:
        n.set(Metallic=n.math("SUBTRACT", metal, n.math("MULTIPLY", n.math("MAXIMUM", grime, pit), .85), True))
    return m, n, c


def see_through(n, hole):
    """Cuts the material away where hole is 1: torn paper, worn ink."""
    out = next(q for q in n.nt.nodes if q.type == "OUTPUT_MATERIAL")
    x, clear = n.new("MixShader"), n.new("BsdfTransparent")
    n.put(x.inputs[0], hole)
    n.nt.links.new(n.bsdf.outputs[0], x.inputs[1])
    n.nt.links.new(clear.outputs[0], x.inputs[2])
    n.nt.links.new(x.outputs[0], out.inputs[0])


def far(n, x, y, sx=1.0, sy=1.0):
    """Distance on the ground plane from a point, stretched."""
    q = n.new("SeparateXYZ")
    n.put(q.inputs[0], n.new("NewGeometry").outputs["Position"])
    dx, dy = n.math("MULTIPLY", n.math("SUBTRACT", q.outputs[0], x), sx), n.math("MULTIPLY", n.math("SUBTRACT", q.outputs[1], y), sy)
    return n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy)))


def crack(n, scale, seed, width=.02, bend=.35, stretch=(1, 1, 1)):
    """Thin wandering cracks."""
    v = n.new("TexVoronoi", feature="DISTANCE_TO_EDGE")
    add = n.new("VectorMath", operation="ADD")
    mp = n.new("Mapping")
    mp.inputs["Scale"].default_value = stretch
    mp.inputs["Location"].default_value = (seed, seed * 1.7, 0)
    n.put(mp.inputs[0], n.new("NewGeometry").outputs["Position"])
    n.put(add.inputs[0], mp.outputs[0])
    n.put(add.inputs[1], n.math("MULTIPLY", n.noise(scale * 1.5, 4, offset=seed, space="World"), bend / scale * 2))
    n.put(v.inputs["Vector"], add.outputs[0])
    v.inputs["Scale"].default_value = scale
    return n.step(v.outputs["Distance"], width, width * .2)


# ------------------------------------------------------------------ strings
def strings(n):
    """Wound strings swinging over an offset-guitar single coil."""
    world_color((0.25, 0.18, 0.35), 0.25)
    body, q, c = aged("body", "#0d2c38", "#3b5a60", 2.0, 1.2, metal=.3, rough=.20, patina=.30, scratch=.55, dirt=.5, Coat_Weight=.8, Coat_Roughness=.12)
    check = q.math("MULTIPLY", crack(q, 1.5, 3.0, .016, .25, (.35, 1.3, 1)), q.step(q.noise(.5, 3, offset=5, space="World"), .40, .56), True)      # lacquer checking
    bare = q.step(q.math("ADD", far(q, 4.6, .2, .55, .40), q.math("MULTIPLY", q.noise(1.4, 6, offset=8, space="World"), 2.2)), 1.86, 1.72)         # worn through by an arm
    wood = q.mix(q.step(q.noise(2.2, 8, (.25, 5, 1), space="World"), .3, .7), "#33281e", "#6a5a44")
    q.set(Base_Color=q.mix(bare, q.mix(q.math("MULTIPLY", check, .8), c, "#04090b"), wood), Coat_Weight=q.lerp(bare, .8, 0.0), Metallic=q.lerp(bare, .3, 0.0), Roughness=q.lerp(bare, .20, .7))
    guard, q, c = aged("guard", "#d8cfb8", "#b9a87f", 4.0, 1.1, rough=.32, patina=.50, scratch=.55, dirt=.85, dust="#4c3b26", reach=.9, Coat_Weight=.25)
    rash = q.math("MULTIPLY", hairs(q, 1.5, 31, .625, (1.05, 1.38, 1.62, 1.95, 2.2), 44), q.step(far(q, 1.1, -.4, .36, .34), 1.25, .30), True)          # years of picks
    q.set(Base_Color=q.mix(q.math("MULTIPLY", rash, .70), c, "#6f5a38"))
    chrome, *_ = aged("chrome", "#d2cac0", "#8f8172", 6.0, 2.4, metal=1, rough=.17, patina=.45, scratch=.55, dirt=.9, dust="#21170f", spots=.75, spot="#7e4420")
    white, q, c = aged("cover", "#cdb27c", "#a8854a", 8.0, 1.6, rough=.38, patina=.65, scratch=.45, dirt=.95, dust="#33261a", bev=.09, Subsurface_Weight=0.10)
    split = q.math("MULTIPLY", crack(q, 1.1, 5.2, .014, .4), q.step(q.noise(.8, 3, offset=3, space="World"), .50, .60), True)
    rub = q.math("MULTIPLY", hairs(q, 1.7, 47, .630, (1.1, 1.45, 1.75, 2.1), 40), .65)
    q.set(Base_Color=q.mix(split, q.mix(rub, c, "#5f4a2c"), "#1d130b"))
    pole, *_ = aged("pole", "#a59c92", "#6d5a48", 9.0, 3.2, metal=1, rough=.36, patina=.6, scratch=.5, dirt=.9, dust="#1f140c", spots=.55, spot="#6e3d1e")
    nickel = mat("nickel", "#b4a68f", metal=1, rough=0.32)
    q = Nodes(nickel)                                              # tarnish and corrosion sit along the string, so they travel with it
    dull = q.step(q.noise(1.1, 5, (1, .05, .05), offset=3), .34, .66)
    rot = q.math("MULTIPLY", q.step(q.noise(5.5, 5, (1, .05, .05), offset=9), .57, .68), q.step(q.noise(.8, 3, (1, .02, .02), offset=14), .50, .66), True)
    under = q.noise(7, 4, (.6, 1, 1), offset=21)
    q.set(Base_Color=q.mix(rot, q.mix(dull, "#cfc5b3", "#8f806b"), q.mix(under, "#2a1a10", "#6e4526")), Metallic=q.lerp(rot, 1.0, .15), Roughness=q.lerp(rot, q.lerp(dull, .24, .46), .92))
    box(4, 10, -0.5, 60, 60, 0.6, body)
    box(0.0, 8.0, -0.17, 5.6, 40, 0.08, guard, 0.03)
    # chrome claw and pickup
    box(0, 0, 0.0, 1.55, 6.3, 0.30, chrome, 0.10)
    box(0, 0, 0.12, 1.12, 5.9, 0.34, white, 0.22)
    ys = [-2.05 + 0.82 * i for i in range(6)]
    for y in ys:
        cyl(0, y, 0.25, 0.345, 0.17, pole, 0.03)
    for y in (-2.9, 2.9):
        cyl(0.0, y, 0.0, 0.22, 0.13, chrome, 0.04)
    gauge = [0.090, 0.074, 0.058, 0.044, 0.030, 0.024]
    objs = []
    N = 240
    for i, y in enumerate(ys):
        wound = i < 4
        o = tube([(-8 + 16 * k / N, y, 0.62) for k in range(N + 1)], gauge[i], nickel, res=5)
        objs.append((o, y, i))
        if wound:      # winding relief
            m = nickel.copy()
            nt = m.node_tree
            tc = nt.nodes.new("ShaderNodeTexCoord")
            wv = nt.nodes.new("ShaderNodeTexWave")
            wv.inputs["Scale"].default_value = 9.0 / (gauge[i] / 0.09)
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = 0.8
            bp.inputs["Distance"].default_value = 0.012
            nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
            nt.links.new(wv.outputs[1], bp.inputs["Height"])
            nt.links.new(bp.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
            o.data.materials[0] = m
    area((-4, 3, 5), (0, 0, 0), 2.5, 420, "#ffd9ae")
    area((5, 4, 3.5), (0, 0, 0.4), 1.2, 330, "#ff6a3a", size_y=5)
    area((1, -7, 3), (0, 0, 0.4), 4, 120, "#7fa8ff", size_y=1)
    camera((-3.3, -4.7, 3.0), (0.25, -0.15, 0.45), 48, 2.2, (0, -1.0, 0.6))

    def frame(f):
        t = f / n
        for o, y, i in objs:
            amp = [0.085, 0.10, 0.085, 0.065, 0.05, 0.035][i] if f < n else 0.0      # frame n = strings at rest
            c1, c2, c3 = 3 + i % 3, 5 + i, 8 + i          # whole cycles per loop: 1st, 2nd, 3rd partial
            for k, p in enumerate(o.data.splines[0].points):
                x = -8 + 16 * k / N
                u = (x + 9) / 18
                d = amp * (math.sin(math.pi * u) * math.cos(TAU * c1 * t + i) + 0.45 * math.sin(2 * math.pi * u) * math.cos(TAU * c2 * t)
                           + 0.28 * math.sin(3 * math.pi * u) * math.cos(TAU * c3 * t + 2 * i))
                q = amp * 0.45 * math.sin(math.pi * u) * math.sin(TAU * c1 * t + i)
                p.co = (x, y + d, 0.62 + q, 1)
    return frame


# ------------------------------------------------------------------ leds
def leds(n):
    """The clipper: a pair of LEDs across an op-amp, driven by the signal."""
    world_color((0.2, 0.25, 0.4), 0.12)
    pcb = mat("pcb", "#0b3a2a", rough=0.35, Coat_Weight=0.6, Coat_Roughness=0.2, bump=(30, 0.05))
    cu = mat("cu", "#1c6a48", rough=0.35, Coat_Weight=0.6)
    tin = mat("tin", "#cfd0cf", metal=1, rough=0.22)
    chip = mat("chip", "#0e0e10", rough=0.45, bump=(60, 0.08))
    silk = mat("silk", "#e8e8e0", rough=0.7)
    box(0, 0, -0.1, 16, 12, 0.2, pcb)
    rnd = random.Random(4)
    for k in range(16):
        y = -3.6 + 0.47 * k
        a, b = rnd.uniform(-6, -1), rnd.uniform(1, 6)
        tube([(a - 6, y, 0.005), (a, y, 0.005), (a + 0.5, y + 0.45, 0.005), (b, y + 0.45, 0.005), (b + 0.5, y, 0.005), (b + 6, y, 0.005)], 0.05, cu, res=1)
    # DIP-8 op-amp
    box(2.5, 0.75, 0.32, 1.95, 1.3, 0.50, chip, 0.05)
    text("4570", 2.5, 0.88, 0.572, 0.36, silk)
    text("LOFI  26", 2.5, 0.52, 0.572, 0.17, silk, bold=False)
    cyl(1.68, 0.75, 0.5, 0.575, 0.09, mat("dot", "#050506", rough=0.6))
    for i in range(4):
        for s in (-1, 1):
            box(1.75 + 0.5 * i, 0.75 + s * 0.78, 0.13, 0.12, 0.10, 0.30, tin, 0.02)
            cyl(1.75 + 0.5 * i, 0.75 + s * 0.86, 0, 0.035, 0.13, tin, 0.02, 32)
    # resistors
    beige = mat("res", "#cdb288", rough=0.45, Coat_Weight=0.3)
    for (x, y, cols) in [(-0.2, -2.0, ("#7a3b12", "#101010", "#c43a1a")), (2.7, -1.75, ("#d3a017", "#5b2c86", "#7a3b12"))]:
        tube([(x - 0.95, y, 0.02), (x - 0.85, y, 0.18), (x + 0.85, y, 0.18), (x + 0.95, y, 0.02)], 0.03, tin)
        prof = [(0, -0.45), (0.15, -0.45), (0.18, -0.40), (0.18, -0.26), (0.14, -0.20), (0.14, 0.20), (0.18, 0.26), (0.18, 0.40), (0.15, 0.45), (0, 0.45)]
        o = lathe(prof, beige, 48)
        o.location, o.rotation_euler = (x, y, 0.18), (0, math.pi / 2, 0)
        for j, c in enumerate(cols):
            r = lathe([(0.142, -0.035), (0.148, -0.03), (0.148, 0.03), (0.142, 0.035)], mat("band", c, rough=0.4), 48)
            r.location, r.rotation_euler = (x - 0.13 + 0.13 * j, y, 0.18), (0, math.pi / 2, 0)
    # electrolytic
    cyl(-3.4, 1.5, 0, 1.25, 0.52, mat("can", "#1d2747", rough=0.3, Coat_Weight=0.5), 0.09)
    cyl(-3.4, 1.5, 1.20, 1.262, 0.42, mat("top", "#b8b8bc", metal=1, rough=0.28), 0.01)
    lens = mat("lens", "#ff2408", rough=0.05, Transmission_Weight=0.80, IOR=1.5)
    die = mat("die", "#ff3010", emit=("#ff3a14", 1.0))
    halo = mat("halo", "#ff1604", rough=0.05, emit=("#ff1200", 0.0), Transmission_Weight=0.80, IOR=1.5)
    pts = []
    for (x, y) in ((-1.75, -0.55), (-0.45, 0.35)):
        prof = [(0, 0.12), (0.46, 0.12), (0.46, 0.22), (0.39, 0.24), (0.39, 0.72)]
        prof += [(0.39 * math.cos(a), 0.72 + 0.39 * math.sin(a)) for a in [math.pi / 2 * k / 12 for k in range(1, 13)]]
        lathe(prof, halo, 96).location = (x, y, 0)
        box(x + 0.06, y, 0.42, 0.22, 0.10, 0.26, tin, 0.02)
        box(x - 0.15, y, 0.38, 0.07, 0.10, 0.30, tin, 0.01)
        cyl(x + 0.05, y, 0.55, 0.60, 0.07, die, 0, 24)
        for s in (-0.13, 0.13):
            cyl(x + s, y, 0, 0.14, 0.035, tin, 0, 24)
        pts.append(point((x, y, 1.0), 1, "#ff2a0c", 0.16))
        pts.append(point((x, y, 0.62), 1, "#ff3a14", 0.06))
    area((-4, 5, 6), (0, 0, 0), 3, 420, "#cfe0ff")
    area((5, -2, 4), (0, 0, 0.3), 1.5, 90, "#ffd2a0")
    camera((-2.7, -5.4, 3.7), (0.05, 0.05, 0.42), 50, 3.2, (-1.2, -0.3, 0.65))

    def frame(f):
        v = (f / (n - 1)) ** 1.6
        for i, p in enumerate(pts):
            p.data.energy = v * (20 if i % 2 == 0 else 3)
        die.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.1 + 26 * v
        halo.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.42 * v
    return frame


# ------------------------------------------------------------------ speaker
def speaker(n):
    """Paper cone breathing with the low end."""
    world_color((0.3, 0.25, 0.35), 0.25)
    paper = mat("paper", "#2c2627", rough=0.72, bump=(16, 0.35))
    rubber = mat("sur", "#100e10", rough=0.42)
    cap = mat("cap", "#2a2427", rough=0.5, bump=(22, 0.2))
    basket = mat("basket", "#b98a4e", metal=1, rough=0.32, Anisotropic=0.6)
    bolt = mat("bolt", "#d7d0c8", metal=1, rough=0.2)
    tolex = mat("tolex", "#3a2030", rough=0.6, bump=(42, 0.9))
    b = lathe([(3.52, 0), (9, 0)], tolex, 128)
    b.location = (0, 0, -0.02)
    lathe([(3.55, -0.3), (3.55, 0.10), (3.48, 0.16), (3.12, 0.16), (3.04, 0.10), (3.04, -0.3)], basket, 192)
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        cyl(3.30 * math.cos(a), 3.30 * math.sin(a), 0.15, 0.27, 0.115, bolt, 0.04, 6)
    cone = empty()
    ribs = [(1.02 + 1.55 * i / 60, -1.42 + 1.32 * (i / 60) ** 0.82 + 0.020 * math.sin(i / 60 * TAU * 7)) for i in range(61)]
    keep(lathe(ribs, paper, 192), cone)
    keep(lathe([(1.06 * math.cos(a), -1.44 + 0.62 * math.sin(a)) for a in [math.pi / 2 * k / 20 for k in range(21)]], cap, 128), cone)
    sur = lathe([(2.55 + 0.52 * i / 24, 0) for i in range(25)], rubber, 192)
    base = [v.co.copy() for v in sur.data.vertices]
    area((-4.5, 4, 5), (0, 0, -0.4), 2.4, 1150, "#ffdcb4")
    area((5, 1, 3), (0, 0, -0.5), 1.0, 520, "#ff7a45", size_y=5)
    area((0, -6, 2.5), (0, 0, -0.5), 4, 90, "#86a6ff", size_y=0.8)
    camera((-1.9, -4.6, 4.7), (0.05, 0.10, -0.55), 44, 3.5, (0, -0.6, -0.8))

    def frame(f):
        z = -0.10 + 0.46 * f / (n - 1)
        cone.location = (0, 0, z)
        for v, c in zip(sur.data.vertices, base):
            r = math.hypot(c.x, c.y)
            u = (r - 2.55) / 0.52
            v.co.z = (z - 0.10) * (1 - u) + 0.04 * u + 0.20 * math.sin(math.pi * min(1, max(0, u)))
        sur.data.update()
    return frame


# ------------------------------------------------------------------ cassette
def cassette(n):
    """Clear-shell cassette, hubs turning; loop = one tooth pitch."""
    world_color((0.25, 0.2, 0.35), 0.22)
    shell, q, c = aged("shell", "#c6b58f", "#a08657", 2.0, .9, rough=.44, patina=.60, scratch=.50, dirt=.60, dust="#5a452c", bev=.10, reach=.22, Coat_Weight=.15, Coat_Roughness=.4)
    split = q.math("MULTIPLY", crack(q, .42, 6.3, .012, .5), q.step(far(q, 4.9, -2.6, .8, 1.0), 3.0, 1.6), True)                              # dropped on this corner once
    q.set(Base_Color=q.mix(split, c, "#1a110a"))
    dark = mat("dark", "#141114", rough=0.35)
    tape = mat("tape", "#2b1710", rough=0.26, Coat_Weight=0.7, Coat_Roughness=0.15)
    hub, *_ = aged("hub", "#d9caa6", "#b59b69", 3.0, 2.0, rough=.36, patina=.5, scratch=.3, dirt=.9, dust="#2c2014", reach=.25, space="Object", Subsurface_Weight=0.12)

    def paper(name, colour, faded, seed):
        """A label: bleached, foxed, handled at the edges, torn where somebody tried to peel it."""
        m = mat(name, colour, rough=.8)
        q = Nodes(m)
        fibre = q.noise(26, 4, (1, .35, 1), offset=seed, space="World")
        c = q.mix(q.step(q.noise(.38, 5, offset=seed, space="World"), .30, .66), colour, faded)
        fox = q.math("MULTIPLY", q.step(q.noise(2.6, 5, offset=seed + 4, space="World"), .62, .72), .5)
        c = q.mix(q.math("MAXIMUM", fox, q.math("MULTIPLY", q.edges(.12), .55)), c, "#7a5228")
        d = q.math("ADD", far(q, 2.35, 2.05), q.math("MULTIPLY", q.noise(1.6, 4, space="World"), .16))                                   # a cup stood here
        ring = q.math("MULTIPLY", q.math("MULTIPLY", q.step(d, .80, .86), q.step(d, .96, .90)), q.step(q.noise(1.1, 3, offset=2, space="World"), .30, .58))
        c = q.mix(q.math("MULTIPLY", ring, .55), c, "#4a2a12")
        scuff = hairs(q, 1.8, seed + 20, .650)
        c = q.mix(q.math("MULTIPLY", scuff, .5), c, "#e9dcc4")
        q.set(Base_Color=c, Normal=q.bump(q.math("ADD", q.math("MULTIPLY", fibre, .5), q.math("MULTIPLY", scuff, -.6)), .35, .02))
        ragged = q.math("ADD", q.math("MULTIPLY", q.noise(1.9, 6, offset=9, space="World"), 1.15), q.math("MULTIPLY", q.noise(7, 4, offset=5, space="World"), .30))
        torn = q.step(q.math("ADD", far(q, 4.75, 3.05, .62, .95), ragged), 1.70, 1.62)
        chip = q.step(q.math("ADD", far(q, -4.65, -1.85, .9, 1.4), q.math("MULTIPLY", ragged, .8)), 1.16, 1.10)
        see_through(q, q.math("MAXIMUM", torn, chip))
        return m

    label = paper("label", "#d96a26", "#cf8448", 1.0)
    cream = paper("cream", "#e6d7b2", "#cdb27c", 7.0)
    ink = mat("ink", "#33222a", rough=0.85)
    q = Nodes(ink)                                                 # printed ink, rubbed thin
    q.set(Base_Color=q.mix(q.noise(3, 4, space="World"), "#2a1a22", "#5a4038"))
    torn = q.step(q.math("ADD", far(q, 4.75, 3.05, .62, .95), q.math("ADD", q.math("MULTIPLY", q.noise(1.9, 6, offset=9, space="World"), 1.15), q.math("MULTIPLY", q.noise(7, 4, offset=5, space="World"), .30))), 1.70, 1.62)
    see_through(q, q.math("MAXIMUM", torn, q.math("MAXIMUM", q.math("MULTIPLY", q.step(q.noise(4.5, 5, offset=3, space="World"), .57, .64), .85), hairs(q, 1.8, 27.0, .640))))
    steel, *_ = aged("steel", "#b5ada2", "#6f5b48", 5.0, 3.0, metal=1, rough=.34, patina=.6, scratch=.5, dirt=.9, dust="#1c120a", spots=1.0, spot="#8c4a20", reach=.12, space="Object")
    glass = mat("glass", "#ffffff", rough=0.02, Transmission_Weight=1.0, IOR=1.25)
    q = Nodes(glass)                                               # the window: rubbed cloudy, scratched, dusty along its frame
    haze = q.math("MAXIMUM", q.math("MULTIPLY", hairs(q, 1.1, 12.0, .660, thin=60), .8), q.math("MULTIPLY", q.step(q.noise(.9, 5, offset=4, space="World"), .54, .80), .30))
    q.set(Roughness=q.lerp(haze, .03, .34), Transmission_Weight=q.lerp(q.math("MULTIPLY", haze, .4), 1.0, .6), Base_Color=q.mix(haze, "#fbf4e6", "#cdbb9c"))
    deck, *_ = aged("deck", "#1b161d", "#4b4249", 8.0, 1.2, rough=.42, patina=.35, scratch=.55, dirt=.5, dust="#4a4034", Coat_Weight=0.15)
    box(0, 0, -0.45, 20, 14, 0.3, deck)
    # shell with a real window opening
    H = 3.2
    box(0, 1.45 + 0.35, 0, 10.0, H - 0.35 * 2, 0.55, shell, 0.10)
    box(0, -2.0, 0, 10.0, 2.5, 0.55, shell, 0.10)
    for s in (-1, 1):
        box(s * 4.02, -0.10, -0.004, 1.96, 1.75, 0.55, shell, 0.04)         # a hair lower: overlapping tops would shade black
    box(0, 2.0, 0.285, 8.9, 1.65, 0.02, cream, 0.01)
    box(0, 1.35, 0.297, 8.9, 0.34, 0.02, label)
    box(0, -1.42, 0.285, 8.9, 0.72, 0.02, label, 0.01)
    text("lofi tapes", -4.15, 2.28, 0.300, 0.62, ink, align="LEFT")
    text("SIDE A", 4.15, 2.30, 0.300, 0.30, ink, align="RIGHT")
    text("BARITONE DIRECT  \u00b7  90", 4.15, 1.35, 0.312, 0.20, cream, align="RIGHT")
    for y in (1.88,):
        tube([(-4.2, y, 0.30), (4.2, y, 0.30)], 0.008, ink, res=1)
    for x, y in ((-4.6, 2.75), (4.6, 2.75), (-4.6, -2.85), (4.6, -2.85), (0, -2.55)):
        cyl(x, y, 0.25, 0.32, 0.16, steel, 0.04, 48)
        o = box(x, y, 0.32, 0.24, 0.045, 0.02, dark)
        o.rotation_euler = (0, 0, x)
    box(0, -0.10, -0.26, 6.2, 1.9, 0.02, dark)
    turn = []
    for x, rad in ((-2.05, 1.75), (2.05, 1.02)):
        cyl(x, -0.10, -0.20, 0.12, rad if x < 0 else rad, tape, 0.02, 160)
        for k in range(6):          # faint wind lines catch the light
            rr = 0.72 + (rad - 0.74) * (k + 0.5) / 6
            r = lathe([(rr - 0.008, 0.12), (rr, 0.1215), (rr + 0.008, 0.12)], mat("wl", "#4a2a1c", rough=0.2), 160)
            r.location = (x, -0.10, 0)
        e = empty((x, -0.10, 0))
        turn.append(e)
        keep(lathe([(0.70, -0.2), (0.70, 0.17), (0.66, 0.20), (0.52, 0.20), (0.48, 0.17), (0.48, -0.2)], hub, 96), e)
        for k in range(6):
            a = TAU * k / 6
            t = keep(box(0.42 * math.cos(a), 0.42 * math.sin(a), 0.05, 0.20, 0.13, 0.26, hub, 0.02), e)
            t.rotation_euler = (0, 0, a)
        keep(box(0.60, 0, 0.202, 0.16, 0.07, 0.01, label), e)
        for k in (2, 4):
            a = TAU * k / 6
            t = keep(box(0.60 * math.cos(a), 0.60 * math.sin(a), 0.202, 0.16, 0.07, 0.01, label), e)
            t.rotation_euler = (0, 0, a)
        s = empty((x, -0.10, 0))
        turn.append(s)
        keep(cyl(0, 0, -0.2, 0.26, 0.17, steel, 0.06, 48), s)
        for k in range(3):
            a = TAU * k / 3
            t = keep(box(0.21 * math.cos(a), 0.21 * math.sin(a), 0.02, 0.16, 0.09, 0.40, steel, 0.02), s)
            t.rotation_euler = (0, 0, a)
    box(0, -0.10, 0.262, 6.12, 1.72, 0.02, glass, 0.01)
    area((-5, 5, 7), (0, 0, 0), 3, 760, "#ffe0ba")
    area((6, 2, 4), (0, 0, 0), 1.2, 260, "#ff7d4a", size_y=6)
    area((1, -8, 4), (0, 0, 0), 5, 150, "#8fb0ff", size_y=1)
    camera((-2.2, -8.6, 8.8), (0.0, 0.10, 0), 47, 3.4, (-1.0, -0.2, 0.2))

    def frame(f):
        a = -TAU / 3 * f / n
        for e in turn:
            e.rotation_euler = (0, 0, a)
    return frame


# ------------------------------------------------------------------ vinyl
def vinyl(n):
    """Record and stylus."""
    world_color((0.22, 0.2, 0.35), 0.22)
    groove = mat("groove", "#0b0a0c", rough=0.24, Anisotropic=0.9, Coat_Weight=0.25)
    nt = groove.node_tree
    tc, wv, bp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump")
    wv.wave_type = "RINGS"
    wv.rings_direction = "Z"
    wv.inputs["Scale"].default_value = 6.0
    wv.inputs["Distortion"].default_value = 0.6
    wv.inputs["Detail"].default_value = 2
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(wv.outputs[1], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    lab, cream, ink = mat("lab", "#e8622a", rough=0.6), mat("cream", "#f6ead2", rough=0.6), mat("ink", "#2a1420", rough=0.8)
    chrome, black = mat("ch", "#e8e4df", metal=1, rough=0.12), mat("bl", "#151316", rough=0.3, Coat_Weight=0.4)
    e = empty()
    prof = [(0, 0.0), (1.55, 0.0), (1.55, 0.055), (1.62, 0.06), (1.72, 0.048)]
    prof += [(1.72 + 3.3 * i / 90, 0.050 + (0.006 if (i % 15) else -0.008)) for i in range(91)]
    prof += [(5.10, 0.07), (5.16, 0.05), (5.16, -0.02)]
    keep(lathe(prof, groove, 256), e)
    keep(cyl(0, 0, 0.05, 0.062, 1.50, lab, 0.004, 128), e)
    keep(lathe([(1.30, 0.063), (1.30, 0.066), (1.26, 0.066), (1.26, 0.063)], cream, 128), e)
    keep(text("LOFI", 0, 0.62, 0.068, 0.56, cream), e)
    keep(text("33\u2153 RPM", 0, -0.50, 0.068, 0.20, cream), e)
    keep(text("SIDE A  \u00b7  STEREO", 0, -0.82, 0.068, 0.13, ink), e)
    cyl(0, 0, 0, 0.32, 0.10, chrome, 0.05, 48)
    lathe([(5.4, -0.12), (5.9, -0.12), (5.95, -0.3)], mat("plat", "#b9b2aa", metal=1, rough=0.25), 256)
    box(0, 0, -0.5, 26, 20, 0.3, mat("plinth", "#2a1812", rough=0.25, Coat_Weight=0.6))
    # headshell + cartridge, tip resting mid-groove
    tip = Vector((1.55, -2.75, 0.06))
    a = empty(tip)
    a.rotation_euler = (0, 0, math.radians(24))
    keep(box(0.0, 0.62, 0.62, 0.62, 1.35, 0.10, black, 0.04), a)
    keep(box(0.0, 0.45, 0.42, 0.52, 0.80, 0.34, mat("cart", "#c8452a", rough=0.25, Coat_Weight=0.6), 0.05), a)
    keep(box(0.0, 0.02, 0.33, 0.40, 0.22, 0.20, black, 0.03), a)
    keep(tube([(0, 0.02, 0.30), (0, -0.02, 0.05), (0, -0.02, 0.0)], 0.022, chrome), a)
    keep(tube([(0, 1.2, 0.64), (0, 2.6, 0.80), (0.5, 5.2, 0.95), (1.2, 8.0, 1.0)], 0.11, chrome), a)
    keep(box(-0.42, 1.0, 0.64, 0.30, 0.10, 0.05, chrome, 0.02), a)
    area((-5, 6, 5), (0, 0, 0), 2.2, 620, "#ffdcb0")
    area((6, 3, 3), (0, -1, 0), 0.7, 260, "#ff7a45", size_y=6)
    area((-2, -7, 2.6), (0, -2, 0), 4, 90, "#8fb0ff", size_y=0.8)
    camera((-1.9, -7.6, 3.3), (0.55, -1.75, 0.12), 52, 2.4, tuple(tip))

    def frame(f):
        e.rotation_euler = (0, 0, -TAU * f / n)
        a.location = tip + Vector((0, 0, 0.012 * math.sin(TAU * f / n) + 0.004 * math.sin(TAU * 5 * f / n)))
    return frame


# ------------------------------------------------------------------ springs
def springs(n):
    """Reverb tank: three springs carrying travelling waves."""
    world_color((0.2, 0.22, 0.35), 0.22)
    pan = mat("pan", "#8f8a84", metal=1, rough=0.34, bump=(24, 0.10, 0.06))
    steel = mat("st", "#e6e1da", metal=1, rough=0.14)
    brass = mat("br", "#d6a04e", metal=1, rough=0.22)
    blk = mat("bk", "#141216", rough=0.4)
    red = mat("rd", "#d0361c", rough=0.4, Coat_Weight=0.4)
    box(0, 7.0, 0, 60, 0.2, 40, mat("wall", "#0d0c12", rough=0.7))
    box(0, 0, -1.0, 60, 40, 0.1, mat("floor", "#0d0c12", rough=0.5))
    box(0, 0, -0.75, 16, 5.6, 0.1, pan)
    for s in (-1, 1):
        box(0, s * 2.45, -0.15, 16, 0.10, 1.2, pan, 0.03)
    for s in (-1, 1):
        box(s * 5.4, 0, -0.35, 0.9, 3.9, 0.7, blk, 0.08)
        for j in range(3):
            cyl(s * 5.4, -1.25 + 1.25 * j, 0.0, 0.10, 0.22, brass, 0.03, 48)
            tube([(s * 5.4, -1.25 + 1.25 * j, 0.06), (s * 4.7, -1.25 + 1.25 * j, 0.15)], 0.03, steel)
    for x, c in ((-4.2, red), (-3.6, blk)):
        tube([(x, 2.4, 0.3), (x + 0.2, 1.9, -0.2), (x + 0.8, 1.9, -0.55), (x + 3, 2.0, -0.62), (x + 9, 2.05, -0.62)], 0.05, c)
    objs = []
    for j in range(3):
        coils, seg = [66, 58, 72][j], 16
        N = coils * seg
        o = tube([(0, 0, 0)] * (N + 1), [0.030, 0.034, 0.028][j], steel, res=3)
        objs.append((o, j, coils, N))
    area((-5, 4, 6), (0, 0, 0), 2.0, 520, "#ffe2c0")
    area((5, -1, 4), (0, 0, 0), 1.0, 240, "#ff6f3c", size_y=4)
    area((0, -6, 2), (0, 0, 0), 6, 110, "#7fa4ff", size_y=0.6)
    camera((-3.5, -5.2, 3.1), (0.1, -0.05, 0.05), 45, 2.6, (-0.8, -1.0, 0.15))

    def frame(f):
        t = f / n
        for o, j, coils, N in objs:
            y0, r = -1.25 + 1.25 * j, [0.235, 0.215, 0.225][j]
            w = [(2, 1, 0.16), (3, 2, 0.13), (2, 1, 0.15)][j]
            pts = o.data.splines[0].points
            for k in range(N + 1):
                u = k / N
                env = math.sin(math.pi * u) ** 0.7
                ph = TAU * (w[0] * u - w[1] * t) + j * 2
                x = -4.7 + 9.4 * u + 0.16 * env * math.sin(TAU * (3 * u - 2 * t) + j)
                dy, dz = w[2] * env * math.sin(ph), 0.6 * w[2] * env * math.cos(ph * 1.0 + 0.7)
                a = TAU * coils * u
                pts[k].co = (x, y0 + dy + r * math.cos(a), 0.15 + dz + r * math.sin(a), 1)
    return frame


# ------------------------------------------------------------------ bow
def bow(n):
    """Bow hair drawn across a string, there and back once per loop."""
    world_color((0.3, 0.2, 0.25), 0.22)
    var = mat("var", "#8a3412", rough=0.10, Coat_Weight=1.0, Coat_Roughness=0.03, bump=(7, 0.05, 0.1))
    ebony = mat("eb", "#0d0a0b", rough=0.22, Coat_Weight=0.4)
    steel = mat("st", "#dcd6cc", metal=1, rough=0.18)
    stick = mat("stk", "#6a2a10", rough=0.16, Coat_Weight=0.9)
    hair = mat("hair", "#f3e6c8", rough=0.45, Sheen_Weight=0.4)
    maple = mat("maple", "#c88a4a", rough=0.35, Coat_Weight=0.3, bump=(12, 0.1))
    b = lathe([(7.0 * math.sin(a), -7.35 + 7.0 * math.cos(a)) for a in [0.9 * k / 40 for k in range(41)]], var, 128)
    b.scale = (1.4, 1.0, 1.0)
    fb = lathe([(1.35 * math.cos(math.pi * k / 24), 1.35 * math.sin(math.pi * k / 24)) for k in range(25)], ebony, 4)
    fb.hide_render = True
    box(0, 4.4, 0.35, 2.3, 5.4, 0.42, ebony, 0.2)
    # bridge
    box(0, -2.35, 0.38, 2.7, 0.20, 1.35, maple, 0.09)
    for s in (-1, 1):
        cyl(s * 0.62, -2.46, 0.3, 0.42, 0.0001, maple)
    strs = []
    for i in range(4):
        x = -0.90 + 0.60 * i
        z = 1.14 - 0.13 * (i - 1.5) ** 2
        strs.append((tube([(x, -7 + 14 * k / 120, z) for k in range(121)], [0.052, 0.040, 0.032, 0.022][i], steel, res=5), x, z, i))
    box(0, 11, 0, 60, 0.2, 40, mat("wall", "#1c0f10", rough=0.8))
    g = empty()
    zb = 1.235
    rnd = random.Random(2)
    for k in range(110):
        y = -0.62 + 0.40 * k / 109 + rnd.uniform(-0.004, 0.004)
        keep(tube([(-13, y, zb + rnd.uniform(-0.006, 0.012)), (13, y, zb + rnd.uniform(-0.006, 0.012))], 0.0048, hair, res=1), g)
    keep(tube([(-13, -0.02, zb + 0.80), (-4, -0.02, zb + 0.40), (4, -0.02, zb + 0.40), (13, -0.02, zb + 0.80)], 0.105, stick), g)
    for k in range(9):       # silver wrap gives the stick visible motion
        o = lathe([(0.112, -0.03), (0.125, 0), (0.112, 0.03)], steel, 32)
        keep(o, g)
        o.location, o.rotation_euler = (-1.6 + 0.10 * k, -0.02, zb + 0.40), (0, math.pi / 2, 0)
    dust = mat("dust", "#ffe6c0", rough=0.9, emit=("#ffcf96", 0.6))
    motes = []
    for k in range(70):
        q = rnd.uniform(0.004, 0.009)
        o = lathe([(q * math.sin(a), -q * math.cos(a)) for a in [math.pi * i / 8 for i in range(9)]], dust, 12)
        motes.append((o, rnd.uniform(-1.1, 1.1), rnd.uniform(-0.75, -0.05), rnd.random(), rnd.uniform(0.3, 1.0), rnd.uniform(-0.5, 0.5)))
    area((-4, 3, 5), (0, 0, 0.6), 2, 900, "#ffd9a8")
    area((-2, -5, 6), (0, -1, 0.8), 2.5, 260, "#ffe6cc")
    area((5, 3, 3), (0, 0, 0.8), 0.9, 330, "#ff8a4a", size_y=4)
    area((1, -6, 2.5), (0, 0, 0.8), 3, 90, "#8fb0ff", size_y=0.8)
    camera((-2.5, -4.7, 4.6), (0.10, -0.95, 0.95), 46, 3.0, (-0.2, -0.55, 1.2))

    def frame(f):
        t = f / n
        g.location = (2.1 * math.sin(TAU * t), 0, 0)
        vel = math.cos(TAU * t)
        for o, x, z, i in strs:
            amp = [0.012, 0.045, 0.030, 0.010][i]
            for k, p in enumerate(o.data.splines[0].points):
                y = -7 + 14 * k / 120
                u = min(1, max(0, (y + 2.35) / 9.35))
                p.co = (x + amp * vel * math.sin(math.pi * u) * math.sin(TAU * (7 + i) * t), y, z if y > -2.35 else z - 0.22 * (-2.35 - y), 1)
        for o, x, y, ph, h, dr in motes:
            q = (t + ph) % 1.0
            s = math.sin(math.pi * q)
            o.location = (x + dr * q + 0.15 * vel * (1 - q), y + 0.2 * dr * q, 1.24 + h * q)
            o.scale = (s, s, s)
    return frame


# ------------------------------------------------------------------ ripple
def ripple(n):
    """Two wave sources interfering on dark liquid: what a chorus does to a note."""
    world_color((0.10, 0.09, 0.16), 0.5)
    liq = mat("liq", "#1a0d24", metal=0.0, rough=0.11, Coat_Weight=1.0, Coat_Roughness=0.02, IOR=1.6)
    G = 230
    S = 13.0
    verts = [(-S / 2 + S * i / G, -S / 2 + S * j / G, 0) for j in range(G + 1) for i in range(G + 1)]
    faces = [(j * (G + 1) + i, j * (G + 1) + i + 1, (j + 1) * (G + 1) + i + 1, (j + 1) * (G + 1) + i) for j in range(G) for i in range(G)]
    o = mesh("liquid", verts, faces, liq, True)
    src = [(-1.45, 0.25), (1.55, 0.75)]
    chrome = mat("ch", "#f0ebe4", metal=1, rough=0.05)
    balls = []
    for x, y in src:
        b = lathe([(0.34 * math.sin(a), -0.34 * math.cos(a)) for a in [math.pi * k / 40 for k in range(41)]], chrome, 96)
        b.location = (x, y, 0.16)
        balls.append(b)
    # a smooth dusk gradient to reflect, instead of hard-edged lamps
    nt = bpy.context.scene.world.node_tree
    tc, sx, rp, bg = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes["Background"]
    nt.links.new(tc.outputs["Generated"], sx.inputs[0])
    nt.links.new(sx.outputs[2], rp.inputs[0])
    nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*hexc("#ff7a30"), 1)
    e[1].position, e[1].color = 1.0, (*hexc("#050409"), 1)
    for p, c in ((0.10, "#ff4a2c"), (0.24, "#a3214e"), (0.42, "#3a1c66"), (0.66, "#0e0c24")):
        el = e.new(p)
        el.color = (*hexc(c), 1)
    bg.inputs[1].default_value = 1.15
    area((-3.5, 5.5, 5.0), (0, 0, 0), 0.7, 260, "#ffe0b8")
    area((4.5, 4.5, 4.0), (0, 0, 0), 0.5, 150, "#ffb487")
    camera((0.0, -5.4, 3.5), (0.05, 0.10, -0.10), 44, 3.4, (0, 0.1, 0.1))

    def frame(f):
        t = f / n
        for v in o.data.vertices:
            x, y = v.co.x, v.co.y
            h = 0.0
            for k, (sx, sy) in enumerate(src):
                d = math.hypot(x - sx, y - sy)
                lam = (1.30, 1.20)[k]
                h += 0.052 * math.exp(-0.15 * d) * min(1.0, d / 0.3) * math.sin(TAU * (d / lam - 2 * t) + k * 1.3)
            v.co.z = h
        o.data.update()
        for k, b in enumerate(balls):
            b.location.z = 0.15 + 0.075 * math.sin(-TAU * 2 * t + k * 1.3 + 0.6)
    return frame


SCENES = dict(strings=strings, leds=leds, speaker=speaker, cassette=cassette, vinyl=vinyl, springs=springs, bow=bow, ripple=ripple)

if __name__ == "__main__":
    out, name = sys.argv[1], sys.argv[2]
    n = L.HEROES[name][0]
    frames = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] != "all" else range(*map(int, os.environ.get("LOFI_SHARD", "0/1").split("/")[:1]), n + (name == "strings"), int(os.environ.get("LOFI_SHARD", "0/1").split("/")[1]))
    spp = int(sys.argv[4]) if len(sys.argv) > 4 else 72
    os.makedirs(out, exist_ok=True)
    s = reset(*L.HERO_PX, spp)
    fn = SCENES[name](n)
    if name in ("strings", "springs", "bow", "leds", "speaker"):
        s.cycles.adaptive_threshold = 0.03
    for f in frames:
        fn(f)
        render(f"{out}/{name}_{f:03d}.png")
