"""A stand-in for Unreal's `unreal` module, so the editor scripts can be run where there is no Unreal.

It refuses every class, method, argument count, property and enum value that is not in unreal_names.json, which lists the names of Epic's Python reference. Only what the scripts lean on
does something: importing a GLB gives meshes with a box, assets have paths, levels hold actors. It shows that the scripts are sound. It does NOT show what Unreal itself does; only a run there can."""
import json
import math
import struct
import types
from pathlib import Path
import numpy as np

NAMES = json.loads((Path(__file__).parent / 'unreal_names.json').read_text())
WORLD = {}


def fresh(home, axes=lambda v: v, scale=100.0, melt='never', drop=()):
    """axes, scale, melt, drop: ways an import can go wrong"""
    WORLD.clear()
    WORLD.update(home=home, axes=axes, scale=scale, melt=melt, drop=set(drop), assets={}, levels={}, level=None, log=[], tags={})
    for n in ('DefaultGLTFAssetsPipeline', 'DefaultGLTFSceneAssetsPipeline', 'DefaultAssetsPipeline'):
        a = CLASS['InterchangeGenericAssetsPipeline']()
        a._v['mesh_pipeline'] = CLASS['InterchangeGenericMeshPipeline']()
        add('/Interchange/Pipelines/' + n, a)


def add(path, a):
    a._path = path
    WORLD['assets'][path] = a
    return a


def line(c):
    while c in NAMES and NAMES[c]:
        yield c
        c = NAMES[c]['base']


def known(cls, name, kind):
    return any(name in NAMES[c][kind] for c in line(cls))


def params(cls, name):
    return next(NAMES[c]['methods'][name] for c in line(cls) if name in NAMES[c]['methods'])


CLOSED = ('EditorAssetLibrary', 'EditorActorSubsystem', 'StaticMeshEditorSubsystem', 'MaterialEditingLibrary')            # Unreal answers these with nothing while Play runs


def call(cls, name, me):
    assert not (WORLD.get('pie') and cls in CLOSED), f'{cls}.{name} is closed while Play runs'
    do = next((DO[c, name] for c in line(cls) if (c, name) in DO), None)
    P = [p for p in params(cls, name) if p not in ('self', 'cls') and not p.startswith('self)')]

    def f(*a, **k):
        assert len(a) + len(k) <= len(P), f'{cls}.{name} takes {P}, got {len(a)} and {list(k)}'
        assert all(any(q.rstrip('=') == n for q in P) for n in k), f'{cls}.{name} takes {P}, got {list(k)}'
        assert all(p.endswith('=') or p.rstrip('=') in k for p in P[len(a):]), f'{cls}.{name} needs {P}, got {len(a)} and {list(k)}'
        return do(me, *a, **k) if do else None
    return f


class Meta(type):
    def __instancecheck__(cls, x):
        return isinstance(type(x), Meta) and (cls.__name__ == 'Thing' or cls.__name__ in line(type(x).__name__))

    def __getattr__(cls, name):
        n = cls.__name__
        if known(n, name, 'values'):
            return f'{n}.{name}'
        if known(n, name, 'methods'):
            return call(n, name, cls)
        raise AttributeError(f'Epic lists no {n}.{name}')


class Thing(metaclass=Meta):
    def __init__(self, *a, **k):
        object.__setattr__(self, '_v', {})
        object.__setattr__(self, '_path', '')
        make = MAKE.get(type(self).__name__)
        if make:
            self._v.update(make(*a, **k))

    def __getattr__(self, name):
        n = type(self).__name__
        if known(n, name, 'methods'):
            return call(n, name, self)
        if known(n, name, 'props'):
            return self._v.get(name)
        raise AttributeError(f'Epic lists no {n}.{name}')

    def __setattr__(self, name, value):
        if name == '_path':
            return object.__setattr__(self, name, value)
        assert known(type(self).__name__, name, 'props'), f'Epic lists no {type(self).__name__}.{name}'
        self._v[name] = value

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


CLASS = {n: Meta(n, (Thing,), {}) for n, d in NAMES.items() if d and not n.startswith('_')}
V = lambda x=0.0, y=0.0, z=0.0: CLASS['Vector'](x, y, z)


def set_prop(me, name, value, notify_mode=None):
    c = type(me).__name__
    assert known(c, name, 'props'), f'Epic lists no {c}.{name}'
    assert not isinstance(value, str) or '.' not in value or value.split('.')[0] not in NAMES or value.split('.')[1] in NAMES[value.split('.')[0]]['values']
    me._v[name] = value


def get_prop(me, name):
    assert known(type(me).__name__, name, 'props'), f'Epic lists no {type(me).__name__}.{name}'
    return me._v.get(name)


# Turning, with Unreal's own angle rules (FQuat::Rotator, FRotator::Quaternion)
def rotator(q):
    x, y, z, w = (q._v[k] for k in 'xyzw')
    s, yy, yx, k = z * x - w * y, 2 * (w * z + x * y), 1 - 2 * (y * y + z * z), 180 / math.pi
    yaw = math.atan2(yy, yx) * k
    if s < -.4999995:
        p, r = -90., (-yaw - 2 * math.atan2(x, w) * k)
    elif s > .4999995:
        p, r = 90., (yaw - 2 * math.atan2(x, w) * k)
    else:
        p, r = math.asin(2 * s) * k, math.atan2(-2 * (w * x + y * z), 1 - 2 * (x * x + y * y)) * k
    return CLASS['Rotator'](roll=r, pitch=p, yaw=yaw)


def quat(r):
    a = [math.radians(r._v[k]) / 2 for k in ('pitch', 'yaw', 'roll')]
    (sp, sy, sr), (cp, cy, cr) = map(math.sin, a), map(math.cos, a)
    return [cr * sp * sy - sr * cp * cy, -cr * sp * cy - sr * cp * sy, cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy]


def carry(t, v):
    q, p = t._v['q'], [v.x * t._v['s'].x, v.y * t._v['s'].y, v.z * t._v['s'].z]
    u = 2 * np.cross(q[:3], p)
    return V(*(np.array(p) + q[3] * u + np.cross(q[:3], u) + t._v['p']))


def glb(path):
    b = Path(path).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def imported(me, folder, source, p):
    j, blob = glb(source._v['file'])
    over = p._v.get('override_pipelines')
    apart = over and all(WORLD['assets'][o._v['path'].split('.')[0]]._v['mesh_pipeline']._v.get('combine_static_meshes_behavior') == 'InterchangeCombineStaticMeshesBehavior.DO_NOT_COMBINE' for o in over)
    meshes, got = [], []
    for m in j['meshes']:
        if m['name'] in WORLD['drop']:
            continue
        lo, hi, tri, slots = [], [], 0, []
        for q in m['primitives']:
            a = j['accessors'][q['attributes']['POSITION']]
            v = j['bufferViews'][a['bufferView']]
            x = np.frombuffer(blob, 'f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)
            x = WORLD['axes'](x[:, [0, 2, 1]].astype('f8')) * WORLD['scale']                       # what Epic's importer is expected to do; twin_measure.py finds out if it does
            lo.append(x.min(0)), hi.append(x.max(0))
            tri += j['accessors'][q['indices']]['count'] // 3
            s = CLASS['StaticMaterial']()
            s._v['material_slot_name'] = j['materials'][q['material']]['name']
            slots.append(s)
        WORLD.setdefault('shape', {})[f"{folder}/StaticMeshes/{m['name']}"] = source._v['file'], m['name']
        meshes.append((m['name'], np.min(lo, 0), np.max(hi, 0), tri, slots))
    if WORLD['melt'] == 'always' or WORLD['melt'] == 'unless told' and not apart:
        meshes = [(source._v['file'].split('/')[-1][:-4], np.min([m[1] for m in meshes], 0), np.max([m[2] for m in meshes], 0), sum(m[3] for m in meshes), meshes[0][4])]
    for name, lo, hi, tri, slots in meshes:
        a = CLASS['StaticMesh']()
        a._v.update(static_materials=slots, tri=tri, lo=lo, hi=hi)
        got.append(add(f'{folder}/StaticMeshes/{name}', a))
    return got


def spawn(me, what, where, turn=None, transient=False):
    assert WORLD['level'], 'no level is open'
    n = 'StaticMeshActor' if isinstance(what, CLASS['StaticMesh']) else what.__name__
    a = CLASS[n]()
    a._v.update(p=np.array([where.x, where.y, where.z]), q=np.array(quat(turn or CLASS['Rotator']())), scale=V(1, 1, 1), label=n, tags=[], up=None)
    if n == 'CameraActor':
        a._v['camera_component'] = CLASS['CameraComponent']()
    if n == 'StaticMeshActor':
        a._v['static_mesh_component'] = c = CLASS['StaticMeshComponent']()
        c._v['static_mesh'] = what if isinstance(what, CLASS['StaticMesh']) else None
    WORLD['levels'][WORLD['level']].append(a)
    return a


def spin(q, v):
    if getattr(v, 'ndim', 2) == 1:                                    # one point: plain numbers are many times faster than np.cross
        (a, b, c, w), (x, y, z) = q.tolist(), v.tolist()
        i, j, k = 2 * (b * z - c * y), 2 * (c * x - a * z), 2 * (a * y - b * x)
        return np.array([x + w * i + b * k - c * j, y + w * j + c * i - a * k, z + w * k + a * j - b * i])
    u = 2 * np.cross(q[:3], v)
    return v + q[3] * u + np.cross(q[:3], u)


def mul(a, b):
    (a, b, c, w), (x, y, z, v) = a.tolist(), b.tolist()
    return np.array([w * x + v * a + b * z - c * y, w * y + v * b + c * x - a * z, w * z + v * c + a * y - b * x, w * v - a * x - b * y - c * z])


NOWHERE = np.zeros(3), np.array([0, 0, 0, 1.])


def world(a):
    """Place and turn of an actor in the level; what hangs on another one is carried along"""
    if a is None:
        return NOWHERE
    v = a._v
    assert not v.get('gone'), 'this actor is gone'
    up, kept = world(v['up']), v.get('kept')
    if not kept or kept[0] is not v['p'] or kept[1] is not v['q'] or kept[2] is not up:      # worked out again only when it, or what it hangs on, has moved
        kept = v['kept'] = v['p'], v['q'], up, (up[0] + spin(up[1], v['p']), mul(up[1], v['q']))
    return kept[3]


def where(a):
    t = CLASS['Transform']()
    p, q = world(a)
    t._v.update(p=p, q=q, s=a._v['scale'])
    return t


def settle(a, p=None, q=None):
    """Give an actor a place or a turn in the level"""
    WORLD['moves'] = WORLD.get('moves', 0) + 1
    P, Q = world(a._v['up'])
    back = Q * [-1, -1, -1, 1]
    if p is not None:
        a._v['p'] = spin(back, np.array([p.x, p.y, p.z]) - P)
    if q is not None:
        a._v['q'] = mul(back, np.array(quat(q)))


def hang(a, parent, socket, *rules):
    assert rules[:3] == ('AttachmentRule.KEEP_WORLD',) * 3
    p, q = world(a)
    a._v['up'] = parent
    P, Q = world(parent)
    back = Q * [-1, -1, -1, 1]
    a._v.update(p=spin(back, p - P), q=mul(back, q))
    return True


HAS = dict(LocalFogVolume='LocalFogVolumeComponent', RectLight='RectLightComponent', DirectionalLight='DirectionalLightComponent', SkyLight='SkyLightComponent', ExponentialHeightFog='ExponentialHeightFogComponent', SpotLight='SpotLightComponent', CameraActor='CameraComponent')


def part(a, cls):
    """The component of that kind, or nothing when the actor has none"""
    n = type(a).__name__
    if n == 'StaticMeshActor' and cls.__name__ == 'StaticMeshComponent':
        return a._v['static_mesh_component']
    return a._v.setdefault('part', {}).setdefault(cls.__name__, cls()) if HAS.get(n) == cls.__name__ else None


def destroy(me, L):
    here = WORLD['levels'][WORLD['level']]
    gone = set(map(id, L))
    for a in here:
        if a._v['up'] is not None and id(a._v['up']) in gone and id(a) not in gone:              # Unreal lets go of what hangs on a deleted actor, where it is
            a._v['p'], a._v['q'] = world(a)
            a._v['up'] = None
    here[:] = [a for a in here if id(a) not in gone]
    for a in L:
        a._v['gone'] = True
    return True


def level(me, path, *_):
    WORLD['levels'].setdefault(path, [])
    WORLD['assets'].setdefault(path, Thing.__new__(Thing))
    WORLD['level'] = path
    return True


def box(m):
    b = CLASS['Box']()
    b._v.update(min=V(*m._v['lo']), max=V(*m._v['hi']))
    return b


def create(me, name, folder, cls, factory, *_):
    return add(f'{folder}/{name}', cls())


# Material graphs. Connectors by kind of node: names of the inputs, and how many numbers come out (0: as many as go in)
PINS = {'Multiply': (['A', 'B'], 0), 'Transform': (['Input'], 3), 'ScalarParameter': ([], 1), 'VectorParameter': ([], 3), 'LocalPosition': ([], 3), 'Time': ([], 1), 'VertexNormalWS': ([], 3), 'CameraVectorWS': ([], 3), 'PixelDepth': ([], 1),
        'ViewProperty': ([], 2), 'ClearCoatNormalCustomOutput': (['Input'], 0), 'ThinTranslucentMaterialOutput': (['TransmittanceColor', 'SurfaceCoverage'], 0),
        'MakeMaterialAttributes': (['BaseColor', 'Metallic', 'Specular', 'Roughness', 'Anisotropy', 'EmissiveColor', 'Opacity', 'OpacityMask', 'Normal', 'Tangent', 'WorldPositionOffset', 'SubsurfaceColor', 'ClearCoat', 'ClearCoatRoughness',
                                    'AmbientOcclusion', 'Refraction', 'PixelDepthOffset', 'ShadingModel'], 0)}
sort = lambda e: type(e).__name__[len('MaterialExpression'):]


def pins(me, e):
    return [str(i._v['input_name']) for i in e._v['inputs']] if sort(e) == 'Custom' else list(PINS[sort(e)][0])


def outs(me, e):
    more = e._v.get('additional_outputs') if WORLD.get('more_outputs', True) else None                   # more_outputs=False: an Unreal that does not show a node's further results
    return ['return', *(str(o._v['output_name']) for o in more)] if more else ['']


def expression(me, m, c, x=0, y=0):
    e = c()
    e._path = f"{m._path}.{c.__name__}_{len(m._v.setdefault('nodes', []))}"
    m._v['nodes'].append(e)
    e._v['from'] = {}
    return e


def connect(me, a, out, b, to):
    names = pins(me, b)
    to = to or names[0]
    if to not in names or out and out not in outs(me, a):
        return False
    b._v['from'][to] = (a, out)
    return True


def finish(me, a, out, prop):
    m = A(a._path)
    if out and out not in outs(me, a):
        return False
    m._v.setdefault('ends', {})[prop] = (a, out)
    return True


def wipe(me, m):
    m._v.update(nodes=[], ends={})


def give(me, i, *v):
    me._v.setdefault('data', {}).update({i + k: x for k, x in enumerate(v)})


# ---- Play: a copy of the level that lives until Play ends, a person at keys and mouse, and rays that meet the real triangles
def begin(me):
    twin, L = {}, WORLD['levels'][WORLD['level']]
    for a in L:
        c = twin[id(a)] = type(a)()
        c._v.update(a._v)
        for k in ('static_mesh_component', 'camera_component'):
            if a._v.get(k) is not None:
                c._v[k] = q = type(a._v[k])()
                q._v.update(a._v[k]._v)
        c._v.setdefault('hidden', False)
    for c in twin.values():
        c._v['up'] = twin.get(id(c._v['up'])) if c._v['up'] is not None else None
    ball = CLASS['DefaultPawn']()
    ball._v.update(p=np.zeros(3), q=np.array([0, 0, 0, 1.]), scale=V(1, 1, 1), label='Ball', tags=[], up=None)
    WORLD['pie'] = dict(actors=[*twin.values(), ball], pc=CLASS['PlayerController'](), ball=ball, wait=3, keys=set(), hit=set(), mouse=(0., 0.), hud=None, sounds=[], world=CLASS['World'](), rays=0, last=None)


def end(me=None):
    for a in WORLD['pie']['actors']:
        a._v['gone'] = True
    WORLD['pie'] = None


def game(me):
    g = WORLD.get('pie')
    if not g:
        return None
    g['wait'] -= 1
    return g['world'] if g['wait'] < 0 else None


def triangles(path):
    file, name = WORLD['shape'][path]
    keep = MESH.get((file, name))
    if keep is None:
        if file not in FILES:
            FILES[file] = glb(file)
        j, blob = FILES[file]
        V_, F, n = [], [], 0
        for q in next(m for m in j['meshes'] if m['name'] == name)['primitives']:
            a, i = j['accessors'][q['attributes']['POSITION']], j['accessors'][q['indices']]
            b, c = j['bufferViews'][a['bufferView']], j['bufferViews'][i['bufferView']]
            v = np.frombuffer(blob, 'f4', a['count'] * 3, b.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)
            V_.append(v[:, [0, 2, 1]].astype('f8') * 100)
            F.append(np.frombuffer(blob, {5125: 'u4', 5123: 'u2'}[i['componentType']], i['count'], c.get('byteOffset', 0) + i.get('byteOffset', 0)).reshape(-1, 3).astype('i8') + n)
            n += len(v)
        v, f = np.concatenate(V_), np.concatenate(F)
        keep = MESH[file, name] = v[f[:, 0]], v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]], v.min(0), v.max(0)
    return keep


FILES, MESH = {}, {}


def meet(o, d, far, path):
    """Where a ray meets a mesh first, both in the mesh's own axes; None when it misses"""
    a, e, f, lo, hi = triangles(path)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.sort(np.stack([(lo - .01 - o) / d, (hi + .01 - o) / d]), 0)
        if np.nanmax(t[0]) > min(np.nanmin(t[1]), far) or np.nanmin(t[1]) < 0:
            return None
        p = np.cross(d, f)
        k = 1 / np.einsum('ij,ij->i', e, p)
        s = o - a
        u = np.einsum('ij,ij->i', s, p) * k
        q = np.cross(s, e)
        v, t = q @ d * k, np.einsum('ij,ij->i', f, q) * k
        ok = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6) & (t <= far)
    return float(t[ok].min()) if ok.any() else None


def ray(me, world_, a, b, channel, deep, ignore, draw, *_):
    """The first actor on the way from a to b. Thought through again only when the eye or a key moved: that is all the tests need"""
    assert deep is True and channel == 'TraceTypeQuery.TRACE_TYPE_QUERY1'
    g = WORLD['pie']
    a, b = (np.array([v.x, v.y, v.z]) for v in (a, b))
    ask = (*a.round(3), *b.round(3))
    if g['last'] and g['last'][0] == ask and not g['hit'] and not WORLD.get('always_look'):
        return g['last'][1]
    g['rays'] += 1
    far = np.linalg.norm(b - a)
    d, best = (b - a) / far, None
    for x in g['actors']:
        c = x._v.get('static_mesh_component')
        m = c._v.get('static_mesh') if c else None
        if m is None or m._path not in WORLD['shape']:
            continue
        p, q = world(x)
        back = q * [-1, -1, -1, 1]
        s = x._v['scale']
        k = np.array([s.x, s.y, s.z])
        o_, d_ = spin(back, a - p) / k, spin(back, d) / k
        lo, hi = m._v['lo'], m._v['hi']
        c_ = (lo + hi) / 2 - o_
        if c_ @ c_ - (c_ @ d_) ** 2 / (d_ @ d_) > (math.dist(hi, lo) / 2 + .1) ** 2:
            continue
        t = meet(o_, d_, best[0] if best else far, m._path)
        if t is not None:
            best = t, x
    h = None
    if best:
        h = CLASS['HitResult']()
        at = V(*(a + d * best[0]))
        h._v['row'] = (True, False, best[0] / far, best[0], at, at, V(), V(), None, best[1], best[1]._v['static_mesh_component'], 'None', 'None', 0, 0, 0, V(*a), V(*b))
    g['last'] = ask, h
    return h


def show_hud(me, cls):
    WORLD['pie']['hud'] = cls()


def text_size(me, text, font=None, scale=1., *_):
    return (WORLD['measure'](text, 10 * scale) if 'measure' in WORLD else len(text) * 5.2 * scale), 12. * scale


def onto(me, v, clamp=False):
    """A point of the world on the screen, by the camera the person looks through"""
    g = WORLD['pie']
    p, q = world(g['eye'])
    x, y, z = spin(q * [-1, -1, -1, 1], np.array([v.x, v.y, v.z]) - p)
    w, h = g.get('size', (1920, 1080))
    f = w / 2 / math.tan(math.radians(g['eye']._v['camera_component']._v['field_of_view'] / 2))
    return V(w / 2 + y / x * f, h / 2 - z / x * f, 1) if x > 1 else V()


def drawn(kind):
    return lambda me, *a: WORLD['pie'].setdefault('drawn', []).append((kind, *a))


def picture():
    """Unreal draws the screen"""
    g = WORLD['pie']
    g['drawn'] = []
    if g['hud']:
        g['hud'].receive_draw_hud(*g.get('size', (1920, 1080)))
    return g['drawn']


def uclass(*a, **k):
    def f(c):
        NAMES[c.__name__] = dict(base=c.__mro__[1].__name__, methods={}, props=[], values=[])
        return c
    return f


def ufunction(*a, **k):
    def f(g):
        assert not k.get('override') or any(g.__name__ in d['methods'] for d in NAMES.values() if d and 'methods' in d), f'{g.__name__} overrides nothing'
        return g
    return f


def sounds(me, tasks):
    for t in tasks:
        assert Path(t._v['filename']).exists(), t._v['filename']
        add(f"{t._v['destination_path']}/{t._v['destination_name']}", CLASS['SoundWave']())


K = lambda k: k._v['key_name']
MAKE = {
    'Vector': lambda x=0.0, y=0.0, z=0.0: dict(x=float(x), y=float(y), z=float(z)),
    'Quat': lambda x=0.0, y=0.0, z=0.0, w=0.0: dict(x=x, y=y, z=z, w=w),
    'Rotator': lambda roll=0.0, pitch=0.0, yaw=0.0: dict(roll=roll, pitch=pitch, yaw=yaw),
    'LinearColor': lambda r=0.0, g=0.0, b=0.0, a=1.0: dict(r=r, g=g, b=b, a=a),
    'SoftObjectPath': lambda path_string='': dict(path=path_string),
    'ScopedSlowTask': lambda amount_of_work, desc='', enabled=True: {},
    'PostProcessVolume': lambda: dict(settings=CLASS['PostProcessSettings']()),
}
A = lambda k: WORLD['assets'].get(k.split('.')[0])
DO = {
    ('_ObjectBase', 'set_editor_property'): set_prop, ('_ObjectBase', 'get_editor_property'): get_prop, ('StructBase', 'set_editor_property'): set_prop, ('StructBase', 'get_editor_property'): get_prop,
    ('_ObjectBase', 'get_name'): lambda me: me._path.split('/')[-1], ('_ObjectBase', 'get_path_name'): lambda me: me._path + '.' + me._path.split('/')[-1],
    ('Paths', 'project_dir'): lambda me: WORLD['home'], ('Paths', 'convert_relative_path_to_full'): lambda me, p, base='': p,
    ('AssetToolsHelpers', 'get_asset_tools'): lambda me: CLASS['AssetTools'](), ('AssetTools', 'create_asset'): create,
    ('EditorAssetLibrary', 'load_asset'): lambda me, p: A(p) or (CLASS['StaticMesh']() if p.startswith('/Engine/') else None), ('EditorAssetLibrary', 'does_asset_exist'): lambda me, p: A(p) is not None,
    ('EditorAssetLibrary', 'does_directory_exist'): lambda me, d: any(k.startswith(d + '/') for k in WORLD['assets']),
    ('EditorAssetLibrary', 'list_assets'): lambda me, d, recursive=True, include_folder=False: [k + '.' + k.split('/')[-1] for k in WORLD['assets'] if k.startswith(d + '/')],
    ('EditorAssetLibrary', 'duplicate_asset'): lambda me, a, b: (lambda c: (c._v.update(mesh_pipeline=CLASS['InterchangeGenericMeshPipeline']()), add(b, c))[1])(type(A(a))()),
    ('EditorAssetLibrary', 'set_metadata_tag'): lambda me, o, k, v: WORLD['tags'].setdefault(o._path, {}).__setitem__(k, v),
    ('InterchangeManager', 'get_interchange_manager_scripted'): lambda me: CLASS['InterchangeManager'](), ('InterchangeManager', 'import_asset'): imported,
    ('InterchangeManager', 'create_source_data'): lambda me, f: (lambda s: (s._v.update(file=f), s)[1])(CLASS['InterchangeSourceData']()),
    ('MaterialEditingLibrary', 'create_material_expression'): expression, ('MaterialEditingLibrary', 'set_material_instance_parent'): lambda me, i, p: i._v.update(parent=p),
    ('MaterialEditingLibrary', 'set_material_instance_vector_parameter_value'): lambda me, i, n, v, *_: i._v.update({n: v}),
    ('MaterialEditingLibrary', 'set_material_instance_scalar_parameter_value'): lambda me, i, n, v, *_: i._v.update({n: v}),
    ('MaterialEditingLibrary', 'get_material_expression_input_names'): pins, ('MaterialEditingLibrary', 'get_material_expression_output_names'): outs, ('MaterialEditingLibrary', 'connect_material_expressions'): connect,
    ('MaterialEditingLibrary', 'connect_material_property'): finish, ('MaterialEditingLibrary', 'delete_all_material_expressions'): wipe,
    ('MaterialEditingLibrary', 'get_statistics'): lambda me, m: (lambda s: (s._v.update(num_pixel_shader_instructions=len(m._v.get('nodes', []))), s)[1])(CLASS['MaterialStatistics']()),
    ('PrimitiveComponent', 'set_default_custom_primitive_data_float'): give, ('PrimitiveComponent', 'set_custom_primitive_data_float'): give, ('PrimitiveComponent', 'set_material'): lambda me, i, m: me._v.update(own={**me._v.get('own', {}), i: m}),
    ('LightComponent', 'set_light_color'): lambda me, c, srgb=True: me._v.update(light_color=c),
    ('EditorAssetLibrary', 'get_metadata_tag'): lambda me, o, k: WORLD['tags'].get(o._path, {}).get(k, ''),
    ('StaticMeshEditorSubsystem', 'get_nanite_settings'): lambda me, m: CLASS['MeshNaniteSettings'](), ('StaticMeshEditorSubsystem', 'set_nanite_settings'): lambda me, m, n, apply=True: m._v.update(nanite=n._v),
    ('StaticMesh', 'set_material'): lambda me, i, m: me._v['static_materials'][i]._v.update(material_interface=m), ('StaticMesh', 'get_bounding_box'): box,
    ('StaticMesh', 'get_num_nanite_triangles'): lambda me: me._v['tri'] if me._v.get('nanite', {}).get('enabled') else 0,
    ('LevelEditorSubsystem', 'new_level'): level, ('LevelEditorSubsystem', 'load_level'): level,
    ('EditorActorSubsystem', 'spawn_actor_from_class'): spawn, ('EditorActorSubsystem', 'spawn_actor_from_object'): spawn,
    ('EditorActorSubsystem', 'get_all_level_actors'): lambda me: list(WORLD['levels'][WORLD['level']]),
    ('EditorActorSubsystem', 'destroy_actors'): destroy, ('EditorActorSubsystem', 'get_selected_level_actors'): lambda me: WORLD.get('chosen', []),
    ('Actor', 'attach_to_actor'): hang, ('Actor', 'set_actor_location'): lambda me, v, sweep, teleport: settle(me, p=v), ('Actor', 'set_actor_rotation'): lambda me, r, teleport: settle(me, q=r),
    ('Actor', 'set_actor_location_and_rotation'): lambda me, v, r, sweep, teleport: settle(me, v, r),
    ('Actor', 'set_actor_relative_location'): lambda me, v, sweep, teleport: me._v.update(p=np.array([v.x, v.y, v.z])), ('Actor', 'set_actor_relative_rotation'): lambda me, r, sweep, teleport: me._v.update(q=np.array(quat(r))),
    ('Quat', 'rotate_vector'): lambda me, v: V(*spin(np.array([me._v[k] for k in 'xyzw']), np.array([v.x, v.y, v.z]))),
    ('EditorDialog', 'show_message'): lambda me, title, text, kind, *_: WORLD.setdefault('said', []).append((title, text)),
    ('UnrealEditorSubsystem', 'set_level_viewport_camera_info'): lambda me, at, turn: WORLD.update(eye=(at, turn)),
    ('ToolMenus', 'get'): lambda me: me(), ('ToolMenus', 'extend_menu'): lambda me, name: CLASS['ToolMenu'](), ('ToolMenu', 'add_sub_menu'): lambda me, *a: CLASS['ToolMenu'](),
    ('ToolMenu', 'add_menu_entry'): lambda me, section, e: WORLD.setdefault('menu', []).append(e), ('ToolMenuEntry', 'set_label'): lambda me, s: me._v.update(label=s),
    ('ToolMenuEntry', 'set_string_command'): lambda me, kind, custom, code: me._v.update(code=code),
    ('AutomationLibrary', 'take_high_res_screenshot'): lambda me, x, y, file, *_: WORLD.setdefault('shots', []).append(file),
    ('Actor', 'set_actor_label'): lambda me, s, dirty=True: me._v.update(label=s), ('Actor', 'get_actor_label'): lambda me, make=True: me._v['label'],
    ('Actor', 'set_actor_scale3d'): lambda me, s: me._v.update(scale=s), ('Actor', 'get_actor_transform'): where, ('Actor', 'get_component_by_class'): part,
    ('LevelEditorSubsystem', 'editor_request_begin_play'): begin, ('LevelEditorSubsystem', 'is_in_play_in_editor'): lambda me: bool(WORLD.get('pie')), ('UnrealEditorSubsystem', 'get_game_world'): game, ('AssetTools', 'import_asset_tasks'): sounds,
    ('GameplayStatics', 'get_player_controller'): lambda me, w, i: WORLD['pie']['pc'], ('GameplayStatics', 'get_all_actors_of_class'): lambda me, w, c: [a for a in WORLD['pie']['actors'] if isinstance(a, c)],
    ('GameplayStatics', 'play_sound2d'): lambda me, w, s, *_: WORLD['pie']['sounds'].append(s._path.split('/')[-1]), ('Controller', 'get_controlled_pawn'): lambda me: WORLD['pie']['ball'],
    ('PlayerController', 'set_view_target_with_blend'): lambda me, a, *_: WORLD['pie'].update(eye=a), ('PlayerController', 'client_set_hud'): show_hud,
    ('PlayerController', 'is_input_key_down'): lambda me, k: K(k) in WORLD['pie']['keys'], ('PlayerController', 'was_input_key_just_pressed'): lambda me, k: K(k) in WORLD['pie']['hit'],
    ('PlayerController', 'get_input_mouse_delta'): lambda me: WORLD['pie']['mouse'], ('SystemLibrary', 'line_trace_single'): ray, ('StructBase', 'to_tuple'): lambda me: me._v['row'],
    ('SceneComponent', 'set_visibility'): lambda me, on, *_: me._v.update(visible=on), ('CameraComponent', 'set_field_of_view'): lambda me, x: me._v.update(field_of_view=x),
    ('Actor', 'set_actor_hidden_in_game'): lambda me, on: me._v.update(hidden=on), ('HUD', 'get_text_size'): text_size, ('HUD', 'project'): onto, ('HUD', 'draw_text'): drawn('text'), ('HUD', 'draw_rect'): drawn('rect'),
    ('HUD', 'draw_line'): drawn('line'),
    ('Quat', 'rotator'): rotator, ('Transform', 'transform_location'): carry,
}


def module():
    m = types.ModuleType('unreal')
    m.__dict__.update(CLASS)
    m.get_editor_subsystem = lambda c: c()
    m.uclass, m.ufunction = uclass, ufunction
    m.register_slate_post_tick_callback = lambda f: (WORLD.setdefault('clock', {}).__setitem__(id(f), f), id(f))[1]
    m.unregister_slate_post_tick_callback = lambda h: WORLD['clock'].pop(h)
    for k in ('log', 'log_warning', 'log_error'):
        setattr(m, k, lambda s, k=k: WORLD['log'].append((k, str(s))))
    return m
