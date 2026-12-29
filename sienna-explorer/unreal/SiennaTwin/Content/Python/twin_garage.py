"""Put the van into the garage of the web page: walls, benches, the hoist, the twelve ceiling lamps, daylight through the windows, a trace of haze. Then hang the van on its hinges, so that
twin_moves.py can open, raise and take it apart, and lay out the tools for twin_play.py. Runs after twin_import.py; safe to run again. Nothing here changes a part of the van: twin_measure.py measures it afterwards, in this level."""
import math
import os
import unreal
import twin_import as T
import twin_look
import twin_shop


def tag(a, label, folder):
    a.set_actor_label(label)
    a.set_folder_path(folder)
    T.put(a, tags=['Twin', 'TwinGarage'])
    return a


def clean(E):
    """Take away what an earlier run put here, and the bare floor and the open sky of twin_import.py: the garage has its own light"""
    old = [a for a in E.get_all_level_actors() if 'TwinGarage' in [str(t) for t in a.tags] or a.get_actor_label() in ('Floor', 'Sun', 'Sky', 'Sky light')]
    if old:
        E.destroy_actors(old)


def shapes(files, parts, materials, surface):
    """The meshes of one table, imported if need be and dressed: ({mesh: asset}, [what did not arrive])"""
    out = {}
    for file in files:
        got = T.meshes(file)
        if any(not T.find(got, p['mesh'], file) for p in parts):
            for way in (T.separate(), None):
                T.bring(file, way)
                got = T.meshes(file)
                if all(T.find(got, p['mesh'], file) for p in parts):
                    break
        mats = twin_look.materials(materials, surface)
        for p in parts:
            sm = T.find(got, p['mesh'], file)
            if not sm:
                continue
            names = [str(q.get_editor_property('material_slot_name')).lower() for q in sm.get_editor_property('static_materials')]
            for i, n in enumerate(names):
                k = next((m for m in p['mats'] if m.lower() == n), p['mats'][i] if len(names) == len(p['mats']) else None)
                if k:
                    sm.set_material(i, mats[k])
            T.exact(sm, False)
            T.LIB.save_loaded_asset(sm)
            out[p['mesh']] = sm
    return out, [p['id'] for p in parts if p['mesh'] not in out]


def stand(E, sm, label, folder, at=(0, 0, 0), q=None, wide=1., move=True):
    a = tag(E.spawn_actor_from_object(sm, unreal.Vector(*at), unreal.Quat(*q).rotator() if q else unreal.Rotator()), label, folder)
    if wide != 1:
        a.set_actor_scale3d(unreal.Vector(wide, wide, wide))
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE if move else unreal.ComponentMobility.STATIC)
    return a


def walls(E, g, surface):
    """The shapes of the garage. The hoist can move, the rest stands still."""
    have, lost = shapes(g['files'], g['parts'], g['materials'], surface)
    for p in g['parts']:
        if p['mesh'] in have:
            a = stand(E, have[p['mesh']], 'Garage ' + p['id'], p['group'], move='move' in p or p['id'] == 'hood_light')
            twin_look.rest(a)
            if any('glow' in g['materials'][m] for m in p['mats']):                          # the bright face of a lamp or window is only for the eye: the light itself comes from a real light in front of it, and must not count twice
                T.put(a.static_mesh_component, cast_shadow=False, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False)
    return lost


def sounds(names):
    """The workshop sounds, once: a second import of a sound that is there asks questions"""
    need = [k for k in names if not T.LIB.does_asset_exist(f'{T.ROOT}/Sounds/{k}')]
    if need:
        T.TOOLS.import_asset_tasks([T.put(unreal.AssetImportTask(), filename=os.path.join(T.HOME, 'Import', 'Sounds', k + '.wav'), destination_path=f'{T.ROOT}/Sounds', destination_name=k, automated=True, replace_existing=True, save=True)
                                    for k in need])
    return len([k for k in names if T.LIB.does_asset_exist(f'{T.ROOT}/Sounds/{k}')])


def tools(E, twin):
    """What hands-on repair needs: the tools on the wall, two tables, every bolt head that is not a modelled bolt already, and the camera of the person walking. The heads hang on their part and stay
    invisible until twin_play.py starts, so the van looks the same as before."""
    s, here = twin['shop'], {a.get_actor_label(): a for a in E.get_all_level_actors()}
    have, lost = shapes(s['files'], s['shapes'], s['materials'], twin['surface'])
    get = have.get
    if get('tables'):
        stand(E, get('tables'), 'Garage tables', 'Shop')
    for k, t in s['tools'].items():
        if get(t['mesh']):
            stand(E, get(t['mesh']), 'Tool ' + k, 'Shop/Tools', t['home'][:3], t['home'][3:])
    hidden = []
    if get('socket'):
        hidden.append(stand(E, get('socket'), 'Tool socket', 'Shop/Tools'))
    n = 0
    for p in twin['parts']:
        i, to = 0, here.get(f"Move part {p['id']}") or here.get(p['id']) if p['set'] == 'van' else None
        for b in p['fasteners'] if to else []:
            sm = get('fx_' + b['kind']) if b.get('kind') else None
            for c in b['at']:
                if sm and str(i) not in s['real'].get(p['id'], {}):
                    a = stand(E, sm, f"Bolt {p['id']}.{i}", 'Shop/Bolts', twin_shop.add(p['at'][0][:3], c), twin_shop.upright(twin_shop.unit(b['dir'])), twin_shop.wide(b))
                    hang(a, to)
                    hidden.append(a)
                    n += 1
                i += 1
    pipes = next((p for p in twin['parts'] if p['id'] == 'brake_lines'), None)                                                      # the front brake hoses, one shape for each step of the way to the wire
    to = here.get('Move part brake_lines') or here.get('brake_lines')
    for side in 'rl' if pipes and to else '':
        for i in range(s['bends'] + 1):
            if get(f'hose_{side}_{i}'):
                a = stand(E, get(f'hose_{side}_{i}'), f'Hose {side}.{i}', 'Shop/Hoses', pipes['at'][0][:3])
                hang(a, to)
                if i:
                    hidden.append(a)
    for a in hidden:
        T.put(a.static_mesh_component, visible=False)
    eye = tag(E.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 162)), 'Twin eye', 'Shop')
    eye.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    T.put(eye.camera_component, field_of_view=75., constrain_aspect_ratio=False)
    lamp = tag(E.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(0, 0, 170)), 'Twin headlamp', 'Shop')                    # a mechanic's headlamp: 300 lumens, off until the key L
    c = lamp.get_component_by_class(unreal.SpotLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    T.put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=300., inner_cone_angle=9., outer_cone_angle=30., attenuation_radius=700., use_temperature=False, visible=False)
    c.set_light_color(unreal.LinearColor(1, .96, .90, 1), True)
    return len([k for k, t in s['tools'].items() if get(t['mesh'])]), n, lost


def rect(E, label, at, turn, wide, high, light):
    a = tag(E.spawn_actor_from_class(unreal.RectLight, unreal.Vector(*at), turn), label, 'Light')
    c = a.get_component_by_class(unreal.RectLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    T.put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=float(light['nits'] * math.pi * wide * high / 1e4), source_width=float(wide), source_height=float(high), barn_door_angle=88.0, barn_door_length=0.0,
          attenuation_radius=2500.0, use_temperature=False)
    c.set_light_color(unreal.LinearColor(*light['color'], 1), True)


def camera(E, look):
    """How the picture is developed. Brightness follows the eye a little: a car park is not an engine bay"""
    v = tag(E.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0)), 'Garage camera', 'Light')
    s = v.get_editor_property('settings')
    want = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=look['ev'][0], auto_exposure_max_brightness=look['ev'][1], auto_exposure_bias=look['bias'], bloom_intensity=.3,
                vignette_intensity=.2, motion_blur_amount=0., lumen_final_gather_quality=2., lumen_scene_lighting_quality=2., lumen_reflection_quality=2., lumen_scene_detail=2., lumen_front_layer_translucency_reflections=True,
                lumen_ray_lighting_mode=unreal.LumenRayLightingModeOverride.HIT_LIGHTING_FOR_REFLECTIONS)
    for k, x in want.items():
        T.put(s, **{'override_' + k: True, k: x})
    T.put(s, override_b_mega_lights=True, mega_lights=True)
    T.put(v, unbound=True, settings=s)


def lights(E, g):
    look = g['light']
    for i, (at, level) in enumerate(zip(g['lamps']['at'], g['lamps']['level'])):                 # full light over the van, less toward the walls
        rect(E, f'Garage lamp {i + 1}', at, unreal.Rotator(roll=0, pitch=-90, yaw=0), g['lamps']['wide'], g['lamps']['long'], dict(look['lamp'], nits=look['lamp']['nits'] * level))
    for i, w in enumerate(g['windows']):
        rect(E, f'Garage window {i + 1}', w['at'], unreal.Rotator(roll=0, pitch=0, yaw=w['yaw']), w['wide'], w['high'], look['window'])
    for s in g['strips']:                                                                                        # the bar under the hood and the strips on the hoist's posts, in their housings
        k = dict(look['lamp'], nits=s['lumens'] / (math.pi * s['wide'] * s['long'] / 1e4))
        rect(E, 'Light ' + s['id'], s['at'][:3], unreal.Quat(*s['at'][3:]).rotator(), s['wide'], s['long'], k)
    if look.get('sun'):
        a = tag(E.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 600), unreal.Rotator(roll=0, pitch=look['sun']['pitch'], yaw=look['sun']['yaw'])), 'Garage sun', 'Light')
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        T.put(c, intensity=float(look['sun']['lux']))
        c.set_light_color(unreal.LinearColor(*look['sun']['color'], 1), True)
    f = tag(E.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0)), 'Garage haze', 'Light')
    T.put(f.get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=.002, enable_volumetric_fog=True)
    camera(E, look)


def pivot(E, label, at, parent=None):
    """An empty actor that other actors hang on"""
    a = tag(E.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*at)), label, 'Moves')
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    if parent:
        hang(a, parent)
    return a


def show(a, on):
    """Light or shape on or off, in the editor as in the game"""
    c = a.get_component_by_class(unreal.RectLightComponent) or a.get_component_by_class(unreal.StaticMeshComponent)
    if c:
        c.set_visibility(on)


def hang(a, parent):
    k = unreal.AttachmentRule.KEEP_WORLD
    a.attach_to_actor(parent, '', k, k, k, False)


def units(twin):
    """How the van comes apart: {part of the van: [(label, place)]}, its own actor or the engine pieces that move with it"""
    out = {}
    for row in twin['levels']['Van']:
        p = twin['parts'][row['part']]
        n = len(row['at'])
        for i, (k, at) in enumerate(zip(row.get('homes') or [row.get('home', p['id'])] * n, row['at'])):                 # six coils are one row, but each belongs to its own cylinder
            out.setdefault(k, []).append((p['id'] if n == 1 else f"{p['id']}.{i + 1}", at))
    return out


def rig(E, twin):
    """Hang every part on the van, the doors on their hinges and the engine's pieces on their assembly. The places in the world stay as they are."""
    here = {a.get_actor_label(): a for a in E.get_all_level_actors()}
    P = {p['id']: p for p in twin['parts'] if p['set'] == 'van'}
    van = pivot(E, 'Move van', (0, 0, 0))
    turn = {k: pivot(E, f'Move {k}', h.get('at', (0, 0, 0)), van) for k, h in twin['hinges'].items()}
    for s in twin['garage']['strips']:
        if s.get('on'):                                                                                            # goes up with the hood, and is there only while it is open
            for a in (here.get('Light ' + s['id']), here.get('Garage ' + s['id'])):
                if a:
                    hang(a, turn[s['on']])
                    show(a, False)
    n = 0
    for k, L in units(twin).items():
        single = len(L) == 1 and L[0][0] == k
        to = turn[P[k]['hinge']] if P[k].get('hinge') else van
        if not single:
            to = pivot(E, f'Move part {k}', (0, 0, 0), to)
        for label, at in L:
            a = here.get(label)
            if a:
                a.set_actor_location_and_rotation(unreal.Vector(*at[:3]), unreal.Quat(*at[3:]).rotator(), False, True)      # home first, should an earlier run have left it raised or open
                hang(a, to)
                n += 1
    return n


def main():
    """One line for the report"""
    twin = T.load()
    g = twin['garage']
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'{T.ROOT}/Maps/Van')
    E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    clean(E)
    lost = walls(E, g, twin['surface'])
    lights(E, g)
    n = rig(E, twin)
    t, b, less = tools(E, twin)
    lost += less
    try:
        k = sounds(twin['shop']['sounds'])
    except Exception as e:                                               # a silent garage is still a garage
        k = 0
        unreal.log_warning(f'Twin: no sounds: {e}')
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    text = f"GARAGE: {len(g['parts']) - len(lost)} of {len(g['parts'])} shapes, {len(g['lamps']['at'])} lamps, {len(g['windows'])} windows; {n} pieces of the van hang on their hinges; {t} tools on the wall, {b} bolt heads, {k} sounds." + (f" Missing: {', '.join(lost[:20])}" if lost else '')
    unreal.log('Twin: ' + text)
    return text


if __name__ == '__main__':
    main()
