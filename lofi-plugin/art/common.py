"""Shared Blender helpers: scene reset, materials, primitives, studio lighting."""
import math, os, sys
import bpy
from mathutils import Vector

FONT_BOLD = os.environ.get("LOFI_FONT_BOLD", "")
FONT_REG = os.environ.get("LOFI_FONT", "")
_fonts = {}
FINE = int(os.environ.get("LOFI_FINE", "6"))       # rays spent per sample on finding edges and corners; 2 is enough for the animations


def reset(w, h, spp=64, transparent=False, exposure=0.0, look="AgX - Medium High Contrast"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _fonts.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = spp
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 8
    s.cycles.sample_clamp_indirect = 6.0
    s.cycles.seed = 7
    s.render.use_persistent_data = True
    if "/" in os.environ.get("LOFI_SHARD", ""):
        s.render.threads_mode, s.render.threads = "FIXED", 1
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    world = bpy.data.worlds.new("w")
    s.world = world
    world.use_nodes = True
    return s


def world_color(rgb, strength):
    bg = bpy.context.scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*rgb, 1)
    bg.inputs[1].default_value = strength


def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, color="#808080", metal=0.0, rough=0.5, bump=None, emit=None, **kw):
    """bump=(scale, strength[, stretch_x]) adds noise micro-relief; emit=(hex, strength)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*(hexc(color) if isinstance(color, str) else color), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if emit:
        b.inputs["Emission Color"].default_value = (*hexc(emit[0]), 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        if len(bump) > 2:
            mp.inputs["Scale"].default_value = (bump[2], 1, 1)
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = bump[0]
        nz.inputs["Detail"].default_value = 4
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump[1]
        bp.inputs["Distance"].default_value = 0.01
        nt.links.new(tc.outputs["Object"], mp.inputs[0])
        nt.links.new(mp.outputs[0], nz.inputs["Vector"])
        nt.links.new(nz.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


class Nodes:
    """Short-hand for building a material's node tree around its Principled BSDF."""
    def __init__(self, m):
        self.nt = m.node_tree
        self.bsdf = self.nt.nodes["Principled BSDF"]

    def new(self, kind, **props):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = (*hexc(v), 1)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        n = self.new("Math", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):                       # colours
        n = self.new("Mix", data_type="RGBA", blend_type=mode)
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def lerp(self, f, a, b):                                  # numbers
        n = self.new("Mix", data_type="FLOAT")
        self.put(n.inputs[0], f)
        self.put(n.inputs[2], a)
        self.put(n.inputs[3], b)
        return n.outputs[0]

    def step(self, x, lo, hi):                                # smooth 0..1 between lo and hi
        n = self.new("MapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs[0], x)
        n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
        return n.outputs[0]

    def noise(self, scale, detail=4, stretch=(1, 1, 1), offset=0.0, turn=0.0, space="Object"):
        tc = self.new("NewGeometry").outputs["Position"] if space == "World" else self.new("TexCoord").outputs[space]
        mp = self.new("Mapping")
        mp.inputs["Scale"].default_value = stretch
        mp.inputs["Location"].default_value = (offset, offset * 1.7, offset * .6)
        n = self.new("TexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        if turn:                                              # turn first, stretch after: streaks at any angle
            t = self.new("Mapping")
            t.inputs["Rotation"].default_value = (0, 0, turn)
            self.put(t.inputs[0], tc)
            tc = t.outputs[0]
        self.put(mp.inputs[0], tc)
        self.put(n.inputs["Vector"], mp.outputs[0])
        return n.outputs[0]

    def edges(self, radius=0.02):
        """1 on convex and concave edges, 0 on flat faces: where paint and plating wear first."""
        b = self.new("Bevel", samples=FINE)
        b.inputs[0].default_value = radius
        d = self.new("VectorMath", operation="DOT_PRODUCT")
        self.put(d.inputs[0], b.outputs[0])
        self.put(d.inputs[1], self.new("NewGeometry").outputs["Normal"])
        return self.step(d.outputs["Value"], 0.998, 0.90)

    def corners(self, distance=0.08):
        """1 deep in grooves and corners, where dust collects."""
        a = self.new("AmbientOcclusion", samples=FINE + 1)
        a.inputs["Distance"].default_value = distance
        return self.math("SUBTRACT", 1.0, a.outputs["AO"], True)

    def bump(self, height, strength=0.4, distance=0.01):
        n = self.new("Bump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
        self.put(n.inputs["Height"], height)
        return n.outputs[0]

    def set(self, **kw):
        for k, v in kw.items():
            self.put(self.bsdf.inputs[k.replace("_", " ")], v)


def link(o, m=None, smooth=False):
    bpy.context.collection.objects.link(o)
    if m:
        o.data.materials.append(m)
    if smooth and hasattr(o.data, "polygons"):
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def mesh(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return link(bpy.data.objects.new(name, me), m, smooth)


def bevel(o, w, seg=3):
    b = o.modifiers.new("b", "BEVEL")
    b.width = w
    b.segments = seg
    b.limit_method = "ANGLE"
    b.harden_normals = False
    for p in o.data.polygons:
        p.use_smooth = True
    n = o.modifiers.new("wn", "WEIGHTED_NORMAL")
    n.keep_sharp = True
    return o


def box(cx, cy, cz, sx, sy, sz, m=None, bev=0.0):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh("box", v, f, m)
    o.location = (cx, cy, cz)
    return bevel(o, bev) if bev else o


def lathe(profile, m=None, seg=128, flute=None, smooth=True):
    """Revolve (r, z) points. flute(angle, i, r) may modulate the radius for knurls."""
    v, f = [], []
    n = len(profile)
    for a in range(seg):
        t = 2 * math.pi * a / seg
        for i, (r, z) in enumerate(profile):
            rr = flute(t, i, r) if flute else r
            v.append((rr * math.cos(t), rr * math.sin(t), z))
    for a in range(seg):
        b = (a + 1) % seg
        for i in range(n - 1):
            f.append((a * n + i, b * n + i, b * n + i + 1, a * n + i + 1))
    o = mesh("lathe", v, f, m, smooth)
    e = o.modifiers.new("es", "EDGE_SPLIT")
    e.split_angle = math.radians(38)
    return o


def cyl(cx, cy, z0, z1, r, m=None, bev=0.0, seg=96, axis="z"):
    b = min(bev, r * 0.5)
    pts = [(0, z0), (r, z0), (r, z1 - b)]
    if b:
        pts += [(r - b + b * math.cos(t), z1 - b + b * math.sin(t)) for t in [math.pi / 2 * k / 5 for k in range(1, 6)]]
    pts.append((0, z1))
    o = lathe(pts, m, seg)
    o.location = (cx, cy, 0)
    if axis == "y":
        o.rotation_euler = (math.pi / 2, 0, 0)
    if axis == "x":
        o.rotation_euler = (0, math.pi / 2, 0)
    return o


def tube(points, r, m=None, cyclic=False, res=8):
    c = bpy.data.curves.new("tube", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = r
    c.bevel_resolution = res
    sp = c.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*q, 1)
    sp.use_cyclic_u = cyclic
    sp.use_smooth = True
    c.use_fill_caps = True
    return link(bpy.data.objects.new("tube", c), m)


def text(s, x, y, z, size, m, align="CENTER", bold=True, spacing=1.0, extrude=0.0006):
    c = bpy.data.curves.new("t", "FONT")
    path = FONT_BOLD if bold else FONT_REG
    if path:
        if path not in _fonts:
            _fonts[path] = bpy.data.fonts.load(path)
        c.font = _fonts[path]
    c.body = s
    c.size = size
    c.align_x = align
    c.align_y = "CENTER"
    c.space_character = spacing
    c.extrude = extrude
    o = link(bpy.data.objects.new("t", c), m)
    o.location = (x, y, z)
    return o


def area(loc, target, size, power, color="#ffffff", size_y=None, spread=180):
    l = bpy.data.lights.new("a", "AREA")
    l.energy = power
    l.color = hexc(color)
    l.size = size
    l.spread = math.radians(spread)
    if size_y:
        l.shape = "RECTANGLE"
        l.size_y = size_y
    o = link(bpy.data.objects.new("a", l))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(loc, power, color="#ffffff", r=0.05):
    l = bpy.data.lights.new("p", "POINT")
    l.energy = power
    l.color = hexc(color)
    l.shadow_soft_size = r
    o = link(bpy.data.objects.new("p", l))
    o.location = loc
    return o


def camera(loc, target, lens=50, fstop=None, focus=None, ortho=None):
    c = bpy.data.cameras.new("c")
    o = link(bpy.data.objects.new("c", c))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho
        o.rotation_euler = (0, 0, 0)
    c.lens = lens
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def panel_lights():
    """The one lighting rig shared by the faceplate and every knob/button strip."""
    world_color((0.60, 0.55, 0.66), 0.42)
    area((-6.5, 7.5, 9), (0, 0, 0), 5, 1500, "#ffe9d2")
    area((7.5, 2.0, 8), (0, 0, 0), 3, 420, "#c9d2ff", size_y=7)
    area((0, -9, 5), (0, 0, 0), 8, 190, "#ffb98a", size_y=1.5)
