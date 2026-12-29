"""Cycles scenes for the watch. python render.py SHOT [width] [samples] [out.png]   SHOT: hero, front, macro, exploded, back, 'film' for the self-building clip (see film.py), 'pixel' for the pixel-art clip (see pixel.py), or 'blend' to save the scene"""
import os, sys, math, pathlib, bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, str(pathlib.Path(__file__).parent))
HERE = pathlib.Path(__file__).parent; T = HERE / 'out' / 'tex'; STL = HERE / 'out' / 'stl'; S = .1                     # 1 Blender unit = 10 mm
import json; TH = json.loads((HERE / 'out' / 'checks.json').read_text())['size_mm']['thick'] * S                    # front face height
SHOT = sys.argv[1] if len(sys.argv) > 1 else 'hero'; WIDTH = int(sys.argv[2]) if len(sys.argv) > 2 else 800; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 48; DEST = sys.argv[4] if len(sys.argv) > 4 else f'/tmp/{SHOT}.png'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection
Y = lambda name: bpy.data.objects[name]

# ---------- shader helpers ----------
class N:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def add(s, kind, props=None, **inp):
        n = s.t.nodes.new('ShaderNode' + kind)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in inp.items(): s.put(n, k, v)
        return n
    def put(s, n, k, v):
        i = n.inputs[int(k[1:])] if k[0] == '_' and k[1:].isdigit() else n.inputs[k.replace('_', ' ')]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], i)
        else: i.default_value = v
    def math(s, op, a, b=0.0, clamp=False): return s.add('Math', {'operation': op, 'use_clamp': clamp}, _0=a, _1=b).outputs[0]
    def ramp(s, v, a, b, c=0.0, d=1.0): return s.add('MapRange', {'clamp': True}, Value=v, From_Min=a, From_Max=b, To_Min=c, To_Max=d).outputs[0]
    def mix(s, f, a, b): n = s.add('Mix', {'data_type': 'RGBA'}); s.put(n, '_0', f); s.t.links.new(a, n.inputs[6]) if isinstance(a, bpy.types.NodeSocket) else setattr(n.inputs[6], 'default_value', a); s.t.links.new(b, n.inputs[7]) if isinstance(b, bpy.types.NodeSocket) else setattr(n.inputs[7], 'default_value', b); return n.outputs[2]
    def tex(s, f, vec, data=False, box=False, interp='Cubic'):
        n = s.add('TexImage', {'interpolation': interp}, Vector=vec); n.image = bpy.data.images.load(str(T / f), check_existing=True); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        if box: n.projection = 'BOX'; n.projection_blend = .18
        return n.outputs[0]
    def mapped(s, size, rot=(0, 0, 0), loc=(0, 0, 0), src='Object'): c = s.add('TexCoord').outputs[src]; return s.add('Mapping', None, Vector=c, Scale=(1 / size,) * 3, Rotation=rot, Location=loc).outputs[0]
    def end(s, sh): s.t.links.new(sh.outputs[0] if isinstance(sh, bpy.types.Node) else sh, s.out.inputs[0]); return s.m

def steel(name, seed=0.0, tone=1.0, wear=1.0, rot=0.0, seams=(), coat=False):
    """Satin stainless with softly rubbed edges. seams: heights, in cm, of bond lines sanded flush."""
    s = N(name); v = s.mapped(2.0, (0, 0, rot), (seed, seed * .37, seed * .71)); col_, rough, h = s.tex('steel_color.png', v, box=True), s.tex('steel_roughness.png', v, True, True), s.tex('steel_height.png', v, True, True)
    geo = s.add('NewGeometry'); bev = s.add('Bevel', {'samples': 6}, Radius=.010); wide = s.add('Bevel', {'samples': 8}, Radius=.045); dot = s.add('VectorMath', {'operation': 'DOT_PRODUCT'}); s.t.links.new(wide.outputs[0], dot.inputs[0]); s.t.links.new(geo.outputs['Normal'], dot.inputs[1])
    nz = s.add('TexNoise', None, Vector=s.mapped(1.0, loc=(seed, 0, 0)), Scale=4.0, Detail=8.0, Roughness=.62).outputs[0]
    rub = s.math('MULTIPLY', s.math('MULTIPLY', s.ramp(s.math('SUBTRACT', 1.0, dot.outputs['Value']), .003, .07), s.ramp(nz, .36, .62), True), wear)
    ao = s.ramp(s.add('AmbientOcclusion', {'samples': 6}, Distance=.07).outputs['AO'], .25, .8, .55, 1.0)
    tint = s.add('Mix', {'data_type': 'RGBA', 'blend_type': 'MULTIPLY'}); tint.inputs[0].default_value = 1.0; s.t.links.new(col_, tint.inputs[6]); tint.inputs[7].default_value = (tone, tone, tone, 1)
    c = s.mix(rub, s.mix(ao, (.10, .095, .088, 1), tint.outputs[2]), (.82, .81, .79, 1)); r = s.math('ADD', s.math('MULTIPLY', rub, -.13), rough, True)
    if seams:
        zc = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Object']).outputs[2]; ln = 0.0
        for q in seams: ln = s.math('ADD', ln, s.ramp(s.math('ABSOLUTE', s.math('SUBTRACT', zc, q)), .0008, .0035, 1, 0))
        nz_ = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Normal']).outputs[2]; ln = s.math('MULTIPLY', ln, s.ramp(s.math('ABSOLUTE', nz_), .1, .3, 1, 0)); c = s.mix(s.math('MULTIPLY', ln, .38), c, (.16, .155, .15, 1))
    if coat:                                                    # hard black finish, rubbed back to steel on the edges and along the odd scratch
        ob = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Object']); up = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Normal']).outputs[2]
        lip = s.math('MULTIPLY', s.ramp(up, .30, .62), s.ramp(up, .90, .985, 1, 0)); corner = s.math('MULTIPLY', s.ramp(s.math('ABSOLUTE', ob.outputs[0]), 1.35, 2.0), s.ramp(s.math('ABSOLUTE', ob.outputs[1]), 1.65, 2.3)); wn = s.add('TexNoise', None, Vector=s.mapped(1.0, loc=(3.1, .7, 0)), Scale=5.0, Detail=11.0, Roughness=.74).outputs[0]
        big = s.math('MAXIMUM', 0.0, s.math('MULTIPLY', lip, s.ramp(s.math('ADD', wn, s.math('MULTIPLY', corner, .16)), .60, .68)))
        scr = s.ramp(h, .535, .47); flat = s.ramp(up, .985, .995); bare = s.math('MAXIMUM', big, s.math('MULTIPLY', s.math('MULTIPLY', scr, flat), .45)); c = s.mix(bare, (.030, .030, .031, 1), (.60, .595, .585, 1)); r = s.math('ADD', s.math('MULTIPLY', bare, -.10), .41)
    n = s.add('Bump', None, Strength=.75, Distance=.0040, Height=h, Normal=bev.outputs[0]); return s.end(s.add('BsdfPrincipled', None, Base_Color=c, Metallic=1.0, Roughness=r, Normal=n, Anisotropic=0.0, Tangent=s.add('VectorTransform', {'vector_type': 'VECTOR', 'convert_from': 'OBJECT', 'convert_to': 'WORLD'}, Vector=(1, .06, 0)).outputs[0]))

def putty(name='Putty finish', seed=0.0):
    """Warm grey baked finish on blasted steel. Soft and even, with bare steel only where a sleeve would rub it: the sharp edges."""
    s = N(name); v = s.mapped(2.0, (0, 0, .3), (seed, seed * .37, seed * .71)); h = s.tex('steel_height.png', v, True, True); geo = s.add('NewGeometry'); bev = s.add('Bevel', {'samples': 6}, Radius=.012); wide = s.add('Bevel', {'samples': 8}, Radius=.040); dot = s.add('VectorMath', {'operation': 'DOT_PRODUCT'}); s.t.links.new(wide.outputs[0], dot.inputs[0]); s.t.links.new(geo.outputs['Normal'], dot.inputs[1])
    wn = s.add('TexNoise', None, Vector=s.mapped(1.0, loc=(3.1 + seed, .7, 0)), Scale=4.2, Detail=10.0, Roughness=.72).outputs[0]; bare = s.math('MULTIPLY', s.ramp(s.math('SUBTRACT', 1.0, dot.outputs['Value']), .010, .055), s.ramp(wn, .53, .60), True)
    ob = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Object']); up = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Normal']).outputs[2]; corner = s.math('MULTIPLY', s.ramp(s.math('ABSOLUTE', ob.outputs[0]), 1.30, 1.75), s.ramp(s.math('ABSOLUTE', ob.outputs[1]), 1.55, 2.05)); rubbed = s.math('MULTIPLY', s.math('MULTIPLY', corner, s.math('MULTIPLY', s.ramp(up, .22, .40), s.ramp(up, .78, .93, 1, 0))), s.ramp(wn, .57, .62)); bare = s.math('MAXIMUM', bare, rubbed)      # a few rubbed spots on the four corners
    soft = s.add('TexNoise', None, Vector=s.mapped(1.0, loc=(seed, 0, 0)), Scale=1.3, Detail=4.0).outputs[0]; ao = s.ramp(s.add('AmbientOcclusion', {'samples': 6}, Distance=.10).outputs['AO'], .2, .85, .72, 1.0)
    c = s.mix(s.ramp(soft, .3, .7), (.415, .392, .350, 1), (.445, .420, .376, 1)); c = s.mix(ao, (.20, .188, .165, 1), c); c = s.mix(bare, c, (.62, .61, .59, 1)); rough = s.math('ADD', .54, s.math('MULTIPLY', bare, -.24)); fine = s.add('TexNoise', None, Vector=s.mapped(1.0), Scale=70.0, Detail=3.0).outputs[0]
    n = s.add('Bump', None, Strength=.5, Distance=.0022, Height=s.math('ADD', s.math('MULTIPLY', fine, .8), s.math('MULTIPLY', h, .25)), Normal=bev.outputs[0]); return s.end(s.add('BsdfPrincipled', None, Base_Color=c, Metallic=bare, Roughness=rough, Normal=n, Specular_IOR_Level=.42))
def plain(name, color, rough=.5, metal=0.0, **k): s = N(name); return s.end(s.add('BsdfPrincipled', None, Base_Color=(*color, 1), Roughness=rough, Metallic=metal, **k))
def glass(name='Mineral glass', ior=1.50, tint=(.990, .993, .990, 1)):
    s = N(name); dust = s.ramp(s.add('TexNoise', None, Vector=s.mapped(1.0), Scale=2.2, Detail=6.0, Roughness=.7).outputs[0], .50, .85, .004, .028); sm = s.add('TexNoise', None, Vector=s.mapped(1.0), Scale=60.0, Detail=2.0).outputs[0]
    g = s.add('BsdfGlass', {'distribution': 'GGX'}, Color=tint, IOR=ior, Roughness=dust); lp = s.add('LightPath'); tr = s.add('BsdfTransparent', None, Color=(.965, .97, .965, 1)); m = s.add('MixShader'); any_ = s.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']); s.put(m, '_0', any_); s.t.links.new(g.outputs[0], m.inputs[1]); s.t.links.new(tr.outputs[0], m.inputs[2]); return s.end(m)
def face(): s = N('E-ink picture'); return s.end(s.add('BsdfPrincipled', None, Base_Color=s.tex('blank_color.png' if SHOT == 'sim' else 'face_color.png', s.add('TexCoord').outputs['UV']), Roughness=.62, Specular_IOR_Level=.28))
def pcb(): s = N('Circuit board'); return s.end(s.add('BsdfPrincipled', None, Base_Color=s.tex('board_color.png', s.add('TexCoord').outputs['UV']), Roughness=.46, Specular_IOR_Level=.4))
def cell(): s = N('Coin cell'); return s.end(s.add('BsdfPrincipled', None, Base_Color=s.tex('cell_color.png', s.add('TexCoord').outputs['UV']), Metallic=.85, Roughness=.34))
def mask(): return plain('Paper-coloured mask', (.455, .450, .434), .62)
def rubber():
    """Matt silicone with a field of small dimples down the middle."""
    s = N('Silicone strap'); sp = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['UV']); u, v = sp.outputs[0], sp.outputs[1]; pitch = .24; cell = lambda q: s.math('SUBTRACT', s.math('FRACT', s.math('DIVIDE', q, pitch)), .5)
    d = s.math('SQRT', s.math('ADD', s.math('POWER', cell(u), 2.0), s.math('POWER', cell(v), 2.0))); dim = s.ramp(d, .20, .27, 1, 0); mid_ = s.ramp(s.math('ABSOLUTE', s.math('SUBTRACT', u, 1.08)), .595, .600, 1, 0); nrm = s.add('SeparateXYZ', None, Vector=s.add('TexCoord').outputs['Normal']).outputs[2]; dim = s.math('MULTIPLY', s.math('MULTIPLY', dim, mid_), s.ramp(nrm, .2, .5))
    fine = s.add('TexNoise', None, Vector=s.mapped(1.0), Scale=90.0, Detail=3.0).outputs[0]; h = s.math('ADD', s.math('MULTIPLY', dim, -1.0), s.math('MULTIPLY', fine, .05)); c = s.mix(dim, (.350, .333, .300, 1), (.175, .167, .150, 1))
    return s.end(s.add('BsdfPrincipled', None, Base_Color=c, Roughness=.60, Normal=s.add('Bump', None, Strength=.9, Distance=.022, Height=h), Sheen_Weight=.12, Sheen_Roughness=.5, Specular_IOR_Level=.35))
def plaster():
    s = N('Plaster'); uv = s.mapped(12.0); n = s.add('Bump', None, Strength=.55, Distance=.035, Height=s.tex('plaster_height.png', uv, True)); return s.end(s.add('BsdfPrincipled', None, Base_Color=s.tex('plaster_color.png', uv), Roughness=s.tex('plaster_roughness.png', uv, True), Normal=n, Specular_IOR_Level=.3))

# ---------- parts from the CAD ----------
def smooth(o, deg=28):
    bpy.context.view_layer.objects.active = o; [x.select_set(x is o) for x in col.all_objects]; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
def part(name, mat, parent):
    bpy.ops.wm.stl_import(filepath=str(STL / f'{name}.stl'), global_scale=S); o = bpy.context.selected_objects[0]; o.name = name; bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(mat); 
    if name in ('5_front', 'bonded_body'):                      # one finish all over; the number and dial marks are filled dark
        me.materials.append(M['mark']); me.materials.append(M['coat']); lo, hi = TH - .0085, TH - .0005; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f in bm.faces:
            zs = [v.co.z for v in f.verts]; c = f.calc_center_median(); chin = (-1.30 < c.x < -.10 and -1.95 < c.y < -1.55) or math.hypot(c.x - 1.26, c.y + 1.76) < .475
            cut = all(min(abs(q - TH), abs(q - TH + .008)) < 2e-4 for q in zs) and min(zs) < hi          # a floor or a wall of an engraved mark, never the rounded edge
            if chin and cut: f.material_index = 1
        bm.to_mesh(me); bm.free()
    smooth(o); o.parent = parent; return o
def planar_uv(o, w, l, cy=0.0):
    uv = o.data.uv_layers.new(name='UVMap').data
    for lp in o.data.loops: v = o.data.vertices[lp.vertex_index].co; uv[lp.index].uv = (v.x / (w * S) + .5, (v.y - cy * S) / (l * S) + .5)

def strap(parent, sign, table_z, length=9.5):
    """One strap half: round the bar, stitched back on itself, down to the bench and away. Built flat in (y, z), 22 mm wide."""
    bar = Vector((2.86, .6155)); pts = []; n = 120; w = 2.16
    def centre(t):                                              # t = distance from the bar, cm
        k = min(1, max(0, (t - .15) / 1.75)); k = k * k * (3 - 2 * k); lift = .035 * math.sin(max(0, t - 2.2) * .85) * min(1, max(0, t - 2.2)) if t > 2.2 else 0
        return Vector((bar.x + t, bar.y * (1 - k) + (table_z + .115) * k + max(0, lift)))
    prof = []
    ts = [length * (i / n) ** 1.35 for i in range(n + 1)]
    th = lambda t: .36 - .11 * min(1, max(0, t / 2.6)) ** .7
    top, bot = [], []
    for i, t in enumerate(ts):
        c = centre(t); d = (centre(t + .01) - centre(max(0, t - .01))).normalized(); nn = Vector((-d.y, d.x)); h = th(t) / 2; extra = (.36 - th(t)) / 2 if t < 1.6 else (.36 - .21) / 2
        top.append(c + nn * h + nn * 0); bot.append(c - nn * h)
    nose = [bar + Vector((-math.sin(a), -math.cos(a))) * .18 for a in [math.pi * k / 14 for k in range(1, 14)]]
    loop = bot[::-1] + nose + top; ncol = 72; ntop = len(bot) + len(nose); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); dist = [0]
    for a, b in zip(loop, loop[1:]): dist.append(dist[-1] + (b - a).length)
    rows = []
    for j in range(ncol + 1):
        x = -w / 2 + w * j / ncol; q_ = min(abs(abs(x) - .70), 1); gv = .045 * max(0, 1 - (q_ / .052) ** 4)      # two grooves along the top
        rows.append([bm.verts.new((x, sign * p.x, p.y - (gv * min(1, max(0, (i - ntop) / 6)) if i >= ntop else 0))) for i, p in enumerate(loop)])
    for j in range(ncol):
        for i in range(len(loop) - 1):
            f = bm.faces.new((rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1])); f.smooth = True
            for l, (jj, ii) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[uvl].uv = (w * jj / ncol, dist[ii])
    m = len(bot)
    for r_, u in ((rows[0], 0), (rows[ncol], w)):
        for i in range(m - 1):
            a, b = i, len(loop) - 1 - i; f = bm.faces.new((r_[a], r_[a + 1], r_[b - 1], r_[b])); f.smooth = True
            for l in f.loops: l[uvl].uv = (u + l.vert.co.z * 1.0, abs(l.vert.co.y))
        f = bm.faces.new([r_[k] for k in range(m - 1, m + 14)]);
        for l in f.loops: l[uvl].uv = (l.vert.co.z, abs(l.vert.co.y))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('strap'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(f'strap_{"12" if sign > 0 else "6"}', me); col.objects.link(o); me.materials.append(M['rubber']); o.parent = parent
    b = o.modifiers.new('edge', 'BEVEL'); b.width = .028; b.segments = 3; b.angle_limit = math.radians(50); b.limit_method = 'ANGLE'

SEAMS = (.675, .993, 1.145)
M = dict(bonded=putty(), back=steel('Steel back', 1.3), a=putty('Putty body', 4.7), b=putty('Putty body 2', 7.9), frame=putty('Putty frame', 11.2), front=putty('Putty front', 2.35), insert=putty('Putty inserts', 5.1), coat=plain('Unused', (.4, .4, .4)), mark=plain('Dark fill', (.045, .043, .040), .55), screw=steel('Screw', 5.5, .55, .6), bar=plain('Bar', (.55, .55, .54), .28, 1.0), glass=glass(), face=face(), pcb=pcb(), rubber=rubber(), clear=glass('Clear back', 1.58, (.985, .990, .992, 1)), mask=mask(), knob=plain('Orange knob', (.90, .115, .008), .36, Coat_Weight=.15, Coat_Roughness=.3), ink=plain('White ink', (.80, .80, .78), .5), magnet=plain('Magnet', (.45, .45, .46), .25, 1.0), plaster=plaster(),
         gasket=plain('Orange seal', (.90, .125, .010), .50), foam=plain('Foam', (.03, .03, .032), .95), panel=plain('Panel glass', (.40, .394, .372), .55), cell=cell(), chip=plain('Chip', (.018, .018, .02), .42), socket=plain('Socket', (.72, .68, .58), .5), can=plain('Can', (.7, .7, .68), .25, 1.0), cap=plain('Capacitor', (.42, .30, .19), .45), nylon=plain('Nylon', (.70, .69, .66), .55), flex=plain('Flex', (.55, .22, .035), .3, Coat_Weight=.5))
WHICH = {'1_back': 'clear', 'mask': 'mask', 'knob': 'knob', 'knob_dot': 'ink', 'knob_magnet': 'magnet', 'knob_post': 'screw', 'knob_spring': 'foam', 'cell_ring': 'nylon', 'cell_pad': 'nylon', 'motor_mount': 'nylon', 'motor_wires': 'can', '2_body_with_lugs': 'a', '3_body': 'b', '4_window_frame': 'frame', 'panel': 'insert', 'porthole': 'insert', '5_front': 'front', 'bonded_body': 'bonded', 'gasket': 'gasket', 'seal_inner': 'screw', 'oring': 'chip', 'knob_sleeve': 'magnet', 'window': 'glass', 'display': 'panel', 'display_picture': 'face', 'cushion': 'foam', 'board': 'pcb', 'coin_cell': 'cell', 'flex': 'flex', 'screws': 'screw', 'spring_bars': 'bar'}
PLACE = json.loads((HERE.parent / 'electronics' / 'out' / 'placement.json').read_text()); LOOK = {'BT': 'can', 'J': 'socket', 'M': 'can', 'Y': 'can', 'C': 'cap', 'L': 'chip'}; PCB = {'pcb_' + n: LOOK.get(n.rstrip('0123456789'), 'chip') for n, q in PLACE['parts'].items() if q['height'] > 0}; WHICH.update(PCB)
watch = bpy.data.objects.new('watch', None); col.objects.link(watch)
for n, m in WHICH.items():
    if SHOT == 'pcb' and n != 'board' and not n.startswith('pcb_'): continue                            # the circuit board on its own
    if SHOT != 'film' and ((n == 'bonded_body') == (SHOT == 'exploded') and n in ('bonded_body',) or SHOT != 'exploded' and n in ('2_body_with_lugs', '3_body', '4_window_frame', '5_front')): continue
    o = part(n, M[m], watch)
    if n == 'display_picture': planar_uv(o, 27, 27, 3.0)
    if n == 'mask': planar_uv(o, 34.7, 38.7, 0)
    if n == 'coin_cell':
        planar_uv(o, 24.5, 24.5, PLACE['cell']['y'])
        for l_ in o.data.uv_layers.active.data: l_.uv.x = 1 - l_.uv.x
    if n == '1_back': o.location.z -= .003                      # a hair of air between the clear back and the seal
    if n == 'board':                                            # one picture, two halves: top on the left, underside on the right and mirrored
        uv = o.data.uv_layers.new(name='UVMap').data
        for f in o.data.polygons:
            for i in f.loop_indices: v = o.data.vertices[o.data.loops[i].vertex_index].co; t_ = (v.y + .0125) / 3.77 + .5; uv[i].uv = ((v.x / 3.205 + .5) / 2, t_) if f.normal.z > -.5 else (.5 + (-v.x / 3.205 + .5) / 2, t_)

# ---------- lights and camera ----------
def area(name, loc, look, size, power, color=(1, 1, 1), sy=None, spread=180):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size; l.size_y = sy or size; l.energy = power; l.color = color; l.spread = math.radians(spread); o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def camera(loc, look, lens, fstop=None, focus=None, up=0.0):
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); col.objects.link(o); o.location = loc; q = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y'); o.rotation_euler = (q @ Matrix.Rotation(math.radians(up), 3, 'Z').to_quaternion()).to_euler(); c.lens = lens; c.sensor_width = 36; c.clip_start = .1; c.clip_end = 1000; sc.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus or look) - Vector(loc)).length; c.dof.aperture_blades = 9
def world(rgb, power=1.0, top=None):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; b = t.nodes['Background']; b.inputs[1].default_value = power
    if top is None: b.inputs[0].default_value = (*rgb, 1); return
    g = t.nodes.new('ShaderNodeTexGradient'); m = t.nodes.new('ShaderNodeMapping'); c = t.nodes.new('ShaderNodeTexCoord'); r = t.nodes.new('ShaderNodeValToRGB'); m.inputs['Rotation'].default_value = (0, math.radians(90), 0); m.inputs['Location'].default_value = (.5, 0, 0); m.inputs['Scale'].default_value = (.5, .5, .5); t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], g.inputs[0]); t.links.new(g.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs[0]); r.color_ramp.elements[0].color = (*top, 1); r.color_ramp.elements[1].color = (*rgb, 1)
def bench():
    me = bpy.data.meshes.new('bench'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('bench', me); col.objects.link(o); me.materials.append(M['plaster'])
if SHOT not in ('exploded', 'unreal', 'pixel'):
    bench(); world((.15, .153, .158), 1.0, (.33, .34, .355))
if SHOT in ('hero', 'macro', 'front', 'sim', 'blend'): watch.location = (0, 0, .002); strap(watch, 1, 0); strap(watch, -1, 0)
def flag(name, loc, look, w, h):                                # a black card: gives the steel dark edges to reflect
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); me.materials.append(plain(name, (.004, .004, .004), .9)); o.visible_camera = False; o.visible_shadow = False; o.visible_diffuse = False
if SHOT in ('hero', 'blend'):
    watch.rotation_euler = (0, 0, math.radians(-24)); area('Key softbox', (-8, 4, 13), (0, 0, .5), 6.5, 1750, (1, .955, .90)); area('Edge strip', (11, 7, 6), (0, 0, 1), 1.6, 620, (.93, .97, 1), 12); flag('Flag front', (4, -15, 1.5), (0, 0, 1), 22, 5); flag('Flag right', (15, -5, 3), (0, 0, 1), 14, 6); camera((4.6, -14.2, 13.2), (.08, -.10, .5), 72, 8, (.4, -1.2, 1.3))
if SHOT in ('front', 'sim'):
    area('Key softbox', (-10, 8, 12), (0, 0, 1), 7, 1900, (1, .955, .90)); area('Edge strip', (13, 0, 7), (0, 0, 1), 1.8, 480, (.93, .97, 1), 14); flag('Flag top', (0, 2, 34), (0, 0, 0), 26, 26); camera((0, 0, 27), (0, 0, 0), 120 if SHOT == 'sim' else 80)
if SHOT == 'macro':
    area('Key softbox', (-5, 5, 13), (1, -1, 1), 5, 1300, (1, .955, .90)); area('Edge strip', (12, 2, 5), (1, -1.5, 1), 1.4, 460, (.93, .97, 1), 10); flag('Flag front', (3, -16, 1.2), (1, -1, 1), 22, 4.5); camera((5.6, -9.4, 6.0), (.75, -1.42, 1.1), 98, 8, (1.2, -1.95, 1.45))
if SHOT == 'back':
    watch.rotation_euler = (0, math.radians(180), math.radians(20)); watch.location = (0, 0, 1.477); area('Key softbox', (-8, 5, 13), (0, 0, 1), 6.5, 1750, (1, .955, .90)); area('Edge strip', (11, 7, 6), (0, 0, 1), 1.6, 620, (.93, .97, 1), 12); flag('Flag front', (4, -15, 1.5), (0, 0, 1), 22, 5); camera((3.4, -13.2, 13.2), (0, -.05, .6), 80, 9, (0, 0, 1.3))
if SHOT == 'pcb':
    watch.rotation_euler = (0, math.radians(180), math.radians(12)); watch.location = (0, 0, .95); area('Key softbox', (-7, 6, 12), (0, 0, .5), 6, 1300, (1, .955, .90)); area('Edge strip', (11, 5, 5), (0, 0, .5), 1.6, 520, (.93, .97, 1), 12); flag('Flag front', (4, -15, 1.5), (0, 0, 1), 22, 5); camera((1.2, -8.2, 15.5), (0, -.02, .3), 138, 11, (0, 0, .4))
if SHOT == 'exploded':
    lift = {'screws': -1.35, '1_back': 0, 'gasket': .75, 'seal_inner': .75, 'oring': .75, '2_body_with_lugs': 1.5, 'spring_bars': 1.5, 'coin_cell': 2.8, 'board': 3.5, 'cushion': 4.3, '3_body': 5.0, 'display': 6.0, 'display_picture': 6.0, 'flex': 6.0, '4_window_frame': 7.0, 'window': 7.85, 'mask': 7.75, 'panel': 8.3, 'porthole': 8.3, '5_front': 8.8, 'knob_post': 10.9, 'knob': 9.9, 'knob_dot': 9.9, 'knob_magnet': 9.45, 'knob_sleeve': 10.35, 'knob_spring': 9.2, 'cell_ring': 2.8, 'cell_pad': .3, 'motor_mount': 2.8, 'motor_wires': 3.5, **{n: 3.5 for n in PCB}}
    for n, z in lift.items(): Y(n).location.z += z
    world((.20, .205, .21), 1.0, (.42, .43, .44)); t = sc.world.node_tree; bg = t.nodes['Background']; b2 = t.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = (.60, .597, .585, 1); mx = t.nodes.new('ShaderNodeMixShader'); lp = t.nodes.new('ShaderNodeLightPath'); t.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); t.links.new(bg.outputs[0], mx.inputs[1]); t.links.new(b2.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_WORLD').inputs[0])
    area('Key softbox', (-16, -8, 20), (0, 0, 6), 9, 4200, (1, .955, .90)); area('Rim', (15, 12, 12), (0, 0, 6), 4, 1900, (.9, .95, 1), 16); area('Fill', (12, -18, 4), (0, 0, 5), 10, 500)
    flag('Flag', (17, -14, 2), (0, 0, 5), 10, 16); camera((17.5, -25, 20.5), (0, 0, 5.15), 72)
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .012; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 10; cy.glossy_bounces = 6; cy.transmission_bounces = 8; cy.transparent_max_bounces = 10; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 6; cy.blur_glossy = .5
if SHOT == 'unreal':                                          # one real-size model with ordinary image materials, for Unreal and other engines
    import numpy as np
    def pbr(name, base, rough=.5, metal=0.0, maps=None):
        s = N(name); uv = s.add('TexCoord').outputs['UV']; p = s.add('BsdfPrincipled', None, Base_Color=(*base, 1), Roughness=rough, Metallic=metal)
        if maps:
            s.put(p, 'Base_Color', s.tex(maps + '_color.png', uv, interp='Linear'))
            if (T / f'{maps}_normal.png').exists(): s.put(p, 'Normal', s.add('NormalMap', None, Strength=.6, Color=s.tex(maps + '_normal.png', uv, True, interp='Linear')))
            if (T / f'{maps}_roughness.png').exists(): s.t.links.new(s.tex(maps + '_roughness.png', uv, True, interp='Linear'), p.inputs['Roughness'])
        return s.end(p)
    G = pbr('M_Glass', (1, 1, 1), .02); g_ = next(n for n in G.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); g_.inputs['Transmission Weight'].default_value = 1.0; g_.inputs['IOR'].default_value = 1.5
    ST = pbr('M_SatinSteel', (.56, .55, .54), .33, 1.0, 'steel'); SW = {m.name: m for m in ()}
    swap = {'glass': G, 'coat': pbr('M_Putty', (.43, .405, .362), .54), 'mark': pbr('M_DarkFill', (.045, .043, .040), .55), 'face': pbr('M_EinkFace', (.4, .4, .37), .62, 0, 'face'), 'pcb': pbr('M_Board', (.03, .2, .2), .35, 0, 'board'), 'clear': G, 'mask': pbr('M_Paper', (.455, .450, .434), .62), 'rubber': pbr('M_Silicone', (.350, .333, .300), .60), 'knob': pbr('M_Orange', (.90, .115, .008), .36), 'gasket': pbr('M_OrangeSeal', (.90, .125, .010), .5), **{k: ST for k in ('back', 'screw')}, **{k: pbr('M_Putty_' + k, (.43, .405, .362), .54) for k in ('bonded', 'insert')}, 'cell': pbr('M_CoinCell', (.6, .6, .6), .34, .85, 'cell')}; back = {M[k]: v for k, v in swap.items()}
    strap(watch, 1, 0); strap(watch, -1, 0)
    for o in [o for o in col.all_objects if o.type == 'MESH']:
        bpy.context.view_layer.objects.active = o; [x.select_set(x is o) for x in col.all_objects]
        for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
        me = o.data; [me.materials.__setitem__(i, back.get(m, m)) for i, m in enumerate(me.materials)]
        d = o.modifiers.new('flat', 'DECIMATE'); d.decimate_type = 'DISSOLVE'; d.angle_limit = math.radians(.6); d.delimit = {'MATERIAL', 'UV'}; bpy.ops.object.modifier_apply(modifier=d.name)
        t_ = o.modifiers.new('tri', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=t_.name)
        if not me.uv_layers:                                    # box-mapped, 30 mm a tile
            uv = me.uv_layers.new(name='UVMap'); nl = len(me.loops); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(nl, int); me.loops.foreach_get('vertex_index', vi); pn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', pn); ax = np.repeat(np.abs(pn.reshape(-1, 3)).argmax(1), 3); q = co[vi] / 3.0; out = np.where((ax == 2)[:, None], q[:, [0, 1]], np.where((ax == 0)[:, None], q[:, [1, 2]], q[:, [0, 2]])); uv.data.foreach_set('uv', out.ravel())
    watch.scale = (.01,) * 3; tris = sum(len(o.data.polygons) for o in col.all_objects if o.type == 'MESH')
    [x.select_set(True) for x in col.all_objects]; bpy.ops.export_scene.gltf(filepath=DEST, export_format='GLB', use_selection=True, export_image_format='JPEG', export_image_quality=90, export_tangents=False); print('triangles', tris, 'bytes', pathlib.Path(DEST).stat().st_size); sys.exit()
AR = {'film': (9, 16), 'pixel': (9, 16), 'hero': (3, 2), 'front': (4, 5), 'sim': (4, 5), 'pcb': (1, 1), 'macro': (3, 2), 'exploded': (3, 4), 'back': (3, 2), 'blend': (3, 2)}[SHOT]; sc.render.resolution_x = WIDTH; sc.render.resolution_y = WIDTH * AR[1] // AR[0]; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'; sc.view_settings.exposure = {'exploded': .25, 'front': .62, 'sim': .62}.get(SHOT, .42); sc.render.image_settings.file_format = 'PNG'; sc.render.threads_mode = 'AUTO'
if SHOT == 'film': import film; film.run(globals())
elif SHOT == 'pixel': import pixel; pixel.run(globals())
elif SHOT == 'blend': bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=DEST, compress=True)
else: sc.render.filepath = DEST; bpy.ops.render.render(write_still=True)
