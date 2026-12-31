"""Principled materials. Values are (base colour, metallic, roughness, extras)."""
import bpy

MATS = {
    'paint': ((.220, .0085, .0022), .35, .30, dict(coat=1.0, coat_rough=.03)),
    'paint_in': ((.150, .0070, .0062), .2, .5, {}),
    'primer': ((.165, .0080, .0070), .1, .5, {}),
    'tan': ((.262, .240, .178), .55, .34, dict(coat=1.0, coat_rough=.05)),
    'black': ((.018, .018, .019), 0, .55, {}),
    'trim': ((.030, .048, .070), 0, .5, {}),
    'chrome': ((.82, .83, .84), 1, .08, {}),
    'mirror': ((.90, .90, .91), 1, .02, {}),
    'white': ((.80, .80, .78), 0, .45, {}),
    'glass': ((.05, .07, .065), 0, .01, dict(alpha=.30)),
    'undercoat': ((.040, .038, .036), 0, .82, {}),
    'privacy': ((.010, .011, .012), 0, .01, dict(alpha=.80)),
    'lens': ((.30, .32, .34), 0, .02, dict(alpha=.10)),
    'red': ((.55, .010, .012), 0, .10, dict(alpha=.88)),
    'amber': ((.95, .43, .022), 0, .08, dict(alpha=.62)),
    'reflector': ((.80, .81, .82), .9, .22, {}),
    'bulb': ((.95, .93, .85), 0, .1, {}),
    'steel': ((.42, .43, .44), 1, .38, {}),
    'dark_steel': ((.085, .088, .092), .8, .48, {}),
    'iron': ((.20, .185, .17), .85, .62, {}),
    'rust': ((.23, .12, .07), .55, .75, {}),
    'heat': ((.37, .25, .165), 1, .42, {}),                                     # bare exhaust steel, tinted tan by the heat
    'alu': ((.74, .75, .76), 1, .38, {}),
    'alu_rough': ((.48, .49, .50), .9, .62, {}),
    'oiled': ((.46, .45, .42), 1, .24, {}), 'oiled_dark': ((.17, .165, .155), .9, .34, {}), 'gasket': ((.30, .31, .33), .9, .42, {}),      # steel inside the engine and gearbox: never rusts
    'machined': ((.74, .75, .76), 1, .22, {}),
    'copper': ((.72, .36, .20), 1, .35, {}),
    'brass': ((.72, .55, .25), 1, .35, {}),
    'rubber': ((.022, .022, .023), 0, .85, {}),
    'belt': ((.035, .035, .037), 0, .75, {}),
    'plastic': ((.030, .030, .032), 0, .48, {}),
    'plenum': ((.36, .37, .39), .75, .45, {}),
    'cover_silver': ((.36, .345, .315), .55, .42, {}),
    'aged': ((.72, .60, .34), 0, .45, {}),
    'tank': ((.78, .78, .73), 0, .40, {}),
    'panel': ((.034, .034, .034), 0, .62, {}),
    'red_plastic': ((.36, .012, .012), 0, .42, {}),
    'purple': ((.12, .05, .32), 0, .4, {}),
    'reservoir': ((.86, .85, .78), 0, .4, dict(alpha=.72)),
    'coolant': ((.75, .10, .16), 0, .2, {}),
    'ceramic': ((.88, .87, .84), 0, .25, {}),
    'friction': ((.13, .12, .11), .2, .9, {}),
    'shield': ((.62, .63, .64), .95, .42, {}),
    'loom': ((.028, .028, .030), 0, .7, {}),
    'orange': ((.85, .25, .03), 0, .5, {}),
    'yellow': ((.90, .62, .03), 0, .45, {}),
    'blue': ((.04, .15, .50), 0, .45, {}),
    'green': ((.03, .30, .12), 0, .5, {}),
    'pale_green': ((.42, .56, .41), 0, .42, {}),
    'w_blue': ((.028, .122, .584), 0, .42, {}),                       # wires; the other colors of wires are plastics that were here already
    'w_black': ((.012, .013, .014), 0, .38, {}),
    'w_orange': ((.855, .230, .018), 0, .42, {}),
    'w_brown': ((.195, .069, .018), 0, .45, {}),
    'w_gray': ((.275, .309, .337), 0, .45, {}),
    'w_pink': ((.863, .323, .479), 0, .42, {}),
    'filter': ((.78, .70, .52), 0, .9, {}),
    'cloth': ((.215, .195, .170), 0, .95, {}),
    'cloth_dark': ((.135, .122, .108), 0, .95, {}),
    'cloth_light': ((.52, .49, .44), 0, .95, {}),
    'carpet': ((.115, .105, .092), 0, 1.0, {}),
    'trim_tan': ((.330, .300, .260), 0, .62, {}),
    'trim_dark': ((.120, .110, .098), 0, .6, {}),
    'screen': ((.012, .016, .020), 0, .15, {}),
    'dial': ((.88, .88, .86), 0, .4, {}),
}


def build():
    out = {}
    for k, (c, metal, rough, x) in MATS.items():
        m = bpy.data.materials.get(k) or bpy.data.materials.new(k)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        if 'coat' in x:
            b.inputs['Coat Weight'].default_value = x['coat']
            b.inputs['Coat Roughness'].default_value = x['coat_rough']
        if 'alpha' in x:
            b.inputs['Alpha'].default_value = x['alpha']
        m.diffuse_color = (*c, 1)
        out[k] = m
    return out


# ---------------------------------------------------------------------------------------------------------------------------
# Render-only look. build() above stays flat because the browser export reads it. realistic() rewires the same materials into
# procedural node trees for Cycles, so call it from render.py and film.py only, never from export_web.py or bake.py.
# Everything runs on object coordinates in metres. A clean object (a hand tool) carries the custom property clean = 1.

class Tree:
    """Small helper for wiring shader nodes. Node calls return output sockets, and any input takes a socket or a number."""

    def __init__(s, m, detail=True):
        m.use_nodes = True
        s.m, s.nt, s.detail = m, m.node_tree, detail
        s.nt.nodes.clear()
        s.cache = {}

    def n(s, kind, out=0, ins=(), **props):
        nd = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in dict(ins).items():
            i = nd.inputs[k] if isinstance(k, int) else next((q for q in nd.inputs if q.name == k and q.enabled), None) or nd.inputs[k]
            s.put(i, v)
        return nd.outputs[out]

    def put(s, i, v):
        if hasattr(v, 'is_output'):
            s.nt.links.new(v, i)
        elif i.type == 'RGBA' and len(v) == 3:
            i.default_value = (*v, 1)
        else:
            i.default_value = v

    def once(s, key, fn):
        if key not in s.cache:
            s.cache[key] = fn()
        return s.cache[key]

    # coordinates: P is shifted per object so two identical parts never share a pattern; O is the plain object position
    @property
    def O(s):
        return s.once('O', lambda: s.n('TexCoord', 'Object'))

    @property
    def P(s):
        r = s.once('rnd', lambda: s.n('ObjectInfo', 'Random'))
        return s.once('P', lambda: s.n('VectorMath', ins={0: s.O, 1: s.n('VectorMath', operation='SCALE', ins={0: (7.3, 3.1, 5.7), 'Scale': r})}))

    @property
    def up(s):
        return s.once('up', lambda: s.xyz(s.n('TexCoord', 'Normal'))[2])

    @property
    def dirty(s):
        """1 on the car, 0 on clean tools."""
        return s.once('dirty', lambda: s.sub(1, s.n('Attribute', 'Fac', attribute_type='OBJECT', attribute_name='clean')))

    def xyz(s, v):
        nd = s.nt.nodes.new('ShaderNodeSeparateXYZ')
        s.put(nd.inputs[0], v)
        return nd.outputs

    def vec(s, x, y, z):
        return s.n('CombineXYZ', ins={0: x, 1: y, 2: z})

    def scale(s, v, k):
        return s.n('VectorMath', operation='MULTIPLY', ins={0: v, 1: k})

    # numbers
    def op(s, o, a, b=0., c=None, clamp=False):
        return s.n('Math', operation=o, use_clamp=clamp, ins={0: a, 1: b} if c is None else {0: a, 1: b, 2: c})

    def add(s, a, b): return s.op('ADD', a, b)
    def sub(s, a, b): return s.op('SUBTRACT', a, b)
    def mul(s, a, b): return s.op('MULTIPLY', a, b)
    def inv(s, a): return s.op('SUBTRACT', 1, a)

    def ramp(s, v, a, b, lo=0., hi=1., smooth=True):
        return s.n('MapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR', ins={0: v, 1: a, 2: b, 3: lo, 4: hi})

    def mix(s, f, a, b):
        return s.n('Mix', 0, {0: f, 2: a, 3: b}, data_type='FLOAT')

    def col(s, f, a, b, blend='MIX'):
        nd = s.nt.nodes.new('ShaderNodeMix')
        nd.data_type, nd.blend_type, nd.clamp_result = 'RGBA', blend, False
        for i, v in ((0, f), (6, a), (7, b)):
            s.put(nd.inputs[i], v)
        return nd.outputs[2]

    # textures; k is cycles per metre
    def noise(s, k, detail=3, rough=.55, v=None, out=0, warp=0.):
        return s.n('TexNoise', out, {'Vector': s.P if v is None else v, 'Scale': k, 'Detail': detail, 'Roughness': rough, 'Distortion': warp})

    def voronoi(s, k, out=0, v=None, feature='F1', rnd=1.):
        return s.n('TexVoronoi', out, {'Vector': s.P if v is None else v, 'Scale': k, 'Randomness': rnd}, feature=feature)

    def bevel(s, r, samples=2):
        return s.n('Bevel', ins={0: r}, samples=samples)

    def bump(s, h, dist, normal=None, strength=1.):
        i = {'Strength': strength, 'Distance': dist, 'Height': h}
        if normal is not None:
            i['Normal'] = normal
        return s.n('Bump', ins=i)

    def flake(s, k, amt, normal=None):
        """Metal flakes: every small cell of space tilts the normal its own way."""
        c = s.n('TexWhiteNoise', 'Color', {0: s.n('VectorMath', operation='FLOOR', ins={0: s.scale(s.P, (k, k, k))})})
        d = s.n('VectorMath', operation='SCALE', ins={0: s.n('VectorMath', operation='SUBTRACT', ins={0: c, 1: (.5, .5, .5)}), 'Scale': amt})
        base = normal if normal is not None else s.n('NewGeometry', 'Normal')
        return s.n('VectorMath', operation='NORMALIZE', ins={0: s.n('VectorMath', ins={0: base, 1: d})})

    def finish(s, color, metal=0., rough=.5, bumps=(), dust=0., grime=0., bevel=0., normal=None, flat=None, dust_col=(.200, .186, .164), shader=None, **pr):
        """Common top layers (dust on upward faces, dirt in corners, rounded edges), then the Principled node.
        Diffuse bounces see a plain colour instead of the whole network: nobody can tell, and it is much faster."""
        rv = s.once('rv', lambda: s.noise(9, 3, .6))
        if bevel and s.detail and normal is None:
            normal = s.bevel(bevel)
        if grime and s.detail:
            ao = s.n('AmbientOcclusion', 'AO', {'Distance': .022}, samples=2, only_local=True)
            g = s.mul(s.mul(s.ramp(ao, .92, .35), grime), s.dirty)
            color, rough = s.col(g, color, (.022, .017, .012)), s.mix(g, rough, .72)
            metal = s.mix(g, metal, 0.)
        if dust:
            sp = s.once('sp', lambda: s.noise(420, 2, .7))
            d = s.mul(s.ramp(s.up, .15, .95), s.add(s.ramp(rv, .34, .74, .08, .50), s.ramp(sp, .56, .70, 0, .30)))
            d = s.mul(s.mul(d, dust), s.dirty)
            color, rough, metal = s.col(d, color, dust_col), s.mix(d, rough, .88), s.mix(d, metal, 0.)
            if 'Coat Weight' in pr:
                pr['Coat Weight'] = s.mul(pr['Coat Weight'], s.sub(1, s.mul(d, 1.2)))
        for h, dist in bumps:
            normal = s.bump(h, dist, normal)
        i = {'Base Color': color, 'Metallic': metal, 'Roughness': rough, **pr}
        if normal is not None:
            i['Normal'] = normal
        full = shader or s.n('BsdfPrincipled', ins=i)
        out = s.nt.nodes.new('ShaderNodeOutputMaterial')
        if flat is None:
            flat = tuple(MATS[s.m.name.split('@')[0]][0]) if s.m.name.split('@')[0] in MATS else None
        if flat is not None:
            lp = s.once('lp', lambda: s.n('LightPath', 'Is Diffuse Ray'))
            full = s.n('MixShader', ins={0: lp, 1: full, 2: s.n('BsdfDiffuse', ins={0: flat})})
        s.nt.links.new(full, out.inputs[0])


# --- recipes: each takes the tree and the flat values
def _paint(t, c, me, r, x, flake=.07, dust=.012, deep=.92):
    lw = t.n('LayerWeight', 'Facing', {0: .5})
    cl = t.noise(2.2, 2)
    base = t.col(t.ramp(lw, 0, .9), tuple(q * k for q, k in zip(c, (deep, deep * .95, deep * 1.25) if c[0] > 4 * c[2] else (deep,) * 3)), tuple(q * deep * .48 for q in c))
    base = t.col(t.ramp(cl, .35, .7, 0, .04), base, (.30, .24, .20))
    n = t.flake(1500, flake)
    peel = t.bump(t.noise(150, 2, .5), .000030)
    t.finish(base, me, r + .10, dust=dust, normal=n, **{'Coat Weight': 1., 'Coat Roughness': t.mix(t.ramp(t.noise(30, 3), .4, .75), .012, .028), 'Coat Normal': peel, 'Coat IOR': 1.5, 'Specular IOR Level': .08})


def _enamel(t, c, me, r, x, dust=.45):
    """Thin factory paint inside the body: no clearcoat, dirtier."""
    w = t.noise(14, 4, .62)
    t.finish(t.col(t.ramp(w, .40, .75, 0, .45), c, tuple(q * .45 + .012 for q in c)), me, t.ramp(w, .3, .7, r - .08, r + .12), [(t.noise(260, 2), .00018)], dust=dust, grime=.7, bevel=.0012)


def _plastic(t, c, me, r, x, dust=.24, grain=1., bevel=.0014, grime=.5):
    w = t.noise(17, 3, .6)
    fade = t.col(t.ramp(w, .35, .75, 0, .5), tuple(q * .8 for q in c), tuple(q * 1.15 + .006 for q in c))
    t.finish(fade, me, t.ramp(w, .30, .72, r - .13, r + .10), [(t.voronoi(1150), .00011 * grain)], dust=dust, grime=grime, bevel=bevel)


def _rubber(t, c, me, r, x):
    w = t.noise(22, 3, .6)
    t.finish(t.col(t.ramp(w, .38, .72, 0, .55), tuple(q * .75 for q in c), (.030, .029, .027)), 0., t.ramp(w, .3, .7, .46, .74), [(t.noise(700, 2), .00010)], dust=.20, bevel=.001, **{'Sheen Weight': .12, 'Sheen Roughness': .4, 'Sheen Tint': (.6, .55, .5)})


def _tire(t, c, me, r, x):
    X, Y, Z = t.xyz(t.O)[:3]
    rad = t.n('VectorMath', 'Value', {0: t.vec(X, 0., Z)}, operation='LENGTH')
    tread = t.ramp(rad, .305, .328)
    w = t.noise(18, 4, .62)
    col = t.col(t.mul(tread, t.ramp(w, .30, .62, .25, .85)), t.col(t.ramp(w, .42, .75, 0, .5), (.013, .013, .014), (.030, .028, .025)), (.078, .070, .060))
    ring = t.op('SINE', t.mul(rad, 1900.))
    t.finish(col, 0., t.mix(tread, t.ramp(w, .3, .7, .42, .62), .86), [(t.noise(520, 3, .6), .00025), (t.mul(ring, t.inv(tread)), .00007)], bevel=.0015, **{'Sheen Weight': .1, 'Sheen Tint': (.6, .55, .5)})


def _cast(t, c, me, r, x, oil=.55, grime=.75, dust=.22):
    """Sand-cast aluminium: grainy skin, pits, grey oxide bloom and old oil film."""
    w, f = t.noise(16, 4, .65), t.noise(620, 2, .6)
    pit = t.ramp(t.voronoi(260), .10, .30)
    base = t.col(t.ramp(w, .30, .70), tuple(q * .92 for q in c), tuple(q * .52 for q in c))
    base = t.col(t.ramp(f, .35, .7, .20, 0), base, (.10, .10, .10))
    base = t.col(t.ramp(t.noise(48, 3, .7), .56, .74, 0, .28), base, (.62, .63, .63))
    film = t.mul(t.mul(t.ramp(t.noise(7.5, 4, .7, warp=.4), .54, .74), oil), t.dirty)
    base = t.col(film, base, (.082, .066, .048))
    t.finish(base, t.mix(t.ramp(w, .35, .75), me * .95, me * .62), t.mix(film, t.ramp(w, .3, .7, r - .10, r + .14), .40), [(t.add(f, t.mul(pit, .8)), .00020)], dust=dust, grime=grime, bevel=.0014)


def _bare(t, c, me, r, x, rust=.12, scratch=1., grime=.45, dust=.15):
    """Plain or plated steel: rolled skin, fine scratches, and freckles of rust where the plating has gone."""
    w = t.noise(20, 4, .62)
    s1 = t.noise(60, 2, .5, t.scale(t.P, (1, 9, 26)))
    ru = t.mul(t.mul(t.ramp(t.add(t.mul(w, .62), t.mul(t.noise(210, 3, .7), .38)), .54, .63), min(1, rust * 4)), t.dirty)
    base = t.col(t.ramp(w, .3, .7), tuple(q * .95 for q in c), tuple(q * .62 for q in c))
    base = t.col(ru, base, t.col(t.noise(120, 2), (.112, .064, .042), (.060, .042, .033)))
    t.finish(base, t.mix(ru, me, .05), t.mix(ru, t.add(t.ramp(w, .3, .7, r - .10, r + .08), t.ramp(s1, .4, .7, 0, .08)), .88), [(s1, .00005 * scratch), (t.mul(ru, t.noise(500, 2)), .0004)], dust=dust, grime=grime, bevel=.0010)


def _oiled(t, c, me, r, x, varnish=.34, wet=.8):
    """Steel that lives inside the engine: no rust, a thin brown varnish that settles in the corners and low areas, and a film of oil on top."""
    w, s1 = t.noise(17, 4, .62), t.noise(70, 2, .5, t.scale(t.P, (1, 11, 24)))
    film = t.noise(5.5, 3, .55)                                                             # where the oil lies thick, it is smooth and soft-edged
    ao = t.n('AmbientOcclusion', 'AO', {'Distance': .016}, samples=2, only_local=True) if t.detail else 1.
    v = t.op('ADD', t.mul(t.ramp(w, .38, .78), .55 * varnish), t.mul(t.ramp(ao, .95, .40), varnish), clamp=True)
    base = t.col(v, tuple(q * .94 for q in c), tuple(q * k for q, k in zip(c, (.50, .33, .17))))
    n = t.bump(s1, .00003, t.bevel(.0009) if t.detail else None)
    t.finish(base, me, t.add(t.ramp(w, .3, .7, max(.12, r - .06), r + .08), t.ramp(s1, .4, .7, 0, .05)), normal=n,
             **{'Coat Weight': t.mul(t.ramp(film, .30, .62, .35, 1.), wet), 'Coat Roughness': t.ramp(film, .35, .7, .16, .045), 'Coat IOR': 1.47, 'Coat Tint': (1., .975, .92, 1.),
                'Coat Normal': t.bump(film, .0006, t.bevel(.0022) if t.detail else None)})


def _gasket(t, c, me, r, x):
    """Multi-layer steel gasket: flat coated sheet, faintly mottled, a light smear of oil."""
    w, f = t.noise(28, 3, .6), t.noise(260, 2, .6)
    t.finish(t.col(t.ramp(w, .35, .75, 0, .55), c, tuple(q * .62 for q in c)), me, t.add(t.ramp(w, .3, .7, r - .06, r + .08), t.ramp(f, .4, .7, 0, .05)), [(f, .00002)], bevel=.0004, grime=.3, **{'Coat Weight': .18, 'Coat Roughness': .20})


def _heat(t, c, me, r, x):
    """Exhaust steel that runs hot, colored after the engine bay photo: copper tan with worn gray patches, few rust spots."""
    a, b, f = t.noise(13, 4, .62, warp=.3), t.noise(61, 3, .66), t.noise(420, 2, .65)
    base = t.col(t.ramp(a, .36, .62), (.27, .135, .075), c)
    base = t.col(t.ramp(t.add(t.mul(t.noise(8, 3, .6), .7), t.mul(b, .3)), .50, .66, 0, .75), base, (.36, .335, .32))
    spot = t.ramp(t.add(t.mul(b, .6), t.mul(f, .4)), .60, .70, 0, .7)
    base = t.col(spot, base, (.115, .062, .040))
    t.finish(base, t.sub(1, spot), t.add(t.ramp(b, .3, .7, .32, .56), t.mul(spot, .3)), [(f, .00012), (t.mul(spot, f), .0003)], dust=.10, grime=.3, bevel=.0012)


def _ecoat(t, c, me, r, x, rust=1.):
    """Black chassis coat: satin, chalky with road film, chipped through to rust."""
    w, f = t.noise(13, 4, .66), t.noise(190, 3, .7)
    chip = t.mul(t.mul(t.ramp(t.add(t.mul(w, .58), t.mul(f, .42)), .55, .60), rust), t.dirty)
    base = t.col(t.mul(t.ramp(w, .32, .68, .05, .55), t.dirty), tuple(q * .55 for q in c), (.092, .080, .066))
    base = t.col(chip, base, t.col(t.noise(90, 2), (.112, .062, .040), (.058, .040, .031)))
    t.finish(base, t.mix(chip, me * .35, .05), t.mix(chip, t.ramp(w, .3, .7, r - .14, r + .14), .90), [(f, .00016), (chip, .00035)], dust=.35, grime=.55, bevel=.0012)


def _rust(t, c, me, r, x, scale=1., dark=.5):
    """Bare or hot steel after twenty years, as in the engine bay photo: gray-brown scale, some bare gray still showing, orange only where it is
    fresh, which is on edges and in small spots. dark: how much bare gray."""
    a, b, f = t.noise(17 * scale, 4, .66, warp=.3), t.noise(58 * scale, 3, .68), t.noise(480, 2, .65)
    m = t.add(t.mul(a, .6), t.mul(b, .4))
    base = t.col(t.ramp(m, .40, .62), (.074, .062, .055), (.138, .086, .060))
    gray = t.ramp(t.add(t.mul(t.noise(11 * scale, 3, .6), .6), t.mul(b, .4)), .48, .64, 0, .50 + .5 * dark)
    base = t.col(gray, base, (.105, .098, .092))
    edge = 0.
    if t.detail:                                                                            # a rounded normal differs from the true one only near an edge
        d = t.n('VectorMath', 'Value', {0: t.bevel(.0032), 1: t.n('NewGeometry', 'True Normal')}, operation='DOT_PRODUCT')
        edge = t.mul(t.ramp(d, .995, .93), t.ramp(b, .36, .60))
    spot = t.ramp(t.add(t.add(t.mul(b, .55), t.mul(f, .25)), t.mul(a, .2)), .56, .68, 0, .50)
    base = t.col(t.op('ADD', t.mul(edge, .50), t.mul(spot, .7), clamp=True), base, (.240, .125, .068))
    base = t.col(t.ramp(f, .30, .70, .30, 0), base, (.045, .034, .028))
    t.finish(base, t.mul(t.ramp(m, .60, .42, .06, .50), t.sub(1, t.mul(spot, 1.5))), t.ramp(b, .3, .7, .56, .86), [(t.add(t.mul(a, .9), t.mul(b, .7)), .0008), (f, .00025)], dust=.12, grime=.5, bevel=.0014)


def _iron(t, c, me, r, x):
    a, f = t.noise(19, 4, .66), t.noise(560, 2, .6)
    base = t.col(t.ramp(a, .42, .66), (.085, .078, .072), (.150, .082, .048))
    base = t.col(t.ramp(t.noise(110, 3, .7), .55, .70, 0, .55), base, (.215, .095, .040))
    t.finish(base, t.ramp(a, .4, .65, .65, .15), t.ramp(a, .3, .7, .55, .86), [(f, .00032), (t.noise(150, 2), .00035)], dust=.2, grime=.5, bevel=.0016)


def _machined(t, c, me, r, x):
    """Milled or ground faces: fine cutter lines and an even, slightly dull metal. Stains stay faint, or a large flat face turns to camouflage."""
    s1, s2 = t.noise(95, 2, .5, t.scale(t.P, (1, 14, 1))), t.noise(340, 2, .5)
    w = t.noise(9, 3, .55)
    t.finish(t.col(t.ramp(w, .35, .75, 0, .22), tuple(q * .84 for q in c), tuple(q * .62 for q in c)), me, t.add(t.ramp(w, .3, .7, r + .09, r + .14), t.add(t.ramp(s1, .35, .7, 0, .08), t.ramp(s2, .35, .7, 0, .05))), [(s1, .00002)], dust=.08, grime=.32, bevel=.0008)


def _turned(t, axis='Y', face=(.076, .1405), ring=900., hat=(.112, .068, .046)):
    """A lathe-turned disc: concentric tool marks on the swept face, rust on the hat and the rim."""
    X, Y, Z = t.xyz(t.O)[:3]
    rad = t.n('VectorMath', 'Value', {0: t.vec(X, 0., Z)}, operation='LENGTH')
    ny = t.n('Math', 0, {0: t.xyz(t.n('TexCoord', 'Normal'))[1]}, operation='ABSOLUTE')
    a, b = t.noise(26, 4, .66), t.noise(150, 3, .7)
    g1 = t.n('TexNoise', 0, {'W': t.mul(rad, ring), 'Scale': 1., 'Detail': 3, 'Roughness': .6}, noise_dimensions='1D')
    swept = t.mul(t.mul(t.ramp(rad, face[0] + .002, face[0] + .006), t.ramp(rad, face[1] - .001, face[1] - .005)), t.ramp(ny, .8, .95))
    old = t.col(t.ramp(a, .35, .65), (.070, .050, .040), hat)
    base = t.col(swept, t.col(t.ramp(b, .5, .7, 0, .6), old, (.160, .092, .055)), t.col(t.ramp(g1, .3, .7), (.50, .49, .48), (.70, .69, .68)))
    t.finish(base, t.mix(swept, .15, 1.), t.mix(swept, .86, t.ramp(g1, .25, .75, .20, .36)), [(t.mul(g1, swept), .00005), (t.mul(b, t.inv(swept)), .0005)],
             **{'Anisotropic': t.mul(swept, .75), 'Tangent': t.n('Tangent', direction_type='RADIAL', axis=axis)}, flat=(.45, .42, .40))


def _spun(t, c, me, r, x, ring=1500.):
    """Bright machined centre cap: fine lathe rings under clear lacquer, a radial sheen, a little road film."""
    X, Y, Z = t.xyz(t.O)[:3]
    rad = t.n('VectorMath', 'Value', {0: t.vec(X, 0., Z)}, operation='LENGTH')
    g = t.n('TexNoise', 0, {'W': t.mul(rad, ring), 'Scale': 1., 'Detail': 2, 'Roughness': .6}, noise_dimensions='1D')
    w = t.noise(22, 4, .66)
    d = t.ramp(w, .45, .80, 0., .16)
    t.finish(t.col(d, t.col(t.ramp(g, .3, .7), (.76, .76, .76), (.86, .86, .85)), (.20, .185, .16)), .90, t.add(t.ramp(g, .25, .75, .30, .40), t.mul(d, .9)), [(g, .00001)], bevel=.0008,
             **{'Anisotropic': .85, 'Tangent': t.n('Tangent', direction_type='RADIAL', axis='Y'), 'Coat Weight': .25, 'Coat Roughness': .05}, flat=(.62, .62, .61))


def _alloy(t, c, me, r, x, bright=1.):
    """Painted road wheel: silver flake under lacquer, brake dust settled near the hub and in the corners."""
    w = t.noise(16, 4, .66)
    ao = t.n('AmbientOcclusion', 'AO', {'Distance': .05}, samples=2, only_local=True) if t.detail else 1.
    d = t.op('ADD', t.mul(t.ramp(w, .40, .75), .07), t.mul(t.ramp(ao, .95, .35), .75), clamp=True)
    base = t.col(d, tuple(q * .92 * bright for q in c), (.052, .044, .038))
    t.finish(base, t.mix(d, .90, .05), t.mix(d, .24, .82), normal=t.flake(1300, .05, t.bevel(.0016) if t.detail else None), **{'Coat Weight': t.mix(d, .8, .05), 'Coat Roughness': .06}, flat=(.5, .5, .5))


def _chrome(t, c, me, r, x):
    w = t.noise(34, 4, .65)
    s1 = t.noise(120, 2, .5, t.scale(t.P, (1, 7, 3)))
    t.finish(t.col(t.ramp(w, .5, .8, 0, .25), c, (.45, .44, .42)), 1., t.add(t.ramp(w, .40, .75, r - .03, r + .14), t.ramp(s1, .5, .75, 0, .07)), [(s1, .00002)], dust=.10, bevel=.0007)


def _coloured(t, c, me, r, x, rust=.35):
    """Painted steel and bright moulded plastic."""
    w = t.noise(18, 4, .62)
    ru = t.mul(t.mul(t.ramp(t.add(t.mul(w, .6), t.mul(t.noise(170, 3, .7), .4)), .57, .61), rust), t.dirty)
    base = t.col(t.mul(t.ramp(w, .35, .75, 0, .35), t.dirty), c, tuple(q * .45 + .02 for q in c))
    t.finish(t.col(ru, base, (.13, .055, .025)), 0., t.mix(ru, t.ramp(w, .3, .7, r - .12, r + .08), .9), [(t.noise(240, 2), .00012)], dust=.25, grime=.45, bevel=.0010, **{'Coat Weight': .25, 'Coat Roughness': .2})


def _patina(t, c, me, r, x):
    w = t.noise(40, 4, .66)
    t.finish(t.col(t.ramp(w, .40, .68), tuple(q * .85 for q in c), (.105, .060, .032)), t.ramp(w, .4, .7, 1., .35), t.ramp(w, .3, .7, r - .08, r + .32), [(t.noise(420, 2), .00012)], grime=.5, bevel=.0008)


def _shield(t, c, me, r, x):
    """Dimpled heat shield, tinted by heat."""
    w = t.noise(11, 3, .6)
    dim = t.voronoi(150, rnd=.15)
    base = t.col(t.ramp(w, .40, .66), tuple(q * .85 for q in c), (.30, .235, .165))
    t.finish(base, t.ramp(w, .4, .7, .95, .6), t.ramp(w, .3, .7, .30, .62), [(dim, .0010), (t.noise(18, 2), .004)], grime=.4)


def _glass(t, c, me, r, x, tint=(.90, .96, .93), film=.04):
    """Thin pane: Fresnel reflection over a tinted, nearly clear body. Both faces of the solid count, so the tint is per face. Only the
    face toward the viewer reflects, for both: rays go straight through without bending, so the far face would see total internal
    reflection past 42 degrees and turn a raked windshield into a hall of mirrors. Shadow and diffuse rays see tint alone."""
    w = t.noise(6, 4, .65)
    clear = t.n('BsdfTransparent', ins={0: tint})
    refl = t.n('BsdfGlossy', ins={0: (1, 1, 1), 'Roughness': 0.})
    near = t.inv(t.n('NewGeometry', 'Backfacing'))
    fr = t.op('MULTIPLY', t.n('Fresnel', ins={0: 1.5}), t.mul(near, 1.6), clamp=True)
    body = t.n('MixShader', ins={0: fr, 1: clear, 2: refl})
    haze = t.mul(t.mul(t.ramp(t.add(t.mul(w, .7), t.mul(t.noise(90, 2, .7), .3)), .42, .70), film), near)
    lp = t.nt.nodes.new('ShaderNodeLightPath')
    sh = t.op('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    s2 = t.n('MixShader', ins={0: haze, 1: body, 2: t.n('BsdfDiffuse', ins={0: (.42, .40, .36)})})
    o = t.nt.nodes.new('ShaderNodeOutputMaterial')
    t.nt.links.new(t.n('MixShader', ins={0: sh, 1: s2, 2: t.n('BsdfTransparent', ins={0: tint})}), o.inputs[0])


def _lens(t, c, me, r, x):
    """Coloured lamp plastic: prisms inside, gloss outside."""
    pr = t.voronoi(190, rnd=.05)
    t.finish(c, 0., .07, normal=t.bump(pr, .0006), **{'Subsurface Weight': .55, 'Subsurface Radius': (1., .25, .2), 'Subsurface Scale': .012, 'Coat Weight': 1., 'Coat Roughness': .03})


def _milky(t, c, me, r, x, age=.25, level=None, fluid=(.75, .28, .30)):
    """Moulded polyethylene tank: light soaks in, seams yellow with age, and the fluid line shows through."""
    w = t.noise(12, 4, .62)
    base = t.col(t.ramp(w, .36, .72, .1 * age, age), c, (.55, .40, .20))
    if level is not None:
        base = t.col(t.ramp(t.xyz(t.O)[2], level + .003, level - .003, 0, .42), base, fluid)
    t.finish(base, 0., t.ramp(w, .3, .7, r - .08, r + .10), [(t.noise(380, 2), .00010)], dust=.42, grime=.35, bevel=.0014, **{'Subsurface Weight': .55, 'Subsurface Radius': (1., .82, .55), 'Subsurface Scale': .010})


def _cloth(t, c, me, r, x, k=900.):
    p = t.O
    X, Y, Z = t.xyz(p)[:3]
    wv = t.mul(t.op('SINE', t.mul(t.add(X, Z), k)), t.op('SINE', t.mul(t.add(Y, t.mul(Z, .5)), k)))
    w = t.noise(9, 4, .6)
    base = t.col(t.ramp(wv, -.8, .8), tuple(q * .70 for q in c), tuple(q * 1.18 for q in c))
    t.finish(t.col(t.ramp(w, .4, .75, 0, .3), base, tuple(q * .7 for q in c)), 0., .95, [(wv, .0003)], **{'Sheen Weight': .35, 'Sheen Roughness': .5})


def _soft(t, c, me, r, x):
    """Moulded interior trim with a leather grain."""
    v = t.voronoi(420, feature='F1')
    w = t.noise(8, 3)
    t.finish(t.col(t.ramp(w, .4, .75, 0, .25), c, tuple(q * .7 for q in c)), 0., t.ramp(w, .3, .7, r - .06, r + .1), [(v, .00025)], dust=.12)


def _silver(t, c, me, r, x):
    """The engine cover's badge plate: satin silver paint with dust lying on it."""
    w = t.noise(20, 4, .66)
    g = sum(c) / 3
    t.finish(t.col(t.ramp(w, .40, .75, 0, .35), (g * 1.12, g * 1.12, g * 1.09), (g * .7, g * .7, g * .67)), .78, t.ramp(w, .3, .7, .28, .42), dust=.22, grime=.35, normal=t.flake(1600, .06, t.bevel(.0012) if t.detail else None))


def _plain(t, c, me, r, x, **k):
    t.finish(c, me, r, **k)


def _shop_floor(t):
    """Power-trowelled concrete: cloudy, sealed, sawn into slabs, with tyre tracks in from the door and old oil under the bay."""
    p = t.O
    X, Y, Z = t.xyz(p)[:3]
    a, b, f = t.noise(.55, 5, .62, p, warp=.5), t.noise(3.4, 4, .66, p, warp=.3), t.noise(230, 2, .7, p)
    base = t.col(t.ramp(a, .32, .70), (.115, .112, .106), (.250, .243, .230))
    base = t.col(t.ramp(b, .35, .75, 0, .45), base, (.300, .290, .272))
    base = t.col(t.ramp(f, .58, .72, 0, .30), base, (.070, .068, .064))
    rough = t.add(t.ramp(a, .3, .7, .22, .36), t.ramp(b, .4, .75, 0, .20))
    # two wheel tracks run from the roll-up door to the lift
    ay = t.op('ABSOLUTE', t.add(Y, t.mul(t.sub(t.noise(.6, 1, .5, t.vec(X, 0., 0.)), .5), .16)))
    track = t.mul(t.ramp(t.op('ABSOLUTE', t.sub(ay, .775)), .115, .080), t.ramp(X, 3.6, 2.6))
    lug = t.ramp(t.noise(34, 2, .6, t.scale(p, (.5, 1.6, 1))), .34, .60)
    track = t.mul(t.mul(track, lug), t.ramp(t.noise(1.3, 4, .7, p), .34, .64, .15, .80))
    base, rough = t.col(track, base, (.030, .028, .027)), t.mix(track, rough, .42)
    # oil and coolant that got away, thickest under the engine
    d = t.n('VectorMath', 'Value', {0: t.scale(t.vec(X, Y, 0.), (.75, 1, 1))}, operation='LENGTH')
    spill = t.ramp(t.add(t.noise(2.6, 3, .55, p), t.ramp(d, 1.3, .1, 0, .16)), .67, .76)
    base, rough = t.col(t.mul(spill, .62), base, (.036, .032, .027)), t.mix(spill, rough, .14)
    sw = lambda v, step, off: t.ramp(t.op('ABSOLUTE', t.sub(t.op('FRACT', t.add(t.op('DIVIDE', v, step), off)), .5)), .0030 / step, .0015 / step)
    cut = t.op('MAXIMUM', sw(X, 2.8, .23), sw(Y, 2.6, 0.))
    base = t.col(cut, base, (.018, .017, .016))
    t.finish(base, 0., t.mix(cut, rough, .8), [(b, .0006), (t.mul(cut, -1.), .002)], flat=(.19, .185, .175), **{'Specular IOR Level': .55})


def _shop_wall(t, c, r=.62, scuff=.35):
    """Painted concrete block with dirty joints and drips."""
    p = t.O
    X, Y, Z = t.xyz(p)[:3]
    br = t.nt.nodes.new('ShaderNodeTexBrick')
    for k, v in {'Vector': t.vec(t.add(X, Y), Z, 0.), 'Color1': (1, 1, 1), 'Color2': (.86, .86, .86), 'Mortar': (.5, .5, .5), 'Scale': 1., 'Mortar Size': .006, 'Mortar Smooth': .6, 'Brick Width': .40, 'Row Height': .20}.items():
        t.put(br.inputs[k], v)
    w, st = t.noise(1.1, 4, .62, p), t.noise(3., 4, .7, t.scale(p, (2.4, 2.4, .25)))
    base = t.col(1., c, br.outputs[0], 'MULTIPLY')
    base = t.col(t.ramp(w, .38, .72, 0, scuff), base, tuple(q * .55 for q in c))
    base = t.col(t.mul(t.ramp(st, .50, .72), t.ramp(Z, 2.2, .1, .08, .55)), base, tuple(q * .30 + .01 for q in c))
    t.finish(base, 0., t.ramp(w, .3, .7, r - .1, r + .1), [(t.inv(br.outputs[1]), .004), (t.noise(120, 2, .6, p), .0008)], flat=tuple(q * .8 for q in c))


def _shop_paint(t, c, me=0., r=.35, coat=.5, chips=.8, under=(.10, .095, .09)):
    """Enamelled steel that has been knocked about."""
    w = t.noise(6, 4, .66)
    chip = t.mul(t.ramp(t.add(t.mul(w, .55), t.mul(t.noise(60, 3, .72), .45)), .60, .63), chips)
    base = t.col(t.ramp(w, .35, .75, 0, .40), c, tuple(q * .5 + .008 for q in c))
    t.finish(t.col(chip, base, under), t.mix(chip, me, .6), t.mix(chip, t.ramp(w, .3, .7, r - .1, r + .14), .6), [(t.noise(130, 2), .0002), (chip, -.0002)], bevel=.002, flat=c, **{'Coat Weight': t.mul(t.inv(chip), coat), 'Coat Roughness': .15})


def _shop_line(t, c):
    p = t.O
    wear = t.ramp(t.add(t.mul(t.noise(2.2, 4, .65, p), .55), t.mul(t.noise(45, 3, .75, p), .45)), .47, .56)
    t.finish(t.col(wear, tuple(q * .8 for q in c), (.19, .185, .175)), 0., t.mix(wear, .42, .3), [(wear, -.0004)], flat=c)


def _shop_wood(t, c):
    X, Y, Z = t.xyz(t.O)[:3]
    g = t.noise(9, 4, .6, t.scale(t.O, (.35, 5, 5)), warp=1.2)
    w = t.noise(3.5, 4, .65)
    base = t.col(t.ramp(g, .32, .68), (.30, .165, .080), (.155, .078, .036))
    base = t.col(t.ramp(w, .48, .70, 0, .75), base, (.045, .032, .024))
    seam = t.ramp(t.op('ABSOLUTE', t.sub(t.op('FRACT', t.op('DIVIDE', Y, .045)), .5)), .03, .012)
    t.finish(t.col(t.mul(seam, .7), base, (.03, .02, .015)), 0., t.ramp(w, .3, .7, .34, .62), [(g, .0005), (seam, -.0008)], bevel=.003, flat=c)


def _shop_metal(t, c, me=.9, r=.42):
    w, s1 = t.noise(5, 4, .66), t.noise(26, 3, .6, t.scale(t.P, (1, 6, 14)))
    t.finish(t.col(t.ramp(w, .4, .72, 0, .6), c, tuple(q * .45 for q in c)), me, t.add(t.ramp(w, .3, .7, r - .12, r + .14), t.ramp(s1, .4, .7, 0, .08)), [(s1, .00012)], bevel=.0015, flat=c)


def _shop_deck(t, c):
    """Ribbed steel roof deck and roll-up door slats."""
    rib = t.op('SINE', t.mul(t.xyz(t.O)[0], 41.9))
    t.finish(t.col(t.ramp(t.noise(1.2, 4, .6), .35, .7, 0, .5), c, tuple(q * .6 for q in c)), .2, .6, [(t.ramp(rib, -.35, .35), .018)], flat=c)


def _shop_card(t, c):
    X, Y, Z = t.xyz(t.O)[:3]
    fl = t.op('SINE', t.mul(X, 900.))
    w = t.noise(4, 4, .62)
    t.finish(t.col(t.ramp(w, .35, .7, 0, .5), c, tuple(q * .62 for q in c)), 0., .85, [(fl, .00015), (t.noise(9, 2), .003)], bevel=.002, flat=c)


RECIPE = {  # flat material -> (recipe, options)
    'paint': (_paint, {}), 'tan': (_paint, dict(flake=.045, dust=.05, deep=1.05)), 'paint_in': (_enamel, {}), 'primer': (_enamel, dict(dust=.5)), 'undercoat': (_plastic, dict(grain=6, grime=.3)),
    'black': (_plastic, {}), 'trim': (_plastic, {}), 'plastic': (_plastic, {}), 'panel': (_plastic, dict(dust=.6, grain=1.4)), 'loom': (_plastic, dict(dust=.4, grain=2)),
    'rubber': (_rubber, {}), 'belt': (_rubber, {}), 'chrome': (_chrome, {}), 'mirror': (_plain, {}), 'reflector': (_chrome, {}),
    'steel': (_bare, dict(rust=.14)), 'dark_steel': (_ecoat, dict(rust=.8)), 'iron': (_iron, {}), 'rust': (_rust, {}), 'heat': (_heat, {}), 'machined': (_machined, {}), 'oiled': (_oiled, {}), 'oiled_dark': (_oiled, dict(varnish=.25, wet=1.)), 'gasket': (_gasket, {}),
    'alu': (_cast, dict(oil=.35, grime=.6)), 'alu_rough': (_cast, {}), 'plenum': (_cast, dict(oil=.12, grime=.5)), 'copper': (_patina, {}), 'brass': (_patina, {}), 'shield': (_shield, {}),
    'cover_silver': (_silver, {}), 'aged': (_milky, dict(age=.7)), 'tank': (_milky, dict(age=.30)), 'reservoir': (_milky, dict(age=.35)), 'coolant': (_coloured, dict(rust=0)), 'purple': (_coloured, dict(rust=0)),
    'white': (_coloured, dict(rust=0)), 'red_plastic': (_coloured, dict(rust=0)), 'orange': (_coloured, dict(rust=0)), 'yellow': (_coloured, dict(rust=0)), 'green': (_coloured, dict(rust=0)), 'pale_green': (_coloured, dict(rust=0)), 'w_blue': (_coloured, dict(rust=0)), 'w_black': (_coloured, dict(rust=0)), 'w_orange': (_coloured, dict(rust=0)), 'w_brown': (_coloured, dict(rust=0)), 'w_gray': (_coloured, dict(rust=0)), 'w_pink': (_coloured, dict(rust=0)), 'blue': (_coloured, dict(rust=.7)),
    'glass': (_glass, dict(tint=(.86, .93, .90))), 'privacy': (_glass, dict(tint=(.32, .34, .35))), 'lens': (_glass, dict(tint=(.96, .97, .97), film=.10)), 'red': (_lens, {}), 'amber': (_lens, {}),
    'ceramic': (_plain, {'Coat Weight': .6}), 'friction': (lambda t, c, *a: _plastic(t, (.050, .046, .043), 0, .85, {}, grain=5, dust=.2), {}), 'filter': (_cloth, dict(k=2600.)), 'cloth': (_cloth, {}), 'cloth_dark': (_cloth, {}), 'cloth_light': (_cloth, {}), 'carpet': (_cloth, dict(k=1400.)),
    'trim_tan': (_soft, {}), 'trim_dark': (_soft, {}), 'screen': (_plain, {'Coat Weight': 1.}), 'dial': (_plain, {})}

# parts whose metal looks different from the shared material: (part id prefix, flat material, recipe, options)
SPECIAL = [('tire_', 'rubber', _tire, {}), ('spare', 'rubber', _tire, {}), ('wheel_', 'alu', _alloy, {}), ('cap_', 'machined', _spun, {}), ('rotor_', 'machined', lambda t, *a: _turned(t), {}),
           ('drum_', 'iron', _rust, dict(dark=.6)), ('hub_', 'machined', _rust, dict(dark=.7)), ('dust_', 'dark_steel', _rust, dict(dark=.6)), ('caliper_', 'alu_rough', _bare, dict(rust=.22)),
           ('center_pipe', 'steel', _rust, dict(dark=.9)), ('muffler', 'steel', _bare, dict(rust=.3)), ('catalyst', 'steel', _rust, dict(dark=.8)), ('crank_pulley', 'dark_steel', _ecoat, dict(rust=1.)), ('door_s_', 'chrome', lambda t, *q: t.finish((.86, .86, .87), 1., .26), {}),
           ('flexplate', 'steel', _bare, dict(rust=.25))]


def realistic(mats=None, detail=True):
    """Swap the flat look for procedural materials. detail=False drops the ray-traced edge rounding and corner dirt, for small or distant shots."""
    done = {}
    for k, (fn, opt) in RECIPE.items():
        m = bpy.data.materials.get(k)
        if m and k in MATS:
            c, me, r, x = MATS[k]
            fn(Tree(m, detail), c, me, r, x, **opt)
            done[k] = m
    for ob in [o for o in bpy.data.objects if o.type == 'MESH']:
        for pre, k, fn, opt in SPECIAL:
            if ob.name.startswith(pre) and k in ob.data.materials:
                nm = f'{k}@{pre}'
                m = bpy.data.materials.get(nm)
                if not m:
                    m = bpy.data.materials.new(nm)
                    fn(Tree(m, detail), *MATS[k], **opt)
                ob.data.materials[ob.data.materials.find(k)] = m
    shop = dict(g_floor=(_shop_floor, {}), g_wall=(_shop_wall, dict(c=(.56, .545, .505))), g_dado=(_shop_wall, dict(c=(.040, .098, .120), r=.40, scuff=.5)), g_ceil=(_shop_deck, dict(c=(.30, .31, .32))), g_door=(_shop_metal, dict(c=(.50, .52, .54), me=.3, r=.5)),
                g_truss=(_shop_paint, dict(c=(.12, .13, .14), coat=0., chips=.3, r=.6)), g_red=(_shop_paint, dict(c=(.36, .016, .013))), g_blue=(_shop_paint, dict(c=(.030, .105, .27))), g_dark=(_shop_paint, dict(c=(.035, .037, .040), coat=.1, r=.5)),
                g_steel=(_shop_metal, dict(c=(.42, .43, .45))), g_wood=(_shop_wood, dict(c=(.24, .135, .070))), g_yellow=(_shop_line, dict(c=(.66, .40, .025))), g_white=(_shop_paint, dict(c=(.70, .70, .67), coat=.1, chips=.15)), g_box=(_shop_card, dict(c=(.36, .235, .13))),
                l_blue=(_shop_paint, dict(c=(.018, .085, .24), r=.34)), l_dark=(_shop_paint, dict(c=(.05, .05, .055), coat=.1, r=.5)), l_steel=(_shop_metal, dict(c=(.36, .37, .39))))
    for k, (fn, opt) in shop.items():
        m = bpy.data.materials.get(k)
        if m:
            fn(Tree(m, detail), **opt)
    for k in ('g_rubber', 'l_rubber'):
        m = bpy.data.materials.get(k)
        if m:
            t = Tree(m, detail)
            w = t.noise(12, 4, .62)
            t.finish(t.col(t.ramp(w, .4, .7, 0, .7), (.018, .018, .019), (.060, .053, .045)), 0., t.ramp(w, .3, .7, .55, .85), [(t.noise(300, 2), .0003)], bevel=.002, flat=(.03, .03, .03))
    return done
