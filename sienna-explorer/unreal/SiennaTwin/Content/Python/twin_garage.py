"""Put the van into the garage of the web page: walls, benches, the hoist, the twelve ceiling lamps, daylight through the windows, a trace of haze. Then hang the van on its hinges, so that
twin_moves.py can open, raise and take it apart. Runs after twin_import.py; safe to run again. Nothing here changes a part of the van: twin_measure.py measures it afterwards, in this level."""
import math
import unreal
import twin_import as T
import twin_look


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


def walls(E, g, surface):
    """The shapes of the garage. The hoist can move, the rest stands still."""
    clear, lost = set(), []
    for file in g['files']:
        got = T.meshes(file)
        if any(not T.find(got, p['mesh'], file) for p in g['parts']):
            for way in (T.separate(), None):
                T.bring(file, way)
                got = T.meshes(file)
                if all(T.find(got, p['mesh'], file) for p in g['parts']):
                    break
        mats = twin_look.materials(g['materials'], surface)
        here = [p for p in g['parts'] if T.find(got, p['mesh'], file)]
        lost = [p['id'] for p in g['parts'] if p not in here]
        for p in here:
            sm = T.find(got, p['mesh'], file)
            names = [str(q.get_editor_property('material_slot_name')).lower() for q in sm.get_editor_property('static_materials')]
            for i, n in enumerate(names):
                k = next((m for m in p['mats'] if m.lower() == n), p['mats'][i] if len(names) == len(p['mats']) else None)
                if k:
                    sm.set_material(i, mats[k])
            T.exact(sm, False)
            T.LIB.save_loaded_asset(sm)
            a = tag(E.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0)), 'Garage ' + p['id'], p['group'])
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE if 'move' in p else unreal.ComponentMobility.STATIC)
            twin_look.rest(a)
            if any('glow' in g['materials'][m] for m in p['mats']):                          # the bright face of a lamp or window is only for the eye: the light itself comes from a real light in front of it, and must not count twice
                T.put(a.static_mesh_component, cast_shadow=False, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False)
    return lost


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
    for i, at in enumerate(g['lamps']['at']):
        rect(E, f'Garage lamp {i + 1}', at, unreal.Rotator(roll=0, pitch=-90, yaw=0), g['lamps']['wide'], g['lamps']['long'], look['lamp'])
    for i, w in enumerate(g['windows']):
        rect(E, f'Garage window {i + 1}', w['at'], unreal.Rotator(roll=0, pitch=0, yaw=w['yaw']), w['wide'], w['high'], look['window'])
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


def hang(a, parent):
    k = unreal.AttachmentRule.KEEP_WORLD
    a.attach_to_actor(parent, '', k, k, k, False)


def units(twin):
    """How the van comes apart: {part of the van: [(label, place)]}, its own actor or the engine pieces that move with it"""
    out = {}
    for row in twin['levels']['Van']:
        p = twin['parts'][row['part']]
        L = [p['id']] if len(row['at']) == 1 else [f"{p['id']}.{i + 1}" for i in range(len(row['at']))]
        out.setdefault(row.get('home', p['id']), []).extend(zip(L, row['at']))
    return out


def rig(E, twin):
    """Hang every part on the van, the doors on their hinges and the engine's pieces on their assembly. The places in the world stay as they are."""
    here = {a.get_actor_label(): a for a in E.get_all_level_actors()}
    P = {p['id']: p for p in twin['parts'] if p['set'] == 'van'}
    van = pivot(E, 'Move van', (0, 0, 0))
    turn = {k: pivot(E, f'Move {k}', h.get('at', (0, 0, 0)), van) for k, h in twin['hinges'].items()}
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
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    text = f"GARAGE: {len(g['parts']) - len(lost)} of {len(g['parts'])} shapes, {len(g['lamps']['at'])} lamps, {len(g['windows'])} windows; {n} pieces of the van hang on their hinges." + (f" Missing: {', '.join(lost[:20])}" if lost else '')
    unreal.log('Twin: ' + text)
    return text


if __name__ == '__main__':
    main()
