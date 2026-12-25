"""Cycles render of the bolted retro case.
Run:  blender -b -P render_case.py -- hero out.png 1200 1500 96
or    python render_case.py hero out.png 1200 1500 96      (with the bpy module)
Views: hero (cover shut), open (cover slid down), exploded, front, detail (a battered corner), buttons (the right side).   The mesh folder is ../stl, in millimetres.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, Euler
a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
VIEW, OUT, RX, RY, SPP = a[0], a[1], int(a[2]), int(a[3]), int(a[4])
HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.environ.get('CASE_STL', os.path.join(HERE, '..', 'stl'))
K = 0.1                                   # 1 unit = 10 mm
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- materials ----------
def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in c)+(1,)
class M:
    """Small helper around a node tree."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        try: s.m.use_nodes = True
        except Exception: pass
        s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n('ShaderNodeOutputMaterial'); s.b = s.n('ShaderNodeBsdfPrincipled')
        s.l(s.b.outputs[0], s.out.inputs[0])
    def n(s, k, **kw):
        n = s.t.nodes.new(k)
        for a, v in kw.items(): setattr(n, a, v)
        return n
    def l(s, a, b): s.t.links.new(a, b)
    def set(s, **kw):
        for k, v in kw.items(): s.b.inputs[k.replace('_', ' ')].default_value = v
        return s
    def math(s, op, a, b=0.0, clamp=False):
        n = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.l(v, n.inputs[i])
        return n.outputs[0]
    def noise(s, scale, detail=6, rough=.6, vec=None, dist=0):
        n = s.n('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        s.l(vec or s.co(), n.inputs['Vector']); return n.outputs[0]
    def co(s):
        if not hasattr(s, '_c'): s._c = s.n('ShaderNodeTexCoord').outputs['Object']
        return s._c
    def ramp(s, v, lo, hi, a=0., b=1.):
        n = s.n('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        s.l(v, n.inputs['Value'])
        for k, x in (('From Min', lo), ('From Max', hi), ('To Min', a), ('To Max', b)): n.inputs[k].default_value = x
        return n.outputs['Result']
    def mix(s, f, a, b):
        n = s.n('ShaderNodeMix', data_type='RGBA')
        s.l(f, n.inputs[0]) if not isinstance(f, float) else setattr(n.inputs[0], 'default_value', f)
        for i, v in ((6, a), (7, b)):
            if isinstance(v, tuple): n.inputs[i].default_value = v
            else: s.l(v, n.inputs[i])
        return n.outputs[2]
    def edge(s, radius):
        """0 on flats, rising on sharp outside and inside edges."""
        bv = s.n('ShaderNodeBevel', samples=6); bv.inputs['Radius'].default_value = radius
        g = s.n('ShaderNodeNewGeometry'); d = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        s.l(bv.outputs[0], d.inputs[0]); s.l(g.outputs['Normal'], d.inputs[1])
        return s.math('SUBTRACT', 1.0, d.outputs['Value'])
    def ao(s, dist):
        n = s.n('ShaderNodeAmbientOcclusion', samples=6); n.inputs['Distance'].default_value = dist
        return n.outputs['AO']
    def bump(s, h, strength, dist):
        b = s.n('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist; s.l(h, b.inputs['Height']); s.l(b.outputs[0], s.b.inputs['Normal'])

def worn_enamel(name, paint, paint2, wear=1.0, ink_y=(-2.06, -1.86), ink_z=(-76, 26), box=(39, 78), er=.17):
    """Old enamel over aluminium: bare at the edges, chipped, scratched, dirty in the corners."""
    m = M(name)
    big, mid, fine = m.noise(.55, 4, .55), m.noise(3.2, 8, .68, dist=.4), m.noise(22, 6, .7)
    e = m.ramp(m.edge(er), .003, .05)
    # corners take the worst of it: 0 in the middle of a face, 1 at the outer corners of the case
    q = m.n('ShaderNodeSeparateXYZ'); m.l(m.co(), q.inputs[0])
    far = m.math('MULTIPLY', m.ramp(m.math('ABSOLUTE', q.outputs[0]), (box[0]-17)*K, (box[0]+1)*K), m.ramp(m.math('ABSOLUTE', q.outputs[2]), (box[1]-26)*K, (box[1]+1)*K))
    side = m.math('MAXIMUM', m.ramp(m.math('ABSOLUTE', q.outputs[0]), (box[0]-5)*K, box[0]*K), m.ramp(m.math('ABSOLUTE', q.outputs[2]), (box[1]-6)*K, box[1]*K))
    beat = m.math('ADD', m.math('MULTIPLY', far, .20*wear), m.math('MULTIPLY', side, .07*wear))
    # edge wear, broken up so that it never looks like an even outline
    hand = m.math('ADD', m.math('MULTIPLY', mid, .75), m.math('MULTIPLY', big, .55))
    worn = m.math('ADD', m.math('ADD', m.math('MULTIPLY', e, .36*wear), hand), beat)
    rub = m.ramp(worn, .815, .84)
    chips = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', mid, .8), m.math('MULTIPLY', fine, .22)), m.math('MULTIPLY', beat, .35)), .604, .612)
    # long fine scratches in two directions
    def scratch(rot, sx, thr):
        mp = m.n('ShaderNodeMapping'); m.l(m.co(), mp.inputs[0])
        mp.inputs['Rotation'].default_value = (0, rot, 0); mp.inputs['Scale'].default_value = (sx, 1, .22)
        return m.ramp(m.noise(4.2, 2, .4, mp.outputs[0]), thr, thr+.02)
    keep = m.ramp(big, .40, .55)
    scr = m.math('MULTIPLY', m.math('MAXIMUM', m.math('MAXIMUM', scratch(.45, 16, .655), scratch(-.95, 22, .65)), scratch(1.35, 19, .655)), keep)
    bare = m.math('MAXIMUM', m.math('MAXIMUM', rub, chips), m.math('MULTIPLY', scr, .85), True)
    # primer shows as a thin halo round each worn patch
    halo = m.math('SUBTRACT', m.ramp(worn, .77, .80), bare, True)
    col = m.mix(m.ramp(big, .35, .65), paint, paint2)
    col = m.mix(m.math('MULTIPLY', halo, .8), col, srgb('#4a4639'))
    metal = m.mix(m.ramp(fine, .35, .65), srgb('#c9c8c4'), srgb('#9b9a96'))
    col = m.mix(bare, col, metal)
    dirt = m.math('MULTIPLY', m.ramp(m.ao(.2), .35, .95, 1, 0), m.ramp(mid, .3, .6, .5, 1.))
    # oily grime in soft patches (aluminium never rusts orange, so there is none here)
    dirt = m.math('MAXIMUM', dirt, m.math('MULTIPLY', m.ramp(m.noise(.9, 7, .72, dist=.8), .52, .70), .55))
    col = m.mix(dirt, col, srgb('#2a241b'))
    # dark paint left in the 0.2 mm engraving, as on old instrument panels: the band just under the back face, inside its bevel
    sp = m.n('ShaderNodeSeparateXYZ'); m.l(m.co(), sp.inputs[0]); x, y, z = sp.outputs
    ink = m.math('MULTIPLY', m.math('GREATER_THAN', y, ink_y[0]*K), m.math('LESS_THAN', y, ink_y[1]*K))
    ink = m.math('MULTIPLY', ink, m.math('LESS_THAN', m.math('ABSOLUTE', x), 37*K))
    ink = m.math('MULTIPLY', ink, m.math('MULTIPLY', m.math('GREATER_THAN', z, ink_z[0]*K), m.math('LESS_THAN', z, ink_z[1]*K)))
    col = m.mix(ink, col, srgb('#1d1b17')); bare = m.math('MULTIPLY', bare, m.math('SUBTRACT', 1., ink))
    m.l(col, m.b.inputs['Base Color'])
    m.l(m.math('MULTIPLY', bare, m.math('SUBTRACT', 1., dirt)), m.b.inputs['Metallic'])
    r = m.math('ADD', m.ramp(bare, 0, 1, .46, .30), m.math('MULTIPLY', m.math('SUBTRACT', fine, .5), .35))
    m.l(r, m.b.inputs['Roughness'])
    # paint has a thickness, and the metal under it is dinged
    ding = m.n('ShaderNodeTexVoronoi', feature='SMOOTH_F1'); ding.inputs['Scale'].default_value = 1.15; ding.inputs['Randomness'].default_value = 1
    m.l(m.co(), ding.inputs['Vector']); pit = m.math('MULTIPLY', m.ramp(ding.outputs['Distance'], .06, .24, 1, 0), 2.2*min(wear, 1.6))
    h = m.math('SUBTRACT', m.math('SUBTRACT', m.math('MULTIPLY', fine, .14), m.math('MULTIPLY', bare, .7)), pit)
    m.bump(h, .5, .014); return m.m
def polymer(name, c, rough=.5, wear='#8a8478', amt=.5):
    m = M(name); mid, fine = m.noise(3.0, 8, .65), m.noise(40, 3, .6)
    e = m.ramp(m.edge(.05), .01, .14)
    w = m.ramp(m.math('ADD', m.math('MULTIPLY', e, .5), m.math('MULTIPLY', mid, .8)), .60, .84)
    mp = m.n('ShaderNodeMapping'); m.l(m.co(), mp.inputs[0]); mp.inputs['Rotation'].default_value = (0, .7, 0); mp.inputs['Scale'].default_value = (15, 1, .2)
    w = m.math('MAXIMUM', w, m.math('MULTIPLY', m.ramp(m.noise(4, 2, .4, mp.outputs[0]), .62, .66), .7))
    dust = m.math('MULTIPLY', m.ramp(m.ao(.12), .5, .95, 1, 0), .6)
    m.l(m.mix(m.math('MAXIMUM', dust, w), srgb(c), srgb(wear)) if amt >= 1 else m.mix(m.math('MULTIPLY', m.math('MAXIMUM', dust, w), amt), srgb(c), srgb(wear)), m.b.inputs['Base Color'])
    m.l(m.math('ADD', rough-.1, m.math('MULTIPLY', mid, .25)), m.b.inputs['Roughness'])
    m.bump(fine, .12, .006); return m.m
def simple(name, c, rough, metal=0., **kw):
    m = M(name).set(Base_Color=srgb(c), Roughness=rough, Metallic=metal, **kw); return m.m
MAT = {
 'enamel': worn_enamel('Worn enamel on 7075', srgb('#8d8974'), srgb('#76735f'), 1.45),
 'olive': worn_enamel('Worn olive enamel, cover', srgb('#565736'), srgb('#43442c'), 1.6, (-6.5, -6.1), (29.6, 70.8), (40, 72)),
 'key': worn_enamel('Worn enamel, buttons', srgb('#6f6c5a'), srgb('#5d5a4a'), 1.3, box=(400, 780), er=.04),
 'key_orange': worn_enamel('Worn orange enamel, action button', srgb('#d2440f'), srgb('#b83a0c'), 1.2, box=(400, 780), er=.04),
 'torn': None,
 'black': polymer('Dark polymer', '#232220', .48, '#8a8272', .75),
 'orange': polymer('Orange polymer', '#e04a12', .42, '#5a2a14', .7),
 'liner': simple('Liner', '#191816', .75),
 'bolt': simple('A286', '#a9a59b', .32, 1.),
 'body': simple('Phone body', '#2b3247', .36, .85),
 'screen': simple('Screen glass', '#030304', .04, Coat_Weight=1.),
 'lens': simple('Lens glass', '#04060c', .03, Coat_Weight=1., Specular_IOR_Level=.9),
 'flash': simple('Flash', '#e9e0c4', .25),
 'magnet': simple('Magnet', '#8f949a', .3, 1.),
}
def torn():
    m = M('Torn metal'); n = m.noise(14, 6, .7)
    m.l(m.mix(m.ramp(n, .3, .7), srgb('#d0cec8'), srgb('#6f6b62')), m.b.inputs['Base Color']); m.set(Metallic=.95)
    m.l(m.ramp(n, .3, .7, .28, .55), m.b.inputs['Roughness']); m.bump(n, .7, .02); return m.m
MAT['torn'] = torn()
# ---------- battle damage ----------
# Render only. The CAD stays clean: on the real case this is done by hand, and only where the metal is thick.
rnd = random.Random(17)
def damage(o, knocks, gouges):
    """knocks: (x, y, z, radius, bite) in mm, on an outer corner or edge.  gouges: (x, z, length, angle, width, depth, y of the face)."""
    bm = bmesh.new()
    def blob(T, s, sub=3):
        g = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)['verts']
        for v in g: v.co = T @ (Vector(v.co)*(1+rnd.uniform(-.07, .07)*s))
    for x, y, z, r, bite in knocks:
        out = Vector((x/39*.8 if abs(x) > 30 else 0, (y-2.5)/6, z/78*.8 if abs(abs(z)-78) < 6 else (.8 if z < 0 else -.8) if abs(x) < 30 else 0)).normalized()
        c = Vector((x, y, z))+out*(r-bite)
        blob(Matrix.Translation(c*K) @ Euler([rnd.uniform(0, 6) for _ in 'xyz']).to_matrix().to_4x4() @ Matrix.Diagonal((r*K, r*K*rnd.uniform(.7, 1.1), r*K*rnd.uniform(.7, 1.1), 1)), 1)
    for x, z, L, ang, w, d, y in gouges:
        blob(Matrix.Translation(Vector((x, y, z))*K) @ Matrix.Rotation(math.radians(ang), 4, 'Y') @ Matrix.Diagonal((L/2*K, d*K, w/2*K, 1)), .8)
    me = bpy.data.meshes.new('cut'); bm.to_mesh(me); bm.free(); me.materials.append(MAT['torn'])
    c = bpy.data.objects.new('cut', me); sc.collection.objects.link(c)
    md = o.modifiers.new('knocks', 'BOOLEAN'); md.object = c; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = True
    try: md.material_mode = 'TRANSFER'
    except Exception: pass
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); n0 = len(o.data.polygons)
    o.modifiers.clear(); bm = bmesh.new(); bm.from_mesh(new); bm.normal_update()
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3) < math.radians(28) and e.link_faces[0].material_index == e.link_faces[1].material_index
    bm.to_mesh(new); bm.free(); o.data = new; bpy.data.objects.remove(c); print('damage', o.name, n0, '->', len(new.polygons), [m.name for m in new.materials])
# ---------- parts ----------
def load(name, mats, at=(0, 0, 0), turn=0):
    bpy.ops.wm.stl_import(filepath=os.path.join(STL, ('phone_for_fit' if name == 'phone' else name)+'.stl'))
    o = bpy.context.selected_objects[0]; o.name = name
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    T = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, 'Z')
    bm.transform(Matrix.Scale(K, 4) @ T); bm.normal_update()
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3) < math.radians(28)
    for m in mats: me.materials.append(MAT[m])
    if name == 'phone':
        cams = [(-21.555, 60.635), (-21.555, 41.395), (-3.565, 51.015)]
        for f in bm.faces:
            c = f.calc_center_median()/K
            if c.y > 8.7: f.material_index = 1
            elif c.y < -4.0 and any(math.hypot(c.x-x, c.z-z) < 6.72 for x, z in cams): f.material_index = 2
            elif -2.45 < c.y < -2.2 and c.x > 18 and abs(f.normal.y) > .9: f.material_index = 3 if abs(c.z-61.2) < 3.5 else 2
    bm.to_mesh(me); bm.free(); return o
P = {
 'phone': load('phone', ['body', 'screen', 'lens', 'flash']), 'liner': load('liner', ['liner']),
 'rear': load('rear', ['enamel']), 'cover': load('cover', ['olive']), 'front': load('front', ['enamel']), 'magnets': load('magnets', ['magnet']),
 'dial': load('dial', ['black']), 'fader': load('fader', ['orange']), 'radio_bar': load('radio_bar', ['black']),
 'action': load('action', ['key_orange'], (35.925, 4.375, 40.725)),
 'volume_up': load('volume_up', ['key'], (35.925, 4.375, 26.575)), 'volume_down': load('volume_down', ['key'], (35.925, 4.375, 12.375)),
 'power': load('power', ['key'], (-35.925, 4.375, 19.475), math.pi)}
for n, b in (('soft_action', 'action'), ('soft_up', 'volume_up'), ('soft_down', 'volume_down'), ('soft_power', 'power')):
    at = {'action': (35.925, 4.375, 40.725), 'volume_up': (35.925, 4.375, 26.575), 'volume_down': (35.925, 4.375, 12.375), 'power': (-35.925, 4.375, 19.475)}[b]
    P[n] = load(n, ['liner'], at, math.pi if b == 'power' else 0)
for n, x, y, z in (('bolt_a', -35.15, -3.9, 74.2), ('bolt_b', 35.15, -3.9, 74.2), ('bolt_c', -35.15, .9, -74.2), ('bolt_d', 35.15, .9, -74.2)):
    P[n] = load(n, ['bolt'], (x, y, z))
def edge(n, x, y, z0, z1, r=(1.2, 3), b=(.2, .5)):      # small knocks scattered along an edge
    return [(x, y, rnd.uniform(z0, z1), rnd.uniform(*r), rnd.uniform(*b)) for _ in range(n)]
def edge_x(n, y, z, x0, x1, r=(1.2, 3), b=(.2, .5)): return [(rnd.uniform(x0, x1), y, z, rnd.uniform(*r), rnd.uniform(*b)) for _ in range(n)]
if not os.environ.get('CLEAN'):
    damage(P['rear'], [(-37.6, -1.6, -76.8, 6, 1.5), (37.8, -1.4, -77, 5, 1.2), (38, -1.3, -70.5, 3, .7), (-34, -1.6, -77.5, 3.5, .8), (37.8, -4.6, 77, 5, 1.3), (-37.8, -4.6, 77, 6, 1.4), (30, -4.7, 77.5, 3, .7)]
           + edge(7, 38.5, -1.6, -66, -12) + edge(7, -38.5, -1.6, -68, -42) + edge_x(7, -1.6, -77.5, -30, 32) + edge_x(4, -4.7, 77.5, -30, 28),
           [(-14, -48, 17, 32, .8, .32, -2.1), (12, -70.5, 22, -9, .9, .35, -2.1), (30, -30, 13, 62, .7, .3, -2.1), (-28, -28, 9, -48, .6, .28, -2.1), (-6, -66, 8, 71, .6, .25, -2.1), (33, -44, 7, 20, .6, .25, -2.1),
            (-34, -10, 10, 80, .6, .28, -2.1), (22, -72, 6, 55, .5, .25, -2.1), (10, 74.6, 14, 6, .7, .3, -5.2), (-20, 74, 9, -12, .6, .28, -5.2)])
    damage(P['cover'], [(-39.6, -6, 29.4, 4.5, 1.), (39.6, -6, 29.2, 5, 1.2), (39.6, -6, 70.8, 4, .9), (-39.6, -6, 70.6, 3.5, .8), (18, -6.2, 28.6, 3, .6), (-9, -6.2, 28.6, 2.5, .5)]
           + edge(5, 40, -6.2, 34, 68, (1.2, 2.6), (.2, .45)) + edge(5, -40, -6.2, 34, 68, (1.2, 2.6), (.2, .45)),
           [(8, 54, 34, 24, 1., .42, -6.55), (-18, 60, 19, -33, .8, .34, -6.55), (25, 63, 12, 48, .7, .3, -6.55), (-4, 46, 12, 12, .6, .28, -6.55), (30, 44, 9, -62, .6, .3, -6.55), (-31, 48, 8, 66, .6, .28, -6.55)])
    damage(P['front'], [(-37.8, 9.7, -77, 4, .8), (37.8, 9.7, -77, 4, .8), (37.8, 9.7, 77, 4, .8), (-37.8, 9.7, 77, 4, .8)] + edge_x(4, 9.8, -77.6, -32, 32, (1.2, 2.2), (.2, .35)), [])
if VIEW in ('open', 'detail', 'front') and not os.environ.get('SHUT'): P['cover'].location.z = -42.2*K
root = bpy.data.objects.new('case', None); sc.collection.objects.link(root)
for o in P.values(): o.parent = root
if VIEW == 'exploded':                 # stacked upright, back half on top, screen half at the bottom (mm along the phone's thickness)
    lift = {'bolt_a': -92, 'bolt_b': -92, 'bolt_c': -84, 'bolt_d': -84, 'cover': -66, 'dial': -66, 'fader': -66, 'rear': -44, 'magnets': -26, 'liner': -14,
            'phone': 20, 'soft_action': 20, 'soft_up': 20, 'soft_down': 20, 'soft_power': 20, 'action': 20, 'volume_up': 20, 'volume_down': 20, 'power': 20, 'radio_bar': 52, 'front': 52}
    for n, d in lift.items(): P[n].location.y = d*K
    for n in ('action', 'volume_up', 'volume_down'): P[n].location.x = 1.5
    for n in ('soft_action', 'soft_up', 'soft_down'): P[n].location.x = .7
    P['power'].location.x = -1.5; P['soft_power'].location.x = -.7; P['radio_bar'].location.z = 1.6
# ---------- stage ----------
def light(name, loc, size, power, col=(1, 1, 1), at=(0, 0, 0)):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = size; d.energy = power; d.color = col
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
w = bpy.data.worlds.new('w'); sc.world = w
try: w.use_nodes = True
except Exception: pass
bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value = (.62, .68, .78, 1); bg.inputs[1].default_value = .22
fm = M('Paper'); fm.set(Roughness=.85); fm.l(fm.mix(fm.ramp(fm.noise(.25, 5, .6), .3, .7), srgb('#a9a498'), srgb('#9a958a')), fm.b.inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=400); floor = bpy.context.object; floor.data.materials.append(fm.m)
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
def aim(loc, at, lens, f=None, focus=None):
    co.location = loc; co.rotation_euler = (Vector(at)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.sensor_width = 36
    if f: cam.dof.use_dof = True; cam.dof.aperture_fstop = f; cam.dof.focus_distance = (Vector(focus or at)-Vector(loc)).length
if VIEW in ('hero', 'open', 'detail'):          # lying on its screen side, back up
    root.rotation_euler = Euler((-math.pi/2, 0, math.radians(24)), 'XYZ'); floor.location.z = -1.03
    light('key', (-13, 9, 17), (9, 13), 1500, (1, .93, .84)); light('fill', (17, -8, 13), (12, 12), 330, (.8, .88, 1))
    light('rim', (8, 20, 7), (16, 3), 900, (1, .97, .92))
    if VIEW != 'detail': aim((9.5, -25, 28), (.1, -.25, 0), 88, 8, (0, -1, .3))
    else: aim((11, -20, 8.5), (2.0, -5.5, -.1), 70, 9, (2.2, -6.6, .2))
elif VIEW == 'buttons':
    root.rotation_euler = Euler((-math.pi/2, 0, math.radians(-62)), 'XYZ'); floor.location.z = -1.03
    light('key', (-9, -14, 14), (9, 9), 1300, (1, .93, .84)); light('fill', (17, -10, 9), (12, 10), 520, (.8, .88, 1)); light('rim', (8, 20, 7), (16, 3), 900)
    aim((8.5, -17, 7), (4.0, -1.5, .15), 92, 8, (4.1, -2.2, -.3))
elif VIEW == 'front':
    root.rotation_euler = Euler((math.pi/2, 0, math.radians(-20)), 'XYZ'); floor.location.z = -.68
    light('key', (-13, 9, 17), (9, 13), 1500, (1, .93, .84)); light('fill', (17, -8, 13), (12, 12), 330, (.8, .88, 1)); light('rim', (8, 20, 7), (16, 3), 900)
    aim((-9, -26, 27), (0, -.3, 0), 74, 8)
else:
    root.rotation_euler = Euler((-math.pi/2, 0, math.radians(58)), 'XYZ'); floor.location.z = -8.2
    light('key', (-14, -4, 24), (12, 12), 3900, (1, .94, .86)); light('fill', (20, -16, 10), (14, 14), 1700, (.82, .9, 1)); light('rim', (4, 22, 14), (18, 8), 1800)
    aim((8, -40, 27), (0, 0, .95), 63)
# ---------- render ----------
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
c.use_denoising = True; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.filepath = os.path.abspath(OUT)
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print(e)
sc.view_settings.exposure = float(os.environ.get('EXPOSURE', .75))
if os.environ.get('SAVE_BLEND'): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.environ['SAVE_BLEND']), compress=True)
bpy.ops.render.render(write_still=True)
