"""Put the van into the garage of the web page: walls, benches, the hoist, the twelve ceiling lamps, daylight through the windows, a trace of haze. Then hang the van on its hinges, so that
twin_moves.py can open, raise and take it apart. Runs after twin_import.py; safe to run again. Nothing here changes a part of the van: twin_measure.py measures it afterwards, in this level."""
import unreal
import twin_import as T

LAMP, WINDOW, SUN = 8000, 6000, 4000                                 # lumens for one lamp and one window, lux for the sun: ours, chosen to give about 400 lux on the floor
GLOW = 90                                                            # what one unit of glow in Blender's room is here


def tag(a, label, folder):
    a.set_actor_label(label)
    a.set_folder_path(folder)
    T.put(a, tags=['Twin', 'TwinGarage'])
    return a


def clean(E):
    """Take away what an earlier run put here, and the bare floor of twin_import.py"""
    old = [a for a in E.get_all_level_actors() if 'TwinGarage' in [str(t) for t in a.tags] or a.get_actor_label() == 'Floor']
    if old:
        E.destroy_actors(old)


def walls(E, g):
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
        mats = T.materials({k: {**d, 'glow': d['glow'] * GLOW} if 'glow' in d else d for k, d in g['materials'].items()})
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
    return lost


def rect(E, label, at, turn, wide, high, lumens, kelvin):
    a = tag(E.spawn_actor_from_class(unreal.RectLight, unreal.Vector(*at), turn), label, 'Light')
    c = a.get_component_by_class(unreal.RectLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    T.put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=float(lumens), source_width=float(wide), source_height=float(high), barn_door_angle=88.0, barn_door_length=0.0,
          attenuation_radius=1200.0, use_temperature=True, temperature=float(kelvin))


def lights(E, g):
    for i, at in enumerate(g['lamps']['at']):
        rect(E, f'Garage lamp {i + 1}', at, unreal.Rotator(roll=0, pitch=-90, yaw=0), g['lamps']['wide'], g['lamps']['long'], LAMP, 4600)
    for i, w in enumerate(g['windows']):
        rect(E, f'Garage window {i + 1}', w['at'], unreal.Rotator(roll=0, pitch=0, yaw=w['yaw']), w['wide'], w['high'], WINDOW, 6500)
    for a in E.get_all_level_actors():
        if a.get_actor_label() == 'Sun':                                                  # in through the windows of the passenger side
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=-42, yaw=68), False)
            T.put(a.get_component_by_class(unreal.DirectionalLightComponent), intensity=float(SUN))
    f = tag(E.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0)), 'Garage haze', 'Light')
    T.put(f.get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=.002, enable_volumetric_fog=True)
    v = tag(E.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0)), 'Garage camera', 'Light')
    s = v.get_editor_property('settings')
    for k, x in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=6.5, auto_exposure_max_brightness=10.5, bloom_intensity=.3, vignette_intensity=.2).items():
        T.put(s, **{'override_' + k: True, k: x})
    T.put(v, unbound=True, settings=s)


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
    lost = walls(E, g)
    lights(E, g)
    n = rig(E, twin)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    text = f"GARAGE: {len(g['parts']) - len(lost)} of {len(g['parts'])} shapes, {len(g['lamps']['at'])} lamps, {len(g['windows'])} windows; {n} pieces of the van hang on their hinges." + (f" Missing: {', '.join(lost[:20])}" if lost else '')
    unreal.log('Twin: ' + text)
    return text


if __name__ == '__main__':
    main()
