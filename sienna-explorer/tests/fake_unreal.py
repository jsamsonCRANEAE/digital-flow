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


def call(cls, name, me):
    do = next((DO[c, name] for c in line(cls) if (c, name) in DO), None)
    P = [p for p in params(cls, name) if p not in ('self', 'cls') and not p.startswith('self)')]

    def f(*a, **k):
        assert len(a) + len(k) <= len(P), f'{cls}.{name} takes {P}, got {len(a)} and {list(k)}'
        assert all(any(q.rstrip('=') == n for q in P) for n in k), f'{cls}.{name} takes {P}, got {list(k)}'
        assert all(p.endswith('=') or p.rstrip('=') in k for p in P[len(a):]), f'{cls}.{name} needs {P}, got {len(a)} and {list(k)}'
        return do(me, *a, **k) if do else None
    return f


class Meta(type):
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
    u = 2 * np.cross(q[:3], v)
    return v + q[3] * u + np.cross(q[:3], u)


def mul(a, b):
    return np.array([*(a[3] * b[:3] + b[3] * a[:3] + np.cross(a[:3], b[:3])), a[3] * b[3] - a[:3] @ b[:3]])


def world(a):
    """Place and turn of an actor in the level; what hangs on another one is carried along"""
    if a is None:
        return np.zeros(3), np.array([0, 0, 0, 1.])
    assert a in WORLD['levels'][WORLD['level']], 'this actor is gone'
    p, q = world(a._v['up'])
    return p + spin(q, a._v['p']), mul(q, a._v['q'])


def where(a):
    t = CLASS['Transform']()
    p, q = world(a)
    t._v.update(p=p, q=q, s=a._v['scale'])
    return t


def settle(a, p=None, q=None):
    """Give an actor a place or a turn in the level"""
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


def part(a, cls):
    return a._v.setdefault('part', {}).setdefault(cls.__name__, cls())


def destroy(me, L):
    here = WORLD['levels'][WORLD['level']]
    gone = set(map(id, L))
    for a in here:
        if a._v['up'] is not None and id(a._v['up']) in gone and id(a) not in gone:              # Unreal lets go of what hangs on a deleted actor, where it is
            a._v['p'], a._v['q'] = world(a)
            a._v['up'] = None
    here[:] = [a for a in here if id(a) not in gone]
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
PINS = {'Multiply': (['A', 'B'], 0), 'Transform': (['Input'], 3), 'ScalarParameter': ([], 1), 'VectorParameter': ([], 3), 'LocalPosition': ([], 3), 'VertexNormalWS': ([], 3), 'CameraVectorWS': ([], 3), 'PixelDepth': ([], 1),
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
    ('PrimitiveComponent', 'set_default_custom_primitive_data_float'): give, ('LightComponent', 'set_light_color'): lambda me, c, srgb=True: me._v.update(light_color=c),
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
    ('Quat', 'rotator'): rotator, ('Transform', 'transform_location'): carry,
}


def module():
    m = types.ModuleType('unreal')
    m.__dict__.update(CLASS)
    m.get_editor_subsystem = lambda c: c()
    m.register_slate_post_tick_callback = lambda f: (WORLD.setdefault('clock', {}).__setitem__(id(f), f), id(f))[1]
    m.unregister_slate_post_tick_callback = lambda h: WORLD['clock'].pop(h)
    for k in ('log', 'log_warning', 'log_error'):
        setattr(m, k, lambda s, k=k: WORLD['log'].append((k, str(s))))
    return m
