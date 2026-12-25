"""The materials: pearl paint under clear coat, cast and rolled metal, molded plastic, rubber, cloth, glass, and the walls of the garage.

The code inside them is the web page's own, carried over by blender/surface.py and stored in twin.json. Every part knows where it belongs on the van (twelve numbers, and one for its age), so
its grain and dust stay put when it moves. Colors, metal and roughness come from twin.json too. wire() never trusts a name: it asks the node which connectors it has, and what cannot be connected is
reported with the measurements instead of failing silently."""
import hashlib
import json
import unreal

ROOT = '/Game/Twin/Materials'
LIB, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
AGE = 12                                                                                      # number 0 to 11: place on the van, number 12: age
RIM = 5, 19, 35                                                                               # that glow at the very edge, in candela per square meter. More of it, and it paints over the part's own color
PICK = 13                                                                                     # number 13: chosen in the factory, so its edges glow
MASTERS = dict(surface='M_Twin', paint='M_TwinPaint', thin='M_TwinThin', glass='M_TwinGlass', clear='M_TwinClear', glow='M_TwinGlow', room='M_TwinRoom',
               block='M_TwinBlock', blockcoat='M_TwinBlockCoat', blockthin='M_TwinBlockThin', hall='M_TwinHall', liquid='M_TwinLiquid', pool='M_TwinPool', mist='M_TwinMist')
CLEAR = ('glass', 'clear', 'pool', 'mist')                                                   # what one can see through: no Nanite
TROUBLE = []
BUILT = {}                                                                                    # parents built or found in this run: {(look, kind): material}


def put(thing, **values):
    for k, v in values.items():
        thing.set_editor_property(k, v)
    return thing


plain = lambda s: str(s).replace(' ', '').replace('_', '').lower()


class Graph:
    """Nodes of one material"""

    def __init__(self, m, surface):
        self.m, self.surface, self.n, self.made = m, surface, 0, {}

    def node(self, cls, **values):
        self.n += 1
        return put(MEL.create_material_expression(self.m, cls, -300 * (1 + self.n % 6), 160 * (self.n // 6)), **values)

    def number(self, name, value, data=None):
        if name not in self.made:
            more = {} if data is None else dict(use_custom_primitive_data=True, primitive_data_index=data)
            self.made[name] = self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=float(value), **more)
        return self.made[name]

    def color(self, name, value):
        if name not in self.made:
            self.made[name] = self.node(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*value, 1))
        return self.made[name]

    def wire(self, a, b, to, out=''):
        """Output 'out' of node a to input 'to' of node b"""
        ins = [str(x) for x in MEL.get_material_expression_input_names(b)]
        at = next((x for x in ins if plain(x) == plain(to)), to)
        ok = MEL.connect_material_expressions(a, out, b, at)
        if not ok:
            TROUBLE.append(f'{self.m.get_name()}: {to} of {b.get_name()} (has {", ".join(ins)})')
        return ok

    def end(self, a, prop, out=''):
        ok = MEL.connect_material_property(a, out, prop)
        if not ok:
            TROUBLE.append(f'{self.m.get_name()}: {prop}')
        return ok

    def code(self, name, only=None, **inputs):
        """A Custom node with the page's code. only: return this further result instead of the main one. A plain number instead of a node is written into the code, so the compiler drops what it does not need"""
        d = self.surface['nodes'][name]
        fixed = {k: v for k, v in inputs.items() if isinstance(v, int)}
        names = [i for i in d['inputs'] if i not in fixed]
        code, size = ''.join(f'const float {k}={v};\n' for k, v in fixed.items()) + d['code'], d['size']
        if only:
            i = code.rindex('return ')
            code, size = ''.join(f'float {x}=0;\n' for x in d['more']) + code[:i] + f'return {only};', 1
        c = self.node(unreal.MaterialExpressionCustom, description=f'Twin {name}' + (f' {only}' if only else ''), output_type=getattr(unreal.CustomMaterialOutputType, f'CMOT_FLOAT{size}'),
                      inputs=[put(unreal.CustomInput(), input_name=i) for i in names])
        if d['more'] and not only:
            put(c, additional_outputs=[put(unreal.CustomOutput(), output_name=x, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1) for x in d['more']])
        put(c, code=code)
        for i in names:
            self.wire(inputs[i], c, i)
        return c

    def result(self, c, name, out, **inputs):
        """Node and connector for a further result. Should this Unreal not offer it on the node, a second node returns it as its main result."""
        if any(plain(x) == plain(out) for x in MEL.get_material_expression_output_names(c)):
            return c, out
        return self.code(name, out, **inputs), ''


FACTORY = ('block', 'blockcoat', 'blockthin', 'hall', 'liquid', 'pool', 'mist')


def basis(g, look):
    """What every surface needs: where it is, how old it is, and, unless it has no grain, how it faces and how finely it is seen"""
    n = lambda c, **k: g.node(getattr(unreal, 'MaterialExpression' + c), **k)
    rest = {f'R{i}': g.number(f'Rest{i}', {0: .01, 5: -.01, 10: .01}.get(i, 0), i) for i in range(12)}
    L = n('LocalPosition', local_origin=unreal.LocalPositionOrigin.INSTANCE)
    P, W = g.code('Place', L=L, **rest), None if look == 'room' or look in FACTORY else g.number('Age', 0, AGE)
    if look in ('glass', 'clear'):
        return dict(P=P, W=W), rest
    N = n('VertexNormalWS')
    D = g.code('Facing', N=N, E=n('CameraVectorWS'))
    if look == 'mist':
        return dict(P=P, N=N, D=D, W=W), rest
    view = lambda k: n('ViewProperty', property_=getattr(unreal.MaterialExposedViewProperty, k))
    S = g.code('Pixel', Z=n('PixelDepth'), T=view('MEVP_TAN_HALF_FIELD_OF_VIEW'), V=view('MEVP_VIEW_SIZE'), D=D)
    return dict(P=P, N=N, D=D, S=S, W=W), rest


def bent(g, b, rest, slope):
    """The normal after a slope on the van has tilted it"""
    t = g.node(unreal.MaterialExpressionTransform, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.wire(g.code('Back', G=slope, **rest), t, '')
    return g.code('Bend', N=b['N'], G=t)


def factory(g, look, b, rest):
    """The paint shop: machines in blocks of one centimeter, the building with its grain, baths, spray. H: seconds, for what moves by itself"""
    C, R = g.color('Color', (.5, .5, .5)), g.number('Roughness', .5)
    if look == 'mist':
        g.end(C, MP.MP_BASE_COLOR)
        g.end(R, MP.MP_ROUGHNESS)
        g.end(g.code('Mist', P=b['P'], D=b['D'], H=g.node(unreal.MaterialExpressionTime), A=g.number('Opacity', .1)), MP.MP_OPACITY)
        return
    if look in ('liquid', 'pool'):
        g.end(C, MP.MP_BASE_COLOR)
        g.end(R, MP.MP_ROUGHNESS)
        g.end(bent(g, b, rest, g.code('Liquid', P=b['P'], S=b['S'], H=g.node(unreal.MaterialExpressionTime))), MP.MP_NORMAL)
        if look == 'pool':
            g.end(g.number('Opacity', .5), MP.MP_OPACITY)
        return
    M = g.number('Metallic', 0)
    if look == 'hall':
        a = dict(K=g.number('Kind', 0), P=b['P'], N=b['N'], C=C, R=R)
        c = g.code('Hall', **a)
        rough = g.result(c, 'Hall', 'oRough', **a)
        g.end(c, MP.MP_BASE_COLOR)
        g.end(rough[0], MP.MP_ROUGHNESS, rough[1])
        g.end(M, MP.MP_METALLIC)
        g.end(bent(g, b, rest, g.code('HallSlope', K=a['K'], P=b['P'], N=b['N'], S=b['S'])), MP.MP_NORMAL)
        return
    own = g.node(unreal.MaterialExpressionTransform, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    g.wire(b['N'], own, '')
    a = dict(P=b['P'], N=own, S=b['S'], C=C, R=R, Q=g.number('Ripple', 0), H=g.node(unreal.MaterialExpressionTime))
    c = g.code('Block', **a)
    rough, top = g.result(c, 'Block', 'oRough', **a), bent(g, b, rest, g.code('BlockSlope', P=b['P'], N=own, S=b['S']))
    edge = g.code('Edge', D=b['D'], A=g.number('Pick', 0, PICK), C=g.color('Rim', RIM))
    if look == 'blockcoat':
        put(g.m, use_material_attributes=True)
        e = g.node(unreal.MaterialExpressionMakeMaterialAttributes)
        for (node, out), to in (((c, ''), 'BaseColor'), ((M, ''), 'Metallic'), (rough, 'Roughness'), ((top, ''), 'Normal'), ((edge, ''), 'EmissiveColor'), ((g.number('Coat', 1), ''), 'ClearCoat'), ((g.number('CoatRoughness', .06), ''), 'ClearCoatRoughness')):
            g.wire(node, e, to, out)
        g.end(e, MP.MP_MATERIAL_ATTRIBUTES)
        return
    for node, prop, out in ((c, MP.MP_BASE_COLOR, ''), (rough[0], MP.MP_ROUGHNESS, rough[1]), (M, MP.MP_METALLIC, ''), (top, MP.MP_NORMAL, ''), (edge, MP.MP_EMISSIVE_COLOR, '')):
        g.end(node, prop, out)
    if look == 'blockthin':
        t = g.node(unreal.MaterialExpressionMultiply)
        g.wire(c, t, 'A')
        g.wire(g.number('Thin', .4), t, 'B')
        g.end(t, MP.MP_SUBSURFACE_COLOR)


def build(g, look, K):
    b, rest = basis(g, look)
    if look in FACTORY:
        return factory(g, look, b, rest)
    C, R = g.color('Color', (.5, .5, .5)), g.number('Roughness', .5)
    if look in ('glass', 'clear'):
        a = dict(P=b['P'], W=b['W'], C=C, R=R, A=g.number('Opacity', .3) if look == 'glass' else 0)
        c = g.code('Glass', **a)
        g.end(c, MP.MP_BASE_COLOR)
        for out, to in (('oRough', MP.MP_ROUGHNESS), ('oAlpha', MP.MP_OPACITY)):
            node, name = g.result(c, 'Glass', out, **a)
            g.end(node, to, name)
        if look == 'clear':                                                                   # window glass: full reflections on top, a tinted view through it; only dirt covers it
            g.wire(g.color('Through', (.7, .7, .7)), g.node(unreal.MaterialExpressionThinTranslucentMaterialOutput), '')
        return
    M = g.number('Metallic', 0)
    if look == 'room':
        a = dict(A=g.number('Grain', 0), B=g.number('Depth', 0), F=g.number('Blotches', 0), Q=g.number('Shine', 0), P=b['P'])
        c = g.code('Room', C=C, R=R, **a)
        node, name = g.result(c, 'Room', 'oRough', C=C, R=R, **a)
        g.end(c, MP.MP_BASE_COLOR)
        g.end(node, MP.MP_ROUGHNESS, name)
        g.end(M, MP.MP_METALLIC)
        g.end(bent(g, b, rest, g.code('RoomSlope', S=b['S'], **a)), MP.MP_NORMAL)
        return
    a = dict(K=K, P=b['P'], N=b['N'], W=b['W'], C=C, R=R, M=M, **({'D': b['D']} if look == 'paint' else {}))
    kind = 'Paint' if look == 'paint' else 'Surface'
    c, top = g.code(kind, **a), bent(g, b, rest, g.code('Slope', K=K, P=b['P'], S=b['S']))
    rough, metal = (g.result(c, kind, x, **a) for x in ('oRough', 'oMetal'))
    if look != 'paint':
        g.end(c, MP.MP_BASE_COLOR)
        g.end(rough[0], MP.MP_ROUGHNESS, rough[1])
        g.end(metal[0], MP.MP_METALLIC, metal[1])
        g.end(top, MP.MP_NORMAL)
        if look == 'thin':                                                                    # light that comes through from behind
            t = g.node(unreal.MaterialExpressionMultiply)
            g.wire(c, t, 'A')
            g.wire(g.number('Thin', .5), t, 'B')
            g.end(t, MP.MP_SUBSURFACE_COLOR)
        return
    # paint: clear coat with orange peel on top, tilted flakes underneath. The clear coat's own connectors exist only on the node for material attributes
    coat = g.result(c, kind, 'oCoat', **a)
    put(g.m, use_material_attributes=True)
    e = g.node(unreal.MaterialExpressionMakeMaterialAttributes)
    for (node, out), to in (((c, ''), 'BaseColor'), (metal, 'Metallic'), (rough, 'Roughness'), ((top, ''), 'Normal'), (coat, 'ClearCoat'), ((g.number('CoatRoughness', .03), ''), 'ClearCoatRoughness')):
        g.wire(node, e, to, out)
    g.end(e, MP.MP_MATERIAL_ATTRIBUTES)
    g.wire(bent(g, b, rest, g.code('Flakes', K=K, P=b['P'], S=b['S'])), g.node(unreal.MaterialExpressionClearCoatNormalCustomOutput), '')


def master(look, kind, surface):
    """A parent material, one for each kind of surface. Built again when its recipe has changed, left alone when not"""
    name = MASTERS[look] + (f'_{kind}' if kind else '')
    path = f'{ROOT}/{name}'
    recipe = hashlib.md5((json.dumps(surface['nodes'], sort_keys=True) + open(__file__, encoding='utf-8').read()).encode()).hexdigest()
    m = LIB.load_asset(path) if LIB.does_asset_exist(path) else None
    if m and LIB.get_metadata_tag(m, 'Twin.Recipe') == recipe:
        return m
    if m:
        MEL.delete_all_material_expressions(m)
    else:
        m = TOOLS.create_asset(name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
    if look == 'glow':
        put(m, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
        g = Graph(m, surface)
        g.end(g.color('Glow', (0, 0, 0)), MP.MP_EMISSIVE_COLOR)
    else:
        put(m, tangent_space_normal=False)
        if look == 'mist':                                                                    # spray: lit through and through, no mirror
            put(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
        elif look in CLEAR:                                                                   # one pane is one surface: front faces only, lit at every pixel, mirrored like a solid
            put(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, screen_space_reflections=True)
        if look == 'clear':
            put(m, shading_model=unreal.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
        if look in ('paint', 'blockcoat'):
            put(m, shading_model=unreal.MaterialShadingModel.MSM_CLEAR_COAT)
        if look in ('thin', 'blockthin'):
            put(m, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        build(Graph(m, surface), look, kind)
    if look not in CLEAR:
        put(m, used_with_nanite=True)
    MEL.recompile_material(m)
    LIB.set_metadata_tag(m, 'Twin.Recipe', recipe)
    LIB.save_loaded_asset(m)
    return m


def recipe_of(k, d, surface):
    """Which parent a material of twin.json gets, and with what numbers"""
    n = dict(Roughness=max(d['r'], .04), Metallic=d['m'])
    if 'glow' in d:
        return 'glow', {}, dict(Glow=[x * d['glow'] for x in d['c']])
    if 'look' in d:                                                                           # the factory's own table says which
        more = {a: d[b] for a, b in (('Kind', 'kind'), ('Ripple', 'ripple'), ('Coat', 'coat'), ('CoatRoughness', 'coat_rough'), ('Thin', 'thin'), ('Opacity', 'alpha')) if b in d}
        return d['look'], dict({'Roughness': n['Roughness']} if d['look'] in ('liquid', 'pool', 'mist') else n, **more), dict(Color=d['c'])
    if k in surface['room']:
        a = surface['room'][k]
        return 'room', dict(Roughness=d['r'], Metallic=a[4] or d['m'], Grain=a[0], Depth=a[1], Blotches=a[2], Shine=a[3]), dict(Color=d['c'])
    if d.get('alpha', 1) < .5:
        return 'clear', dict(Roughness=n['Roughness']), dict(Color=d['c'], Through=d.get('through') or [1 - d['alpha'] * (1 - x) for x in d['c']])
    if 'alpha' in d:
        return 'glass', dict(Roughness=n['Roughness'], Opacity=d['alpha']), dict(Color=d['c'])
    if 'coat' in d:
        return 'paint', dict(n, CoatRoughness=d.get('coat_rough', .03)), dict(Color=d['c'])
    if k in surface['thin']:
        return 'thin', dict(n, Thin=surface['thin'][k]), dict(Color=d['c'])
    return 'surface', n, dict(Color=d['c'])


def materials(defs, surface):
    out = {}
    for k, d in defs.items():
        look, numbers, colors = recipe_of(k, d, surface)
        key = look, surface['kinds'].get(k, 0) if look in ('surface', 'paint', 'thin') else 0
        BUILT[key] = BUILT.get(key) or master(*key, surface)
        path = f'{ROOT}/MI_{k}'
        i = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(f'MI_{k}', ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(i, BUILT[key])
        for n, v in numbers.items():
            MEL.set_material_instance_scalar_parameter_value(i, n, float(v))
        for n, v in colors.items():
            MEL.set_material_instance_vector_parameter_value(i, n, unreal.LinearColor(*v, 1))
        MEL.update_material_instance(i)
        LIB.save_loaded_asset(i)
        out[k] = i
    return out


def rest(a, at=(0, 0, 0, 0, 0, 0, 1), age=0.):
    """Tell an actor where it belongs on the van: numbers that turn its own centimeters into meters on the van, as the page counts them (y to the passenger side)"""
    q, c = unreal.Quat(*at[3:]), a.static_mesh_component
    X, Y, Z = (q.rotate_vector(unreal.Vector(*e)) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    for i, (k, s) in enumerate((('x', .01), ('y', -.01), ('z', .01))):
        for j, v in enumerate((getattr(X, k), getattr(Y, k), getattr(Z, k), at[i])):
            c.set_default_custom_primitive_data_float(4 * i + j, float(v * s))
    c.set_default_custom_primitive_data_float(AGE, float(age))


def report():
    """One line: which parents exist, how much work they are for the graphics card, what could not be connected"""
    L = []
    for (look, kind), m in sorted(BUILT.items()):
        L.append(f"{look}{f' {kind}' if kind else ''} {MEL.get_statistics(m).get_editor_property('num_pixel_shader_instructions')}")
    return 'LOOK: instructions per pixel: ' + ', '.join(L) + '. ' + ('Not connected: ' + '; '.join(TROUBLE[:12]) if TROUBLE else 'All connected.')
