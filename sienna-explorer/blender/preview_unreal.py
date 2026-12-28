"""What should the garage look like in Unreal? A ray-traced answer, drawn from the transfer package alone.

    python preview_unreal.py scene OUT                runs the editor scripts in the stand-in for Unreal (tests/fake_unreal.py) and writes down what they set: every actor, material number, lamp and camera
    python preview_unreal.py load OUT                 loads the shapes of the package into OUT/twin.blend
    python preview_unreal.py draw OUT "Whole van" 960 64 [age]     ray-traces one view with exactly those numbers and the same surface code; writes light in candela per square meter (.npy)
    python preview_unreal.py develop OUT              the pictures, developed at the brightness Unreal's automatic exposure would choose

It is the yardstick for the real thing: where Unreal's picture differs from this one, Unreal's shortcuts are the reason. It is not a picture from Unreal."""
import json, os, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'blender')]
IMPORT = ROOT / 'unreal' / 'SiennaTwin' / 'Import'
CODE = ['surface', 'paint', 'thin', 'glass', 'clear', 'glow', 'room', 'block', 'blockcoat', 'blockthin', 'hall', 'liquid', 'pool', 'mist']
OFF = os.environ.get('OFF', '')                                                            # leave out one technique, to see what it does: noise, bumps, rough, wet, caustics, thin, soft, rim
SECOND = 7.                                                                                  # the moment at which water and spray are drawn


FONT = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'


def at_work(U, tick, round_, size=(1920, 1080)):
    """One moment of hands-on repair: the job is the spark plugs, the ratchet is on the bolt of a coil. Including what the screen says"""
    import twin_moves, twin_play
    from PIL import ImageFont
    U.WORLD['measure'] = lambda text, px: ImageFont.truetype(FONT, 100).getlength(text) * px / 100
    twin_moves.home_now()
    twin_play.start(fresh=True)
    tick(6)
    g, play = U.WORLD['pie'], twin_play.PLAY
    shop, man = play.shop, play.man
    g['size'] = size
    shop.job = next(dict(j) for j in shop.jobs if j['id'] == 'plugs')
    play.rig.goal['hood'] = 1.
    tick(60)
    k = 'coil_2'
    todo = shop.job_left(shop.job)
    shop.restore(todo[:todo.index(k)])
    man.x, man.y, man.eye = -112., -52., 158.
    man.sit = (False, man.eye)
    man.face(shop.bolt(shop.fx[k][-1])[0])
    man.pitch += 1.2
    play.help = False
    play.list_left = 0
    g['hit'] = {'Tab'}
    tick(2)
    g['hit'], g['keys'] = {'LeftMouseButton'}, {'LeftMouseButton'}
    tick(1)
    g['hit'] = set()
    for _ in range(400):
        tick(1)
        f = next((f for f in shop.fx[k] if 0 < f['u'] < 1), None)
        if shop.last and f and f['u'] > .45:
            break
    play.text_left = 0
    w = dict(round_([a for a in g['actors'] if not a._v.get('hidden')]), hud=[[*(x if isinstance(x, (str, int, float)) else [x.r, x.g, x.b, x.a] if x is not None and hasattr(x, 'r') else None for x in d)] for d in U.picture()], size=size, lens=man.fov)
    p, q = U.world(g['eye'])
    print('at work:', play.target, shop.busy, shop.last, play.status())
    w['eye'] = [*map(float, p), *map(float, q)]
    U.end()
    tick(2)
    return w


def with_code(U, tick, round_, code='P0303', size=(1920, 1080)):
    """One moment with a fault code open, the hood up"""
    import twin_moves, twin_play
    from PIL import ImageFont
    U.WORLD['measure'] = lambda text, px: ImageFont.truetype(FONT, 100).getlength(text) * px / 100
    twin_moves.home_now()
    twin_play.start(fresh=True)
    tick(6)
    g, play = U.WORLD['pie'], twin_play.PLAY
    shop, man = play.shop, play.man
    g['size'] = size
    play.rig.goal['hood'] = 1.
    tick(60)
    man.x, man.y, man.eye = -196., 60., 178.
    man.sit = (False, man.eye)
    man.face((20., -45., 78.))
    play.help = False
    shop.code = next(c for c in shop.codes['list'] if c['code'] == code)
    tick(2)
    play.text_left = 0
    w = dict(round_([a for a in g['actors'] if not a._v.get('hidden')]), hud=[[*(x if isinstance(x, (str, int, float)) else [x.r, x.g, x.b, x.a] if x is not None and hasattr(x, 'r') else None for x in d)] for d in U.picture()], size=size, lens=man.fov)
    p, q = U.world(g['eye'])
    w['eye'] = [*map(float, p), *map(float, q)]
    U.end()
    tick(2)
    return w


def paint_hud(im, v):
    """What Unreal would write over the picture"""
    from PIL import Image, ImageDraw, ImageFont
    k, k0 = 3, im.width / v['size'][0]
    top = Image.new('RGBA', (im.width * k, im.height * k))
    s = k * k0
    color = lambda c: tuple(int(255 * (12.92 * x if x < .0031308 else 1.055 * x ** (1 / 2.4) - .055) + .5) for x in c[:3]) + (int(255 * c[3]),)
    for kind, *a in v['hud']:
        one = Image.new('RGBA', top.size)
        d = ImageDraw.Draw(one)
        if kind == 'rect':
            c, x, y, w, h = a
            d.rectangle([x * s, y * s, (x + w) * s, (y + h) * s], fill=color(c))
        elif kind == 'line':
            x0, y0, x1, y1, c, t = a
            d.line([x0 * s, y0 * s, x1 * s, y1 * s], fill=color(c), width=max(1, round(t * s)))
        else:
            text, c, x, y, _, z = a[:6]
            d.text((x * s, y * s), text, fill=color(c), font=ImageFont.truetype(FONT, max(1, 10 * z * s)))
        top = Image.alpha_composite(top, one)
    return Image.alpha_composite(im.convert('RGBA'), top.resize(im.size, Image.LANCZOS)).convert('RGB')


def scene(out):
    sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'unreal/SiennaTwin/Content/Python')]
    import fake_unreal as U
    sys.modules['unreal'] = U.module()
    home = Path(tempfile.mkdtemp())
    (home / 'Import').symlink_to(IMPORT)
    U.fresh(str(home) + '/')
    import twin_import, twin_garage, twin_moves, twin_look
    twin_import.main()
    twin_garage.main()
    of = {id(m): look for (look, _), m in twin_look.BUILT.items()}
    kind = {id(m): k for (_, k), m in twin_look.BUILT.items()}
    look = lambda i: dict(name=i._path.split('/MI_')[1], look=of[id(i._v['parent'])], kind=kind[id(i._v['parent'])], **{k: (v if isinstance(v, (int, float)) else [v.r, v.g, v.b]) for k, v in i._v.items() if k != 'parent'})
    mats, views = {}, {}

    def tick(n):
        for _ in range(n):
            for f in list(U.WORLD.get('clock', {}).values()):
                f(1 / 30)

    def round_(actors):
        """Everything that can be seen, every lamp that is on, and how the camera is set"""
        rows, lamps = [], []
        for a in actors:
            p, q = U.world(a)
            c, w = a._v.get('static_mesh_component'), a._v.get('part', {})
            if c and c._v.get('static_mesh') and c._v.get('visible') is not False:
                sm = c._v['static_mesh']
                M = [look(s._v['material_interface']) for s in sm._v['static_materials']]
                mats.update({m['name']: m for m in M})
                rows.append(dict(id=a._v['label'], file=sm._path.split('/')[4], mesh=sm._path.split('/')[-1], at=[*map(float, p), *map(float, q)], mats=[m['name'] for m in M], data=[float(c._v['data'][i]) if 'data' in c._v else {0: .01, 5: -.01, 10: .01}.get(i, 0.) for i in range(13)], face=c._v.get('cast_shadow') is False))
            for k in ('RectLightComponent', 'DirectionalLightComponent'):
                if k in w and w[k]._v.get('visible') is not False:
                    v = w[k]._v
                    lamps.append(dict(kind=k[:4], at=[*map(float, p), *map(float, q)], power=v['intensity'], color=[v['light_color'].r, v['light_color'].g, v['light_color'].b], wide=v.get('source_width'), high=v.get('source_height')))
            if a._v['label'] == 'Garage camera':
                s = a._v['settings']._v
                ev = [s['auto_exposure_min_brightness'], s['auto_exposure_max_brightness'], s['auto_exposure_bias']]
        return dict(rows=rows, lamps=lamps, ev=ev)
    for name in twin_moves.rig().garage['views']:
        at, turn = twin_moves.view(name)
        tick(900)
        views[name] = dict(round_(U.WORLD['levels'][U.WORLD['level']]), eye=[at.x, at.y, at.z, *U.quat(turn)], lens=twin_moves.rig().garage['lens'])
    views['Hands-on repair'] = at_work(U, tick, round_)
    views['Fault code'] = with_code(U, tick, round_)
    (out / 'scene.json').write_text(json.dumps(dict(mats=mats, views=views)))
    print(len(mats), 'materials,', {k: (len(v['rows']), len(v['lamps'])) for k, v in views.items()})


# Unreal counts in centimeters with y to the driver side; Blender here in meters with y to the passenger side
place = lambda at: ((at[0] / 100, -at[1] / 100, at[2] / 100), (at[6], -at[3], at[4], -at[5]))


def load(out):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in sorted(IMPORT.glob('*.glb')):
        had = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(f), import_shading='NORMALS')
        for o in set(bpy.data.objects) - had:
            if o.type == 'MESH':
                o.data.name = f"{f.stem}/{o.name.split('.')[0]}"
                o.data.use_fake_user = True
            bpy.data.objects.remove(o)
    for m in list(bpy.data.materials):
        m.name = 'raw ' + m.name
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'twin.blend'), compress=False)
    print(len(bpy.data.meshes), 'shapes')


class Param:
    """What Blender's script node wants to know about one input or output of a shader, read from the compiled file. Its own reader, oslquery, is not part of the bpy package."""

    def __init__(self, line):
        from types import SimpleNamespace as N
        w = line.split('\t')
        self.isoutput, t, self.name = w[0] == 'oparam', w[1], w[2]
        num = [float(x) for x in w[3].split()]
        self.value = num[0] if t in ('float', 'int') else (num * 3)[:3]
        self.varlenarray = self.isstruct = self.isclosure = False
        self.metadata = []
        sem = N(COLOR='color', POINT='point', VECTOR='vector', NORMAL='normal', NONE='none')
        self.type = N(arraylen=0, vecsemantics=type('S', (str,), vars(sem))(t if t in vars(sem).values() else 'none'), aggregate=type('A', (str,), dict(SCALAR='s'))('s' if t in ('float', 'int') else 'v'),
                      basetype=type('B', (str,), dict(INT='int', FLOAT='float', STRING='string'))(t if t in ('int', 'float') else 'float'))


def script(out):
    """The surface code for the ray tracer, from the same source as the one for Unreal"""
    import surface, types
    q = types.ModuleType('oslquery')

    class OSLQuery:
        def __init__(self, path):
            self.parameters = [Param(x) for x in Path(path).read_text().split('\n') if x.startswith(('param', 'oparam'))]
    q.OSLQuery = OSLQuery
    sys.modules['oslquery'] = q
    f = out / f'twin{OFF}.osl'
    code = surface.osl()
    swap = dict(noise=('blockDetail(p,q,s,c,r);', 'blockDetail(p,q,s,none,r);', 'hallDetail(Kind,p,n,c,r);', 'hallDetail(Kind,p,n,none,r);'), rough=('blockDetail(p,q,s,c,r);', 'blockDetail(p,q,s,c,same);', 'hallDetail(Kind,p,n,c,r);', 'hallDetail(Kind,p,n,c,same);'),
                bumps=('if(s<.5)Top=Under=bend(n,blockSlope', 'if(0)Top=Under=bend(n,blockSlope', 'if(s<.5)Top=Under=bend(n,hallSlope', 'if(0)Top=Under=bend(n,hallSlope'), caustics=('Ripple*(caustic', '0*(caustic')).get(OFF, ())
    if OFF == 'wet':
        code = code.replace('float wetFloor(', 'float wetFloor(vector p){return 0;}\nfloat wetBefore(', 1)
    shader = '''
vector bend(vector n,vector g,vector r0,vector r1,vector r2){vector l=vector(r0[0]*g[0]+r1[0]*g[1]+r2[0]*g[2],r0[1]*g[0]+r1[1]*g[1]+r2[1]*g[2],r0[2]*g[0]+r1[2]*g[1]+r2[2]*g[2]);
 vector w=transform("object","common",l);return normalize(n-(w-dot(w,n)*n));}
shader twin(int Look=0,float Kind=0,color Color=.5,float Roughness=.5,float Metallic=0,float Opacity=1,float Grain=0,float Depth=0,float Blotches=0,float Shine=0,float Fine=.001,float Ripple=0,float Second=0,float Pick=0,
 vector L=0,vector R0=0,vector R1=0,vector R2=0,vector T=0,float Age=0,output color C=0,output float Rough=0,output float Metal=0,output float Coat=0,output float Cover=1,output float Edge=0,output vector Under=0,output vector Top=0){
 vector p=vector(dot(R0,L),dot(R1,L),dot(R2,L))+T,n=N,c=vector(Color[0],Color[1],Color[2]);vector none=c;float d=clamp(abs(dot(N,I)),0.,1.),s=1.,len=0.,r=Roughness,same=Roughness,m=Metallic,o=1.;
 if(raytype("camera")){getattribute("path:ray_length",len);s=len*Fine*sqrt(.5+.5/max(d*d,.01));}
 Top=n;Under=n;Cover=Opacity;
 if(Look==6){vector a=vector(Grain,Depth,Blotches),q=vector(p[0],p[2],-p[1]);roomDetail(a,Shine,q,c,r);if(s<.5){vector g=roomSlope(a,Shine,q,s);Under=bend(n,vector(g[0],-g[2],g[1]),R0,R1,R2);}}
 else if(Look==3||Look==4){float w=glassDirt(p,Age);r=mix(r,.9,w);Cover=max(Look==4?0.:Opacity,w*.8);c=mix(c,vector(.115,.088,.062),w);}
 else if(Look>=7&&Look<=9){vector q=normalize(transform("common","object",N));blockDetail(p,q,s,c,r);c*=1+Ripple*(caustic(p,Second)-1)*smoothstep(-3.5,-2.3,-p[2]);if(s<.5)Top=Under=bend(n,blockSlope(p,q,s),R0,R1,R2);}
 else if(Look==10){hallDetail(Kind,p,n,c,r);if(s<.5)Top=Under=bend(n,hallSlope(Kind,p,n,s),R0,R1,R2);}
 else if(Look==11||Look==12){Top=Under=bend(n,liquidSlope(p,Second,s),R0,R1,R2);}
 else if(Look==13){Cover=Opacity*mist(p,d,Second);}
 else if(Look!=5){if(Look==1)c*=pearl(d);surfaceDetail(Kind,p,n[2],Age,c,r,m,o);if(s<.5){vector g=surfaceSlope(Kind,p,s);Top=bend(n,g,R0,R1,R2);Under=Look==1?bend(n,g+flakeSlope(p,s),R0,R1,R2):Top;}}
 Edge=Pick*pow(1-d,3);
 C=color(c[0],c[1],c[2]);Rough=r;Metal=m;Coat=o;}
'''
    for a, b in zip(swap[::2], swap[1::2]):
        assert shader.count(a) == 1, a
        shader = shader.replace(a, b)
    f.write_text(code + shader)
    return str(f)


def material(m, osl, fine):
    import bpy
    M = bpy.data.materials.new(m['name'])
    M.use_nodes = True
    nt = M.node_tree
    nt.nodes.clear()
    N, W = (lambda k, **v: (lambda n: ([setattr(n, a, b) for a, b in v.items()], n)[1])(nt.nodes.new('ShaderNode' + k))), nt.links.new
    end = N('OutputMaterial')
    if m['look'] == 'glow':
        e = N('Emission')
        e.inputs['Color'].default_value, e.inputs['Strength'].default_value = (*[x / max(m['Glow']) for x in m['Glow']], 1), max(m['Glow'])
        W(e.outputs[0], end.inputs[0])
        return M
    s = N('Script', mode='EXTERNAL')
    s.filepath = osl
    assert s.inputs, 'the surface code did not compile'
    s.inputs['Look'].default_value, s.inputs['Kind'].default_value, s.inputs['Fine'].default_value = CODE.index(m['look']), m['kind'], fine
    s.inputs['Second'].default_value = SECOND
    if m['look'] == 'hall':
        s.inputs['Kind'].default_value = m['Kind']
    for k in ('Roughness', 'Metallic', 'Opacity', 'Grain', 'Depth', 'Blotches', 'Shine', 'Ripple'):
        if k in m:
            s.inputs[k].default_value = m[k]
    s.inputs['Color'].default_value = (*m['Color'], 1)
    W(N('TexCoord').outputs['Object'], s.inputs['L'])
    for k in ('R0', 'R1', 'R2', 'T', 'Age', 'Pick'):
        a = N('Attribute', attribute_type='OBJECT', attribute_name=k)
        W(a.outputs['Fac' if k in ('Age', 'Pick') else 'Vector'], s.inputs[k])
    b, o = N('BsdfPrincipled'), s.outputs
    for x, y in (('C', 'Base Color'), ('Rough', 'Roughness'), ('Metal', 'Metallic'), ('Under', 'Normal')):
        W(o[x], b.inputs[y])
    if OFF != 'rim':                                                                           # the thing one looks at glows along its edges
        k = N('Math', operation='MULTIPLY')
        k.inputs[1].default_value, b.inputs['Emission Color'].default_value = 100, (.15, .55, 1, 1)
        W(o['Edge'], k.inputs[0])
        W(k.outputs[0], b.inputs['Emission Strength'])
        M.cycles.emission_sampling = 'NONE'                                                    # it is seen, but it is no lamp
    if m['look'] == 'mist':
        g, t, x = N('BsdfTranslucent'), N('BsdfTransparent'), N('MixShader')
        for a, c in ((o['C'], g.inputs[0]), (o['Cover'], x.inputs[0]), (t.outputs[0], x.inputs[1]), (g.outputs[0], x.inputs[2]), (x.outputs[0], end.inputs[0])):
            W(a, c)
        return M
    if m['look'] == 'blockcoat':
        b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value, b.inputs['Coat IOR'].default_value = m['Coat'], m['CoatRoughness'], 1.5
        W(o['Top'], b.inputs['Coat Normal'])
    if m['look'] == 'paint':
        W(o['Coat'], b.inputs['Coat Weight'])
        W(o['Top'], b.inputs['Coat Normal'])
        b.inputs['Coat Roughness'].default_value, b.inputs['Coat IOR'].default_value = m['CoatRoughness'], 1.5
    shade = b.outputs[0]
    if m['look'] in ('thin', 'blockthin') and OFF != 'thin':                                                                    # light from behind, as the two-sided shading model does it
        t, mix = N('BsdfTranslucent'), N('AddShader')
        k = N('MixRGB', blend_type='MULTIPLY')
        k.inputs[0].default_value, k.inputs[2].default_value = 1, (*[m['Thin']] * 3, 1)
        W(o['C'], k.inputs[1])
        W(k.outputs[0], t.inputs[0])
        W(shade, mix.inputs[0])
        W(t.outputs[0], mix.inputs[1])
        shade = mix.outputs[0]
    if m['look'] in ('glass', 'pool'):
        W(o['Cover'], b.inputs['Alpha'])
    if m['look'] == 'clear':                                                                   # full reflection on top, a tinted view through it, dirt covers both
        t, g, f, one, two = N('BsdfTransparent'), N('BsdfGlossy'), N('Fresnel'), N('MixShader'), N('MixShader')
        t.inputs[0].default_value = (*m['Through'], 1)
        W(o['Rough'], g.inputs['Roughness'])
        for a, c in ((f.outputs[0], one.inputs[0]), (t.outputs[0], one.inputs[1]), (g.outputs[0], one.inputs[2]), (o['Cover'], two.inputs[0]), (one.outputs[0], two.inputs[1]), (shade, two.inputs[2])):
            W(a, c)
        shade = two.outputs[0]
    if m['look'] in ('glass', 'clear', 'pool'):                                                        # Unreal draws only the faces turned to the eye: the back of a pane must not count a second time
        back, side, none = N('NewGeometry'), N('MixShader'), N('BsdfTransparent')
        for a, c in ((back.outputs['Backfacing'], side.inputs[0]), (shade, side.inputs[1]), (none.outputs[0], side.inputs[2])):
            W(a, c)
        shade = side.outputs[0]
    W(shade, end.inputs[0])
    return M


def outside(v):
    """The van alone on a road, from the angle of the owner's own photo: the check of its two colors"""
    from mathutils import Vector
    at, to = Vector((-3.42, -3.98, 1.14)), Vector((1.12, -.06, .74))
    q = (to - at).to_track_quat('X', 'Z')
    return dict(v, rows=[r for r in v['rows'] if not r['id'].startswith('Garage')], lamps=[], ev=[-99, 99, 0], eye=[at.x * 100, -at.y * 100, at.z * 100, -q.x, q.y, -q.z, q.w], lens=50.7)


def open_air(sc):
    """Soft evening sky, a band of dark trees, dry grass, gray road: measured by eye from that photo, in cd/m2"""
    import bpy
    nt = sc.world.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    xyz, ramp, co = nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB'), nt.nodes.new('ShaderNodeTexCoord')
    e = ramp.color_ramp.elements
    for x, c in ((.0, (.10, .10, .11)), (.46, (.30, .25, .13)), (.505, (.36, .30, .14)), (.525, (.055, .07, .03)), (.60, (.06, .075, .035)), (.64, (.95, .97, 1.)), (1., (.62, .74, 1.))):
        k = e.new(x)
        k.color = (*c, 1)
    e.remove(e[0])
    e.remove(e[len(e) - 1])
    half = nt.nodes.new('ShaderNodeMath')
    half.operation, half.inputs[1].default_value, half.inputs[2].default_value = 'MULTIPLY_ADD', .5, .5
    for a, b in ((co.outputs['Generated'], xyz.inputs[0]), (xyz.outputs[2], half.inputs[0]), (half.outputs[0], ramp.inputs[0]), (ramp.outputs[0], bg.inputs[0])):
        nt.links.new(a, b)
    bg.inputs[1].default_value = 300
    me = bpy.data.meshes.new('road')
    me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('road')
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.12, .12, .13, 1), .85
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new('road', me))
    L = bpy.data.lights.new('low sun', 'SUN')
    L.energy, L.angle, L.color = 420, .35, (1, .93, .82)
    o = bpy.data.objects.new('low sun', L)
    from mathutils import Vector
    o.rotation_mode, o.rotation_quaternion = 'QUATERNION', Vector((.50, .30, -.81)).to_track_quat('-Z', 'Y')
    sc.collection.objects.link(o)


def draw(out, name, width=960, spp=64, age=0.):
    import bpy, math, time
    t0 = time.time()
    d = json.loads((out / 'scene.json').read_text())
    v, (w, h) = d['views'].get(name) or outside(d['views']['Whole van']), (width, width * 9 // 16)
    bpy.ops.wm.open_mainfile(filepath=str(out / 'twin.blend'))
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.shading_system = True
    osl, fine = script(out), 2 * math.tan(math.radians(v['lens']) / 2) / w
    M = {k: material(m, osl, fine) for k, m in d['mats'].items()}
    low, coats = {me.name.lower(): me for me in bpy.data.meshes}, {}
    for r in v['rows']:
        me = low[f"{r['file']}/{r['mesh']}".lower()]
        if not me.get('dressed'):
            assert me.name.endswith('/bare') or [m.name[4:].split('.')[0] for m in me.materials] == r['mats'], f"{r['id']}: {[m.name for m in me.materials]} but Unreal has {r['mats']}"
            for i, k in enumerate(r['mats']):
                me.materials[i] = M[k]
            me['dressed'] = 1
        elif [m.name for m in me.materials] != r['mats']:                                      # bodies share one shape but not one coat: one copy of the shape for every coat
            key = f"{me.name} {' '.join(r['mats'])}"
            if key not in coats:
                coats[key] = me.copy()
                for i, k in enumerate(r['mats']):
                    coats[key].materials[i] = M[k]
            me = coats[key]
        o = bpy.data.objects.new(r['id'], me)
        o.location, (o.rotation_mode, o.rotation_quaternion) = place(r['at'])[0], ('QUATERNION', place(r['at'])[1])
        R = np.array(r['data'][:12]).reshape(3, 4)
        for i in range(3):
            o[f'R{i}'] = [float(x) for x in R[i, :3] * [100, -100, 100]]
        o['Pick'] = float(r['data'][13]) if len(r['data']) > 13 else 0.
        o['T'], o['Age'] = [float(x) for x in R[:, 3]], float(age if not r['id'].startswith('Garage') else 0)
        if r['face']:
            o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = o.visible_volume_scatter = False
        sc.collection.objects.link(o)
    from mathutils import Quaternion, Vector
    aim = lambda at: Quaternion(place(at)[1]) @ Vector((1, 0, 0))                               # Unreal's lamps and cameras look along x, Blender's along minus z
    for i, k in enumerate(v['lamps']):
        if k['kind'] == 'Rect':
            L = bpy.data.lights.new(f'lamp{i}', 'AREA')
            L.shape, L.energy = 'RECTANGLE', k['power']                                          # as many watts as the lamp has lumens: then light in the picture comes out in candela per square meter
            q = Quaternion(place(k['at'])[1])
            side, up = q @ Vector((0, 1, 0)), q @ Vector((0, 0, 1))
            L.size, L.size_y = (.02, .02) if OFF == 'soft' else (k['wide'] / 100, k['high'] / 100)
        else:
            L = bpy.data.lights.new(f'lamp{i}', 'SUN')
            L.energy, L.angle = k['power'], math.radians(.53)
        L.color, L.use_shadow = k['color'], True
        o = bpy.data.objects.new(f'lamp{i}', L)
        o.location = place(k['at'])[0]
        o.rotation_mode = 'QUATERNION'
        if k['kind'] == 'Rect':
            from mathutils import Matrix
            f = aim(k['at'])
            X, Z = side.normalized(), -f.normalized()
            o.rotation_quaternion = Matrix((X, Z.cross(X), Z)).transposed().to_quaternion()
        else:
            o.rotation_quaternion = aim(k['at']).to_track_quat('-Z', 'Y')
        o.visible_camera, o.visible_glossy = False, k.get('mirror', True)
        sc.collection.objects.link(o)
    sc.world = bpy.data.worlds.new('dark')
    sc.world.use_nodes = True
    next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = 0
    if name not in d['views']:
        open_air(sc)
    cam = bpy.data.objects.new('eye', bpy.data.cameras.new('eye'))
    cam.data.angle, cam.data.clip_start, cam.location = math.radians(v['lens']), .02, place(v['eye'])[0]
    cam.rotation_mode, cam.rotation_quaternion = 'QUATERNION', aim(v['eye']).to_track_quat('-Z', 'Y')
    sc.collection.objects.link(cam)
    sc.camera = cam
    c, r = sc.cycles, sc.render
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_denoising, c.denoiser, c.denoising_input_passes = spp, True, .02, True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect, c.light_sampling_threshold = 6, 4, 4, 16, 3e4, .01
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = w, h, 100, False
    r.image_settings.file_format, r.image_settings.color_depth = 'OPEN_EXR', '32'
    sc.view_settings.view_transform = 'Raw' if 'Raw' in [x.name for x in type(sc.view_settings).bl_rna.properties['view_transform'].enum_items] else sc.view_settings.view_transform
    stem = out / (name.replace(' ', '_') + (f'_{age:g}' if age else '') + (f'_without_{OFF}' if OFF else ''))
    r.filepath = str(stem) + '.exr'
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath)
    a = np.empty(w * h * 4, 'f4')
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_get(a)
    np.save(str(stem) + '.npy', a.reshape(h, w, 4)[::-1, :, :3])
    print(f'{name}: ready after {t1 - t0:.0f} s, drawn in {time.time() - t1:.0f} s, brightness {np.median(a.reshape(-1, 4)[:, :3] @ [.2126, .7152, .0722]):.1f} cd/m2 in the middle')


def aces(x):
    """The film curve of the Academy, in Stephen Hill's well known short form; Epic says its own curve follows the same standard. Scaled so that middle gray stays middle gray"""
    A = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]])
    B = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
    f = lambda v: (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .4329510) + .238081)
    lo, hi = .01, 5.
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(.18 * mid) < .18 else (lo, mid)
    return np.clip(f((x * lo) @ A.T) @ B.T, 0, 1)


def develop(out):
    """Unreal takes the brightness between the darkest 10 and the brightest 10 percent of the picture as middle gray, within the limits set in the volume"""
    from PIL import Image
    V = json.loads((out / 'scene.json').read_text())['views']
    for f in sorted(out.glob('*.npy')):
        a = np.load(f)
        lo, hi, bias = next((v['ev'] for k, v in V.items() if f.stem.startswith(k.replace(' ', '_'))), (-99, 99, 0))
        y = np.sort((a @ [.2126, .7152, .0722]).ravel())
        y = y[len(y) // 10: len(y) * 9 // 10]
        want = np.log2(max(np.exp(np.log(np.maximum(y, 1e-3)).mean()), 1e-3) / .18)
        ev = min(max(want, lo), hi)
        x = aces(a / 2 ** ev * 2 ** bias)
        x = np.where(x < .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
        im = Image.fromarray((x * 255 + .5).astype('u1'))
        v = next((v for k, v in V.items() if f.stem == k.replace(' ', '_')), {})
        (paint_hud(im, v) if v.get('hud') else im).save(f.with_suffix('.png'))
        print(f'{f.stem}: exposure {want:.2f} wanted, {ev:.2f} used; {(x > .995).all(-1).mean() * 100:.1f} % burnt out, {(x.max(-1) < .03).mean() * 100:.1f} % black')


if __name__ == '__main__':
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    dict(scene=scene, load=load, develop=develop, draw=lambda o: draw(o, sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]) if len(sys.argv) > 6 else 0.))[sys.argv[1]](out)
