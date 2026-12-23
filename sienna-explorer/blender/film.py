"""The teardown film: real tools take real parts off the van, rendered in Cycles.

  python film.py --board [--out DIR]                                 a few small key frames of every shot, and one contact sheet
  python film.py --shot wheel --frames 0-149 --res 1280x720 --spp 32 --out DIR
  python film.py --out DIR --encode FILE.mp4                         grade the finished frames and cut the shots together
  python film.py --blend FILE.blend --shot wheel                     save a shot to open in Blender

Every shot is a function that hands pose functions to a Stage: object -> f(frame) -> (position, rotation). The Stage samples them once
per frame into linear keys, so motion blur sees the true path. Bolt seats, sizes, exit directions and the order things come off are read
from web/assets/service.json; tools and fasteners are the solids in tools.py.
"""
import argparse, json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import bmesh                                                                                # only exists once bpy is loaded
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import scene, materials, garage, geo
import tools as shop

FPS = 24
SV = json.loads((scene.ROOT / 'web' / 'assets' / 'service.json').read_text())
PARTS = SV['parts']
V = Vector
I = Quaternion()

# ------------------------------------------------------------------------------------------------------------ timing
clamp = lambda t: 0. if t < 0 else 1. if t > 1 else t
EASE = {
    'lin': lambda t: t, 'hold': lambda t: 0. if t < 1 else 1.,
    'io': lambda t: t * t * (3 - 2 * t), 'io3': lambda t: t ** 3 * (t * (6 * t - 15) + 10),
    'in': lambda t: t ** 2.2, 'in3': lambda t: t ** 3.2, 'out': lambda t: 1 - (1 - t) ** 2.4, 'out3': lambda t: 1 - (1 - t) ** 3.6,
    'back': lambda t: 1 + 2.1 * (t - 1) ** 3 + 1.1 * (t - 1) ** 2,                          # runs past the mark, then settles
    'snap': lambda t: 1 - math.exp(-6.5 * t) * math.cos(9.5 * t) if t < 1 else 1.}          # arrives hard and rings


def seg(f, a, b, ease='io'):
    return EASE[ease](clamp((f - a) / (b - a)))


def lerp(a, b, t):
    return a + (b - a) * t


def ring(f, f0, amp, period, tau):
    """A knock at frame f0 that dies away: follow-through."""
    t = f - f0
    return 0. if t <= 0 else amp * math.sin(2 * math.pi * t / period) * math.exp(-t / tau)


def path(f, *keys):
    """keys: (frame, value, ease into this key[, arc]) where value is a number, Vector or Quaternion. arc bends a move off the straight line."""
    if f <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if f < b[0]:
            t = seg(f, a[0], b[0], b[2])
            if isinstance(b[1], Quaternion):
                q = b[1] if a[1].dot(b[1]) >= 0 else -b[1]
                return a[1].slerp(q, t) if 0 <= t <= 1 else (a[1] * (1 - t) + q * t).normalized()
            v = lerp(a[1], b[1], t)
            return v + b[3] * (4 * clamp(t) * (1 - clamp(t))) if len(b) > 3 else v
    return keys[-1][1]


def spin(axis, deg):
    return Quaternion(V(axis), math.radians(deg))


def aim(d, h):
    """Rotation that puts a tool's +Z along d and its handle (+X) as near h as it can."""
    z = V(d).normalized()
    x = V(h) - z * V(h).dot(z)
    x.normalize()
    return Matrix((x, z.cross(x), z)).transposed().to_quaternion()


def drift(f, seed, amp):
    """Slow handheld float."""
    return V([amp * sum(math.sin(f * w + seed * 7.1 + k * 2.3 + j) / (j + 1.5) for j, w in enumerate((.071, .163, .31))) for k in range(3)])


MOUNT = {'fog_l': 'bumper_f', 'fog_r': 'bumper_f', 'hood_prop': 'rad_support', 'fuse_box': 'rad_support'}                   # bolted to these, though the service order does not say so


def riders(out, inner=()):
    """Whatever sits on a removed part leaves with it."""
    out, grown = set(out), True
    while grown:
        more = {k for k, p in PARTS.items() if (p.get('rides') in out or MOUNT.get(k) in out) and k not in out and k not in inner}
        out |= more
        grown = bool(more)
    return out


def closure(ids, inner=()):
    """Everything that has to be off the car before these can go (service order), leaving out the parts in inner."""
    out, todo = set(), list(ids)
    while todo:
        for n in PARTS[todo.pop()]['needs']:
            if n in PARTS and n not in out and n not in inner:
                out.add(n)
                todo.append(n)
    return riders(out, inner)


# ------------------------------------------------------------------------------------------------------------ stage
class Stage:
    def __init__(s, res=(960, 540), spp=32, detail=True, blur=True, film=True):
        s.sc, s.ctrl, s.parts, s.room, s.lift = scene.build()
        s.van, s.info = bpy.data.objects['VAN'], {p['id']: p for p in s.parts}
        s.coll = bpy.data.collections.new('Film')
        s.sc.collection.children.link(s.coll)
        s.moves, s.cam, s.meshes, s.lifted = {}, None, {}, 0.
        s.mats = lambda k: bpy.data.materials.get(k) or garage.mat(k, *([garage.LM[k][0], garage.LM[k][2], garage.LM[k][1]] if k in garage.LM else [garage.GM[k][0], garage.GM[k][1]]))
        s.dress()
        materials.realistic(detail=detail)
        scene.cycles(s.sc, res, spp, film)
        s.sc.render.use_motion_blur, s.sc.render.motion_blur_shutter = blur, .5
        s.sc.render.fps = FPS
        s.sc.render.use_persistent_data = False                                              # with it on, Cycles draws an object black for one frame when it stops moving

    # --- props
    def solid(s, name, pairs, parent=None, clean=1., angle=35):
        """One object from (solid, material) pairs; the mesh is shared between copies of the same name."""
        if name not in s.meshes:
            o = garage.mesh_obj(name, [(m, g) for g, m in pairs], s.mats, s.coll, angle)
            s.meshes[name] = o.data
        else:
            o = bpy.data.objects.new(name, s.meshes[name])
            s.coll.objects.link(o)
        o.rotation_mode = 'QUATERNION'
        o['clean'] = float(clean)
        o.parent = parent
        return o

    def tool(s, tid, parent=None):
        return s.solid('tool_' + tid, shop.T[tid]['geo'], parent)

    def fx(s, kind, size, parent=None, clean=0.):
        nm = kind if kind.startswith('socket') else 'fx_' + kind
        g = shop.FX['socket' if kind.startswith('socket') else nm]
        g = [(m, 'dark_steel' if kind == 'socket_impact' else 'steel' if q == 'copper' else q) for m, q in g]          # the bay's spring clamps are plain steel
        o = s.solid(nm, g, parent, clean)
        k = float(size) / 10
        o.scale = (k, k, k)
        return o

    def dress(s):
        """Hang the tools on the wall and stand the parts tables where the viewer has them."""
        s.home = {}
        for k, t in shop.T.items():
            o = s.tool(k)
            o.location = t['home']
            o.rotation_quaternion = scene_euler(t['rot'])
            s.home[k] = o
        s.table = garage.mesh_obj('tables', shop.tables(), s.mats, s.coll)

    def bolts(s, ids=None, skip=()):
        """Stand every fastener on the parts it holds."""
        out = {}
        for i in ids or PARTS:
            ob = bpy.data.objects.get(i)
            if not ob or i in skip or ob.hide_render:
                continue
            for g in PARTS[i]['fx']:
                k = g.get('k')
                if not k or k == 'weld' or 'fx_' + k not in shop.FX or i.startswith('lugs'):
                    continue
                z = g.get('s', '10')
                for p in g['p']:
                    o = s.fx(k, z if str(z).isdigit() and k in ('hex', 'nut', 'flare') else 10, ob)
                    o.location, o.rotation_quaternion = p, aim(g['d'], perp(g['d']))
                    out.setdefault(i, []).append(o)
        return out

    def pieces(s, i):
        """Cut a part made of several fasteners into one object per fastener, each about its own seat, in the order of the service data."""
        o, P, out = bpy.data.objects[i], [V(p) for p in PARTS[i]['fx'][0]['p']], []
        for j, p in enumerate(P):
            me, bm = o.data.copy(), bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if min(range(len(P)), key=lambda k: (v.co - P[k]).length) != j], context='VERTS')
            bmesh.ops.translate(bm, vec=-p, verts=bm.verts)
            bm.to_mesh(me)
            bm.free()
            n = bpy.data.objects.new(f'{i}_{j}', me)
            s.coll.objects.link(n)
            n.rotation_mode, n.parent = 'QUATERNION', s.van
            out.append(n)
        s.off([i])
        return out

    # --- posing
    def org(s, i):
        return V(s.info[i]['origin'])

    def off(s, ids):
        for i in ids:
            o = bpy.data.objects.get(i)
            if o:
                o.hide_render = o.hide_viewport = True

    def free(s, i, parent='van'):
        """Cut a part loose from its hinge and explode drivers so a shot can move it. Its rest pose is its origin in van coordinates."""
        o = bpy.data.objects[i]
        for k in range(3):
            o.driver_remove('delta_location', k)
        if o.rotation_mode == 'AXIS_ANGLE':
            o.driver_remove('rotation_axis_angle', 0)
        o.parent = s.van if parent == 'van' else parent
        o.rotation_mode, o.location, o.rotation_quaternion = 'QUATERNION', s.org(i), I
        return o

    def move(s, o, fn, hide=None):
        """fn(frame) -> (position, rotation) or (position, rotation, scale). hide(frame) -> bool."""
        s.moves[o] = (fn, hide)
        return o

    def seat(s, i, g=0, k=0):
        """Where fastener k of group g on part i seats, and which way it backs out (van coordinates)."""
        x = PARTS[i]['fx'][g]
        return s.org(i) + V(x['p'][k]), V(x['d']).normalized(), x

    def camera(s, fn):
        """fn(frame) -> dict(at, to, lens, focus, stop, roll, shake)."""
        s.cam = fn

    def bake(s, a, b):
        """Sample every pose function into linear keys over a-1 .. b+1."""
        s.sc.frame_start, s.sc.frame_end = a, b
        F = list(range(a - 1, b + 2))

        def curves(idb, chans):
            act = bpy.data.actions.new(idb.name)
            idb.animation_data_create()
            idb.animation_data.action = act
            for (dp, i), vals, const in chans:
                fc = act.fcurve_ensure_for_datablock(idb, dp, **({} if i is None else {'index': i}))
                fc.keyframe_points.add(len(F))
                fc.keyframe_points.foreach_set('co', np.column_stack([F, vals]).ravel())
                fc.keyframe_points.foreach_set('interpolation', [0 if const else 1] * len(F))
                fc.update()

        for o, (fn, hide) in s.moves.items():
            P, Q, S, last = [], [], [], None
            for f in F:
                r = fn(f)
                q = r[1].copy()
                if last and last.dot(q) < 0:
                    q.negate()
                last = q
                P.append(r[0]), Q.append(q), S.append(r[2] if len(r) > 2 else None)
            ch = [(('location', i), [p[i] for p in P], 0) for i in range(3)] + [(('rotation_quaternion', i), [q[i] for q in Q], 0) for i in range(4)]
            if S[0] is not None:
                ch += [(('scale', i), [q[i] for q in S], 0) for i in range(3)]
            if hide:
                ch.append((('hide_render', None), [float(hide(f)) for f in F], 1))
            curves(o, ch)
        if s.cam:
            c = scene.camera(s.sc, (0, 0, 0), (1, 0, 0))
            c.rotation_mode, c.data.dof.use_dof = 'QUATERNION', True
            c.data.dof.aperture_blades = 7
            K, last = [], None
            for f in F:
                k = s.cam(f)
                sh = k.get('shake', .0012)
                at, to = V(k['at']) + drift(f, 1, sh), V(k['to']) + drift(f, 5, sh * 1.6)
                q = (to - at).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(k.get('roll', 0)))
                if last and last.dot(q) < 0:
                    q.negate()
                last = q
                K.append((at, q, k.get('lens', 35), (V(k.get('focus', k['to'])) - at).length, k.get('stop', 4)))
            curves(c, [(('location', i), [k[0][i] for k in K], 0) for i in range(3)] + [(('rotation_quaternion', i), [k[1][i] for k in K], 0) for i in range(4)])
            curves(c.data, [(('lens', None), [k[2] for k in K], 0), (('dof.focus_distance', None), [k[3] for k in K], 0), (('dof.aperture_fstop', None), [k[4] for k in K], 0)])
        bpy.context.view_layer.update()

    def shoot(s, f, file):
        t, k = time.time(), time.process_time()
        s.sc.frame_set(f)
        part = Path(file).with_name('part_' + Path(file).name)                               # a frame only gets its name once it is whole, so a stopped render can go on
        s.sc.render.filepath = str(part)
        bpy.ops.render.render(write_still=True)
        part.replace(file)
        print('frame', f, Path(file).name, round(time.time() - t, 1), 's, cpu', round(time.process_time() - k, 1), 's', flush=True)


def scene_euler(r):
    return (Matrix.Rotation(math.radians(r[2]), 3, 'Z') @ Matrix.Rotation(math.radians(r[1]), 3, 'Y') @ Matrix.Rotation(math.radians(r[0]), 3, 'X')).to_quaternion()


def perp(d):
    d = V(d)
    return d.cross(V((0, 0, 1)) if abs(d.z) < .8 else V((1, 0, 0)))


# ------------------------------------------------------------------------------------------------------------ actions
TIP = .007                                                                                  # a socket stands this far off the bolt's seat


class Undo:
    """One tool on one fastener. Frames: arrive, seat, work, out (thread clear), gone. The bolt leaves inside the socket."""

    def __init__(s, st, tid, size, kind, seat, d, h, f, frm, to, turns=2.5, travel=None, sock=1.35, parent='van', swing=62, bolt=None, drop=None, brk='out3'):
        s.st, s.p, s.d, s.h, s.tid = st, V(seat), V(d).normalized(), V(h), tid
        s.f0, s.f1, s.f2, s.f3, s.f4 = f
        s.frm, s.to, s.turns, s.swing = V(frm), V(to), turns, swing
        s.brk, s.k = brk, float(size) / 10 if size else 1.
        s.travel = travel or .021 * s.k
        par = st.van if parent == 'van' else parent
        s.tool = st.tool(tid, par)
        s.sock = st.fx('socket', size, par, 1.) if size and tid in ('ratchet', 'breaker', 'torque', 'impact') else None
        s.sz = sock
        s.lift = shop.SOCK * (sock - 1) if s.sock else 0.
        s.q = aim(s.d, s.h)
        s.bolt = bolt or (st.fx(kind, size, par) if kind else None)
        s.drop = drop
        away = lambda f: f <= s.f0 or f >= s.f4
        st.move(s.tool, s.pose_tool, away)
        if s.sock:
            st.move(s.sock, s.pose_sock, away)
        if s.bolt:
            st.move(s.bolt, s.pose_bolt, None if s.drop else lambda f: f >= s.f4)

    # how far the fastener has turned (degrees, loosening) and how far it has backed out
    def turned(s, f):
        t = clamp((f - s.f1) / (s.f2 - s.f1))
        if s.tid == 'impact':
            return 360 * s.turns * t ** 1.5
        n = 4                                                                               # ratchet or bar: lean on it, it lets go, then quick strokes
        if t < .42:
            u = t / .42
            return s.swing * (0 if u < .45 else seg(u, .45, 1., s.brk))
        u = (t - .42) / .58 * (n - 1)
        i = min(n - 2, int(u))
        return s.swing * (1 + i + seg(u - i, .42, 1., 'io'))

    def handle(s, f):
        """The handle swings with each working stroke and clicks back between strokes."""
        t = clamp((f - s.f1) / (s.f2 - s.f1))
        w = s.swing
        if t <= 0:
            return -w * .5
        if t < .42:
            u = t / .42
            give = 3.5 * seg(u, 0, .40, 'out')                                              # the steel flexes before the bolt moves
            return give - w * .5 + (w - give) * (0 if u < .45 else seg(u, .45, 1., s.brk))
        u = (t - .42) / .58 * 3
        i = min(2, int(u))
        r = u - i
        if t >= 1:
            return w * .5
        return lerp(w * .5, -w * .5, seg(r, 0, .42, 'io')) if r < .42 else lerp(-w * .5, w * .5, seg(r, .42, 1., 'io'))

    def out(s, f):
        """Distance backed out along d while the tool works, then the pull away."""
        t = clamp((f - s.f1) / (s.f2 - s.f1))
        a = s.travel * (t ** 1.7 if s.tid == 'impact' else max(0, (t - .30) / .70) ** 1.4)
        return a

    def base(s, f):
        """Tip of the tool, without the bolt's own travel."""
        hover = s.p + s.d * (.045 + .02 * s.k)
        if f < s.f1:
            m = lerp(s.f0, s.f1, .72)
            return path(f, (s.f0, s.frm, 'out'), (m, hover, 'io', s.d * .03), (s.f1, s.p + s.d * TIP, 'in')) - s.d * 0
        press = -ring(f, s.f1, .0012, 5, 3) if f < s.f1 + 10 else 0.
        q = s.p + s.d * (TIP + s.out(f) + press)
        if f <= s.f2:
            return q
        clear = s.p + s.d * (TIP + s.travel + .05 + .02 * s.k)
        return path(f, (s.f2, q, 'in'), (s.f3, clear, 'in'), (s.f4, s.to, 'io', s.d * .05))

    def rot(s, f):
        q = s.q
        if s.tid != 'impact':
            q = spin(s.d, s.handle(f)) @ q
        else:
            kick = -7 * seg(f, s.f1, s.f1 + 1.5, 'out') * (1 - seg(f, s.f1 + 1.5, s.f2 + 2, 'io')) if f > s.f1 else 0
            buzz = (math.sin(f * 2.9) * .7 + math.sin(f * 5.3) * .4) if s.f1 < f < s.f2 else 0
            q = spin(s.d, kick + buzz) @ q
        side = s.d.cross(V(s.h)).normalized()
        lead = path(f, (s.f0, 26., 'out'), (lerp(s.f0, s.f1, .72), 3., 'io'), (s.f1, 0., 'out'), (s.f3, 0., 'lin'), (s.f4, 30., 'in'))  # wrist: the tip leads in, drags out
        return spin(side, lead) @ q

    def pose_tool(s, f):
        r = s.rot(f)
        return s.base(f) + r @ V((0, 0, s.lift)), r

    def pose_sock(s, f):
        r = s.rot(f)
        t = s.turned(min(f, s.f2))
        k = s.k
        return s.base(f), r @ spin((0, 0, 1), t if s.tid == 'impact' else t - s.handle(min(f, s.f2))), V((k, k, s.sz))

    def pose_bolt(s, f):
        k = s.k if s.bolt.name.startswith('fx') else 1.
        if f <= s.f2:
            return s.p + s.d * s.out(f), spin(s.d, s.turned(f)) @ s.q, V((k,) * 3)
        if s.drop and f > s.drop[0]:                                                        # shaken out of the socket: free fall, tumbling
            t = (f - s.drop[0]) / FPS
            p0, r0 = s.held(s.drop[0])
            return p0 + V(s.drop[1]) * t + V((0, 0, -4.9 * t * t)), spin(s.drop[2], 900 * t) @ r0, V((k,) * 3)
        p, r = s.held(f)
        return p, r, V((k,) * 3)

    def held(s, f):
        r = s.rot(f)
        return s.base(f) - r @ V((0, 0, TIP)), r @ spin((0, 0, 1), s.turned(s.f2) - s.handle(s.f2))


class Rev:
    """A stage that plays backwards. An action built through it as taking something off is seen putting it on; its frames are given negative."""

    def __init__(s, st):
        s.st = st

    def __getattr__(s, k):
        return getattr(s.st, k)

    def move(s, o, fn, hide=None):
        return s.st.move(o, lambda f: fn(-f), hide and (lambda f: hide(-f)))


def fasten(st, tid, size, kind, seat, d, h, f, frm, to, **k):
    """A tool runs one fastener in. f = (tool appears, over the hole, on the threads, tight, tool gone). The bolt arrives in the socket and stays."""
    a, b, c, t, e = f
    return Undo(Rev(st), tid, size, kind, seat, d, h, (-e, -t, -c, -b, -a), to, frm, brk='in3', **k)


def leave(o0, d, r, f, to, turn=None, lift=(0, 0, 0), stick=.0):
    """A part coming free: it sticks, gives, slides along d by r, then is carried off on an arc, its far side dragging behind.
    f = (start, clear, gone)."""
    d = V(d).normalized()
    a, b, c = f

    def fn(t):
        tug = .0007 * math.sin(math.pi * clamp((t - a + 5) / 4)) if t < a else 0.          # a first shiver, away from the seat
        p = path(t, (a, V(o0), 'in'), (b, V(o0) + d * r, 'in'), (c, V(to), 'io', V(lift))) + d * tug
        q = path(t, (a, I, 'io'), (b, spin(perp(d), stick), 'io'), (c, turn or I, 'io'))
        return p, q
    return fn


# ------------------------------------------------------------------------------------------------------------ shots
def shot_wheel(st):
    """Impact gun runs five nuts off in a star, the wheel comes away and rolls past the lens, then caliper, pads and rotor."""
    up = .46
    st.ctrl['lift'] = up
    st.lifted = up
    c = st.org('lugs_fr')
    x = PARTS['lugs_fr']['fx'][0]
    P = [V(p) for p in x['p']]
    star = sorted(range(len(P)), key=lambda j: math.atan2(P[j].z, P[j].x))
    nuts = st.pieces('lugs_fr')
    st.off(['cap_fr'])                                                                      # the centre cap has been pried off already
    d = V((0, 1, 0))
    t = [7.]
    for w in (13.5, 11.5, 10.5, 10):
        t.append(t[-1] + w)
    n = [star[i] for i in (3, 0, 2, 4, 1)]
    gun = Gun(st, [(c + P[j], q) for j, q in zip(n, t)], [nuts[j] for j in n], V((.10, 1.55, .20)), V((.75, 1.9, .55)))
    f0 = gun.done
    # wheel: rock it off the hub, take the weight, set it down, roll it past the camera
    hub, R = st.org('wheel_fr'), .334
    floor = R - up
    grab, clear, down, go = f0 + 3, f0 + 15, f0 + 28, f0 + 26

    def wheel(f):
        rock = 2.2 * math.sin((f - grab) * 1.25) * seg(f, grab, grab + 2) * (1 - seg(f, clear - 5, clear))
        y = path(f, (grab + 2, 0., 'in'), (clear, .16, 'in'), (down, .40, 'out'))
        z = path(f, (clear - 4, 0., 'in'), (down, floor - hub.z, 'in')) + abs(ring(f, down, .012, 9, 5))
        roll = 1.75 * seg(f, go, go + 22, 'in') if f > go else 0.
        lean = path(f, (clear - 4, 0., 'io'), (down - 4, 7., 'io'), (down + 6, 2., 'back'), (go + 22, -3., 'io'))
        yaw = path(f, (go - 4, 0., 'io'), (go + 22, -16., 'io'))
        q = spin((0, 0, 1), yaw) @ spin((1, 0, 0), rock + lean) @ spin((0, 1, 0), -math.degrees(roll / R))
        return hub + V((-roll, y + roll * .27, z)), q
    for i in ('wheel_fr', 'tire_fr'):
        o = st.free(i)
        st.move(o, lambda f, k=st.org(i) - hub: (lambda p, q: (p + q @ k, q))(*wheel(f)))
    # caliper: last bolt from behind, then it backs off the rotor's rim and comes out through the wheel arch, and the pads the same way
    a = go + 13
    s0, dd, g = st.seat('caliper_fr', 0, 1)
    Undo(st, 'ratchet', g['s'], 'hex', s0, dd, (-.40, 0, .90), (a - 9, a, a + 16, a + 19, a + 31), s0 + V((-.35, -.10, .30)), s0 + V((-.55, -.05, .30)), swing=46)
    b = a + 21
    cal = st.org('caliper_fr')
    st.move(st.free('caliper_fr'), leave(cal, (-.87, 0, .50), .070, (b, b + 7, b + 25), cal + V((-.24, .74, .30)), spin((.3, 1, .4), 55), (.12, .10, .03), 6))
    st.move(st.free('pads_fr'), leave(st.org('pads_fr'), (-.87, 0, .50), .065, (b + 7, b + 14, b + 31), cal + V((-.20, .72, -.06)), spin((1, .2, .5), -50), (.12, .10, .02), -5))
    ro = st.org('rotor_fr')
    st.move(st.free('rotor_fr'), leave(ro, (0, 1, 0), .10, (b + 14, b + 22, b + 36), ro + V((-.14, .74, .04)), spin((.35, .1, 1), 50), (.06, .06, .03), 4))
    end = 144
    hc = hub + V((0, 0, up))

    def cam(f):
        k = seg(f, f0 + 1, go + 2, 'io3')
        m = seg(f, go - 1, a + 3, 'io3')                                                      # push in over the wheel as it rolls away, and stop before the ratchet pulls
        e = seg(f, 0, end, 'lin')
        at = lerp(lerp(V((-.66, 1.72, 1.00)), V((-1.20, 2.12, .62)), k), V((-.70, 1.46, .93)), m) + V((.03, -.05, .02)) * e
        to = lerp(lerp(hc + V((0, .06, 0)), hc + V((-.02, .10, -.16)), k), hc + V((-.05, -.03, .02)), m)
        fo = lerp(hc + V((0, .06, 0)), hc + V((-.08, .0, .02)), m)
        return dict(at=at, to=to, focus=fo, lens=lerp(lerp(52, 38, k), 46, m), stop=lerp(3.2, 4.5, k), shake=.0022)
    st.camera(cam)
    scene.photo(st.sc, key=260, rim=60, fill=20, work=26, work_at=(-1.4, 2.5, 1.9), work_to=(0, .8, .75), side=1)
    return end


class Gun:
    """The impact gun working round a set of nuts. Each nut spins out inside the socket and is thrown clear on the way to the next."""

    def __init__(s, st, jobs, nuts, frm, to):
        s.st, s.jobs = st, jobs
        s.d, s.k, s.tp = V((0, 1, 0)), 1.78, .010                                              # thin-wall 21 mm lug socket, 29 mm outside: it has to fit the bowl
        s.q0 = aim(s.d, (.62, 0, -.78))
        s.run, s.exitt = 6., .030
        s.body, s.sock = st.tool('impact', st.van), st.fx('socket_impact', 21, st.van, 1.)
        s.done = jobs[-1][1] + s.run
        c = jobs[0][0]
        s.keys = [(jobs[0][1] - 12, c + V((.28, .42, .10)), 'out')]
        for i, (p, f) in enumerate(jobs):
            s.keys += [(f - 2.6, p + s.d * .052, 'io', s.d * .035), (f, p + s.d * s.tp, 'in'), (f + s.run, p + s.d * (s.tp + s.exitt), 'in'), (f + s.run + 2.2, p + s.d * .085, 'out')]
        s.keys.append((s.done + 18, c + V((.70, .85, .25)), 'io', V((0, .12, .05))))
        st.move(s.body, s.pose)
        st.move(s.sock, lambda f: (s.tip(f), s.rot(f) @ spin((0, 0, 1), s.turn(f)), V((s.k, s.k, 1.5))))
        rng = np.random.default_rng(4)
        for i, (p, f) in enumerate(jobs):
            st.move(nuts[i], s.nut(p, f, V((rng.uniform(-.15, .5), rng.uniform(.25, .6), rng.uniform(.2, .6))), V(rng.normal(size=3))))

    def live(s, f):
        """0..1 progress on the nut being worked, or None."""
        for p, a in s.jobs:
            if a <= f <= a + s.run:
                return (f - a) / s.run
        return None

    def tip(s, f):
        return path(f, *s.keys)

    def turn(s, f):
        n = sum(clamp((f - a) / s.run) ** 1.5 for _, a in s.jobs)
        return 360 * 3.4 * n

    def rot(s, f):
        kick = sum(-9 * seg(f, a, a + 1.2, 'out') * (1 - seg(f, a + 1.2, a + s.run, 'io')) for _, a in s.jobs)
        t = s.live(f)
        buzz = math.sin(f * 2.9) * .8 + math.sin(f * 5.3) * .5 if t is not None else 0.
        a, b = s.jobs[0][1], s.done
        lead = path(f, (a - 12, 22., 'out'), (a - 3, 3., 'io'), (a, 0., 'out'), (b, 0., 'lin'), (b + 18, -28., 'in'))
        roll = path(f, *[(q, r, 'io') for (_, q), r in zip(s.jobs, (0, -8, 10, -5, 7))])
        return spin((0, 0, 1), lead) @ spin(s.d, kick + buzz + roll) @ s.q0

    def pose(s, f):
        r = s.rot(f)
        t = s.live(f)
        jit = V((math.sin(f * 4.1), 0, math.cos(f * 3.7))) * .0007 if t is not None else V()
        return s.tip(f) + r @ V((0, 0, shop.SOCK * .5)) + jit, r

    def nut(s, p, a, vel, ax):
        rel = a + s.run + 3.2

        def fn(f):
            if f <= a:
                return p, I
            hold = lambda q: (s.tip(q) - s.d * s.tp, spin(s.d, s.turn(q)))
            if f <= rel:
                return hold(f)
            t = (f - rel) / FPS
            p0, r0 = hold(rel)
            return p0 + vel * t + V((0, 0, -4.9 * t * t)), spin(ax, 700 * t) @ r0
        return fn


def on_axis(st, i, s, d):
    """Point s moved sideways onto the middle line of a round part."""
    d = V(d).normalized()
    u, w = perp(d), d.cross(perp(d))
    c = [v.co + st.org(i) - s for v in bpy.data.objects[i].data.vertices if abs((v.co + st.org(i) - s) @ d) < .012]
    mid = lambda k: .5 * (min(p @ k for p in c) + max(p @ k for p in c))
    return s + u * mid(u) + w * mid(w)


def shot_coil(st):
    """Hood open. The cover's last bolt, the cover, then one coil and the plug under it."""
    st.ctrl['hood'] = 1.
    keep = bpy.data.objects
    st.bolts([i for i in PARTS if i in keep and (s := st.info[i]) and s['origin'][0] < .45 and i not in ('engine_cover', 'coil_4', 'hood') and PARTS[i]['needs'] is not None and not i.startswith(('tire', 'lugs', 'wheel'))])
    s0, d, g = st.seat('engine_cover', 0, 0)
    Undo(st, 'ratchet', g['s'], 'hex', s0, d, (0, .75, .62), (-14, -8, 9, 12, 24), s0 + V((-.3, .1, .1)), s0 + V((-.42, .34, .34)), swing=48)
    co = st.org('engine_cover')
    cov = st.free('engine_cover')
    a = 10

    def cover(f):
        pop = seg(f, a, a + 5, 'back')                                                       # front edge lets go of its grommets first
        z = path(f, (a - 4, 0., 'io'), (a, .0008, 'io'), (a + 5, .024, 'out'), (a + 12, .066, 'in'), (a + 32, .50, 'io'))
        x = path(f, (a + 9, 0., 'in'), (a + 32, -.72, 'io'))
        y = path(f, (a + 9, 0., 'in'), (a + 32, -.62, 'io'))
        tilt = 3.0 * pop + path(f, (a + 8, 0., 'io'), (a + 20, 14.5, 'io'), (a + 32, 35.5, 'io'))
        roll = path(f, (a + 8, 0., 'io'), (a + 32, -32., 'io'))
        q = spin((0, 0, 1), roll * .6) @ spin((1, 0, 0), roll * -.6) @ spin((0, 1, 0), tilt)
        return co + V((x, y, z)), q
    st.move(cov, cover)
    cap = st.free('oil_cap')
    k = st.org('oil_cap') - co
    st.move(cap, lambda f: (lambda p, q: (p + q @ k, q))(*cover(f)))
    # coil bolt
    s1, d1, g1 = st.seat('coil_4', 0, 0)
    b = 33
    Undo(st, 'ratchet', g1['s'], 'hex', s1, d1, (-.35, -.9, 0), (b - 13, b, b + 18, b + 21, b + 34), s1 + V((-.34, .50, .40)), s1 + V((-.40, -.66, .40)), swing=54)
    # its plug pops off, then the coil slides up its well
    s2, d2, _ = st.seat('coil_4', 1, 0)
    pl = st.fx('plug', 10, st.van)
    e = b + 18
    st.move(pl, lambda f: (path(f, (e - 4, s2, 'io'), (e, s2 - d2 * .001, 'io'), (e + 4, s2 + d2 * .022, 'back'), (e + 18, s2 + V((-.05, -.14, .035)), 'io')), path(f, (e, aim(d2, (1, 0, 0)), 'io'), (e + 18, spin((.3, 1, 0), -50) @ aim(d2, (1, 0, 0)), 'io'))))
    cc, dc = st.org('coil_4'), V(PARTS['coil_4']['d'])
    c = e + 3
    st.move(st.free('coil_4'), leave(cc, dc, .165, (c, c + 12, c + 28), cc + V((-.26, .42, .36)), spin((.2, 1, .7), 48), (0, .02, .05), -1))
    # plug socket goes down the hole and brings the plug back in its jaws
    s3, d3, g3 = st.seat('plug_4', 0, 0)
    s3 = on_axis(st, 'plug_4', s3, d3)
    p = c + 16
    pp = st.org('plug_4')
    plug = st.free('plug_4')
    ent = .20
    qh = aim(d3, (-.2, -1, .1))

    def tip(f):
        return path(f, (p - 15, s3 + d3 * .34 + V((-.16, .52, .16)), 'out'), (p - 5, s3 + d3 * ent, 'io', V((0, 0, .03))), (p + 1, s3, 'in'), (p + 3, s3 - d3 * .001, 'out'), (p + 13, s3 + d3 * .014, 'io'), (p + 26, s3 + d3 * .215, 'io'), (p + 42, s3 + d3 * .29 + V((-.03, -.06, .03)), 'io'))

    def twist(f):
        t = f - (p + 3)
        w = 0 if t < 0 else 230 * seg(t, 0, 10, 'io')
        return w - ring(f, p + 2, 5, 7, 4)
    st.move(st.tool('plug', st.van), lambda f: (tip(f), spin(d3, twist(f) - 130) @ qh), lambda f: f < p - 14)
    st.move(plug, lambda f: ((lambda o: (s3 + (tip(f) - s3 if f > p + 1 else V()) + spin(d3, twist(f)) @ (pp - s3), spin(d3, twist(f))))(0)))
    end = 98

    def cam(f):
        k = seg(f, 14, 46, 'io3')
        m = seg(f, c + 6, p + 12, 'io3')
        e = f / end
        at = lerp(lerp(V((-1.16, -.42, 1.40)), V((-.98, -.20, 1.22)), k), V((-.90, -.10, 1.16)), m) + V((.02, .03, -.01)) * e
        u = seg(f, p + 11, p + 27, 'io3')                                                    # tilt up with the plug as it clears the well
        to = lerp(lerp(V((-.24, .05, .86)), V((-.31, .10, .81)), k), V((-.32, .10, .85)), m) + V((-.03, 0, .055)) * u
        fo = lerp(V((-.36, .05, .86)), V((-.33, .12, .81)), k) + V((-.05, 0, .09)) * u
        return dict(at=at, to=to, focus=fo, lens=lerp(lerp(36, 52, k), 50, m), stop=lerp(5, 4.5, k), shake=.0016)
    st.camera(cam)
    scene.photo(st.sc, key=250, rim=140, fill=14, work=18, exposure=.2, work_at=(-1.35, .95, 1.75), work_to=(-.3, .05, .8))
    return end


# --- the crane, cut out of the tool in tools.py so its boom can move
class Crane:
    PIV, TIP0 = V((.76, 0, 1.63)), V((-.36, 0, 1.94))

    def __init__(s, st):
        g = shop.T['crane']['geo']
        red, wheels = g[0][0], g[2][0]
        cut = geo.box((-.10, 0, 2.05), (1.80, .5, 1.0))                                      # everything forward of x .80 and above z 1.55
        far = geo.box((-.15, 0, 2.05), (1.70, .5, 1.0))
        s.st = st
        st.home['crane'].hide_render = True
        s.frame = st.solid('crane_frame', [(red - far, 'g_red'), (wheels, 'black')], None, 0.)
        s.boom = st.solid('crane_boom', [(red ^ cut, 'g_red')], None, 0.)
        s.barrel = st.solid('crane_barrel', [(geo.cyl((0, 0, 0), (0, 0, .80), .034, n=28), 'dark_steel')], None, 0.)
        s.rod = st.solid('crane_rod', [(geo.cyl((0, 0, -.98), (0, 0, 0), .018, n=24), 'chrome')], None, .6)
        hook = geo.pipe([(0, 0, .0), (0, 0, -.045), (.030, 0, -.085), (0, 0, -.130), (-.034, 0, -.095)], [.010, .011, .012, .011, .006], 14)
        s.hook = st.solid('crane_hook', [(geo.U(hook, geo.cyl((0, 0, -.012), (0, 0, .03), .017, n=20)), 'steel')], None, .3)
        s.link = [(geo.pipe([(0, .009, .012), (0, .009, -.012), (0, .006, -.0185), (0, 0, -.021), (0, -.006, -.0185), (0, -.009, -.012), (0, -.009, .012), (0, -.006, .0185), (0, 0, .021), (0, .006, .0185)], .0036, 8, 3, closed=True), 'steel')]
        s.len = (s.TIP0 - s.PIV).length

    def rig(s, base, tipz):
        """base(f) -> world x of the crane's own origin (it faces the van, so its axes are turned half a turn); tipz(f) -> boom tip height."""
        half = spin((0, 0, 1), 180)
        a0 = math.atan2(s.TIP0.z - s.PIV.z, s.PIV.x - s.TIP0.x)
        W = lambda f, p: V((base(f), 0, 0)) + half @ V(p)
        ang = lambda f: math.asin((tipz(f) - s.PIV.z) / s.len)
        rot = lambda f: spin((0, 1, 0), math.degrees(ang(f) - a0))
        s.tip = lambda f: W(f, s.PIV + rot(f) @ (s.TIP0 - s.PIV))
        s.st.move(s.frame, lambda f: (W(f, (0, 0, 0)), half))
        s.st.move(s.boom, lambda f: (W(f, s.PIV - rot(f) @ s.PIV), half @ rot(f)))
        eye = V((.40, 0, 1.755))
        lo = lambda f: W(f, (.70, 0, .74))
        hi = lambda f: W(f, s.PIV + rot(f) @ (eye - s.PIV))
        s.st.move(s.barrel, lambda f: (lo(f), (hi(f) - lo(f)).to_track_quat('Z', 'Y')))
        s.st.move(s.rod, lambda f: (hi(f), (hi(f) - lo(f)).to_track_quat('Z', 'Y')))

    def chain(s, a, b, parent=None, rigid=None):
        """Links from a(f) to b(f); a, b in world coordinates."""
        n = max(2, round((b(0) - a(0)).length / .033))
        for i in range(n):
            o = s.st.solid('chain_link', s.link, parent, .3)
            t = (i + .5) / n
            s.st.move(o, lambda f, t=t, i=i: ((lambda A, B: (lerp(A, B, t), (B - A).to_track_quat('Z', 'Y') @ spin((0, 0, 1), 90 * (i % 2))))(a(f), b(f))))


def hang(st, C, load, tips, sway):
    """Hang the engine under the crane. load = the engine's rig empty at the hook point; returns world position functions for the lift eyes."""
    pass


HOOK = V((-.10, .06, 1.17))                                                                 # where the crane hook sits with the engine still in the van
EYES = [V((-.240, .330, .820)), V((-.040, -.070, .780))]                                    # lifting brackets on opposite corners of the heads; both chains run clear
COVER = ('engine_cover', 'oil_cap')                                                         # the plastic cover came off in the coil shot


def brackets(st, rig):
    """A steel strap from each head to its lifting eye."""
    from mathutils.bvhtree import BVHTree
    for e, i in zip(EYES, ('head_f', 'head_r')):
        me = bpy.data.objects[i].data
        h = BVHTree.FromPolygons([v.co + st.org(i) for v in me.vertices], [tuple(q.vertices) for q in me.polygons]).find_nearest(e)[0]
        d, w = (h - e).normalized(), perp(h - e)
        a = [e + (d * math.cos(t) + w * math.sin(t)) * .011 for t in np.linspace(0, 2 * math.pi, 15)[:-1]]
        P = lambda q: tuple(V(q) - HOOK)
        st.solid('eye_' + i, [(geo.U([geo.pipe([P(q) for q in a], .0038, 10, closed=True), geo.pipe([P(e + d * .013), P(h + d * .006)], .0065, 12), geo.cyl(P(h - d * .001), P(h - d * .006), .012, n=20)]), 'steel')], rig, .3)


def engine_out(st, extra=()):
    """Everything the service order wants gone before the engine lifts, and the engine on its own rig."""
    E = SV['engine']
    gone = set(E['needs'])
    gone |= closure(list(E['needs']), ())
    gone = riders(gone | set(extra), set(E['parts']))
    st.off(gone)
    rig = bpy.data.objects.new('ENGINE', None)
    rig.rotation_mode = 'QUATERNION'
    st.sc.collection.objects.link(rig)
    ids = [i for i in E['parts'] if i not in gone]
    for i in ids:
        o = st.free(i, rig)
        o.location = st.org(i) - HOOK
    return rig, ids, gone


def shot_crane(st):
    """The crane takes the weight and brings engine and transaxle up out of the bay, one pump of the handle at a time."""
    rig, ids, gone = engine_out(st, COVER)
    brackets(st, rig)
    st.bolts([i for i in ids if not i.startswith(('cam_', 'crank', 'idler', 'timing_cover_i', 'tensioner', 'head', 'piston', 'rod'))])
    C = Crane(st)
    end = 78
    pump = (17, 36, 55)

    def rise(f):
        """Hook height. First the slack and the weight, then the plenum has to come out from under the cowl, then up, one pump at a time."""
        h = .004 * seg(f, -8, 0, 'io') + .026 * seg(f, 8, 17, 'io')
        for a in pump:                                                                      # a slow push, a small sag as the valve closes
            h += .190 * seg(f, a, a + 16, 'io') - .006 * seg(f, a + 16, a + 19, 'io')
        return h
    gap = [(0., .148), (.08, .150), (.12, .166), (.16, .171), (.25, .181), (.32, .180), (.37, .208), (.60, .222)]   # height, and how far forward it must be there: past cowl and hood seal, short of the condenser

    def ahead(f):                                                                           # the crane rolls back with it, into the empty radiator space
        h = rise(f)
        k = next((n for n in range(len(gap) - 1) if h <= gap[n + 1][0]), len(gap) - 2)
        return -lerp(gap[k][1], gap[k + 1][1], clamp((h - gap[k][0]) / (gap[k + 1][0] - gap[k][0]))) * seg(f, -3, 17, 'io')
    C.rig(lambda f: 0., lambda f: HOOK.z + .45 + rise(f))
    reach = C.tip
    tx = {f: reach(f).x for f in range(-2, end + 3)}
    kn = [(-3, .15), (17, -.25)] + [(a, w) for a, w in zip(pump[1:], (.25, .7))]
    sway = lambda f: sum(ring(f, a + 2, w, 34, 40) for a, w in kn)
    x = lambda f: HOOK.x + ahead(f)
    st.moves = {k: v for k, v in st.moves.items() if k not in (C.frame, C.boom, C.barrel, C.rod)}
    C.rig(lambda f: x(f) - (tx.get(f) if f in tx else reach(f).x), lambda f: HOOK.z + .45 + rise(f))
    twist = lambda f: -2.2 * seg(f, 58, 84, 'io')                                          # it only starts to turn once it hangs free
    pos = lambda f: V((x(f) + math.sin(math.radians(sway(f))) * .25, HOOK.y, HOOK.z + rise(f)))
    rot = lambda f: spin((0, 1, 0), sway(f)) @ spin((0, 0, 1), twist(f)) @ spin((1, 0, 0), .8 * seg(f, 56, 78, 'io'))
    st.move(rig, lambda f: (pos(f), rot(f)))
    top = lambda f: C.tip(f)
    st.move(C.hook, lambda f: (pos(f) + V((0, 0, .130)), spin((0, 1, 0), sway(f)) @ spin((0, 0, 1), 90 + twist(f))))
    C.chain(top, lambda f: pos(f) + V((0, 0, .155)))
    for e in EYES:
        C.chain(lambda f: pos(f) + V((0, 0, .004)), lambda f, e=e: pos(f) + rot(f) @ (e - HOOK))

    def cam(f):
        t = seg(f, -10, end + 20, 'io')
        at = lerp(V((-2.55, 2.10, .92)), V((-2.75, 1.80, 1.12)), t)
        to = lerp(V((-.30, .05, .98)), V((-.42, .05, 1.22)), t)
        return dict(at=at, to=to, focus=V((-.30, .30, .95)), lens=33, stop=4.5, shake=.003)
    st.camera(cam)
    scene.photo(st.sc, key=300, rim=220, fill=25, work=34, work_at=(-1.7, 2.5, 2.3), work_to=(-.2, .1, 1.0), side=1)
    scene.skip(st.sc, 'rim', 'garage')
    return end


def shot_timing(st):
    """Engine hanging clear of the van: crank bolt and pulley, lower cover, tensioner, and the belt slides off."""
    rig, ids, gone = engine_out(st, ('timing_cover_u',) + COVER)
    brackets(st, rig)
    C = Crane(st)
    lift, fwd = .52, -1.55
    base = lambda f: -.505 + .06 + fwd
    C.rig(base, lambda f: HOOK.z + .45 + lift)
    sway = lambda f: .35 * math.sin(f * .16 + 1.) + ring(f, 7, .8, 30, 18) + ring(f, 24, -.6, 30, 18)
    pos = lambda f: C.tip(f) + V((0, HOOK.y, -.45))
    rot = lambda f: spin((1, 0, 0), sway(f)) @ spin((0, 0, 1), 4 + 1.2 * math.sin(f * .05))
    st.move(rig, lambda f: (pos(f), rot(f)))
    st.move(C.hook, lambda f: (pos(f) + V((0, 0, .130)), spin((1, 0, 0), sway(f)) @ spin((0, 0, 1), 90)))
    C.chain(lambda f: C.tip(f), lambda f: pos(f) + V((0, 0, .155)))
    for e in EYES:
        C.chain(lambda f: pos(f) + V((0, 0, .004)), lambda f, e=e: pos(f) + rot(f) @ (e - HOOK))
    R = lambda p: V(p) - HOOK
    y = V((0, 1, 0))
    st.bolts([i for i in ids if not i.startswith(('crank', 'timing_cover_l', 'tensioner', 'cam_', 'idler', 'head', 'piston', 'rod'))])
    # crank bolt: the big bar, one long pull
    s0, d, g = st.seat('crank_pulley', 0, 0)
    Undo(st, 'breaker', g['s'], 'hex', R(s0), d, (-.75, 0, .62), (-14, -7, 11, 14, 27), R(s0) + V((-.3, .4, .2)), R(s0) + V((-.75, .75, .35)), swing=38, parent=rig, travel=.032)
    cp = R(st.org('crank_pulley'))
    a = 14
    st.move(st.free('crank_pulley', rig), leave(cp, y, .065, (a, a + 8, a + 24), cp + V((-.42, .62, -.30)), spin((.3, .2, 1), 65), (0, .06, .06), 1))
    # lower cover: the last of its five bolts
    s1, d, g = st.seat('timing_cover_l', 0, 0)
    b = 27
    Undo(st, 'ratchet', g['s'], 'hex', R(s1), d, (-.8, 0, .6), (b - 11, b, b + 11, b + 13, b + 23), R(s1) + V((.30, .42, .42)), R(s1) + V((-.45, .40, .30)), swing=52, parent=rig)
    lc = R(st.org('timing_cover_l'))
    st.move(st.free('timing_cover_l', rig), leave(lc, y, .055, (b + 12, b + 19, b + 34), lc + V((-.34, .75, -.62)), spin((1, .1, .4), -70), (0, .05, .04), -5))
    # tensioner
    s2, d, g = st.seat('tensioner', 0, 0)
    c = b + 28                                                                              # the ratchet waits for the cover to drop clear
    Undo(st, 'ratchet', g['s'], 'hex', R(s2), d, (.85, 0, .5), (c - 9, c, c + 10, c + 12, c + 23), R(s2) + V((.10, .34, .20)), R(s2) + V((.45, .45, .25)), swing=52, parent=rig)
    tn = R(st.org('tensioner'))
    e = c + 11
    st.move(st.free('tensioner', rig), leave(tn, y, .05, (e, e + 5, e + 18), tn + V((.30, .45, -.25)), spin((.2, .4, 1), 60), (0, .04, .03), 4))
    # belt: goes slack as the tensioner leaves, then slides off the sprockets
    belt, bo = st.free('timing_belt', rig), R(st.org('timing_belt'))
    slack(belt, lambda f: seg(f, e + 11, e + 23, 'io'))
    sag(st, belt, BELT_ON, lambda f: (seg(f, e - 1, e + 4, 'back') + ring(f, e + 4, .20, 6, 6)) * (1 - seg(f, e + 12, e + 23, 'io')))
    st.move(belt, leave(bo, y, .055, (e + 3, e + 10, e + 29), bo + V((-.10, .52, -.20)), spin((1, .1, .3), 38), (0, .03, .03), 3))
    end = 92

    def cam(f):
        t = seg(f, 0, end, 'io')
        o = pos(0) + (V((-.10, .40, .60)) - HOOK)
        at = lerp(o + V((-.92, 1.10, .20)), o + V((-.38, 1.12, .12)), t)
        to = lerp(o + V((-.03, 0, -.03)), o + V((.0, 0, .02)), t)
        return dict(at=at, to=to, focus=o, lens=lerp(47, 44, t), stop=4.5, shake=.002)
    st.camera(cam)
    scene.photo(st.sc, key=260, rim=200, fill=30, work=34, work_at=(-3.0, 2.4, 2.4), work_to=(-1.6, .4, 1.2), side=1)
    scene.skip(st.sc, 'rim', 'garage')
    return end


def slack(ob, amount):
    """Give a belt a second shape in which its spans hang, and drive it by amount(frame)."""
    me = ob.data
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    x, y, z = v.T                                                                           # smooth fields, so the loop bends without kinking
    q = np.column_stack([x * .93 + .013 * np.sin(15 * z + 1.), y + .012 * np.sin(9 * x + 7 * z), z * .97 - .016 * np.sin(8 * np.abs(x) + .5) + .006 * np.sin(22 * x)])
    key(ob, 'slack', q, amount)


def key(ob, name, co, amount):
    if not ob.data.shape_keys:
        ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name=name)
    k.data.foreach_set('co', np.asarray(co, np.float64).ravel())
    ob['slack_fn'] = 1
    SLACK[(ob.name, name)] = (k, amount)


def coords(ob):
    v = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get('co', v)
    return v.reshape(-1, 3)


def loose(ob, amount, grow=.016):
    """An accessory belt slipped over its pulleys: the loop stands off all round, then snugs down. The loop is taken as convex."""
    v = coords(ob)
    P = v[:, [0, 2]]
    a = np.linspace(0, 2 * np.pi, 361)[:-1]
    N = np.column_stack([np.cos(a), np.sin(a)])
    h = (P @ N.T).max(0)                                                                    # how far the loop reaches in every direction
    w = np.exp(((P @ N.T) - h) / .0015)                                                     # the directions in which a point is (nearly) the outermost one
    n = w @ N
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    q = v.copy()
    q[:, [0, 2]] += n * grow
    key(ob, 'loose', q, amount)


def sag(st, ob, on, amount, depth=.020):
    """A belt that lies on its pulleys while the free runs between them hang. on: the parts it runs over."""
    from mathutils.bvhtree import BVHTree
    v, o = coords(ob), np.array(st.org(ob.name))
    hit = np.zeros(len(v), bool)
    for i in on:
        me = bpy.data.objects[i].data
        t = BVHTree.FromPolygons([c.co + st.org(i) for c in me.vertices], [tuple(p.vertices) for p in me.polygons])
        hit |= np.array([t.find_nearest(V(p), .005)[0] is not None for p in v + o])
    P = v[:, [0, 2]]
    D = np.linalg.norm(P[:, None] - P[None], axis=2)
    far = D[:, hit].min(1) if hit.any() else np.full(len(v), .1)
    n = np.zeros_like(P)
    for i in range(len(P)):                                                                 # the run's own direction, from its neighbours
        q = P[D[i] < .022]
        e = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][0]
        n[i] = (-e[1], e[0])
        if abs(n[i][1]) > .3:
            n[i] *= -np.sign(n[i][1])
        else:
            n[i] *= np.sign(n[i] @ (P[i] - P.mean(0))) or 1
    q = v.copy()
    q[:, [0, 2]] += n * (depth * (1 - np.exp(-(far / .045) ** 2)))[:, None]
    key(ob, 'sag', q, amount)


SLACK = {}
BELT_ON = ('cam_pulley_f', 'cam_pulley_r', 'crank_sprocket', 'water_pump', 'idler', 'tensioner')        # what the timing belt runs over


# ------------------------------------------------------------------------------------------------------------ assembly
TRANS = ('trans_case', 'planetary', 'clutches', 'countershaft', 'differential', 'torque_converter', 'valve_body', 'trans_pan', 'flexplate', 'starter')    # the block hangs on a stand by its bellhousing face, so these wait
DRIVEN = ('alternator', 'ac_compressor', 'ps_pump', 'belt_ps', 'belt_alt')                  # off before the engine lifts, but part of a finished engine
CAMS = {'cam_pulley_f': .5, 'cam_pulley_r': .5}


def num(z):
    """The wrench size in a service entry: 17 -> 17, '12pt' -> 12."""
    return int(''.join(c for c in str(z) if c.isdigit())[:2] or 0)


def fasteners(st, i, only=None):
    """(group, seat number, entry, seat in van coordinates) of every real bolt or nut that holds part i."""
    o = st.org(i)
    return [(g, j, x, o + V(p)) for g, x in enumerate(PARTS[i].get('fx', [])) if x.get('k') and 'fx_' + x['k'] in shop.FX and num(x.get('s')) for j, p in enumerate(x['p']) if not only or only(o + V(p), V(x['d']))]


def middle_out(P):
    """Tightening order for a cover or a head: from the middle toward the ends."""
    y = sum(p.y for p in P) / max(1, len(P))
    return sorted(range(len(P)), key=lambda i: (round(abs(P[i].y - y), 3), P[i].x))


class Build:
    """The engine coming together on a roll-over stand. roll(f) turns it about the stand's axis (degrees), turn(f) turns the crank.

    Every part is told when to be home; home[] keeps those times so the order can be checked against the service data."""
    AT = V((-2.55, .25, 1.03))

    def __init__(s, st, have=(), roll=lambda f: 0., turn=lambda f: 0., yaw=0.):
        s.st, s.roll, s.turn, s.home, s.bolt = st, roll, turn, {}, {}
        E = SV['engine']
        gone = riders(set(E['needs']) | closure(list(E['needs']), ()))
        s.ids = [i for i in dict.fromkeys(list(E['parts']) + list(DRIVEN)) if i not in TRANS and i in st.info]
        st.off((gone | set(TRANS)) - set(s.ids))
        b = st.org('block')
        s.ax = V((b.x, 0, b.z + .02))                                                       # the roll axis, through the middle of the block
        s.rig = bpy.data.objects.new('BUILD', None)
        s.rig.rotation_mode = 'QUATERNION'
        st.sc.collection.objects.link(s.rig)
        s.q0 = spin((0, 0, 1), yaw)
        st.move(s.rig, lambda f: (s.AT, s.q0 @ spin((0, 1, 0), roll(f))))
        s.stand()
        s.tag = {i: st.info[i]['tag'] for i in s.ids if isinstance(st.info[i].get('tag'), dict)}
        for i in s.ids:
            o = st.free(i, s.rig)
            o['clean'] = .72                                                                # washed and rebuilt: most of the road is gone
            if i in have or i == 'block':
                s.home[i] = -1e9
                st.move(o, s.rest(i))
            else:
                st.off([i])

    # --- where a part sits, with the crank turned
    def R(s, p):
        return V(p) - s.ax

    def world(s, p, f=0):
        """A point given in van coordinates, as it stands in the shop."""
        return s.AT + s.q0 @ spin((0, 1, 0), s.roll(f)) @ s.R(p)

    def rest(s, i, org=None):
        o, t = s.R(org or s.st.org(i)), s.tag.get(i, {})
        k = t.get('anim')
        if k in ('crank', 'cam'):
            c, w = s.R(t['c']), CAMS.get(i, 1.)
            return lambda f: (lambda q: (c + q @ (o - c), q))(spin((0, 1, 0), -s.turn(f) * w))
        if k in ('piston', 'rod'):
            c, b, ps, r, L = s.R(t['c']), t['bank'], t['psi'], t['r'], t['L']
            A = V((b * .5, 0, math.sqrt(3) / 2))
            pin = lambda a: c + V((math.sin(a), 0, math.cos(a))) * r

            def up(a):
                e = a - math.radians(30 * b)
                return r * math.cos(e) + math.sqrt(L * L - (r * math.sin(e)) ** 2)
            if k == 'piston':
                return lambda f: (o + A * (up(ps - math.radians(s.turn(f))) - up(ps)), I)
            d0 = c + A * up(ps) - pin(ps)

            def rod(f):
                a = ps - math.radians(s.turn(f))
                d1 = c + A * up(a) - pin(a)
                q = d0.rotation_difference(d1)
                return pin(a) + q @ (o - pin(ps)), q
            return rod
        return lambda f: (o, I)

    # --- parts arriving
    def put(s, i, home, frm, T=20, r=.10, d=None, turn=None, lift=(0, 0, 0), slide=.42, ob=None, also=(), org=None):
        """Bring part i home at frame `home`: it swings in from home + frm, squares up r off its seat, then slides down its own way out.
        also: parts that travel with it."""
        st, a = s.st, home - T
        b = home - T * slide
        d = V(d or PARTS[i]['d']).normalized()
        o = ob or bpy.data.objects[i]
        o.hide_render = o.hide_viewport = False
        rest, q1 = s.rest(i, org), turn or I
        s.home.setdefault(i, home)

        def shift(f):
            if f >= home:
                return d * abs(ring(f, home, .0008, 6, 1.6)), I                            # a small bounce off the seat, never into it
            p = path(f, (a, V(frm), 'io'), (b, d * r, 'out', V(lift)), (home, V(), 'io'))
            return p, path(f, (a, q1, 'io'), (lerp(a, b, .95), I, 'out'))
        st.move(o, lambda f: (lambda A, B: (A[0] + B[0], B[1] @ A[1]))(rest(max(f, home)), shift(f)), lambda f: f < a)
        for j in also:
            u = bpy.data.objects[j]
            u.hide_render = u.hide_viewport = False
            s.home.setdefault(j, home)
            rj = s.rest(j)
            st.move(u, lambda f, rj=rj: (lambda A, B, c: (c + B[0] + B[1] @ (A[0] - c), B[1] @ A[1]))(rj(max(f, home)), shift(f), rest(max(f, home))[0]), lambda f: f < a)
        return o

    def bolts(s, i, t0, gap=.8, T=8, h=.05, skip=(), par=None, order=middle_out, only=None, wave=11):
        """The part's own fasteners spin down their threads one after another, the whole lot within `wave` frames however many there are.
        par: hang them on something other than the part."""
        st, ob = s.st, par or bpy.data.objects[i]
        L = [q for q in fasteners(st, i, only) if (q[0], q[1]) not in skip]
        gap = min(gap, wave / max(1, len(L) - 1))
        for n, m in enumerate(order([q[3] for q in L])):
            x, p = L[m][2], L[m][3] - (s.ax if par else st.org(i))
            o = st.fx(x['k'], str(num(x['s'])), ob)
            o['clean'] = .8
            d = V(x['d']).normalized()
            q0, a = aim(d, perp(d)), t0 + n * gap
            st.move(o, lambda f, p=p, d=d, q0=q0, a=a: (p + d * (h * (1 - seg(f, a, a + T, 'out')) + abs(ring(f, a + T, .0005, 4, 2))), spin(d, 900 * (1 - seg(f, a, a + T, 'out'))) @ q0), lambda f, a=a: f < a)
            s.bolt.setdefault(i, []).append(o)
        return t0 + max(0, len(L) - 1) * gap + T

    def rigged(s, skip=()):
        """Everything already on the engine has its bolts in. The crank turns inside its main bolts, so those hang on the block."""
        for j in [i for i, t in s.home.items() if t < -1e8 and i not in skip]:
            s.bolts(j, -99, 0, 1, par=s.rig if j == 'crankshaft' else None, only=s.main if j == 'crankshaft' else None)

    def main(s, p, d=None):
        """True for a seat that lies between the two ends of the block."""
        y = [c[1] + s.st.org('block').y for c in bpy.data.objects['block'].bound_box]
        return min(y) + .02 < p.y < max(y) - .02

    def rest_of(s, home):
        """Any part of the engine no shot has asked for by name goes on the way it comes off."""
        for n, i in enumerate([i for i in s.ids if i not in s.home]):
            d = V(PARTS[i]['d']).normalized()
            s.put(i, home + n, d * .42, T=15, r=.07)
            s.bolts(i, home + n, .6, 6)

    def finish(s):
        """Whatever arrived without its bolts gets them now."""
        for i, t in list(s.home.items()):
            if t > -1e8 and i not in s.bolt:
                s.bolts(i, t + 1, .6, 6, .04)
        s.st.B = s

    # --- the stand: a post on casters, a bearing, and a face plate whose four arms bolt to the bellhousing side of the block
    def stand(s):
        st, blk = s.st, bpy.data.objects['block']
        from mathutils.bvhtree import BVHTree
        t = BVHTree.FromPolygons([v.co + s.st.org('block') - s.ax for v in blk.data.vertices], [tuple(q.vertices) for q in blk.data.polygons])
        c = s.R(st.org('crankshaft')) if 'crankshaft' in st.info else V()
        yp = -.225                                                                          # face plate, clear of everything that hangs over the back of the engine
        arms, pads = [], []
        for x, z in ((-.100, -.040), (.100, -.040), (-.080, .135), (.080, .135)):
            a = V((c.x + x, 0, c.z + z))
            h = t.ray_cast(V((a.x, -.6, a.z)), V((0, 1, 0)))[0]
            y = h.y if h else -.055
            e = V((a.x, 0, a.z)).normalized() * .085
            arms.append(geo.pipe([(e.x, yp, e.z), (a.x, yp + .008, a.z), (a.x, yp + .05, a.z), (a.x, y - .004, a.z)], .0125, 12))
            pads.append(geo.cyl((a.x, y - .012, a.z), (a.x, y, a.z), .019, n=24))
        head = geo.U([geo.cyl((0, yp - .010, 0), (0, yp + .010, 0), .112, n=48), geo.cyl((0, yp - .34, 0), (0, yp, 0), .029, n=32)] + arms)
        bar = geo.U([geo.cyl((-.21, yp - .315, 0), (.21, yp - .315, 0), .0105, n=20)] + [geo.cyl((x, yp - .315, 0), (x + .05 * (1 if x > 0 else -1), yp - .315, 0), .0155, n=20) for x in (-.21, .21)])
        s.head = st.solid('stand_head', [(head, 'g_red'), (geo.U(pads), 'dark_steel'), (bar, 'dark_steel')], s.rig, .3)
        z = -s.AT.z
        y0 = yp - .20
        post = geo.U([geo.cyl((0, y0 - .085, 0), (0, y0 + .085, 0), .045, n=36), geo.rbox((0, y0, z / 2 - .01), (.076, .076, -z - .12), .006), geo.rbox((0, y0 + .42, z + .085), (.070, 1.10, .060), .006),
                      geo.rbox((0, y0 - .10, z + .085), (.80, .060, .060), .006), geo.rbox((0, y0 + .95, z + .085), (.46, .060, .060), .006),
                      geo.pipe([(0, y0 + .32, z + .10), (0, y0 + .03, z + .46)], .019, 14)])
        cast = [geo.cyl((x - .014, y, z + .028), (x + .014, y, z + .028), .028, n=24) for x, y in ((-.36, y0 - .10), (.36, y0 - .10), (-.20, y0 + .95), (.20, y0 + .95))]
        fork = [geo.rbox((x, y, z + .050), (.040, .034, .012), .003) for x, y in ((-.36, y0 - .10), (.36, y0 - .10), (-.20, y0 + .95), (.20, y0 + .95))]
        s.post = st.solid('stand_post', [(post, 'g_red'), (geo.U(cast), 'black'), (geo.U(fork), 'dark_steel')], None, .3)
        st.move(s.post, lambda f: (s.AT, s.q0))


def pieces(me):
    """The loose pieces of a mesh, as lists of vertex numbers, each with its middle."""
    near = [[] for _ in me.vertices]
    for a, b in (e.vertices for e in me.edges):
        near[a].append(b)
        near[b].append(a)
    seen, out = set(), []
    for v in range(len(near)):
        if v not in seen:
            todo, isl = [v], []
            seen.add(v)
            while todo:
                u = todo.pop()
                isl.append(u)
                for w in near[u]:
                    if w not in seen:
                        seen.add(w)
                        todo.append(w)
            C = [me.vertices[u].co for u in isl]
            lo, hi = (V([fn(c[k] for c in C) for k in range(3)]) for fn in (min, max))
            out.append((isl, (lo + hi) / 2, hi - lo))
    return out


def split(st, i, groups):
    """Lift groups of loose pieces out of part i as objects of their own. The part keeps the rest."""
    o, out = bpy.data.objects[i], []

    def keep(v):
        me, bm = o.data.copy(), bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[u for u in bm.verts if u.index not in v], context='VERTS')
        bm.to_mesh(me)
        bm.free()
        return me
    G = [{u for isl in g for u in isl} for g in groups]
    for n, g in enumerate(G):
        c = bpy.data.objects.new(f'{i}_cap{n}', keep(g))
        st.coll.objects.link(c)
        c.parent, c.rotation_mode, c['clean'] = o.parent, 'QUATERNION', o.get('clean', 0.)
        out.append(c)
    if G:
        o.data = keep(set(range(len(o.data.vertices))) - set().union(*G))
    return out


def rod_cap(st, i):
    """The half of a connecting rod that closes round the crankpin from below."""
    t, me = st.info[i]['tag'], bpy.data.objects[i].data
    pin = V(t['c']) + V((math.sin(t['psi']), 0, math.cos(t['psi']))) * t['r'] - st.org(i)
    up = -pin.normalized()                                                                  # from the pin toward the part's middle: up the beam
    g = [isl for isl, m, _ in pieces(me) if (m - pin).dot(up) < .002]
    return split(st, i, [g]) if g else []


def bottom_end(st):
    """What the block carries as loose pieces but cannot be there before the crank: the main bearing caps with their lower shells (one group per
    bearing, front to back), the bolts that enter each cap from the side, and the seal round the back of the crank. Returns three lists of objects."""
    o, c = bpy.data.objects['block'], V(st.info['rod_1']['tag']['c']) - st.org('block')
    P = pieces(o.data)
    big = max(P, key=lambda q: len(q[0]))
    back = min(v[1] for v in o.bound_box)
    Y = sorted({round(p.y - st.org('block').y, 2) for i in ('crankshaft', 'block') for _, _, x, p in fasteners(st, i) if x['d'][2] < -.7}, reverse=True)
    caps, side, seal = {y: [] for y in Y}, [], []
    for isl, m, size in P:
        d = m - c
        near = [y for y in Y if abs(m.y - y) < .02]
        if isl is big[0]:
            continue
        if m.y - size.y / 2 < back + .02 and size.y < .03 and abs(d.x) < .09 and abs(d.z) < .09:
            seal.append(isl)
        elif near and abs(d.x) < .02 and -.10 < d.z < -.004 and size.y < .06:
            caps[near[0]].append(isl)
        elif near and .05 < abs(d.x) < .13 and -.06 < d.z < 0 and max(size) < .05:
            side.append(isl)
    caps = [g for g in caps.values() if g]
    out = split(st, 'block', caps + [[q] for q in side] + ([seal] if seal else []))
    n, k = len(caps), len(side)
    return out[:n], out[n:n + k], out[n + k:]


# what is on the engine when each shot opens
SHORT = ['crankshaft'] + [f'{a}_{n}' for a in ('rod', 'piston') for n in range(1, 7)]
LONG = SHORT + ['oil_pump', 'oil_pickup', 'oil_pan', 'gasket_f', 'gasket_r', 'head_f', 'head_r', 'valves_f', 'valves_r', 'cams_f', 'cams_r', 'valve_cover_f', 'valve_cover_r', 'intake_lower']
FRONT = LONG + ['timing_cover_i', 'water_pump', 'crank_sprocket', 'cam_pulley_f', 'cam_pulley_r', 'idler', 'timing_belt', 'tensioner', 'timing_cover_l', 'timing_cover_u', 'crank_pulley']


def frame_on(B, ids, look, lens, pad=.90, f=0):
    """Where a camera has to stand so that these parts just fill the frame, seen from direction `look`. Returns position and aim."""
    st, n = B.st, V(look).normalized()
    R = (-n).cross(V((0, 0, 1))).normalized()
    U = R.cross(-n)
    tx = 18 / lens * pad
    ty = tx * st.sc.render.resolution_y / st.sc.render.resolution_x
    P = [B.world(V(c) + st.org(i), f) for i in ids if i in st.info for c in bpy.data.objects[i].bound_box]
    A, C, D = ([p.dot(k) for p in P] for k in (R, U, n))
    a1, a0, b1, b0 = max(a + tx * d for a, d in zip(A, D)), min(a - tx * d for a, d in zip(A, D)), max(c + ty * d for c, d in zip(C, D)), min(c - ty * d for c, d in zip(C, D))
    at = R * (a1 + a0) / 2 + U * (b1 + b0) / 2 + n * max((a1 - a0) / (2 * tx), (b1 - b0) / (2 * ty))
    return at, at - n * (at.dot(n) - sum(D) / len(D))


def shot_short(st):
    """Bare block, upside down on the stand. The crank goes in, the stand rolls it over, six pistons drop down their bores and the crank turns."""
    end = 140
    roll = lambda f: path(f, (46, 180., 'io'), (65, 330., 'io3'), (82, 332., 'lin'), (91, 389., 'io3'), (106, 390., 'lin'), (118, 360., 'io3'))
    cyl = (1, 3, 5, 2, 4, 6)
    home = (68, 75, 82, 93, 100, 107)
    keys, th = [(-99, 0., 'lin')], 0.                                                       # before each piston drops, the crank is turned to bring its journal to the bottom
    for n, h in zip(cyl, home):
        t = st.info[f'rod_{n}']['tag']
        goal = math.degrees(t['psi']) - 180 - 30 * t['bank']
        goal = th + (goal - th) % 360
        keys += [(max(h - 6.2, 45), th, 'lin'), (h - 1.8, goal, 'io')]
        th = goal
    keys += [(112, th, 'lin'), (150, th + 520, 'io')]
    turn = lambda f: path(f, *keys)
    B = Build(st, (), roll, turn)
    B.put('crankshaft', 12, (-.10, .10, -.55), T=26, r=.12, turn=spin((0, 1, 0), 70))
    caps, side, seal = bottom_end(st)
    for n, o in enumerate(caps):
        B.put('block', 18 + 2 * n, (-.10, .05, -.42), T=13, r=.13, d=(0, 0, -1), ob=o, turn=spin((0, 0, 1), 30))
    for n, o in enumerate(side):                                                            # each cap is also pinned from both sides
        k = 1 if sum(v.co.x for v in o.data.vertices) / len(o.data.vertices) + st.org('block').x > B.ax.x else -1
        B.put('block', 37 + n, (k * .16, 0, 0), T=8, r=.05, d=(k, 0, 0), ob=o, turn=spin((1, 0, 0), 720), slide=.7)
    for o in seal:
        B.put('block', 28, (0, -.08, -.36), T=14, r=.05, d=(0, -1, 0), ob=o)
    # Main bolts, run down in a wave. The torque wrench gives the last one its final quarter turn.
    host = max(('crankshaft', 'block'), key=lambda i: len(fasteners(st, i, B.main)))
    x = max((q for q in fasteners(st, host, B.main) if q[2]['d'][2] < -.7), key=lambda q: (round(q[3].y, 2), q[3].x))
    B.bolts(host, 21, 1.4, 8, .07, par=B.rig, skip=[x[:2]], only=B.main)
    fasten(st, 'torque', num(x[2]['s']), 'hex', B.R(x[3]), V(x[2]['d']), (-.55, .80, 0), (18, 26, 28, 41, 49), B.R(x[3]) + V((-.40, .20, -.42)), B.R(x[3]) + V((-.50, .25, -.40)), swing=90, parent=B.rig, sock=1.6)
    A = {1: V((.5, 0, .866)), -1: V((-.5, 0, .866))}
    for n, t in zip(cyl, home):
        i, j = f'piston_{n}', f'rod_{n}'
        b = st.info[i]['tag']['bank']
        cap = rod_cap(st, j)
        B.put(i, t, A[b] * .50 + V((b * .06, .04, 0)), T=20, r=.26, d=A[b], turn=spin(A[b], 80 * b), slide=.62, also=(j,))
        for o in cap:
            B.put(j, t, A[b] * -.24, T=10, r=.10, d=-A[b], ob=o)
    B.finish()
    E1 = frame_on(B, ('block',), (-.80, .70, .74), 40, 1.04, f=130)

    def cam(f):
        k, m = seg(f, 36, 70, 'io3'), seg(f, 96, 130, 'io3')
        c = B.AT
        at = lerp(lerp(c + V((-.80, .88, .44)), c + V((-1.02, .96, .50)), k), E1[0], m)
        to = lerp(lerp(c + V((0, .08, .08)), c + V((0, .07, .07)), k), E1[1], m)
        return dict(at=at, to=to, focus=c + V((0, .12, .10)), lens=lerp(lerp(42, 36, k), 40, m), stop=5.6, shake=.002)
    st.camera(cam)
    scene.rake(st.sc, B.AT)
    return end


def shot_long(st):
    """Pump, pickup and pan from below while gaskets, heads, cams and covers come down from above."""
    end = 88
    B = Build(st, SHORT)
    B.rigged()
    A = {'r': V((.5, 0, .866)), 'f': V((-.5, 0, .866))}
    B.put('oil_pump', 9, (-.10, .50, -.10), T=16, r=.10)
    B.bolts('oil_pump', 8, .6, 7)
    B.put('oil_pickup', 17, (.0, .30, -.42), T=16, r=.12)
    B.put('oil_pan', 31, (-.10, .10, -.50), T=20, r=.14, turn=spin((0, 1, 0), -25))
    B.bolts('oil_pan', 30, .7, 7, .06)
    for s, dt in (('f', 0), ('r', 4)):
        a, b = A[s], -1 if s == 'f' else 1
        B.put(f'gasket_{s}', 13 + dt, a * .40 + V((b * .16, .10, 0)), T=15, r=.12, turn=spin((0, 1, 0), 40 * b))
        B.put(f'head_{s}', 27 + dt, a * .48 + V((b * .22, .06, 0)), T=20, r=.13, turn=spin((.2, 1, 0), 38 * b), also=(f'valves_{s}',))
        B.bolts(f'head_{s}', 27 + dt, .9, 8, .10)
        B.put(f'cams_{s}', 45 + dt, a * .40 + V((b * .12, .12, 0)), T=18, r=.09, turn=spin(a, 30 * b))
        B.bolts(f'cams_{s}', 44 + dt, .5, 6, .05, wave=7)
        B.put(f'valve_cover_{s}', 60 + dt, a * .46 + V((b * .20, 0, 0)), T=20, r=.10, turn=spin((.3, 1, 0), -34 * b))
        B.bolts(f'valve_cover_{s}', 60 + dt, .7, 7, .06)
    B.put('intake_lower', 75, (0, .10, .55), T=20, r=.13, turn=spin((0, 0, 1), 35))
    B.bolts('intake_lower', 74, .6, 7, .07)
    B.finish()

    def cam(f):
        t = seg(f, -6, end + 10, 'io')
        c = B.AT
        at = lerp(c + V((-1.16, .98, -.10)), c + V((-1.16, 1.24, .44)), t)
        return dict(at=at, to=lerp(c + V((0, .06, .02)), c + V((0, .06, .055)), t), focus=c + V((-.08, .20, .08)), lens=lerp(36, 38, t), stop=5.6, shake=.002)
    st.camera(cam)
    scene.rake(st.sc, B.AT, front=9)
    return end


def shot_front(st):
    """The timing side: sprockets, idler, belt, then the tensioner's bolt pulled down by hand, covers, and the crank pulley."""
    end = 118
    B = Build(st, LONG)
    B.rigged()
    y = V((0, 1, 0))
    B.put('timing_cover_i', 6, (0, .45, .10), T=14, r=.06)
    B.bolts('timing_cover_i', 6, .8, 6, .04)
    B.put('water_pump', 13, (.12, .45, .05), T=15, r=.06, turn=spin(y, 50))
    B.bolts('water_pump', 13, .7, 6, .04)
    B.put('crank_sprocket', 18, (-.15, .42, -.10), T=15, r=.06, turn=spin(y, 90))
    B.put('cam_pulley_f', 24, (-.22, .42, .12), T=16, r=.06, turn=spin(y, 100))
    B.put('cam_pulley_r', 28, (.22, .42, .12), T=16, r=.06, turn=spin(y, -100))
    B.bolts('cam_pulley_f', 24, 0, 8, .05, par=B.rig)
    B.bolts('cam_pulley_r', 28, 0, 8, .05, par=B.rig)
    B.put('idler', 32, (-.20, .40, -.05), T=13, r=.05)
    B.bolts('idler', 32, 0, 6, .04)
    belt = B.put('timing_belt', 47, (-.12, .46, .18), T=22, r=.055, turn=spin((1, .1, .3), 30))
    B.put('tensioner', 56, (.30, .40, -.18), T=16, r=.05, turn=spin((.2, .4, 1), 55))
    # the ratchet draws the tensioner up and the belt goes tight with it
    s0, d, g = st.seat('tensioner', 0, 0)
    fasten(st, 'ratchet', g['s'], 'hex', B.R(s0), d, (.80, 0, .60), (50, 58, 60, 78, 90), B.R(s0) + V((.35, .40, .35)), B.R(s0) + V((.50, .45, .30)), swing=52, parent=B.rig)
    B.bolts('tensioner', 57, 0, 5, .03, skip=[(0, 0)])
    slack(belt, lambda f: 1 - seg(f, 30, 38, 'io'))                                          # limp in the hand, open before it goes over the pulleys
    sag(st, belt, BELT_ON,
        lambda f: 1. - seg(f, 60, 78, 'out') + (ring(f, 48, .22, 7, 6) if f < 78 else ring(f, 78, -.05, 5, 4)))
    B.put('timing_cover_l', 95, (-.25, .45, -.25), T=16, r=.06, turn=spin((1, .1, .4), -40))
    B.put('timing_cover_u', 101, (.05, .48, .30), T=16, r=.06, turn=spin((1, 0, .2), 45))
    B.bolts('timing_cover_l', 94, .6, 6, .04)
    B.bolts('timing_cover_u', 100, .6, 6, .04)
    B.put('crank_pulley', 109, (-.30, .50, -.22), T=16, r=.07, turn=spin((.3, .2, 1), 60))
    B.bolts('crank_pulley', 107, 0, 9, .06)
    B.finish()

    TOP = ('cam_pulley_f', 'cam_pulley_r', 'timing_belt', 'crank_sprocket')
    A0, A1 = frame_on(B, TOP + ('oil_pump',), (-.50, 1, .24), 40, .84), frame_on(B, TOP, (-.26, 1, .20), 40, .84)
    A2 = frame_on(B, ('timing_cover_u', 'timing_cover_l', 'crank_pulley', 'oil_pump'), (-.36, 1, .13), 40, .86)
    w = B.world(s0)
    A3 = (w + V((.14, .98, .24)), w + V((-.03, 0, .10)))

    def cam(f):
        t, m, u = seg(f, -4, 46, 'io3'), seg(f, 50, 62, 'io3'), seg(f, 78, 93, 'io3')
        at, to = (lerp(lerp(lerp(a, b, t), c, m), d, u) for a, b, c, d in zip(A0, A1, A3, A2))
        return dict(at=at, to=to, focus=lerp(lerp(to, w, m), to, u), lens=lerp(lerp(40, 46, m), 40, u), stop=4.5, shake=.002)
    st.camera(cam)
    scene.rake(st.sc, B.AT, side=36, front=52)
    return end


def shot_dress(st):
    """Everything that bolts on outside, both belts, the cover, and the finished engine turns over once."""
    end = 104
    turn = lambda f: 420 * seg(f, 74, 110, 'io')
    B = Build(st, FRONT, turn=turn)
    B.rigged()
    up, sd = V((0, 0, 1)), {'f': V((-.5, 0, .866)), 'r': V((.5, 0, .866))}
    for k, n in enumerate((1, 3, 5, 2, 4, 6)):                                               # plugs, then coils; the rear three before the plenum hides them
        b = sd['r' if n % 2 else 'f']
        B.put(f'plug_{n}', 2 + 1.5 * k, b * .36, T=12, r=.22, d=b, turn=spin(b, 300), slide=.75)
        B.put(f'coil_{n}', (9 if n % 2 else 40) + 2 * (k % 3), b * .40 + V((-.10, 0, 0)), T=15, r=.13, turn=spin(b, 70))
        B.bolts(f'coil_{n}', (9 if n % 2 else 40) + 2 * (k % 3), 0, 6, .04)
    B.put('water_outlet', 12, (0, .22, .36), T=14, r=.06, also=('radiator_cap',))
    B.bolts('water_outlet', 12, .8, 6, .04)
    B.put('thermostat', 14, (-.32, -.16, .05), T=14, r=.05)
    P = pieces(bpy.data.objects['injectors'].data)
    x0 = sum(q[1].x for q in P) / len(P)
    banks = [[q for q in P if (q[1].x > x0) == k] for k in (False, True)]
    for q, o in zip(banks, split(st, 'injectors', [[u[0] for u in q] for q in banks])):     # each row leans into its own bank
        X, Z = (np.array([u[1][k] for u in q]) for k in (0, 2))
        B.put('injectors', 14, (0, 0, .30), T=13, r=.085, d=(np.polyfit(Z, X, 1)[0], 0, 1), ob=o)
    B.put('fuel_rail', 20, (0, .10, .36), T=14, r=.07)
    B.bolts('fuel_rail', 20, .7, 6, .04)
    B.put('plenum', 33, (.12, 0, .50), T=19, r=.10, turn=spin((.2, 1, 0), 28), also=('throttle_body',))
    B.bolts('plenum', 33, .7, 6, .05)
    B.put('exhaust_manifold_f', 24, (-.46, .06, -.08), T=17, r=.09, turn=spin((0, 0, 1), 22))
    B.bolts('exhaust_manifold_f', 24, .8, 7, .05)
    B.put('exhaust_manifold_r', 26, (.25, .06, -.45), T=17, r=.10)
    B.put('manifold_shield_f', 34, (-.36, 0, .16), T=13, r=.06)
    B.put('manifold_shield_r', 36, (.40, .04, .02), T=13, r=.045)
    B.put('oil_filter', 30, (-.32, .06, -.30), T=14, r=.06, turn=spin(PARTS['oil_filter']['d'], 300), slide=.6)
    d = V(PARTS['dipstick']['d'])
    B.put('dipstick', 32, d * .62 + V((-.10, -.06, 0)), T=17, r=.40, slide=.62)                # before the alternator, which stands in its way
    B.put('ps_pump', 36, (.26, .38, .10), T=16, r=.07)
    B.bolts('ps_pump', 36, 1, 6, .05)
    B.put('ac_compressor', 40, (-.32, .12, -.36), T=17, r=.09, turn=spin((0, 1, 0), 25))
    B.bolts('ac_compressor', 40, 1, 7, .05)
    B.put('alternator', 47, (-.44, .20, .16), T=15, r=.09, turn=spin((0, 1, 0), -30))
    B.bolts('alternator', 47, 1.5, 7, .05)
    for i, t, p in (('belt_ps', 53, (.10, .42, .10)), ('belt_alt', 61, (-.10, .46, .05))):
        loose(B.put(i, t, p, T=16, r=.075, slide=.5), lambda f, t=t: 1 - seg(f, t + 1, t + 7, 'out') + ring(f, t + 7, -.06, 5, 3))
    B.put('engine_cover', 69, (-.18, 0, .55), T=22, r=.09, turn=spin((0, 1, .3), -26), also=('oil_cap',))
    B.bolts('engine_cover', 69, 1.2, 7, .05)
    B.rest_of(48)
    B.finish()

    ALL = ('oil_pan', 'crank_pulley', 'timing_cover_u', 'plenum', 'engine_cover', 'alternator', 'ac_compressor', 'ps_pump', 'exhaust_manifold_f', 'block', 'head_f')
    K = []
    for a, h, pad in ((150, .33, .94), (128, .26, .96), (113, .10, .95)):                    # drift round from the exhaust side to the belts
        K.append(frame_on(B, ALL, (math.cos(math.radians(a)), math.sin(math.radians(a)), h), 36, pad))

    def cam(f):
        t, u = seg(f, -6, 70, 'io'), seg(f, 58, end + 12, 'io')
        at, to = (lerp(lerp(a, b, t), c, u) for a, b, c in zip(*K))
        return dict(at=at, to=to, focus=to + (at - to).normalized() * .16, lens=36, stop=5.6, shake=.002)
    st.camera(cam)
    scene.rake(st.sc, B.AT)
    return end


class Torque:
    """A torque wrench going round a set of nuts: on, one slow pull, a click, off, across to the next."""

    def __init__(s, st, jobs, d, h, frm, to, pull=44, size=21, tid='torque', deep=2.5, T=8., gone=15):
        s.st, s.jobs, s.d, s.pull, s.T, s.tp = st, jobs, V(d), pull, T, .010
        s.k, s.sz, s.q0 = 1.78, deep, aim(d, h)
        a, b = jobs[0][1], jobs[-1][1] + T
        s.keys = [(a - 13, jobs[0][0] + V(frm), 'out')]
        for p, f in jobs:
            s.keys += [(f - 2.2, p + s.d * .055, 'io', s.d * .030), (f, p + s.d * s.tp, 'in'), (f + T, p + s.d * s.tp, 'lin'), (f + T + 1.8, p + s.d * .060, 'out')]
        s.keys.append((b + gone, jobs[-1][0] + V(to), 'io', s.d * .05))
        hide = lambda f: f <= a - 13 or f >= b + gone
        st.move(st.tool(tid, st.van), lambda f: (path(f, *s.keys) + s.rot(f) @ V((0, 0, shop.SOCK * (deep - 1))), s.rot(f)), hide)
        st.move(st.fx('socket', size, st.van, 1.), lambda f: (path(f, *s.keys), s.rot(f), V((s.k, s.k, deep))), hide)

    def stroke(s, f, a):
        """0..1 through one pull: it loads up, moves, slows as the torque rises, and stops dead at the click."""
        t = clamp((f - a) / s.T)
        return seg(t, .12, .80, 'out')

    def rot(s, f):
        ang = s.pull * .5
        for p, a in s.jobs:
            if f >= a:
                ang = s.pull * (.5 - s.stroke(f, a)) + ring(f, a + .8 * s.T, 2.2, 3, 1.6)
            if a + s.T <= f:
                ang = lerp(-s.pull * .5, s.pull * .5, seg(f, a + s.T, a + s.T + 3.0, 'io'))
        return spin(s.d, ang) @ s.q0

    def nut(s, i):
        """How far nut i still has to turn at frame f (degrees, counted down to 0)."""
        return lambda f: s.pull * (1 - s.stroke(f, s.jobs[i][1]))


def corner_view(st, up=.46):
    st.ctrl['lift'] = up
    st.lifted = up
    return st.org('wheel_fr'), V((0, 0, up))


def shot_hub(st):
    """The bare knuckle on the lift: hub and its axle nut, rotor, pads, caliper, and the caliper bolt run in with a ratchet."""
    end = 78
    hub, u = corner_view(st)
    st.off(['wheel_fr', 'tire_fr', 'lugs_fr', 'cap_fr'])
    y = V((0, 1, 0))
    h0 = st.org('hub_fr')
    st.move(st.free('hub_fr'), lambda f: leave(h0, y, .10, (-13, -5, 9), h0 + V((-.22, .62, .10)), spin((.2, 1, .1), 60), (.05, .05, .02))(-f))
    s0, d0, g0 = st.seat('hub_fr', 0, 0)
    fasten(st, 'breaker', g0['s'], 'hex', s0, d0, (-.70, 0, .70), (6, 14, 16, 29, 41), s0 + V((-.45, .55, .20)), s0 + V((-.65, .60, .10)), swing=34, travel=.018, sock=1.6)
    r0 = st.org('rotor_fr')
    st.move(st.free('rotor_fr'), lambda f: leave(r0, y, .10, (-43, -35, -20), r0 + V((-.16, .70, .04)), spin((.35, .1, 1), 48), (.06, .06, .03))(-f))
    cal = st.org('caliper_fr')
    st.move(st.free('pads_fr'), lambda f: leave(st.org('pads_fr'), (-.87, 0, .50), .065, (-50, -43, -28), cal + V((-.20, .72, -.06)), spin((1, .2, .5), -50), (.12, .10, .02))(-f))
    st.move(st.free('caliper_fr'), lambda f: leave(cal, (-.87, 0, .50), .070, (-57, -50, -34), cal + V((-.24, .74, .30)), spin((.3, 1, .4), 55), (.12, .10, .03))(-f))
    s1, d1, g1 = st.seat('caliper_fr', 0, 1)
    fasten(st, 'ratchet', g1['s'], 'hex', s1, d1, (-.40, 0, .90), (48, 57, 59, 74, 86), s1 + V((-.45, -.10, .30)), s1 + V((-.45, -.05, .30)), swing=46)
    hc = hub + u

    def cam(f):
        t = seg(f, 0, end, 'io')
        at = lerp(V((-.92, 1.62, .98)), V((-.70, 1.44, .92)), t)
        return dict(at=at, to=hc + V((-.04, -.03, .02)), focus=hc + V((-.07, .0, .02)), lens=lerp(42, 48, t), stop=4.5, shake=.0022)
    st.camera(cam)
    scene.photo(st.sc, key=260, rim=60, fill=20, work=26, work_at=(-1.4, 2.5, 1.9), work_to=(0, .8, .75), side=1)
    return end


def shot_torque(st):
    """The wheel rolls in and goes up onto the studs, five nuts spin on, the torque wrench goes round in a star, and the cap is pressed home."""
    end = 118
    hub, u = corner_view(st)
    R, floor = .334, .334 - u.z
    on = 30

    def wheel(f):                                                                            # the teardown's roll, played toward the hub
        g = on - f
        y = path(g, (0, 0., 'in'), (10, .13, 'in'), (22, .40, 'out'))
        z = path(g, (7, 0., 'in'), (22, floor - hub.z, 'in')) + (abs(ring(f, on - 22, .004, 7, 4)) if f > on - 22 else 0.)
        roll = 1.30 * seg(g, 21, 44, 'in') if g > 21 else 0.
        lean = path(g, (8, 0., 'io'), (18, 6., 'io'), (26, 1., 'io'))
        yaw = path(g, (18, 0., 'io'), (42, -14., 'io'))
        jog = 1.6 * math.sin(f * 1.3) * seg(f, on - 9, on - 6) * (1 - seg(f, on - 3, on))    # finding the studs
        q = spin((0, 0, 1), yaw) @ spin((1, 0, 0), lean + jog) @ spin((0, 1, 0), -math.degrees(roll / R))
        return hub + V((-roll, y + roll * .27, z)) + V((0, ring(f, on, -.0015, 5, 2.5), 0)), q
    for i in ('wheel_fr', 'tire_fr'):
        o = st.free(i)
        st.move(o, lambda f, k=st.org(i) - hub: (lambda p, q: (p + q @ k, q))(*wheel(f)))
    c, d = st.org('lugs_fr'), V((0, 1, 0))
    P = [V(p) for p in PARTS['lugs_fr']['fx'][0]['p']]
    nuts = st.pieces('lugs_fr')
    ang = sorted(range(len(P)), key=lambda j: math.atan2(P[j].z, P[j].x))
    star = [ang[i] for i in (3, 0, 2, 4, 1)]
    jobs = [(c + P[j], 50. + 8.6 * k) for k, j in enumerate(star)]
    tq = Torque(st, jobs, d, (-.80, 0, .60), (-.35, .45, .25), (-.75, .70, .45), T=6.2, gone=9)
    for k, j in enumerate(star):
        a, T = on + 1 + 2.6 * k, 15
        left = tq.nut(k)
        frm = V((-.25 + .05 * k, .36, -.10))

        def nut(f, p=c + P[j], a=a, left=left, frm=frm):
            s = seg(f, a + 5, a + T, 'lin')
            q = path(f, (a - 9, p + frm, 'out'), (a, p + d * .060, 'io', d * .03), (a + 5, p + d * .030, 'in'), (a + T, p + d * .0004, 'lin'))
            return (q if f < a + T else p + d * .0004 * left(f) / tq.pull), spin(d, 1400 * (1 - s) + left(f))
        st.move(nuts[j], nut, lambda f, a=a: f < a - 9)
    # the cap: lined up, then a palm drives it past its clips
    co, h = st.org('cap_fr'), 109
    st.move(st.free('cap_fr'), lambda f: (path(f, (h - 17, co + V((-.42, .46, -.10)), 'out'), (h - 7, co + d * .035, 'io', d * .03), (h - 3, co + d * .009, 'io'), (h - 1, co + d * .0085, 'lin'), (h, co, 'in')) + d * ring(f, h, -.0006, 4, 2),
                                          path(f, (h - 17, spin((.4, .3, 1), 55), 'io'), (h - 7, spin((1, 0, 0), 5), 'io'), (h - 3, spin((1, 0, .3), 4), 'io'), (h, I, 'in'))), lambda f: f < h - 17)
    hc = hub + u

    def cam(f):
        k, m = seg(f, 6, 44, 'io3'), seg(f, 92, 114, 'io3')
        at = lerp(lerp(V((-1.25, 2.16, .66)), V((-.58, 1.86, 1.02)), k), V((-.42, 1.66, .98)), m)
        to = lerp(lerp(hc + V((-.06, .12, -.14)), hc + V((-.02, .06, .01)), k), hc + V((0, .06, 0)), m)
        return dict(at=at, to=to, focus=hc + V((0, .08, 0)), lens=lerp(lerp(38, 46, k), 50, m), stop=lerp(5., 3.6, k), shake=.0022)
    st.camera(cam)
    scene.photo(st.sc, key=260, rim=60, fill=20, work=26, work_at=(-1.4, 2.5, 1.9), work_to=(0, .8, .75), side=1)
    return end


def scatter(st, clock=lambda f: f):
    """Every part hangs in the air around the shell, then flies home in reverse order of service. clock maps the frames of the shot onto that flight."""
    hold = 7
    ids = [p['id'] for p in st.parts]
    order = sorted(ids, key=lambda i: (i.startswith('cap_'), -PARTS[i]['o']))                # the wheel caps go on last of all
    n = len(order)
    land = lambda f: ring(f, 60, -.016, 11, 6)                                               # the body drops onto its springs when the last panel closes
    still = ('tire_', 'wheel_', 'lugs_', 'hub_', 'rotor_', 'drum_', 'caliper_', 'pads_', 'shoes_', 'dust_', 'knuckle_', 'cap_')
    rng = np.random.default_rng(11)
    for j, i in enumerate(order):
        p = st.info[i]
        ex = V(p['ex'])
        o = st.free(i)
        a = hold + 32 * (j / n) ** .9
        T = 12 + 8 * min(1, ex.length / 1.6)
        if i.startswith('cap_'):
            a, T = 45 + 1.5 * (j - n + 4), 17                                                # they snap on just after the van has settled
        ax, w, ph = V(rng.normal(size=3)).normalized(), rng.uniform(5, 15) * min(1, ex.length), rng.uniform(0, 6)

        def fn(f, o0=st.org(i), ex=ex, a=a, T=T, ax=ax, w=w, ph=ph, b=not i.startswith(still)):
            t = clamp((f - a) / T)
            k = 1 + .045 * math.sin(math.pi * clamp(t / .30)) if t < .30 else 1.             # a small gather outward first
            k *= 1 - (0 if t < .16 else EASE['io3']((t - .16) / .84))
            bob = V((0, 0, .007 * math.sin(f * .12 + ph))) * min(1, k)
            return o0 + ex * k + bob * min(1, ex.length) + (V((0, 0, land(f))) if b else V()), spin(ax, w * .35 * math.sin(math.pi * clamp(t)))
        st.move(o, lambda f, fn=fn: fn(clock(f)))
    for k, o in st.lift.items():
        sgn = 1 if k.endswith('_r') else -1
        o.driver_remove('location', 1)
        o.rotation_mode = 'QUATERNION'
        st.move(o, lambda f, g=sgn: (V((0, g * 1.55, 0)), I))                                # columns stand aside: a clear view of the van


def shot_home(st):
    """The van comes together, lands, settles, and is whole."""
    end = 84
    scatter(st)

    def cam(f):
        t = seg(f, 4, 72, 'io3')
        at = lerp(V((-5.15, -4.05, 2.05)), V((-4.75, -2.75, 1.22)), t) + V((.10, .05, 0)) * (f / end)
        to = lerp(V((1.35, 0, 1.62)), V((1.05, 0, .76)), t)
        return dict(at=at, to=to, focus=lerp(V((-.4, -.8, 1.2)), V((-.55, -.75, .75)), t), lens=lerp(19.5, 39, t), stop=lerp(9, 5, t), shake=.004)
    st.camera(cam)
    scene.photo(st.sc, lamps=.17, sky=.9, key=470, rim=340, fill=14, exposure=.25)
    scene.skip(st.sc, 'rim', 'garage')
    return end


def shot_apart(st):
    """The whole van lets go, in service order, and hangs in the air."""
    end = 92
    scatter(st, lambda f: 74 - 74 * EASE['io'](clamp((f + 2) / 76)) - .25 * max(0, f - 74))

    def cam(f):
        t = seg(f, 2, 84, 'io3')
        at = lerp(V((-4.35, 3.05, 1.10)), V((-4.95, 4.10, 2.35)), t) + V((-.05, .08, .02)) * (f / end)
        to = lerp(V((1.00, 0, .72)), V((1.35, 0, 1.50)), t)
        return dict(at=at, to=to, focus=lerp(V((-.55, .75, .75)), V((-.3, .8, 1.2)), t), lens=lerp(38, 20, t), stop=lerp(5, 9, t), shake=.004)
    st.camera(cam)
    scene.photo(st.sc, lamps=.17, sky=.9, key=470, rim=340, fill=14, exposure=.25, side=1)
    scene.skip(st.sc, 'rim', 'garage')                                                      # otherwise it burns out the floor under the open van
    return end


SHOTS = {'wheel': (shot_wheel, 144, (11, 36, 70, 87, 101, 112, 127, 141)), 'coil': (shot_coil, 98, (4, 23, 45, 63, 80, 96)), 'crane': (shot_crane, 78, (1, 10, 18, 30, 46, 60, 76)),
         'timing': (shot_timing, 92, (3, 20, 34, 44, 60, 70, 79, 88)), 'apart': (shot_apart, 92, (2, 24, 40, 52, 64, 88)),
         'short': (shot_short, 140, (4, 14, 26, 38, 54, 63, 70, 78, 90, 100, 116, 134)), 'long': (shot_long, 88, (4, 12, 20, 27, 36, 46, 58, 70, 84)),
         'front': (shot_front, 118, (4, 14, 24, 36, 46, 56, 66, 78, 90, 98, 106, 116)), 'dress': (shot_dress, 104, (4, 14, 24, 32, 42, 52, 62, 72, 88, 102)),
         'hub': (shot_hub, 78, (3, 12, 24, 36, 46, 55, 66, 76)), 'torque': (shot_torque, 118, (4, 18, 30, 44, 60, 68, 78, 90, 104, 116)), 'home': (shot_home, 84, (1, 16, 28, 40, 52, 82))}
CLIPS = {'teardown': ('wheel', 'coil', 'crane', 'timing', 'apart'), 'assembly': ('short', 'long', 'front', 'dress', 'hub', 'torque', 'home')}


def slack_keys(a, b):
    F = list(range(a - 1, b + 2))
    for k, fn in SLACK.values():
        for f in F:
            k.value = max(0., min(1.2, fn(f)))
            k.keyframe_insert('value', frame=f)


def sheet(files, out, cols, w=480):
    """Contact sheet, drawn with Blender's own image reader so nothing else is needed."""
    ims = []
    for f in files:
        im = bpy.data.images.load(str(f))
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a)
        ims.append(a.reshape(im.size[1], im.size[0], 4)[::-1])
        bpy.data.images.remove(im)
    h, w = ims[0].shape[:2]
    rows = math.ceil(len(ims) / cols)
    S = np.zeros((rows * (h + 6) + 6, cols * (w + 6) + 6, 4), np.float32)
    S[..., 3] = 1
    for i, a in enumerate(ims):
        y, x = 6 + (i // cols) * (h + 6), 6 + (i % cols) * (w + 6)
        S[y:y + h, x:x + w] = a[:h, :w]
    o = bpy.data.images.new('sheet', S.shape[1], S.shape[0])
    o.pixels.foreach_set(S[::-1].ravel())
    o.filepath_raw, o.file_format = str(out), 'PNG'
    o.save()


GRADE = ('atadenoise=0a=.03:0b=.05:1a=.03:1b=.05:2a=.03:2b=.05:s=5,'                         # average only what stands still, which takes out the last shimmer
         'scale=1920:-2:flags=lanczos:out_color_matrix=bt709,unsharp=5:5:.45:3:3:0,eq=contrast=1.04:saturation=1.05,vignette=PI/9,noise=c0s=5:c0f=t+u')


def encode(folder, out, order, crf=17):
    """Cut the shots together. Each shot is filtered on its own so nothing bleeds across a cut."""
    import shutil, subprocess
    clips = []
    for k in order:
        if (folder / f'{k}_0000.png').exists():
            c = folder / f'{k}.mp4'
            subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(folder / f'{k}_%04d.png'), '-vf', GRADE + ',format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', str(c)], check=True)
            clips.append(c)
    lst = folder / 'cut.txt'
    lst.write_text(''.join(f"file '{c}'\n" for c in clips))
    subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shot', choices=list(SHOTS), action='append')
    ap.add_argument('--frames', default=None, help='a-b, or a list like 3,40,71')
    ap.add_argument('--res', default=None)
    ap.add_argument('--spp', type=int, default=None)
    ap.add_argument('--out', default=None)
    ap.add_argument('--board', action='store_true')
    ap.add_argument('--fast', action='store_true', help='skip the ray-traced edge rounding and corner dirt')
    ap.add_argument('--blend', default=None)
    ap.add_argument('--encode', default=None, help='join the frames already in --out into this mp4')
    ap.add_argument('--clip', choices=list(CLIPS), default=None, help='all shots of one clip')
    ap.add_argument('--threads', type=int, default=0)
    a = ap.parse_args()
    names = a.shot or (CLIPS[a.clip] if a.clip else list(SHOTS))
    out = Path(a.out or scene.ROOT / 'kling' / 'film')
    out.mkdir(parents=True, exist_ok=True)
    if a.encode:
        return encode(out.resolve(), Path(a.encode).resolve(), names)
    res = tuple(map(int, (a.res or ('576x242' if a.board else '1152x484')).split('x')))
    done = []
    for name in names:
        fn, n, marks = SHOTS[name]
        SLACK.clear()
        st = Stage(res, a.spp or 6, detail=not a.fast)
        if a.threads:
            st.sc.render.threads_mode, st.sc.render.threads = 'FIXED', a.threads
        st.ctrl.update_tag()
        fn(st)
        if a.frames:
            fr = [int(x) for x in a.frames.split(',')] if ',' in a.frames or '-' not in a.frames else list(range(int(a.frames.split('-')[0]), int(a.frames.split('-')[1]) + 1))
        else:
            fr = marks if a.board else range(n)
        st.bake(min(fr), max(fr))
        slack_keys(min(fr), max(fr))
        if a.blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.blend).resolve()), compress=True)
            continue
        for f in fr:
            p = out / f'{name}_{f:04d}.png'
            if a.board or not p.exists():
                st.shoot(f, p)
            done.append(p)
    if a.board:
        sheet([out / f'{k}_{f:04d}.png' for k in names for f in SHOTS[k][2] if (out / f'{k}_{f:04d}.png').exists()], out / (f'board_{names[0]}.png' if len(names) == 1 else 'board.png'), 4)


if __name__ == '__main__':
    main()
