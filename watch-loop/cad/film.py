"""The watch builds itself: fixed camera, no hands, a floating screwdriver. The order is the real one from mechanical/ASSEMBLY.md.
python render.py film WIDTH SAMPLES OUTDIR [first last step]   Writes one PNG a frame. Then film_sound.py makes the clicks and ffmpeg joins them."""
import math, sys, pathlib, bpy, bmesh
from mathutils import Vector, Matrix, Euler
FPS, END = 24, 13.0
YAW_DOWN, YAW_UP = 16, -13                                                            # how the watch lies: back up while it is built, then face up
PLATES = [('front', ['5_front', 'panel', 'porthole'], .25, (-9, -4, 5), (40, 30, -70)), ('frame', ['4_window_frame'], .55, (9, -2, 6), (-30, 40, 60)), ('body', ['3_body'], .85, (-8, 6, 6), (35, -30, -50)), ('lugs', ['2_body_with_lugs'], 1.15, (8, 7, 6), (-40, -20, 60))]
INSIDE = [('window', ['window', 'mask'], 1.80, (-8, -3, 7), (25, 35, -40)), ('display', ['display', 'display_picture'], 2.20, (8, -3, 7), (-25, -40, 40)), ('cushion', ['cushion'], 2.60, (-7, 5, 7), (20, 20, -90)), ('board', None, 2.95, (6, 6, 8), (-50, 35, 50)), ('ring', ['cell_ring', 'motor_mount'], 3.45, (-7, 2, 7), (30, 0, 120)), ('cell', ['coin_cell'], 3.80, (7, -4, 8), (-70, 40, 200)), ('seal', ['seal_inner', 'gasket'], 4.30, (-8, 5, 6), (25, 25, -60)), ('oring', ['oring'], 4.70, (8, 3, 7), (-40, 30, 90)), ('back', ['1_back', 'cell_pad'], 5.10, (0, 9, 8), (-60, 0, 20))]
STAR = [(-9.5, 22.4), (9.5, -22.4), (9.5, 22.4), (-9.5, -22.4), (-19.5, 0), (19.5, 0)]  # the order the guide asks for: across, not round
FLY, DROP, TURN = .50, 5.55, 6.10                                                     # seconds a part takes; first screw drops; first screw is driven
PER = .34; FLIP = (8.35, 9.30); KNOB = 9.35; KSCREW = 9.70; KTURN = 10.0; STRAPS = 10.35; WAKE = 11.05
clicks = [(t + FLY, k) for (k, _, t, _, _) in PLATES + INSIDE]
def out3(u): return 1 - (1 - u) ** 3
def smoothstep(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)

def run(G):
    sc, col, watch, S, TH, M = G['sc'], G['col'], G['watch'], G['S'], G['TH'], G['M']; DEST = pathlib.Path(G['DEST']); DEST.mkdir(parents=True, exist_ok=True); Y = G['Y']
    # ---- groups: an empty at the pivot carries its parts ----
    def group(name, objs, pivot=(0, 0, 0)):
        e = bpy.data.objects.new('g_' + name, None); col.objects.link(e); e.parent = watch; e.location = pivot; e['home'] = tuple(pivot); e.rotation_mode = 'XYZ'
        for o in objs: o.parent = e; o.location = Vector(o.location) - Vector(pivot)
        return e
    def loose(name):                                                                  # one object with several solids becomes several objects, each turning on its own axis
        o = Y(name); bpy.context.view_layer.objects.active = o; [x.select_set(x is o) for x in col.all_objects]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT'); return [x for x in col.all_objects if x.name == name or x.name.startswith(name + '.')]
    mid = lambda o: sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    pcb = ['board', 'flex', 'motor_wires'] + [n for n in G['PCB']]
    g = {}; info = {}
    for k, names, t, off, rot in PLATES + INSIDE: objs = [Y(n) for n in (names or pcb)]; g[k] = group(k, objs, (0, 0, .7)); info[k] = (t, off, rot, objs)
    bonded = Y('bonded_body'); bits = loose('screws'); screws = []
    for x, y in STAR:
        near = [o for o in bits if math.hypot(mid(o).x - x * S, mid(o).y - y * S) < .3]; screws.append(group(f'screw{x}{y}', near, (x * S, y * S, 0)))
    kx, ky = 1.26, -1.76; knob = group('knob', [Y(n) for n in ('knob', 'knob_dot', 'knob_magnet', 'knob_spring', 'knob_sleeve')], (kx, ky, 0)); post = group('post', [Y('knob_post')], (kx, ky, 0))
    G['strap'](watch, 1, 0); G['strap'](watch, -1, 0); bars = loose('spring_bars')
    straps = [(s, group(f'strap{s}', [Y('strap_12' if s > 0 else 'strap_6')] + [o for o in bars if mid(o).y * s > 0])) for s in (1, -1)]
    # ---- a plain precision screwdriver of our own: tip at 0, handle along -z ----
    prof = [(0, 0), (.035, 0), (.075, .11), (.125, .20), (.125, 2.6), (.20, 2.66), (.36, 2.80), (.46, 3.05), (.50, 3.5), (.50, 6.6), (.44, 6.85), (.30, 6.95)]; cap = [(0, 6.96), (.40, 6.96), (.47, 7.05), (.47, 7.42), (.40, 7.52), (0, 7.53)]; band = [(.515, 3.30), (.525, 3.34), (.525, 3.62), (.515, 3.66)]
    def lathe(name, p, mat, flute=0.0, seg=96):
        bm = bmesh.new(); rows = []
        for r, z in p:
            k = flute * min(1, max(0, (z - 3.75) / .3)) * min(1, max(0, (6.75 - z) / .3)); rows.append([bm.verts.new(((r * (1 - k * (.5 + .5 * math.cos(8 * a)))) * math.cos(a), (r * (1 - k * (.5 + .5 * math.cos(8 * a)))) * math.sin(a), -z)) for a in (2 * math.pi * i / seg for i in range(seg))])
        for a, b in zip(rows, rows[1:]):
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); col.objects.link(o); me.materials.append(mat); G['smooth'](o, 32); return o
    zs = [3.9 + .1 * i for i in range(27)]; grip = [(.50, z) for z in zs]; i_ = prof.index((.50, 6.6)); body = prof[5:i_] + grip + prof[i_ + 1:]
    driver = group('driver', [lathe('shaft', prof[:6], G['plain']('Tool steel', (.62, .62, .63), .22, 1.0)), lathe('handle', body, G['plain']('Tool handle', (.05, .05, .053), .55), .16), lathe('band', band, M['knob']), lathe('cap', cap, M['knob'])])
    # ---- the picture on the glass: pale, then the black flash every e-ink panel makes, then the time ----
    N = G['N']; s = N('E-ink waking'); uv = s.add('TexCoord').outputs['UV']; w = s.add('Mix', {'data_type': 'RGBA'}); b = s.add('Mix', {'data_type': 'RGBA'}); s.t.links.new(s.tex('blank_color.png', uv), w.inputs[6]); s.t.links.new(s.tex('face_color.png', uv), w.inputs[7]); s.t.links.new(w.outputs[2], b.inputs[6]); b.inputs[7].default_value = (.022, .022, .022, 1); pic = s.end(s.add('BsdfPrincipled', None, Base_Color=b.outputs[2], Roughness=.62, Specular_IOR_Level=.28)); Y('display_picture').data.materials.clear(); Y('display_picture').data.materials.append(pic)
    # ---- light and camera ----
    G['area']('Key softbox', (-8, 5, 13), (0, 0, 1), 6.5, 1850, (1, .955, .90)); G['area']('Edge strip', (11, 7, 6), (0, 0, 1), 1.6, 620, (.93, .97, 1), 12); G['flag']('Flag front', (4, -15, 1.5), (0, 0, 1), 22, 5); G['camera']((1.6, -12.4, 15.4), (0, .45, .9), 60, 10, (0, -.3, 1.2))
    # ---- poses ----
    HALF = Vector((0, 0, TH / 2)); down, up = Euler((0, math.pi, math.radians(YAW_DOWN))), Euler((0, 0, math.radians(YAW_UP)))
    def lie(t):
        u = smoothstep((t - FLIP[0]) / (FLIP[1] - FLIP[0])); r = Euler((0, math.pi * (1 - u), math.radians(YAW_DOWN + (YAW_UP - YAW_DOWN) * u))); return Vector((0, 0, TH / 2 + .004 + 3.1 * math.sin(math.pi * u))) - r.to_matrix() @ HALF, r
    def fly(home, u, off, rot, pose, hover):                                           # glide in, hang for a moment, then click home
        inv = pose.to_matrix().inverted(); far = inv @ Vector(off); h = Vector((0, 0, hover)); home = Vector(home)
        if u < .74: k = out3(u / .74); return home + far.lerp(h, k), Euler([math.radians(q) * (1 - k) for q in rot])
        return home + h * (1 - ((u - .74) / .26) ** 2), Euler((0, 0, 0))
    def drive(t):                                                                      # where the driver's tip is, how far it has turned, which way it points
        P = [Vector((x * S, y * S, .03)) for x, y in STAR]; T = [TURN + i * PER for i in range(6)]
        if t < T[-1] + PER + .45:
            if t < T[0]: u = out3(max(0, (t - T[0] + .5) / .5)); a = down.to_matrix().inverted() @ Vector((7, 3, 8)); return P[0] + (a + Vector((0, 0, -.5))) * (1 - u) + Vector((0, 0, -.45)), 0, True
            i = min(5, int((t - T[0]) / PER)); v = (t - T[i]) / PER
            if i == 5 and v > .72: u = smoothstep((v - .72) / 1.6); return P[5] + down.to_matrix().inverted() @ Vector((6, 4, 9)) * u, 0, True
            if v < .72: return P[i] + Vector((0, 0, -.45 * (1 - v / .72))), -v / .72 * 3 * 2 * math.pi, True
            u = smoothstep((v - .72) / .28); return P[i].lerp(P[i + 1], u) + Vector((0, 0, -.45 * u - .5 * math.sin(math.pi * u))), 0, True
        K = Vector((kx, ky, 1.70)); inv = up.to_matrix().inverted()
        if t < KTURN: u = out3(max(0, (t - KTURN + .45) / .45)); return K + inv @ Vector((7, 3, 9)) * (1 - u) + Vector((0, 0, .45)), 0, False
        if t < KTURN + .42: v = (t - KTURN) / .42; return K + Vector((0, 0, .45 * (1 - v))), v * 3 * 2 * math.pi, False
        u = smoothstep((t - KTURN - .42) / .5); return K + inv @ Vector((7, 4, 10)) * u, 0, False
    def show(o, on, f):
        for x in ([o] if o.type != 'EMPTY' else o.children): x.hide_render = not on; x.keyframe_insert('hide_render', frame=f)
    def key(e, loc, rot, f): e.location = loc; e.rotation_euler = rot; e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_euler', frame=f)
    glued = PLATES[-1][2] + FLY + .02; last = int(END * FPS)
    for f in range(last + 1):
        t = f / FPS; l, r = lie(t); key(watch, l, r, f); face_up = t > FLIP[1]
        for k, (t0, off, rot, objs) in info.items():
            u = min(1, max(0, (t - t0) / FLY)); p, q = fly(g[k]['home'], u, off, rot, down, -.55); key(g[k], p, q, f); plate = k in ('front', 'frame', 'body', 'lugs')
            for o in objs: o.hide_render = not (t >= t0 and not (plate and t >= glued and o.name not in ('panel', 'porthole'))); o.keyframe_insert('hide_render', frame=f)
        show(bonded, t >= glued, f)
        for i, e in enumerate(screws):
            a = DROP + i * .07; u = min(1, max(0, (t - a) / .35)); v = min(1, max(0, (t - TURN - i * PER) / (PER * .72))); key(e, Vector(e['home']) + Vector((0, 0, -.45 * (1 - v) - 6 * (1 - out3(u)))), Euler((0, 0, -v * 3 * 2 * math.pi)), f); show(e, t >= a, f)
        for e, a, hv in ((knob, KNOB, .5), (post, KSCREW, 0)):
            u = min(1, max(0, (t - a) / (.42 if e is knob else .28))); v = min(1, max(0, (t - KTURN) / .42)) if e is post else 1; p, q = fly(e['home'], u, (6, -5, 7), (0, 0, 200), up, hv); key(e, p + Vector((0, 0, .45 * (1 - v))), Euler((q.x, q.y, q.z + (v * 6 * math.pi if e is post else 0))), f); show(e, t >= a, f)
        d, turn, back = drive(t); key(driver, d, Euler((0 if back else math.pi, 0, turn)), f); show(driver, TURN - .5 <= t <= TURN + 5 * PER + PER * .72 + .55 or KTURN - .45 <= t <= KTURN + .92, f)
        for sgn, e in straps: u = min(1, max(0, (t - STRAPS - (0 if sgn > 0 else .14)) / .45)); k = out3(u); key(e, (0, sgn * 9.5 * (1 - k), 0), Euler((0, 0, 0)), f); show(e, u > 0, f)
        z = t - WAKE; dark = 1.0 if .10 <= z < .22 or .34 <= z < .44 else 0.0; w.inputs[0].default_value = 1.0 if z >= .34 else 0.0; b.inputs[7].default_value = (.022, .022, .022, 1); b.inputs[0].default_value = dark; w.inputs[0].keyframe_insert('default_value', frame=f); b.inputs[0].keyframe_insert('default_value', frame=f)
    for act in bpy.data.actions:
        try: curves = act.fcurves
        except AttributeError: curves = [c for la in act.layers for st in la.strips for bag in st.channelbags for c in bag.fcurves]
        for c in curves:
            for kp in c.keyframe_points: kp.interpolation = 'CONSTANT' if 'hide' in c.data_path or 'default_value' in c.data_path else 'LINEAR'
    sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, last; sc.render.use_persistent_data = True; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .45; sc.cycles.adaptive_threshold = .03
    a, z, st = (int(q) for q in (sys.argv[5:8] + ['0', str(last), '1'][len(sys.argv[5:8]):]))
    for f in range(a, z + 1, st):
        out = DEST / f'{f:04d}.png'
        if out.exists(): continue                                                      # so a stopped run carries on where it was
        sc.frame_set(f); sc.render.filepath = str(out); bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
