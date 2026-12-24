"""The set: puppets built from the game's own voxel meshes, snow, winter light. Reads poses straight from moves.json rows,
so a render shows exactly what the game will play."""
import json, math, os

import bpy
import numpy as np

from core import CH, HERE, load_rig, rot

RIG = load_rig()
BL = lambda p: (p[0], -p[2], p[1])                     # Godot metres -> Blender metres
_mesh, _mats = {}, {}
PLAIN = False


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


def material(name, color=None, rough=.85, emit=0.0, coat=0.0, bump=0.0, sss=0.0, metal=0.0):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if PLAIN and not coat:       # the reel: plain diffuse renders about twice as fast and looks the same on wool and snow
        nt.nodes.remove(b); b = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(b.outputs[0], nt.nodes["Material Output"].inputs[0])
        if color is None: a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "col"; nt.links.new(a.outputs["Color"], b.inputs["Color"])
        else: b.inputs["Color"].default_value = (*color, 1)
        _mats[name] = m; return m
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if color is None:
        a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "col"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Sheen Weight"].default_value = .25; b.inputs["Sheen Roughness"].default_value = .5
    else: b.inputs["Base Color"].default_value = (*color, 1)
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = emit
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 9.0; n.inputs["Detail"].default_value = 4.0
        g = nt.nodes.new("ShaderNodeBump"); g.inputs["Strength"].default_value = bump; g.inputs["Distance"].default_value = .05
        nt.links.new(n.outputs["Fac"], g.inputs["Height"]); nt.links.new(g.outputs["Normal"], b.inputs["Normal"])
    _mats[name] = m
    return m


def node_mesh(who, n):
    key = (who, n["id"])
    if key not in _mesh:
        v = np.array(n["q"], dtype=float).reshape(-1, 3) / 1000
        me = bpy.data.meshes.new(n["id"]); q = v.reshape(-1, 4, 3)
        far = np.linalg.norm(q[:, 1:] - q[:, :1], axis=2).argmax(1) + 1           # the corner across from the first one
        rim = [(0, [2, 1, 1][f - 1], f, [3, 3, 2][f - 1]) for f in far]
        me.from_pydata([BL(p) for p in v], [], [[4 * i + k for k in r] for i, r in enumerate(rim)])
        at = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        pal = [lin(c) + [1.0] for c, _ in RIG["palette"]]
        at.data.foreach_set("color", np.repeat(np.array([pal[c] for c in n["c"]]), 4, 0).ravel())
        me.materials.append(material("voxel")); _mesh[key] = me
    return _mesh[key]


class Puppet:
    def __init__(self, who, tag=""):
        self.who, self.o = who, {}
        col = bpy.context.scene.collection
        self.root = bpy.data.objects.new(who + tag, None); col.objects.link(self.root)
        self.rest = {}
        for n in RIG[who]:
            ob = bpy.data.objects.new(n["id"] + tag, node_mesh(who, n) if "q" in n else None); col.objects.link(ob)
            ob.parent = self.o[n["parent"]] if n["parent"] in self.o else self.root
            ob.rotation_mode = "YXZ"; self.o[n["id"]] = ob; self.rest[n["id"]] = n
            self.set(n["id"], n["pos"], n["rot"]); ob.hide_render = not n["show"]
        self.C = CH.get(who, [])

    def set(self, id, pos, rot=(0, 0, 0), scale=(1, 1, 1)):
        ob = self.o[id]; ob.location = BL(pos); ob.rotation_euler = (rot[0], -rot[2], rot[1]); ob.scale = (scale[0], scale[2], scale[1])

    def place(self, x=0, y=0, z=0, yaw=0.0):
        self.root.location = BL((x, y, z)); self.root.rotation_euler = (0, 0, yaw)

    def show(self, id, on=True): self.o[id].hide_render = not on

    def pose(self, row, tail=(0.0, 0.0), shut=0.0, lying=False, ball=0.0, mug=False, tongue=False):
        r = dict(zip(self.C, row)); g = lambda c: r.get(c, 0.0); p = lambda i: np.array(self.rest[i]["pos"], dtype=float); sq = g("sq")
        if lying:      # what the game does for snow angels
            self.set("body", (0, .16, -.55), (math.pi / 2, 0, 0))
        else: self.set("body", (g("x"), g("y"), g("z")), (g("bx"), g("by"), g("bz")), (1 - sq / 2, 1 + sq, 1 - sq / 2))
        self.set("head", p("head") + [0, g("hyo"), 0], (g("hx"), g("hy"), g("hz")))
        if self.who == "kid":
            for i, a in (("arm_l", "al"), ("arm_r", "ar")): self.set(i, p(i), (g(a), g(a + "y"), g(a + "z")), (1, 1 + g(a + "s"), 1))
            for i, a in (("leg_l", "ll"), ("leg_r", "lr")): self.set(i, p(i) + [0, g(a + "y"), 0], (g(a), 0, g(a + "z")))
            self.set("tail1", p("tail1"), (-tail[0] - .12, 0, tail[1])); self.set("tail2", p("tail2"), (-tail[0] * .35, 0, tail[1] * 1.5))
            self.o["eyes"].scale[2] = 1 - .84 * shut
            self.show("ball_mi", ball > .02); self.o["ball_mi"].scale = [max(ball, .02)] * 3; self.show("mug_mi", mug)
        else:
            for i in ("fl", "fr", "bl", "br"): self.set("leg_" + i, p("leg_" + i) + [0, g(i + "y"), 0], (g(i), 0, 0))
            if self.who == "cat":
                R = rot(-g("tx"), 0, 0) @ rot(0, g("tz"), 0); x = -math.asin(R[1, 2]); self.set("tail0", p("tail0"), (x, math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1])))
                for k in range(1, 5): self.set("tail%d" % k, p("tail%d" % k), (-g("tc"), g("ts"), 0))
                self.o["eyes"].scale[2] = 1 - .9 * min(1, 1.25 * max(shut, g("bk")))
            else: self.set("tail", p("tail"), (g("tx"), 0, g("tz")))
            self.set("ear_l", p("ear_l"), (g("el"), 0, 0)); self.set("ear_r", p("ear_r"), (g("er"), 0, 0))
            if self.who == "dog": self.show("tongue", tongue)


def moves():
    return json.load(open(os.path.join(HERE, "..", "baked", "moves.json")))


def winter(res, samples=16, threads=2, bounces=4):
    """soft low sun as key, blue sky as fill, a warm lantern-coloured rim from behind"""
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_denoising = True
    try: c.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    c.max_bounces = bounces; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 0; c.caustics_reflective = c.caustics_refractive = False
    r.threads_mode = "FIXED"; r.threads = threads; r.use_persistent_data = True
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .25
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); ra = nt.nodes.new("ShaderNodeValToRGB")
    ra.color_ramp.elements[0].position = .49; ra.color_ramp.elements[0].color = (.80, .62, .60, 1)
    ra.color_ramp.elements[1].position = .72; ra.color_ramp.elements[1].color = (.20, .33, .62, 1)
    mp = nt.nodes.new("ShaderNodeMapRange"); mp.inputs[1].default_value = -1; mp.inputs[2].default_value = 1
    nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs["Z"], mp.inputs[0]); nt.links.new(mp.outputs[0], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .75
    return sc


def light(kind, name, loc, target, energy, color, size=1.0, angle=.1):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == "SUN": d.angle = angle
    if kind == "AREA": d.size = size
    ob = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(ob); ob.location = loc; aim(ob, target)
    return ob


def aim(ob, target):
    from mathutils import Vector
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = (Vector(target) - ob.location).to_track_quat("-Z", "Y")


def ground(size=60.0, ice=False, z=0.0):
    me = bpy.data.meshes.new("ground"); s = size / 2; me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material("ice", (.42, .62, .78), .12, coat=.5) if ice else material("snow", (.83, .87, .95), .75, bump=.35))
    return ob
