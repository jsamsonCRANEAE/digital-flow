"""The finished engine in the van. The engine bench (blender/lab) draws every piece of the engine upright round its crankshaft; this module joins them to the parts of the van and
stands them in the engine bay. data/engine/in_van.json says where ("lean_deg", "move") and which pieces make up which part ("parts", "copies").

    python engine_van.py            if the bench or the pose changed: draw the changed pieces again and thin them out for the van, some twenty minutes for all of them (cache/engine_pieces, cache/engine_van.thin)
    python engine_van.py thin       only thin them out again

Importing it registers the parts from cache/engine_van.thin. Screws and holes come without their threads: the bench has those. What cannot be seen even when a part is off the van is left out, and
the rest is thinned; the light still falls on it as on the full shape. Sizes, places and bolts stay the bench's."""
import functools, json, math, pickle, sys
from pathlib import Path
import numpy as np
from registry import *

HERE = Path(__file__).resolve().parent
CACHE = HERE / 'cache'
PIECES, THIN = CACHE / 'engine_pieces', CACHE / 'engine_van.thin'
POSE = json.loads((HERE.parent / 'data' / 'engine' / 'in_van.json').read_text())
BUDGET = 440000                                                                          # triangles for the whole engine

# ---- from the bench to the van --------------------------------------------------------------------------------------
LEAN = math.radians(POSE['lean_deg'])
TURN = rot('y', POSE['lean_deg'])                                                        # the top of the engine leans to the rear
C0 = np.array(POSE['bench_crank'], float)
BACK = C0 - TURN @ C0 + POSE['move']
van = lambda p: np.asarray(p, float) @ TURN.T + BACK                                     # a point of the bench, in the van
way = lambda d: np.asarray(d, float) @ TURN.T                                            # a direction of the bench, in the van
XC, ZC = (float(c) for c in van(C0)[[0, 2]])                                             # the crankshaft's axis
YS = float(POSE['move'][1])                                                              # how far the engine moved along its crankshaft
bank_of = lambda n: 1 if n % 2 else -1                                                   # rear bank 1, front bank -1
UP = way((0, 0, 1))
ALONG = {b: way((b * .5, 0, math.sqrt(3) / 2)) for b in (1, -1)}                          # along the bores of a bank, away from the crank


COAT = {'manifold_lh': lambda q: ['rust', 'heat'], 'radiator_cap': lambda q: ['yellow']}      # what the photo shows in another color than the clean engine on the bench
SCALED = {'manifold_lh': lambda q: q[:, 2] > -.0445}                                    # from here on the second of the two: the flange is gray with scale, the pipes in front of it are tinted by the heat
BARE = set(POSE.get('not_fitted', []))                                                  # on the bench, but not on this van
LIFT = {'sta_terminal_nut': .002, 'alt_terminal_nut': .002}                            # in the van the end of a battery cable lies under these nuts


def pieces():
    """{shape: (points, triangles, finish of each triangle, names of the finishes)} and {piece: shape, assembly, 4x4 for every copy, thread}, in the bench's own coordinates"""
    S, W = {}, {}
    for f in sorted(PIECES.glob('*.pkl')):
        _, s, w = pickle.loads(f.read_bytes())
        S.update(s), W.update(w)
    W = {i: w for i, w in W.items() if i not in BARE}
    for i, m in COAT.items():
        p, t, f, _ = S[W[i]['shape']]
        S[W[i]['shape']] = (p, t, SCALED[i](np.asarray(p)[np.asarray(t)].mean(1)).astype(np.asarray(f).dtype) if i in SCALED else np.zeros_like(f), m(i))
    for i, h in LIFT.items():
        W[i]['at'] = [T @ np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, h], [0, 0, 0, 1]]) for T in W[i]['at']]
    return S, W


def owner(i, n, table=POSE):
    """The van part that copy n of a bench piece belongs to"""
    w = table['copies'].get(i)
    return w[n] if w else next(v for v, L in table['parts'].items() if i in L)


# ---- drawing the pieces ---------------------------------------------------------------------------------------------
def modules():
    """The bench's modules, each with a mark that changes when it or one of the bench files it builds on does"""
    import hashlib, re
    T = {f.stem: f.read_text() for f in sorted((HERE / 'lab').glob('*.py'))}

    def reach(m, seen):
        if m not in seen:
            seen.add(m)
            for q in re.findall(r'^\s*(?:from|import)\s+(\w+)', T[m], re.M):
                if q in T:
                    reach(q, seen)
        return seen
    return {m: hashlib.sha1(''.join(T[q] for q in sorted(reach(m, set()))).encode()).hexdigest()[:12] for m in T if re.search(r'^\s*(?:\w+\.)?L\(|\bL\(', T[m], re.M) and m not in ('kit', 'labtool', 'export', 'films')}


def draw(mod):
    """Every piece of one module of the bench as one closed body, with smooth cylinders where the threads are"""
    sys.path[:0] = [str(HERE / 'lab')]
    import kit

    def plain(d, pitch, z0, z1, n=28, inner=False, minor=None):
        if inner:
            r = (d / 2 + .00005) / math.cos(math.pi / n)                                 # the flats of the many-sided hole keep clear of the screw
            return outline([(0, z0), (r, z0), (r, z1), (0, z1)]).revolve(n)
        r, c = d / 2 - .00002, min(.7 * pitch, (z1 - z0) * .2)
        return outline([(0, z0), (r - c, z0), (r, z0 + c), (r, z1), (0, z1)]).revolve(n)
    kit.thread = plain
    import core
    core.crest = lambda m, d, p: 0.                                                      # there is no thread to turn into step
    import labtool
    from export import finish, fuse, of
    mark = modules()[mod]
    labtool.load({mod})
    S, W = {}, {}
    for i, p in kit.PIECE.items():
        if p['mod'] != mod:
            continue
        if not p['same']:
            t, own = fuse(kit.geo_of(i))
            v, f = arrays(t)
            S[i] = (v, f, of(t, own), [finish(i, m) for _, m in kit.geo_of(i)])
        a = kit.ASM[p['asm']]
        W[i] = dict(shape=p['same'] or i, asm=p['asm'], thread=p['thread'], src=p['src'],
                    at=[pl @ (a['lean'][k] if p['lean'] and a['lean'] else np.eye(4)) @ T for k, pl in enumerate(a['places']) for T in p['at']])
    if mod == 'exhaust':                                                                 # the faces the van's front pipe is bolted to, see outlet()
        E = sys.modules['exhaust']
        for i, T, b in ('cone_rh', E.TFR, 1), ('cone_lh', E.TFL, -1):
            T = np.linalg.inv(kit.PIECE[i]['at'][0]) @ E.EXFR[b] @ T
            q = (S[i][0] - T[:3, 3]) @ T[:3, :3]
            W[i]['face'] = T @ E.xf((0, 0, .0100)), float(q[(q[:, 2] > .001) & (q[:, 2] < .009), 0].max()) - .0138      # flange 10 mm thick, its ends 13.8 mm round the bolts
    PIECES.mkdir(parents=True, exist_ok=True)
    (PIECES / f'{mod}.pkl').write_bytes(pickle.dumps((mark, S, W)))
    print(f'{mod}: {len(W)} pieces, {sum(len(q[1]) for q in S.values()):,} triangles', flush=True)


def drawn():
    """Draw again what changed on the bench since the last time"""
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    old = {f.stem: pickle.loads(f.read_bytes())[0] for f in PIECES.glob('*.pkl')}
    todo = [m for m, k in modules().items() if old.get(m) != k]
    with ThreadPoolExecutor(3) as pool:
        bad = [m for m, r in zip(todo, pool.map(lambda m: subprocess.run([sys.executable, __file__, 'draw', m]).returncode, todo)) if r]
    assert not bad, f'the bench could not be drawn: {bad}'


# ---- what holds each part -------------------------------------------------------------------------------------------
# The bolts and nuts the wrench undoes, one group for each group in the part's line in service.py. The viewer and the films draw these bolts themselves, so they are left out of the part's own
# shape. After ">" the side the heads look to, after "#" the number of the copy, where a group has only some of them.
HOLD = {'engine_cover': 'engine_cover_bolt', 'main_caps': 'main_cap_bolt; side_bolt side_bolt_short >R; side_bolt side_bolt_short >F', 'rear_seal': 'retainer_bolt',
        'oil_pan': 'pan1_bolt; pan1_nut; pan1_bolt_10; pan2_bolt; pan2_nut', 'oil_pickup': 'strainer_nut; strainer_bolt', 'oil_pump': 'oil_pump_bolt_10; oil_pump_bolt_12; oil_pump_bolt_14',
        'crank_sensor': 'crank_sensor_bolt', 'flexplate': 'flex_bolt', 'head_r': 'head_bolt; head_bolt_hex', 'head_f': 'head_bolt_f; head_bolt_hex_f', 'cams_r': 'cap_bolt', 'cams_f': 'cap_bolt_f',
        'cam_valves': 'ocv_bolt >R; ocv_bolt >F; vvt_sensor_bolt >R; vvt_sensor_bolt >F', 'valve_cover_r': 'cover_bolt', 'valve_cover_f': 'cover_bolt', 'cam_pulley_r': 'cam_pulley_bolt', 'cam_pulley_f': 'cam_pulley_bolt',
        'idler': 'idler_2_bolt', 'tensioner': 'tensioner_bolt tensioner_bolt_long; idler_1_pivot', 'water_pump': 'pump_bolt; pump_nut', 'timing_cover_i': 'timing_cover_3_bolt; idler_bracket_bolt', 'crank_sprocket': 'belt_plate_bolt',
        'timing_cover_u': 'timing_cover_2_bolt', 'timing_cover_l': 'timing_cover_1_bolt', 'crank_pulley': 'crank_pulley_bolt', 'alternator': 'br_gen_bolt_a; br_gen_bolt_b',
        'bracket_alt': 'br_gen_1_nut; br_bar_nut; br_bar_bolt_b; br_bar_bolt_c; br_comp_bolt', 'ac_compressor': 'br_comp_stud_bolt; br_comp_low_bolt; br_link_bolt; br_link_nut',
        'ps_pump': 'br_pump_bolt_a; br_pump_bolt_b', 'bracket_ps': 'br_pump_bracket_bolt; br_pump_bracket_bolt_low; br_mount_lower_bolt_c', 'belt_alt': '', 'plenum': 'plenum_bolt; plenum_nut; stay_bolt#0; stay_bolt#1; hanger_1_bolt#0; hanger_1_bolt#1',
        'intake_flap': 'acis_nut', 'throttle_body': 'throttle_bolt throttle_bolt_short; throttle_nut', 'intake_lower': 'intake_bolt_long intake_bolt_short; intake_nut', 'fuel_rail': 'rail_bolt >R; rail_bolt >F; fuel_pipe_bolt',
        'exhaust_manifold_r': 'manifold_nut', 'exhaust_manifold_f': 'manifold_nut; stay_nut; stay_bolt_ex', 
        'mount_upper': 'br_gen_2_nut; br_mount_upper_nut; br_mount_upper_bolt', 'dipstick': 'guide_bolt', 'thermostat': 'water_inlet_nut; inlet_pipe_bolt', 'inlet_housing': 'inlet_housing_bolt; inlet_housing_nut',
        'water_outlet': 'water_outlet_bolt water_outlet_bolt_long; water_outlet_nut', **{f'coil_{i}': 'coil_bolt' for i in range(1, 7)}, **{f'rod_{i}': 'rod_bolt' if i % 2 else 'rod_bolt_f' for i in range(1, 7)}}
HOLD['belt_alt'] = 'br_screw'                                                            # belongs to the bracket and stays in it; turning it slackens the belt
for v_, g_ in dict(alternator='@alternator', ac_compressor='@compressor', starter='@starter; @starter_ear', oil_filter='@oil_filter', ps_pump='@ps_switch', cam_valves='@oil_valve >R; @oil_valve >F; @cam_sensor >R; @cam_sensor >F', crank_sensor='@crank_sensor', knock_sensors='@knock >R; @knock >F; @knock_hex >R; @knock_hex >F',
                   af_sensors='@af_sensor >R; @af_sensor >F; @af_hex >R; @af_hex >F', intake_flap='@flap_valve', throttle_body='@throttle_sensor; @idle_valve', injectors='@injector >R; @injector >F', water_outlet='@temp_sensor', oil_pan='', **{f'coil_{i}': '@coil' for i in range(1, 7)}).items():
    HOLD[v_] = '; '.join(filter(None, [HOLD.get(v_, ''), g_]))
SIDE = {'R': (1, 0, 0), 'F': (-1, 0, 0)}
c_, s_ = lambda a: math.cos(math.radians(a)), lambda a: math.sin(math.radians(a))
AC_Z = (407 - 1096) / 7610                                                              # compressor.py's place of its plug along the shaft
# Every electrical socket and terminal of the engine: piece, mouth of its socket, the way a plug leaves it, both in the piece's own frame. bay.py runs the harness to them.
SPOT = {'coil': ('coil_connector', (0, 0, .0221), (0, 0, 1)), 'injector': ('injector_connector', (0, 0, .0222), (0, 0, 1)), 'flap_valve': ('acis_vsv_connector', (0, 0, .0185), (0, 0, 1)), 'throttle_sensor': ('throttle_sensor', (-.0260, -.0120, .0185), (-1, 0, 0)),
        'idle_valve': ('idle_valve', (0, -.0380, .0410), (0, 0, 1)), 'oil_valve': ('ocv_body', (.0390 * c_(50), .0390 * s_(50), .0310), (c_(50), s_(50), 0)), 'cam_sensor': ('vvt_sensor', (-.0020, 0, .0300), (0, 0, 1)), 'temp_sensor': ('temp_sensor', (0, 0, .0268), (0, 0, 1)),
        'crank_sensor': ('crank_sensor', (.0010, -.0020, .0470), (0, 0, 1)), 'knock': ('knock_sensor', (.0270, 0, .0190), (1, 0, 0)), 'oil_switch': ('oil_pressure_switch', (0, 0, .0305), (0, 0, 1)), 'ps_switch': ('ps_switch', (0, 0, None), (0, 0, 1)),
        'af_sensor': ('af_lead', (0, .0690 + .965 * .0180 / .99939, .1243 - .26 * .0180 / .99939), (0, .965, -.26)), 'alternator': ('alt_regulator', (.0735 * c_(80), .0735 * s_(80), -.0015), (c_(80), s_(80), 0)), 'compressor': ('ac_harness', (.0690, -.0040, AC_Z), (0, 1, 0)),
        'starter': ('sta_terminal_block', (-.0270, -.0378, .1194), (0, 0, 1)), 'charge': ('alt_terminal_nut', (0, 0, 0), (0, 0, 1)), 'battery': ('sta_terminal_nut', (0, 0, 0), (0, 0, 1)),
        # and three places for a wrench on something that is not a bolt of its own, with the ears of the starter
        'oil_filter': ('oil_filter', (0, 0, None), (0, 0, 1)), 'knock_hex': ('knock_sensor', (0, 0, .0018), (0, 0, 1)), 'af_hex': ('af_shell', (0, 0, .0060), (0, 0, 1)), 'starter_ear': ('sta_housing', [(.06378, .02085, .0124), (-.04940, -.02463, .0124)], (0, 0, 1))}


def spots(name, at, tops={}):
    """Place and direction in the van of every copy of a socket; at: {piece: 4x4 of each copy, in the van}, tops: {piece: how high it stands}"""
    i, p, d = SPOT[name]
    return [(T[:3, :3] @ np.array([tops[i] if c is None else c for c in q], float) + T[:3, 3], T[:3, :3] @ np.array(d, float) / np.linalg.norm(d)) for T in at[i] for q in (p if isinstance(p, list) else [p])]


def holds(v, W, at_, tops):
    """What holds part v: the bolts and nuts [[(piece, copy)]] of each group, where their heads sit, and which way each group points. A group with @ is a plug: nothing is left out for it."""
    out, at, d = [], [], []
    for g in filter(None, HOLD.get(v, '').split('; ')):
        names, _, side = g.partition(' >')
        if g[0] == '@':
            i = SPOT[names[1:]][0]
            q = spots(names[1:], at_, tops)
            q = [x for n, x in enumerate(q) if owner(i, n * len(W[i]['at']) // len(q)) == v]
            if side and len(q) > 1:                                                      # the rear bank first
                q = sorted(q, key=lambda x: x[0] @ SIDE[side])[len(q) // 2:]
            assert q, f'{v}: no {g}'
            out.append([]), at.append([p for p, _ in q]), d.append(np.mean([e for _, e in q], 0))
            assert min(e @ d[-1] for _, e in q) > .97, f'{v}: {g} points {np.round([e for _, e in q], 2).tolist()}'
            continue
        L_ = [(i, n) for q in names.split() for i, _, c in [q.partition('#')] for n, T in enumerate(W[i]['at']) if (owner(i, n) == v or v == 'belt_alt') and c in ('', str(n)) and (not side or T[:3, 2] @ SIDE[side] > .2)]
        assert L_, f'{v}: no {g}'
        z = np.array([W[i]['at'][n][:3, 2] for i, n in L_])
        assert (z @ z[0] > .97).all(), f'{v}: {g} points {np.round(z, 2).tolist()}'
        out.append(L_), at.append([van(W[i]['at'][n][:3, 3]) for i, n in L_]), d.append(way(z.mean(0) / np.linalg.norm(z.mean(0))))
    return out, at, d


# ---- thinning -------------------------------------------------------------------------------------------------------
FINER = {'piston': .5, 'crankshaft': .5, 'liner': .4, 'timing_belt': .6, 'engine_cover': .6, 'cover_lh': .7, 'plenum': .7, 'cam_pulley_lh': .7, 'cam_pulley_rh': .7, 'crank_pulley': .7}      # steps for these, times the usual one
RATIO = (1, .8, .65, .5, .4, .32, .25, .2, .16, .125, .1, .08, .063, .05, .04, .03, .022, .016)


def decimate(v, f, k, ratio, fixed=None):
    """Blender's collapse. fixed: points that stay as they are (their share of the triangles is not counted in `ratio`)."""
    import bpy
    me = bpy.data.meshes.new('d')
    me.from_pydata((v * 1000).tolist(), [], f.tolist())
    for i in range(int(k.max()) + 1):
        me.materials.append(bpy.data.materials.get(f'k{i}') or bpy.data.materials.new(f'k{i}'))
    me.polygons.foreach_set('material_index', k.astype('i4'))
    ob = bpy.data.objects.new('d', me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio, m.use_collapse_triangulate = ratio, True
    if fixed is not None:
        g = ob.vertex_groups.new(name='w')
        g.add(np.flatnonzero(~fixed).tolist(), 1., 'REPLACE')
        m.vertex_group, m.vertex_group_factor = 'w', 1000
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q = e.to_mesh()
    q.calc_loop_triangles()
    V_, F_, K_ = np.empty(len(q.vertices) * 3, 'f4'), np.empty(len(q.loop_triangles) * 3, 'i4'), np.empty(len(q.loop_triangles), 'i4')
    q.vertices.foreach_get('co', V_), q.loop_triangles.foreach_get('vertices', F_), q.loop_triangles.foreach_get('material_index', K_)
    e.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return V_.reshape(-1, 3).astype(float) / 1000, F_.reshape(-1, 3).astype(int), K_


def outside(v, f, k):
    """The shape without the closed hollows inside it, which nobody can see"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, c = connected_components(coo_matrix((np.ones(len(f) * 2), (f[:, :2].ravel(), f[:, 1:].ravel())), (len(v), len(v))), False)
    vol = np.bincount(c[f[:, 0]], np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])), c.max() + 1)
    on = vol[c[f[:, 0]]] > 0
    u, g = np.unique(f[on], return_inverse=True)
    return v[u], g.reshape(-1, 3), k[on]


def lighter(job):
    """One shape in steps no larger than asked for: {step in mm: (points, triangles, finish of each)}. Nearly all points (97.5 %) of the thin shape lie that close to the full one and the other way round."""
    import bpy
    from mathutils.bvhtree import BVHTree
    i, v, f, k, steps = job
    v, f, k = outside(v, f, k)
    size = float(np.linalg.norm(np.ptp(v, axis=0)))
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    ar = np.linalg.norm(np.cross(e1, e2), axis=1)
    thick = 2 * abs(np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) / 6) / (ar.sum() / 2)
    rng = np.random.default_rng(0)

    def dots(v, f, n=2500):
        a, b, c = (v[f[:, q]] * 1000 for q in range(3))
        w = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        j, r = rng.choice(len(f), n, p=w / w.sum()), rng.random((n, 2))
        s = r.sum(1) > 1
        r[s] = 1 - r[s]
        return a[j] + r[:, :1] * (b[j] - a[j]) + r[:, 1:] * (c[j] - a[j])
    tree = lambda v, f: BVHTree.FromPolygons((v * 1000).tolist(), f.tolist())
    full, on = tree(v, f), dots(v, f)
    lim = lambda t: min(t * float(np.clip((size / .1) ** .3, .65, 1.3)) * FINER.get(i, 1), thick * 500)
    found = [(0., v, f, k)]
    for r in RATIO[1:]:
        if len(f) * r < 12:
            break
        V_, F_, K_ = decimate(v, f, k, r)
        try:
            if len(F_) < 9 or solid(V_, F_).volume() <= 0:
                continue
        except ValueError:
            continue
        far = tree(V_, F_)
        d = np.array([far.find_nearest(p)[3] for p in on.tolist()] + [full.find_nearest(p)[3] for p in np.vstack([dots(V_, F_), V_ * 1000])[:6000].tolist()])
        found.append((max(np.quantile(d, .975), np.quantile(d, .996) / 3, d.max() / 12), V_, F_, K_))
        if found[-1][0] > lim(max(steps)) * 1.5:
            break
    return i, {t: min((q[1:] for q in found if q[0] <= lim(t)), key=lambda q: len(q[1])) for t in steps}


def remembered(job):
    """lighter(), kept in cache/engine_pieces/thin until the shape or the rules change"""
    import hashlib, inspect
    i, v, f, k, steps = job
    key = hashlib.sha1(v.tobytes() + f.tobytes() + k.tobytes() + repr((steps, FINER.get(i), RATIO)).encode() + (inspect.getsource(outside) + inspect.getsource(lighter) + inspect.getsource(decimate)).encode()).hexdigest()
    q = PIECES / 'thin' / f'{i}.pkl'
    if q.exists():
        old = pickle.loads(q.read_bytes())
        if old[0] == key:
            return i, old[1]
    q.parent.mkdir(parents=True, exist_ok=True)
    out = lighter(job)[1]
    q.write_bytes(pickle.dumps((key, out)))
    return i, out


def daylight(job):
    """Which triangles of a part can be seen while it floats on its own: from seven spots on each, in 50 directions"""
    import bpy
    from mathutils.bvhtree import BVHTree
    v, f = job[1] * 1000, job[2]
    g = np.arange(24) + .5
    a, b = np.arccos(1 - g / 12), np.pi * (1 + 5 ** .5) * g
    D = np.vstack([[(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], np.c_[np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)]])
    D /= np.linalg.norm(D, axis=1)[:, None]
    tree = BVHTree.FromPolygons(v.tolist(), f.tolist())
    t = v[f]
    m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-15)[:, None]
    P_ = np.stack([t.mean(1)] + [t.mean(1) * .1 + (t[:, q] * (1 - e) + t[:, (q + 1) % 3] * e) * .9 for q in range(3) for e in (0, .5)], 1) + m[:, None] * .006
    on, C = np.zeros(len(f), bool), m @ D.T
    for i in range(len(f)):
        go = [tuple(D[j]) for j in np.argsort(-C[i]) if C[i, j] > .08]
        on[i] = any(tree.ray_cast(tuple(q), d)[0] is None for q in P_[i] for d in go)
    return job[0], on


def key():
    """Changes when the bench, the pose, the table or this file does"""
    import hashlib
    return hashlib.sha1((json.dumps([modules(), POSE], sort_keys=True) + Path(__file__).read_text()).encode()).hexdigest()


def thin():
    """Write cache/engine_van.thin: {part: closed bodies [(points, triangles, finish)], meshes for the screen [(points, triangles, normals, finish)], seats, ways}"""
    from concurrent.futures import ProcessPoolExecutor
    from multiprocessing import get_context
    S, W = pieces()
    left = set(POSE['parts']) and {i for L_ in POSE['parts'].values() for i in L_} ^ set(W)
    assert not left, f'the table "parts" and the bench do not agree: {sorted(left)}'
    left = {i for i, L_ in POSE['copies'].items() if len(L_) != len(W.get(i, {'at': ()})['at'])}
    assert not left, f'the table "copies" and the bench do not agree: {sorted(left)}'
    M_ = np.eye(4)
    M_[:3, :3], M_[:3, 3] = TURN, BACK
    at_ = {i: [M_ @ T for T in w['at']] for i, w in W.items()}
    tops = {i: float(S[W[i]['shape']][0][:, 2].max()) for i in ('ps_switch', 'oil_filter')}
    held = {v: holds(v, W, at_, tops) for v in POSE['parts']}
    off = {q for v, (g, _, _) in held.items() if v != 'belt_alt' for L_ in g for q in L_}
    want = {}
    for i, w in W.items():
        for n, T in enumerate(w['at']):
            if (i, n) not in off:
                want.setdefault(owner(i, n), []).append((w['shape'], T))
    steps = [float(x) for x in np.geomspace(.03, .6, 14)]
    big = sorted({i for L_ in want.values() for i, _ in L_}, key=lambda i: -len(S[i][1]))
    with ProcessPoolExecutor(3, get_context('spawn')) as pool:
        lean = dict(pool.map(remembered, [(i, *S[i][:3], steps) for i in big]))
        print('triangles by step in mm:', {round(t, 3): sum(len(lean[i][t][1]) for L_ in want.values() for i, _ in L_) for t in steps}, flush=True)
        last, more = len(steps) - 1, {v: [0] * len(L_) for v, L_ in want.items()}        # more: how many steps coarser than the rest
        pick = lambda v, j, i, n: lean[i][steps[min(n + more[v][j], last)]]
        guess = lambda n: sum(share[v][j] * len(pick(v, j, i, n)[1]) for v, L_ in want.items() for j, (i, _) in enumerate(L_))

        def light(n):
            """Which triangles of every part see daylight, by piece, at step n"""
            jobs, cut = [], {}
            for v, L_ in want.items():
                o, V_, F_ = 0, [], []
                for j, (i, T) in enumerate(L_):
                    p, f, _ = pick(v, j, i, n)
                    V_.append(p @ T[:3, :3].T + T[:3, 3]), F_.append(f + o)
                    o += len(p)
                jobs.append((v, np.vstack(V_), np.vstack(F_)))
                cut[v] = np.cumsum([len(f) for f in F_])[:-1]
            seen = {v: np.split(q, cut[v]) for v, q in pool.map(daylight, sorted(jobs, key=lambda j: -len(j[2])))}
            m = sum(int(q.sum()) for L_ in seen.values() for q in L_)
            print(f'step {steps[n]:.3f} mm: {m:,} triangles see daylight', flush=True)
            return m, seen
        n, (m, seen) = last, light(last)
        share = {v: [q.mean() for q in L_] for v, L_ in seen.items()}                    # about the same share is hidden at every step
        (PIECES / 'thin' / '_share').write_bytes(pickle.dumps((steps, {v: [(i, q, len(pick(v, j, i, last)[1])) for j, ((i, _), q) in enumerate(zip(want[v], L_))] for v, L_ in share.items()})))
        more = {v: [4 if q < .1 else 2 if q < .35 else 0 for q in L_] for v, L_ in share.items()}      # what hardly shows may be coarser
        for g in [g for g in range(last) if guess(g) <= BUDGET]:
            m, seen = light(g)
            n = g
            if m <= BUDGET:
                break
        assert m <= BUDGET, 'the budget is too small'
        soft = dict(pool.map(shade, [((i, t), S[i][:2], lean[i][t][:2]) for i, t in {(i, steps[min(n + more[v][j], last)]) for v, L_ in want.items() for j, (i, _) in enumerate(L_)}]))
    out = {}
    for v, L_ in want.items():
        body, skin = [], {}
        for j_, (i, T) in enumerate(L_):
            (p, f, k), mats, R, on = pick(v, j_, i, n), S[i][3], TURN @ T[:3, :3], seen[v][j_]
            t, q = steps[min(n + more[v][j_], last)], van(p @ T[:3, :3].T + T[:3, 3])
            body.append((q.astype('f4'), f.astype('i4'), mats[int(np.bincount(k).argmax())]))
            for c in np.unique(k[on]):
                j = on & (k == c)
                u, g = np.unique(f[j], return_inverse=True)
                skin.setdefault(mats[c], []).append((q[u], g.reshape(-1, 3), soft[i, t][j] @ R.T))
        mesh = []
        for m, X in skin.items():
            o = np.cumsum([0] + [len(x[0]) for x in X])
            mesh.append((np.vstack([x[0] for x in X]).astype('f4'), np.vstack([x[1] + a for x, a in zip(X, o)]).astype('i4'), np.vstack([x[2] for x in X]).astype('f4'), m))
        out[v] = dict(body=body, mesh=mesh, seats=dict(enumerate(held[v][1])), ways={n: tuple(map(float, d)) for n, d in enumerate(held[v][2])}, bolts=held[v][0])
    THIN.write_bytes(pickle.dumps(dict(key=key(), step=steps[n], parts=out, at=at_, tops=tops, faces={i: w['face'] for i, w in W.items() if 'face' in w})))
    print(f"{len(out)} parts, {sum(len(q[1]) for p in out.values() for q in p['mesh']):,} triangles, within about {steps[n]:.2f} mm of the bench")


def shade(job):
    """Which way each corner of the thin shape faces, read off the full one"""
    sys.path[:0] = [str(HERE / 'lab')]
    import bpy
    import export
    export.arrays = lambda q: q
    return job[0], export.shading(job[2], job[1])


# ---- the parts of the van -------------------------------------------------------------------------------------------
# id: name, system, how sure its shape is, where it floats when the engine is taken apart (along the leaning engine), what it does, what its shape rests on
PART = {
    'engine_cover': ('Engine cover', 'Engine', 'pho', (0.0, 0.0, 1.44), 'Trim over the front bank and the valley between the banks. It quiets the injectors and hides the wiring.',
        'Outline, ribs, badge and lettering traced from the photo. It slopes with the front bank.'),
    'oil_cap': ('Oil filler cap', 'Engine', 'est', (0.0, -0.1, 1.62), 'Fresh oil goes in here: 4.7 liters with a filter change, 5W-30, per the owner’s manual.',
        'Thread and sizes are by eye.'),
    'block': ('Engine block', 'Engine', 'pub', (0.0, 0.0, 0.0), 'Holds six cylinders in two banks at 60 degrees, and the crankshaft in four main bearings.',
        'Bank angle, bore spacing, bank offset and main bearing bores are Toyota’s. The casting and nearly all its holes are traced from Toyota’s views of all six sides, good to about 1 mm (RM917E 14-61, 14-62). The four main bearing caps are a part of their own here because they stay still while the crankshaft turns.'),
    'main_caps': ('Main bearing caps', 'Engine', 'pub', (0, 0, -0.16), 'Four caps that hold the crankshaft in the block, each with four bolts from below and one from either side.',
        'The 66.0 mm bore, the bolts and the tightening come from Toyota (RM917E); height and material are by eye.'),
    'crankshaft': ('Crankshaft', 'Engine', 'pub', (0.0, 0.0, -0.3), 'Turns the pistons’ up-and-down motion into rotation. Throw radius is half the published 83 mm stroke.',
        'Journals (61.0 mm), crankpins (53.0 mm), stroke, bore spacing and bank offset are Toyota’s; lengths, webs and weights are scaled from its side view, good to about 1 mm (RM917E). Crankpin angles calculated from the 1-2-3-4-5-6 firing order.'),
    'rear_seal': ('Rear crankshaft seal', 'Engine', 'der', (0, -0.1, -0.02), 'Plate with a rubber lip that keeps the oil in where the crankshaft leaves the block.',
        'Scaled from Toyota’s drawings with two sections.'),
    'knock_sensors': ('Knock sensors', 'Electrical', 'est', (0, 0, 0.42), 'Listen for the ringing of fuel that burns too early, so the computer can delay the spark.',
        'Two in the V, one for each bank, as Toyota shows. The type is the Camry’s; the Sienna’s is not confirmed.'),
    'oil_pan': ('Oil pan', 'Engine', 'der', (0.0, 0.0, -0.52), 'Reservoir for the engine oil, with the drain plug at its low point.',
        'Two pieces, as in Toyota’s drawing: an aluminum upper pan and a small steel lower pan. Outline and bolts are scaled from its views from above; height and walls of the upper pan are by eye.'),
    'oil_pickup': ('Oil pickup and strainer', 'Engine', 'est', (0.1, 0.0, -0.42), 'Draws oil from the pan through a mesh screen.',
        'Flange, tube, bell and strap follow Toyota; place and tilt are measured in its sections of the 3.3 liter sister engine, good to about 4 mm. It hangs clear of the crankshaft and rods through a full turn.'),
    'oil_pump': ('Oil pump', 'Engine', 'der', (0.0, 0.16, -0.12), 'Driven straight off the crankshaft; pushes oil to every bearing.',
        'Nine bolts, two rotors behind a ten-screw cover and a relief valve plug. Outline and holes are traced from Toyota’s views from behind and from the front, good to about 1 mm. Depths and ribs are by eye.'),
    'crank_sensor': ('Crankshaft position sensor', 'Electrical', 'est', (0, 0.3, -0.16), 'Sends one pulse for every tooth of the wheel on the timing sprocket.',
        'Pick-up coil type with one ear, as Toyota shows. Size and exact place are by eye.'),
    'oil_filter': ('Oil filter', 'Engine', 'est', (-0.32, 0.0, -0.14), 'Spin-on filter. Replaced at every oil change.',
        'Its place on the block is traced from Toyota’s side view, and the photo shows something blue there. Size of the can by eye.'),
    'flexplate': ('Flex plate and ring gear', 'Engine', 'est', (0.0, -0.16, 0.0), 'Bolts the crankshaft to the torque converter. The starter engages its rim.',
        'Eight crank bolts with a spacer on each side, six large round holes and six converter bolts between them, placed as in Toyota’s drawing (RM915E 14-154). The 122 teeth are worked out from the starter pinion and from Toyota’s square view of the gearbox’s bell (A541E book 40-14), not printed anywhere.'),
    'gasket_r': ('Head gasket, rear bank', 'Engine', 'der', (0.155, 0.0, 0.269), 'Seals combustion pressure, oil and coolant from each other.',
        'Outline and openings are traced from Toyota’s drawing. The thickness of 1.0 mm is by eye.'),
    'gasket_f': ('Head gasket, front bank', 'Engine', 'der', (-0.155, 0.0, 0.269), 'Seals combustion pressure, oil and coolant from each other.',
        'Outline and openings are traced from Toyota’s drawing. The thickness of 1.0 mm is by eye.'),
    'head_r': ('Cylinder head, rear bank', 'Engine', 'pub', (0.21, 0.0, 0.364), 'Contains the combustion chambers, ports and 12 valves for this bank.',
        'Spark plug spacing, lifter bores and the angle between the valves are Toyota’s. Outline, chambers, bearings and bolt holes are traced from its views, good to about 1 mm (RM917E). The rear end comes from the 3.3 liter sister engine.'),
    'head_f': ('Cylinder head, front bank', 'Engine', 'pub', (-0.21, 0.0, 0.364), 'Contains the combustion chambers, ports and 12 valves for this bank.',
        'Spark plug spacing, lifter bores and the angle between the valves are Toyota’s. Outline, chambers, bearings and bolt holes are traced from its views, good to about 1 mm (RM917E). The rear end comes from the 3.3 liter sister engine.'),
    'valves_r': ('Valves and springs, rear bank', 'Engine', 'pub', (0.3, 0.0, 0.52), 'Two intake and two exhaust valves per cylinder let the engine breathe.',
        'Lengths, stems, tappets and installed spring height are Toyota’s service sizes (RM917E); head diameters come from parts catalogs. Drawn with cylinder 1 at the top of its compression stroke, so two cylinders have a pair of valves open.'),
    'valves_f': ('Valves and springs, front bank', 'Engine', 'pub', (-0.3, 0.0, 0.52), 'Two intake and two exhaust valves per cylinder let the engine breathe.',
        'Lengths, stems, tappets and installed spring height are Toyota’s service sizes (RM917E); head diameters come from parts catalogs. Drawn with cylinder 1 at the top of its compression stroke, so two cylinders have a pair of valves open.'),
    'cams_r': ('Camshafts, rear bank', 'Engine', 'pub', (0.37, 0.0, 0.641), 'Two shafts per bank open the valves at half crankshaft speed.',
        'The belt drives the exhaust cam; gears at the transmission end turn the intake cam through the variable timing unit. Journals are Toyota’s service size and lobe height is for the engine without VVT-i (RM917E); this van’s own lobe height was not found. The timing unit follows Toyota’s drawings, its sizes are by eye.'),
    'cams_f': ('Camshafts, front bank', 'Engine', 'pub', (-0.37, 0.0, 0.641), 'Two shafts per bank open the valves at half crankshaft speed.',
        'The belt drives the exhaust cam; gears at the transmission end turn the intake cam through the variable timing unit. Journals are Toyota’s service size and lobe height is for the engine without VVT-i (RM917E); this van’s own lobe height was not found. The timing unit follows Toyota’s drawings, its sizes are by eye.'),
    'cam_valves': ('Variable timing valves and sensors', 'Electrical', 'est', (0, -0.08, 0.86), 'Two solenoid valves steer oil to the timing units on the intake camshafts; two sensors watch where those stand.',
        'Placed as Toyota draws them. Sizes are by eye.'),
    'valve_cover_r': ('Valve cover, rear bank', 'Engine', 'der', (0.46, 0.0, 0.797), 'Keeps oil on the camshafts.',
        'Nine bolts, as Toyota lists, on the rim it draws. The rest is scaled from Toyota’s sections, some of them of the 3.3 liter sister engine (NCF209E EG-49, DR012N EG-2).'),
    'valve_cover_f': ('Valve cover, front bank', 'Engine', 'der', (-0.46, 0.0, 0.797), 'Keeps oil on the camshafts. The oil filler neck is on this one.',
        'Nine bolts, as Toyota lists, on the rim it draws. The rest is scaled from Toyota’s sections, some of them of the 3.3 liter sister engine (NCF209E EG-49, DR012N EG-2).'),
    'cam_pulley_r': ('Camshaft pulley, rear bank', 'Engine', 'der', (0.08, 0.24, 0.08), 'Twice as many teeth as the crank sprocket, so the cams turn at half speed.',
        '48 teeth are counted on Toyota’s drawing and the place is scaled from its timing belt diagram. Five spokes follow RM917E 14-26; hub and width of the spokes are by eye.'),
    'cam_pulley_f': ('Camshaft pulley, front bank', 'Engine', 'der', (-0.08, 0.24, 0.08), 'Twice as many teeth as the crank sprocket, so the cams turn at half speed.',
        '48 teeth are counted on Toyota’s drawing and the place is scaled from its timing belt diagram. Five spokes follow RM917E 14-26; hub and width of the spokes are by eye.'),
    'crank_sprocket': ('Crankshaft timing sprocket', 'Engine', 'der', (0.0, 0.24, -0.04), 'Drives the timing belt. The toothed plate behind it tells the engine computer where the crankshaft is.',
        'With the small belt plate behind it. 24 belt teeth and 34 sensor teeth on 36 places are counted on Toyota’s drawings.'),
    'timing_belt': ('Timing belt', 'Engine', 'pub', (0.0, 0.4, 0.02), 'Toothed rubber belt that keeps the crankshaft and camshafts in step.',
        '211 teeth, 32 mm wide, from parts catalogs; the path is from Toyota’s diagram. Sources disagree on whether valves hit pistons if it breaks. Treat it as a must-not-fail part.'),
    'idler': ('Timing belt idler pulley', 'Engine', 'der', (-0.1, 0.28, -0.02), 'Guides the belt.',
        'The No. 2 idler, between the two cam pulleys. Diameter (63 mm) and place are scaled from Toyota’s timing belt diagram.'),
    'tensioner': ('Timing belt tensioner', 'Engine', 'der', (0.1, 0.28, -0.02), 'Keeps constant tension using a hydraulic plunger that pushes the No. 1 idler against the belt.',
        'The No. 1 idler and its place are scaled from Toyota’s timing belt diagram, the plunger unit from its section (NCF209E EG-57). The arm is by eye.'),
    'water_pump': ('Water pump', 'Cooling', 'est', (0.0, 0.19, 0.1), 'Driven by the back of the timing belt, which is why the two are usually replaced together.',
        'Held by four bolts and two nuts. Outline, ears and bolt places are scaled from Toyota’s views of the pump and of the block, good to about 2 mm. What lies inside is by eye.'),
    'timing_cover_i': ('Inner timing cover', 'Engine', 'der', (0.0, 0.13, 0.1), 'Back plate behind the cam pulleys. It keeps oil and grit off the belt from the engine side.',
        'Toyota’s No. 3 cover, held by six bolts, with openings for both cams and the upper idler. Outline and openings are traced from its front view (RM917E 14-26). The small bracket that carries the upper idler stands behind the cover and comes off right after it, so it is part of this piece here; its shape is by eye.'),
    'timing_cover_u': ('Upper timing cover', 'Engine', 'der', (0.0, 0.56, 0.16), 'Keeps dirt off the belt.',
        'Toyota’s No. 2 cover: outline and five screws as Toyota draws them on the cover behind it. Depth and wall are by eye.'),
    'timing_cover_l': ('Lower timing cover', 'Engine', 'der', (0.0, 0.56, -0.06), 'Sits behind the crankshaft pulley.',
        'Toyota’s No. 1 cover, and behind it the belt guide, a cupped disc that slips off the crankshaft. Its edge follows the wall round the belt on the oil pump (RM1088E 14-23); depth and the timing scale are by eye.'),
    'crank_pulley': ('Crankshaft pulley', 'Engine', 'der', (0.0, 0.74, -0.06), 'Drives the accessory belts and damps crankshaft vibration.',
        'Six outer grooves for the alternator and air conditioning belt, four inner ones for the power steering belt. A rubber ring between hub and rim soaks up vibration. Scaled from Toyota’s section by the spacing of its ribs, good to about 1 mm (NCF209E EG-53).'),
    'alternator': ('Alternator', 'Electrical', 'der', (-0.5, 0.22, 0.16), 'Charges the battery and runs the electrics while the engine turns.',
        'Frames, slots, ears and pulley are scaled from Toyota’s drawings (RM917E). Walls and corners are by eye.'),
    'bracket_alt': ('Alternator and compressor brackets', 'Engine', 'est', (-0.3, 0.12, -0.02), 'Hold the alternator and the A/C compressor on the block. A long screw in the slotted bar tightens their belt.',
        'Bolts as Toyota draws them (RM915E 14-155, 17-10); shapes by eye.'),
    'ac_compressor': ('A/C compressor', 'Cooling', 'est', (-0.46, 0.2, -0.14), 'Pumps refrigerant for the air conditioning. Its clutch cycles on and off.',
        'Bolted sections, lugs, clutch and coil lead follow Toyota’s exploded drawing of the Camry with this engine (RM915E). The strap from its lower ear to the alternator’s bar has to come off with it and is part of it here.'),
    'ps_pump': ('Power steering pump', 'Suspension & steering', 'est', (0.32, 0.3, 0.06), 'Supplies hydraulic pressure to the steering rack.',
        'Built after the pump pages for this engine in Toyota’s Camry manual (RM915E). Its height on the engine is good to about 8 mm.'),
    'bracket_ps': ('Steering pump bracket', 'Engine', 'est', (0.2, 0.18, 0.03), 'Holds the power steering pump on the block. The pump swings on it to tighten its belt.',
        'Read from a slanted drawing (RM915E 14-166). The slotted plate that sets the belt stands on a plain post by eye: in the Camry it is bolted to a bracket that this van does not have, and no page shows its foot here. Toyota lists it as an adjusting strut, 44446-AC010.'),
    'belt_alt': ('Alternator and A/C belt', 'Engine', 'der', (-0.3, 0.92, 0.06), 'Ribbed belt off the crank pulley.',
        'Six ribs. 1,018 mm around with the three pulleys where Toyota’s front view shows them (RM915E 14-141). Shops list a 1,036 mm belt for cars with this engine; whether the Sienna has that one is open.'),
    'belt_ps': ('Power steering belt', 'Engine', 'der', (0.14, 0.96, 0.0), 'Second ribbed belt off the crank pulley.',
        'Four ribs and about 883 mm around; shops list 880 mm.'),
    'starter': ('Starter motor', 'Electrical', 'der', (-0.4, -0.12, 0.02), 'Electric motor that spins the engine through the flex plate.',
        'Scaled from Toyota’s section of a starter of this type (RM917E). It stands where the A541E gearbox has its opening (40-14), 48 degrees above the front of the crankshaft; which way it is turned is good to 10 degrees. Its two mounting holes are 122 mm apart, as sellers list.'),
    'plenum': ('Upper intake plenum', 'Engine', 'est', (0.0, 0.0, 1.16), 'Shared air chamber. On many of these jobs it comes off first, to reach the rear spark plugs.',
        'Ribbed box, six runners and the lower flange follow Toyota’s drawings (NCF209E EG-63, RM915E 14-154). How high the box stands over the flange is good to about 15 mm only.'),
    'intake_flap': ('Intake flap valve and vacuum tank', 'Engine', 'est', (0, 0.18, 1.16), 'A flap between the two chambers of the plenum. It opens at high speed, when short intake paths breathe better, moved by vacuum from the small tank.',
        'After Toyota’s drawings (NCF209E EG-63, RM915E 13-4). The way of the hoses is by eye.'),
    'throttle_body': ('Throttle body', 'Engine', 'est', (0.0, -0.3, 1.12), 'The butterfly valve your right foot controls.',
        'Flange, bosses, plate, cable cam, throttle position sensor and idle valve follow Toyota’s drawing (RM915E 10-17). Sizes are by eye.'),
    'intake_lower': ('Lower intake manifold', 'Engine', 'est', (0.0, 0.0, 0.56), 'Feeds air from the plenum to all six intake ports.',
        'Openings, bolts and rail posts are scaled from Toyota’s view from above, the slope of its two faces and the coolant passage from its section (RM915E 14-203, NCF209E EG-64).'),
    'fuel_rail': ('Fuel rails', 'Fuel & exhaust', 'est', (0.0, 0.0, 0.82), 'Hold pressurised fuel ready for the injectors.',
        'Two tubes, joined at the transmission end by a pipe. The pulsation damper screws into the end of the rear rail. Places and lengths are scaled from Toyota’s drawings (RM915E 11-57, 14-203).'),
    'injectors': ('Fuel injectors', 'Fuel & exhaust', 'est', (0.0, 0.0, 0.7), 'Six electric valves that spray a timed dose of fuel into each port.',
        'Scaled from Toyota’s section (NCF209E EG-67). The length of 76.6 mm comes from the 3.3 liter sister engine and is not confirmed for this van.'),
    'exhaust_manifold_r': ('Exhaust manifold, rear bank', 'Fuel & exhaust', 'est', (0.42, 0.0, 0.02), 'Collects hot exhaust from the three rear cylinders.',
        'Scaled from Toyota’s view square on to the flange (NCF209E EG-64, RM915E 14-155). How far it stands off the head is by eye. A first small converter sits inside its lower end.'),
    'exhaust_manifold_f': ('Exhaust manifold, front bank', 'Fuel & exhaust', 'est', (-0.42, 0.0, 0.02), 'Collects hot exhaust from the three front cylinders.',
        'Height and outline scaled from Toyota’s view square on to the flange (NCF209E EG-64, RM915E 14-155), depth and the brown color from the engine bay photo. A first small converter sits inside its lower end.'),
    'af_sensors': ('Air-fuel sensors', 'Fuel & exhaust', 'est', (-0.1, 0, -0.1), 'One ahead of each converter in the manifolds. They tell the computer how much fuel to add.',
        'That a sensor sits there is Toyota’s (NCF209E EG-64); its shape is typical for this kind.'),
    'mount_upper': ('Upper engine mount bracket', 'Engine', 'pho', (0.16, 0.5, 0.62), 'Stands across the timing belt. Its two posts carry the block that the control rod is bolted to. For the belt it comes off after the two covers.',
        'Two brackets that come off one after the other: alternator bracket No. 2, measured on Toyota’s front view (RM915E 14-141), and the mount bracket behind it. That casting is drawn after two dealer photos of this van’s own part, 12315-0A010 and its successor 12315-20020. Two studs of the block, the tapped tail of the water pump and the dish round the pump in Toyota’s front view put it in its place to about 3 mm. 28 N·m each.'),
    'dipstick': ('Oil dipstick', 'Engine', 'pho', (-0.3, 0.1, 0.42), 'Shows the oil level.',
        'Yellow loop seen in the photo. Its place on the tube, the marks and the length are by eye.'),
    'thermostat': ('Water inlet and thermostat housing', 'Cooling', 'est', (0, -0.26, 0.52), 'Stays shut until the engine warms, then lets coolant circulate through the radiator.',
        'Thermostat, its cover and the pipe the lower hose is pushed on to. The thermostat is scaled from Toyota’s views (RM915E 16-26, 16-35); the cover follows its drawings by eye.'),
    'inlet_housing': ('Water inlet housing', 'Cooling', 'est', (0, -0.12, 0.52), 'Joins the coolant from the radiator and the bypass and leads it to the water pump. The thermostat sits in its mouth.',
        'Outline and bolts are scaled from Toyota’s view from below and from the holes of the block (RM917E 14-16, 14-61).'),
    'water_outlet': ('Water outlet and filler neck', 'Cooling', 'est', (0, -0.1, 0.8), 'Hot coolant leaves the engine here on its way to the radiator.',
        'Bridge between both heads with the filler neck on top, after RM915E 14-203 and NCF209E EG-60; the photo shows the cap there. On this engine the pressure cap sits here, not on the radiator. The long pipe under it leads cold coolant straight back to the thermostat.'),
    'bypass_hose': ('Bypass hose', 'Cooling', 'est', (0, -0.12, 0.62), 'Short hose between the bypass pipe and the water inlet housing.',
        'Toyota names it in the step for the water outlet (RM915E 14-203). Size follows from the pipes, by eye.'),
    'radiator_cap': ('Radiator cap', 'Cooling', 'est', (0, -0.1, 1.0), 'Holds the cooling system under pressure so the coolant boils later.',
        'Round cap with two ears, where the photo shows it. Everything inside is by eye. Never open it on a hot engine.'),
    'coil_1': ('Ignition coil 1', 'Electrical', 'est', (0.59, 0.0, 1.022), 'Turns 12 volts into the tens of thousands needed to jump the plug gap.',
        'Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). The size of its head comes from sections of the 3.3 liter sister engine.'),
    'coil_3': ('Ignition coil 3', 'Electrical', 'est', (0.59, 0.0, 1.022), 'Turns 12 volts into the tens of thousands needed to jump the plug gap.',
        'Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). The size of its head comes from sections of the 3.3 liter sister engine.'),
    'coil_5': ('Ignition coil 5', 'Electrical', 'est', (0.59, 0.0, 1.022), 'Turns 12 volts into the tens of thousands needed to jump the plug gap.',
        'Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). The size of its head comes from sections of the 3.3 liter sister engine.'),
    'coil_2': ('Ignition coil 2', 'Electrical', 'est', (-0.59, 0.0, 1.022), 'Turns 12 volts into the tens of thousands needed to jump the plug gap.',
        'Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). The size of its head comes from sections of the 3.3 liter sister engine.'),
    'coil_4': ('Ignition coil 4', 'Electrical', 'est', (-0.59, 0.0, 1.022), 'Turns 12 volts into the tens of thousands needed to jump the plug gap.',
        'Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). The size of its head comes from sections of the 3.3 liter sister engine.'),
    'coil_6': ('Ignition coil 6', 'Electrical', 'est', (-0.59, 0.0, 1.022), 'Turns 12 volts into the tens of thousands needed to jump the plug gap.',
        'Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). The size of its head comes from sections of the 3.3 liter sister engine.'),
    'plug_1': ('Spark plug 1', 'Engine', 'pub', (0.51, 0.0, 0.883), 'Ignites the air and fuel mixture. The rear three sit against the firewall and are the hard ones to reach.',
        'The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.'),
    'plug_3': ('Spark plug 3', 'Engine', 'pub', (0.51, 0.0, 0.883), 'Ignites the air and fuel mixture. The rear three sit against the firewall and are the hard ones to reach.',
        'The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.'),
    'plug_5': ('Spark plug 5', 'Engine', 'pub', (0.51, 0.0, 0.883), 'Ignites the air and fuel mixture. The rear three sit against the firewall and are the hard ones to reach.',
        'The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.'),
    'plug_2': ('Spark plug 2', 'Engine', 'pub', (-0.51, 0.0, 0.883), 'Ignites the air and fuel mixture.',
        'The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.'),
    'plug_4': ('Spark plug 4', 'Engine', 'pub', (-0.51, 0.0, 0.883), 'Ignites the air and fuel mixture.',
        'The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.'),
    'plug_6': ('Spark plug 6', 'Engine', 'pub', (-0.51, 0.0, 0.883), 'Ignites the air and fuel mixture.',
        'The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.'),
    'piston_1': ('Piston 1 and rings', 'Engine', 'pub', (0.117, 0.0, 0.203), 'Combustion pushes it down with several tons of force; three rings seal it to the bore.',
        'Diameter (87.41 mm), pin (22.0 mm) and the play of the rings are Toyota’s service sizes (RM917E). Heights, valve pockets and side windows are scaled from its drawings.'),
    'piston_3': ('Piston 3 and rings', 'Engine', 'pub', (0.117, 0.0, 0.203), 'Combustion pushes it down with several tons of force; three rings seal it to the bore.',
        'Diameter (87.41 mm), pin (22.0 mm) and the play of the rings are Toyota’s service sizes (RM917E). Heights, valve pockets and side windows are scaled from its drawings.'),
    'piston_5': ('Piston 5 and rings', 'Engine', 'pub', (0.117, 0.0, 0.203), 'Combustion pushes it down with several tons of force; three rings seal it to the bore.',
        'Diameter (87.41 mm), pin (22.0 mm) and the play of the rings are Toyota’s service sizes (RM917E). Heights, valve pockets and side windows are scaled from its drawings.'),
    'rod_1': ('Connecting rod 1', 'Engine', 'pub', (0.05, 0.0, -0.043), 'Links the piston to the crankshaft.',
        'Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Bores, bearing walls and pin bush follow from its service sizes (RM917E, RM1088E).'),
    'rod_3': ('Connecting rod 3', 'Engine', 'pub', (0.05, 0.0, -0.043), 'Links the piston to the crankshaft.',
        'Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Bores, bearing walls and pin bush follow from its service sizes (RM917E, RM1088E).'),
    'rod_5': ('Connecting rod 5', 'Engine', 'pub', (0.05, 0.0, -0.043), 'Links the piston to the crankshaft.',
        'Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Bores, bearing walls and pin bush follow from its service sizes (RM917E, RM1088E).'),
    'piston_2': ('Piston 2 and rings', 'Engine', 'pub', (-0.117, 0.0, 0.203), 'Combustion pushes it down with several tons of force; three rings seal it to the bore.',
        'Diameter (87.41 mm), pin (22.0 mm) and the play of the rings are Toyota’s service sizes (RM917E). Heights, valve pockets and side windows are scaled from its drawings.'),
    'piston_4': ('Piston 4 and rings', 'Engine', 'pub', (-0.117, 0.0, 0.203), 'Combustion pushes it down with several tons of force; three rings seal it to the bore.',
        'Diameter (87.41 mm), pin (22.0 mm) and the play of the rings are Toyota’s service sizes (RM917E). Heights, valve pockets and side windows are scaled from its drawings.'),
    'piston_6': ('Piston 6 and rings', 'Engine', 'pub', (-0.117, 0.0, 0.203), 'Combustion pushes it down with several tons of force; three rings seal it to the bore.',
        'Diameter (87.41 mm), pin (22.0 mm) and the play of the rings are Toyota’s service sizes (RM917E). Heights, valve pockets and side windows are scaled from its drawings.'),
    'rod_2': ('Connecting rod 2', 'Engine', 'pub', (-0.05, 0.0, -0.043), 'Links the piston to the crankshaft.',
        'Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Bores, bearing walls and pin bush follow from its service sizes (RM917E, RM1088E).'),
    'rod_4': ('Connecting rod 4', 'Engine', 'pub', (-0.05, 0.0, -0.043), 'Links the piston to the crankshaft.',
        'Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Bores, bearing walls and pin bush follow from its service sizes (RM917E, RM1088E).'),
    'rod_6': ('Connecting rod 6', 'Engine', 'pub', (-0.05, 0.0, -0.043), 'Links the piston to the crankshaft.',
        'Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Bores, bearing walls and pin bush follow from its service sizes (RM917E, RM1088E).'),
}

# The engine turns in the viewer and the films (web/js/van.js, film.py): 'bank' times 30 degrees is the lean of a bore, 'psi' the angle of its crank pin, both from straight up to the rear, 'c' the axis it turns on
CR, CL = .0415, .149                                                                      # half the stroke, and the rod from center to center (scaled, see its note)
PSI = {n: math.pi / 6 * bank_of(n) + 2 * math.pi / 3 * (n - 1) for n in range(1, 7)}      # crank pin angles on the bench, with cylinder 1 at the top
spin = lambda kind, c: dict(anim=kind, c=[float(x) for x in c])
TAG = {'block': 'core', **{i: spin('crank', (XC, YS, ZC)) for i in ('crankshaft', 'flexplate', 'crank_sprocket', 'crank_pulley')}}


@functools.cache
def made():
    """What thin() wrote"""
    return pickle.loads(THIN.read_bytes())


@functools.cache
def bench():
    """Where the pieces of the bench that this file leaves out stand in the van"""
    M_ = np.eye(4)
    M_[:3, :3], M_[:3, 3] = TURN, BACK
    return {i: [M_ @ T for T in w['at']] for f in sorted(PIECES.glob('*.pkl')) for i, w in pickle.loads(f.read_bytes())[2].items() if i in BARE}


def port(i, p=(0, 0, 0), d=(0, 0, 1), n=0):
    """A place on copy n of a bench piece and a direction there, given in the piece's own frame, both in the van. Hoses, cables and pipes of the van end on such places."""
    T = (made()['at'][i] if i not in BARE else bench()[i])[n]
    return T[:3, :3] @ np.array(p, float) + T[:3, 3], T[:3, :3] @ np.array(d, float) / np.linalg.norm(d)


def loose(*ids):
    """Bench pieces that a part of another file carries on, one closed body for each copy, where they stand in the van. The table's "not_fitted" names them."""
    out = []
    for f in sorted(PIECES.glob('*.pkl')):
        _, S, W = pickle.loads(f.read_bytes())
        out += [solid(van(p @ T[:3, :3].T + T[:3, 3]), t) for i in ids if i in W for p, t, *_ in [S[W[i]['shape']]] for T in W[i]['at']]
    return out


def outlet(i):
    """The face of a converter's outlet in the van: its middle, the way of the gas, the line of its two bolts, half the distance between them"""
    T, half = made()['faces'][i]
    T = made()['at'][i][0] @ T
    return T[:3, 3], T[:3, 2], T[:3, 0], half


def socket(name):
    """[(mouth, the way a plug leaves it)] of every copy of an electrical socket in SPOT, in the van"""
    return spots(name, made()['at'], made()['tops'])


FOOT = np.array([-.1494, .0490])                                                         # foot of that plate on the bench (lab/brackets.py)


def register():
    done = made()['parts']
    TAG.update({f'cam_pulley_{k}': spin('cam', port('cam_pulley_bolt', n=n)[0]) for n, k in enumerate('rf')})      # they turn on the axis of their own bolt
    for n in range(1, 7):                                                                 # and each piston in the middle of its cylinder
        i = 'piston' if n % 2 else 'piston_f'
        y = float(next(T for k, T in enumerate(made()['at'][i]) if owner(i, k) == f'piston_{n}')[1, 3])
        TAG.update({f'{k}_{n}': dict(anim=k, cyl=n, bank=bank_of(n) + POSE['lean_deg'] / 30, c=[XC, y, ZC], psi=PSI[n] + LEAN, r=CR, L=CL) for k in ('piston', 'rod')})
    assert set(PART) == set(POSE['parts']) == set(done), set(PART) ^ set(POSE['parts']) | set(PART) ^ set(done)
    for i, (name, system, src, en, fn, note) in PART.items():
        d, e = done[i], way(en)
        P(i, name, system, [(solid(v, f), m) for v, f, m in d['body']], src, np.array([XC, YS, .62]) + .55 * e, fn, note, en=e, tag=TAG.get(i), seats=d['seats'])
        assert all(m.volume() > 0 for m, _ in PARTS[i]['geo']), f'{i} is inside out'                      # solid() has already refused what is not closed
        PARTS[i].update(meshes=list(d['mesh']), ways=d['ways'])
    q = np.vstack([[(*(FOOT + .0095 * np.array([math.cos(a), math.sin(a)])), z) for a in np.arange(24) * math.pi / 12] for z in (.3992, .4763)])      # what holds the foot of the pump's slotted plate is not known on this van
    T = made()['at']['br_pump_plate'][0]                                                  # the plate's own frame, in the van
    post = M.hull_points([tuple(p) for p in q @ T[:3, :3].T + T[:3, 3]])
    PARTS['bracket_ps']['geo'].append((post, 'dark_steel'))
    g = post.to_mesh()
    c, f = np.asarray(g.vert_properties, float)[:, :3], np.asarray(g.tri_verts, int)
    n = np.cross(c[f[:, 1]] - c[f[:, 0]], c[f[:, 2]] - c[f[:, 0]])
    PARTS['bracket_ps']['meshes'].append((c[f].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3), np.repeat(n / np.linalg.norm(n, axis=1)[:, None], 3, 0), 'dark_steel'))


if __name__ == '__main__':
    if sys.argv[1:2] == ['draw']:
        draw(sys.argv[2])
    else:
        if 'thin' not in sys.argv:
            drawn()
        if 'thin' in sys.argv or not THIN.exists() or made().get('key') != key():
            thin()
        else:
            print('engine_van: nothing changed on the bench')
elif __name__ == 'engine_van':                                                          # not in the helpers that thin() starts
    register()
