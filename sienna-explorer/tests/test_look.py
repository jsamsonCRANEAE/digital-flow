"""Are the materials wired right? Builds them with the stand-in for Unreal, checks every connection, then writes each graph out as one shader, the way Unreal does, and compiles it with Microsoft's compiler.

    DXC=dxc python3 -B tests/test_look.py          (without DXC only the wiring is checked)"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'unreal/SiennaTwin/Content/Python'), str(ROOT / 'blender')]
import fake_unreal as U
sys.modules['unreal'] = U.module()
import twin_look as L
import surface
import export_unreal

done = []


def check(what, ok, note=''):
    done.append(bool(ok))
    print(('ok    ' if ok else 'FAIL  ') + what + (f'  ({note})' if note else ''))


S = dict(nodes=surface.nodes(), kinds=surface.kinds(), thin=surface.table('real.js', 'THIN'), room=export_unreal.ROOM)
D = json.loads((ROOT / 'web/assets/parts.json').read_text())['materials']
SIZE = dict(MP_BASE_COLOR=3, MP_ROUGHNESS=1, MP_METALLIC=1, MP_NORMAL=3, MP_OPACITY=1, MP_SUBSURFACE_COLOR=3, MP_EMISSIVE_COLOR=3)
PART = dict(EmissiveColor=3, BaseColor=3, Metallic=1, Roughness=1, Normal=3, ClearCoat=1, ClearCoatRoughness=1)
OWN = [('ClearCoatNormalCustomOutput', 'Input', 'under the coat'), ('ThinTranslucentMaterialOutput', 'TransmittanceColor', 'through')]      # nodes that hand their input to Unreal themselves
GIVEN = dict(LocalPosition='q.xyz*300', VertexNormalWS='normalize(q.zxy)', CameraVectorWS='normalize(q.yzx)', PixelDepth='q.w*500', Time='q.w*77', ViewProperty='float2(.6,.4)')


def shader(m):
    """The whole graph as one HLSL program; wrong sizes and missing connections stop here"""
    body, funcs, name = [], [], {}

    def var(e, out=''):
        k, inp = U.sort(e), e._v['from']
        if id(e) not in name:
            v = name[id(e)] = f'v{len(name)}'
            if k == 'Custom':
                want = [str(i._v['input_name']) for i in e._v['inputs']]
                assert set(want) == set(inp), f'{e._v["description"]}: not connected: {set(want) - set(inp)}'
                got, wide = [var(*inp[i]) for i in want], [surface.WIDE.get(i, 1) for i in want]
                assert [w for _, w in got] == wide, f'{e._v["description"]}: {list(zip(want, [w for _, w in got], wide))}'
                more, size = [str(o._v['output_name']) for o in e._v.get('additional_outputs') or []], int(e._v['output_type'][-1])
                f = lambda n: 'float' if n == 1 else f'float{n}'
                funcs.append(f"{f(size)} C{v}({','.join([f(w) + ' ' + i for i, w in zip(want, wide)] + ['inout float ' + o for o in more])}){{\n{e._v['code']}\n}}")
                body.extend(f'float {v}_{o}=0;' for o in more)
                body.append(f"{f(size)} {v}=C{v}({','.join([g for g, _ in got] + [f'{v}_{o}' for o in more])});")
                name[v] = size
            else:
                n = U.PINS[k][1]
                if k == 'ScalarParameter':
                    x = f"q.x*{float(e._v['default_value']) + .37}"
                elif k == 'VectorParameter':
                    x = 'abs(q.yxz)'
                elif k == 'Multiply':
                    (a, n), (b, w) = var(*inp['A']), var(*inp['B'])
                    assert w in (1, n)
                    x = f'{a}*{b}'
                elif k == 'Transform':
                    a, w = var(*inp['Input'])
                    way = e._v['transform_source_type'].split('_')[-1], e._v['transform_type'].split('_')[-1]
                    assert w == 3 and way in (('LOCAL', 'WORLD'), ('WORLD', 'LOCAL'))
                    x = f"mul({a},float3x3({'0,1,0,-1,0,0,0,0,1' if way[0] == 'LOCAL' else '0,-1,0,1,0,0,0,0,1'}))"
                else:
                    x = GIVEN[k]
                body.append(f"{'float' if n == 1 else f'float{n}'} {v}={x};")
                name[v] = n
        v = name[id(e)]
        return (v, name[v]) if out in ('', 'return') else (f'{v}_{out}', 1)

    ends = []
    for prop, (e, out) in m._v['ends'].items():
        if prop.endswith('MATERIAL_ATTRIBUTES'):
            ends += [(k, PART[k], *var(*x)) for k, x in e._v['from'].items()]
        else:
            ends.append((prop, SIZE[prop.split('.')[1]], *var(e, out)))
    for e in m._v['nodes']:
        for kind, pin, what in OWN:
            if U.sort(e) == kind:
                ends.append((what, 3, *var(*e._v['from'][pin])))
    assert all(w == n or n == 1 for _, w, _, n in ends), ends
    total = '+'.join(f'float4({v}{"" if n == 3 else ".xxx" if n == 1 else ""},0)' for _, _, v, n in ends)
    lost = [U.sort(e) for e in m._v['nodes'] if id(e) not in name and U.sort(e) not in ('MakeMaterialAttributes', *(x[0] for x in OWN))]
    return '\n'.join(funcs) + f'\nfloat4 main(float4 q:TEXCOORD0):SV_Target{{{" ".join(body)} return {total};}}', [k for k, *_ in ends], lost


def compile_(text, name, where):
    (where / f'{name}.hlsl').write_text(text)
    r = subprocess.run(f"{os.environ['DXC']} -T ps_6_6 -E main {name}.hlsl -Fc {name}.txt", shell=True, cwd=where, capture_output=True, text=True)
    return r.returncode, r.stderr[-1500:], sum(' = ' in x or 'call void' in x for x in (where / f'{name}.txt').read_text().split('\n')) if r.returncode == 0 else 0


WANT = dict(surface={'BASE_COLOR', 'ROUGHNESS', 'METALLIC', 'NORMAL'}, thin={'BASE_COLOR', 'ROUGHNESS', 'METALLIC', 'NORMAL', 'SUBSURFACE_COLOR'}, glass={'BASE_COLOR', 'ROUGHNESS', 'OPACITY'}, glow={'EMISSIVE_COLOR'}, clear={'BASE_COLOR', 'ROUGHNESS', 'OPACITY', 'through'},
            room={'BASE_COLOR', 'ROUGHNESS', 'METALLIC', 'NORMAL'}, paint={'BaseColor', 'Metallic', 'Roughness', 'Normal', 'ClearCoat', 'ClearCoatRoughness', 'under the coat'})
block = {'BASE_COLOR', 'ROUGHNESS', 'METALLIC', 'NORMAL', 'EMISSIVE_COLOR'}
WANT |= dict(block=block, blockthin=block | {'SUBSURFACE_COLOR'}, blockcoat={'BaseColor', 'Metallic', 'Roughness', 'Normal', 'EmissiveColor', 'ClearCoat', 'ClearCoatRoughness'}, hall=block - {'EMISSIVE_COLOR'}, liquid={'BASE_COLOR', 'ROUGHNESS', 'NORMAL'},
             pool={'BASE_COLOR', 'ROUGHNESS', 'NORMAL', 'OPACITY'}, mist={'BASE_COLOR', 'ROUGHNESS', 'OPACITY'})
plant = {'p_' + k: dict(c=(.4, .4, .4), m=0, r=.5, look=k, **v) for k, v in dict(block=dict(ripple=.5), blockthin=dict(thin=.4), blockcoat=dict(coat=1., coat_rough=.06), hall=dict(kind=3), liquid={}, pool=dict(alpha=.5), mist=dict(alpha=.1)).items()}
room = {k: dict(c=(.4, .4, .4), m=0, r=.5) for k in S['room']} | dict(g_lamp=dict(c=(1, 1, 1), m=0, r=.5, glow=2500))
work, jobs = Path(tempfile.mkdtemp()), []
for more in (True, False):
    U.fresh('/nowhere/')
    U.WORLD['more_outputs'] = more
    L.TROUBLE.clear()
    L.BUILT.clear()
    M = L.materials(D, S) | L.materials(room, S) | L.materials(plant, S)
    way = '' if more else ', on an Unreal without further results'
    check('every connection holds' + way, not L.TROUBLE, '; '.join(L.TROUBLE[:3]) or f'{len(M)} materials')
    bad = []
    for (look, kind), m in L.BUILT.items():
        name = m._path.split('/')[-1]
        text, ends, lost = shader(m)
        bad += [] if ({e.replace('MaterialProperty.MP_', '') for e in ends} == WANT[look] and not lost) else [f'{name} {ends} {lost}']
        jobs.append((f"{name}{'' if more else '_plain'}", text))
    check(f'{len(L.BUILT)} parents complete{way}', not bad, '; '.join(bad[:2]))
if os.environ.get('DXC'):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        R = dict(zip([j[0] for j in jobs], pool.map(lambda j: compile_(j[1], j[0], work), jobs)))
    check(f"Microsoft's compiler takes all {len(R)} shaders", not any(c for c, *_ in R.values()), next((k + ': ' + e for k, (c, e, _) in R.items() if c), ''))
    print('      | instructions: ' + ', '.join(f'{k[2:]} {n}' for k, (_, _, n) in R.items() if 'plain' not in k))

# every number an instance sets must exist in its parent
for k, i in M.items():
    have = {str(e._v['parameter_name']) for e in i._v['parent']._v['nodes'] if 'parameter_name' in e._v}
    sets = set(i._v) - {'parent'}
    if sets - have:
        check(f'{k} sets only what its parent knows', False, str(sets - have))
check('every material has the parent that fits it', {k: M[k]._v['parent']._path.split('/')[-1] for k in ('paint', 'tan', 'alu', 'tank', 'glass', 'privacy', 'g_floor', 'g_wall', 'g_lamp')} ==
      dict(paint='M_TwinPaint_1', tan='M_TwinPaint_1', alu='M_Twin_8', tank='M_TwinThin_3', glass='M_TwinClear', privacy='M_TwinGlass', g_floor='M_TwinRoom', g_wall='M_TwinRoom', g_lamp='M_TwinGlow'))
n = len(U.A(L.ROOT + '/M_Twin_5')._v['nodes'])
L.BUILT.clear()
L.materials(D, S)
check('building again adds nothing', len(U.A(L.ROOT + '/M_Twin_5')._v['nodes']) == n)
S2 = json.loads(json.dumps(S).replace('*.42;', '*.43;'))
L.BUILT.clear()
L.materials(D, S2)
check('a changed recipe is built anew', S2 != S and len(U.A(L.ROOT + '/M_Twin_5')._v['nodes']) == n and any('.43;' in e._v.get('code', '') for e in U.A(L.ROOT + '/M_Twin_5')._v['nodes']))

# the twelve numbers: a point of a turned part must come out where it stands on the van
rng = np.random.default_rng(1)
q = rng.normal(size=4)
q /= np.linalg.norm(q)
at, p = [12., -34., 56., *q], rng.uniform(-50, 50, 3)
a = U.CLASS['StaticMeshActor']()
a._v['static_mesh_component'] = U.CLASS['StaticMeshComponent']()
L.rest(a, at, .5)
R = [a._v['static_mesh_component']._v['data'][i] for i in range(12)]
got = [R[4 * i] * p[0] + R[4 * i + 1] * p[1] + R[4 * i + 2] * p[2] + R[4 * i + 3] for i in range(3)]
check('grain and dust sit at the right place of a turned part', np.abs(np.array(got) - (U.spin(q, p) + at[:3]) * [.01, -.01, .01]).max() < 1e-9 and a._v['static_mesh_component']._v['data'][12] == .5)
print(f'{sum(done)} of {len(done)} passed')
sys.exit(sum(done) != len(done))
