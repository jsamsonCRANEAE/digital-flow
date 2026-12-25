"""Build the level PaintShop: Paint 2 of the Georgetown plant as it was in late 2002, when it painted the 2003 Sienna. Hall and machines, 570 bodies in all their coats, robots, lifts, people, lamps, haze.
Runs after twin_import.py; safe to run again. Everything it needs is in Import/paint.json, which blender/paintshop/export.py writes. twin_visit.py lets the shop run and walks a person through it."""
import json
import math
import os
import unreal
import twin_garage as G
import twin_import as T
import twin_line
import twin_look

NAME = 'PaintShop'
FAR = 9000.                                                                                  # lamps farther away than this only show their bright tubes, cm
ZONES = ('skin', 'tan', 'inner', 'under', 'front')                                             # the slots of the body, in the order of "skins"


def load():
    with open(os.path.join(T.HOME, 'Import', 'paint.json'), encoding='utf-8') as f:
        return json.load(f)


def bring(d, mats):
    """The meshes, imported if need be and dressed: ({name: asset}, [what did not arrive])"""
    have, lost = {}, []
    for file in d['files']:
        need = [k for k, s in d['shapes'].items() if s['file'] == file]
        got = T.meshes(file)
        if any(not T.find(got, k, file) for k in need):
            for way in (T.separate(), None):
                T.bring(file, way)
                got = T.meshes(file)
                if all(T.find(got, k, file) for k in need):
                    break
        for k in need:
            sm, s = T.find(got, k, file), d['shapes'][k]
            if not sm:
                lost.append(k)
                continue
            names = [str(q.get_editor_property('material_slot_name')).lower() for q in sm.get_editor_property('static_materials')]
            for i, n in enumerate(names):
                m = next((x for x in s['mats'] if x.lower() == n), s['mats'][i] if len(names) == len(s['mats']) else None)
                if m in mats:                                                                  # the body's five zones are painted body by body
                    sm.set_material(i, mats[m])
            T.exact(sm, any(d['materials'].get(m, {}).get('look') in twin_look.CLEAR or 'alpha' in d['materials'].get(m, {}) and d['materials'][m].get('look') != 'liquid' for m in s['mats']))
            T.LIB.save_loaded_asset(sm)
            have[k] = sm
    return have, lost


def measure(d, have):
    """Largest difference in cm between the box of a mesh here and the box it was drawn with"""
    worst = 0., ''
    for k, sm in have.items():
        b, want = sm.get_bounding_box(), d['shapes'][k]['box']
        got = b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z
        worst = max(worst, (max(abs(x - y) for x, y in zip(got, want)), k))
    return worst


class Stage:
    """Places things in the level"""

    def __init__(self, E, d, have, mats):
        self.E, self.d, self.have, self.mats, self.n = E, d, have, mats, 0
        self.slots = {}

    def put(self, shape, label, folder, at, yaw=0., pitch=0., moves=True):
        sm = self.have.get(shape)
        if not sm:
            return None
        a = self.E.spawn_actor_from_object(sm, unreal.Vector(*at), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
        a.set_actor_label(label)
        a.set_folder_path(folder)
        T.put(a, tags=['Twin', 'TwinPaint', shape])
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE if moves else unreal.ComponentMobility.STATIC)
        building = any(self.d['materials'].get(m, {}).get('look') == 'hall' for m in self.d['shapes'][shape]['mats'])
        half = math.radians(yaw) / 2
        twin_look.rest(a, (*at, 0., 0., math.sin(half), math.cos(half)) if building else (0, 0, 0, 0, 0, 0, 1))                 # a wall's grain lies in the hall, a machine's blocks in the machine
        c.set_default_custom_primitive_data_float(twin_look.PICK, 0.)
        if shape.endswith('_lit') and not shape.startswith('arch') or shape in ('lamp', 'highbay'):                      # bright faces are for the eye; the light comes from real lamps and must not count twice
            T.put(c, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False)
        if shape.endswith(('_see', '_lit')) or shape.startswith('spray'):
            T.put(c, cast_shadow=False)
        self.n += 1
        return a

    def paint(self, a, state):
        """The coats a body wears"""
        c = a.static_mesh_component
        for i, z in self.slot(a):
            c.set_material(i, self.mats[self.d['skins'][state][ZONES.index(z)]])

    def slot(self, a):
        """[(number, zone)] of the body's slots, as the import numbered them"""
        if not self.slots:
            names = [str(q.get_editor_property('material_slot_name')).lower() for q in self.have['bare'].get_editor_property('static_materials')]
            want = self.d['shapes']['bare']['mats']
            self.slots = [(i, n if n in ZONES else want[i]) for i, n in enumerate(names)]
        return self.slots


def pivot(E, label):
    a = E.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    a.set_actor_label(label)
    a.set_folder_path('Moves')
    T.put(a, tags=['Twin', 'TwinPaint'])
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return a


def bodies(s, line):
    """Every body with its sealer and what carries it. Those that slide straight on hang on a common pivot; that one is moved, and they all go"""
    movers = [pivot(s.E, f'Mover {i}') for i in range(len(line.movers))]
    seat = s.d['seat']
    for k, b in enumerate(line.bodies):
        x, y, z, yaw, pitch = line.body(k, 0.)
        state = line.coat(k, 0.)
        L = [s.put('bare', f'Body {k}', 'Bodies', (x, y, z), yaw + 180, -pitch), s.put('sealer', f'Sealer {k}', 'Bodies', (x, y, z), yaw + 180, -pitch) if any(s.d['skins'][n][5] for _, n in b['looks']) else None]
        L.append(s.put('hanger', f'Carrier {k}', 'Bodies', (x, y, z), yaw, pitch) if b['on'] == 'hanger' else s.put('dolly', f'Carrier {k}', 'Bodies', (x, y, z - seat), yaw, pitch))
        if L[0]:
            s.paint(L[0], state)
        if L[1]:
            T.put(L[1].static_mesh_component, visible=bool(s.d['skins'][state][5]))
        if 'mover' in b:
            for a in L:
                if a:
                    G.hang(a, movers[b['mover']])


def moving(s, line):
    """Empty carriers on their way back, lifts, robots, people"""
    for kind, down in (('hanger', 0.), ('dolly', s.d['seat'])):
        for i, rows in enumerate(s.d['hangers' if kind == 'hanger' else 'dollies']):
            p = line.carrier(rows, 0.)
            q = p or rows[0][1:]
            a = s.put(kind, f'Empty {kind} {i}', 'Carriers', (q[0], q[1], q[2] - down), q[3], q[4])
            if a and not p:
                T.put(a.static_mesh_component, visible=False)
    for i, q in enumerate(s.d['tables']):
        z, w = line.table(q, 0.)
        s.put(q['shape'], f'Lift {i}', 'Lifts', (*q['at'], z), -90 + w)
    for i, r in enumerate(line.robots):
        for part, (at, yaw, pitch) in zip(('bot_turn', 'bot_upper', 'bot_fore', 'bot_bell' if r['tool'] == 'bell' else 'bot_nozzle'), line.limbs(r, 0.)):
            s.put(part, f'Robot {i} {part[4:]}', 'Robots', at, yaw, pitch)
        if r['spray']:
            at, yaw, pitch = line.limbs(r, 0.)[3]
            a = s.put('spray_' + r['spray'][2], f'Robot {i} spray', 'Robots', at, yaw, pitch)
            if a:
                T.put(a.static_mesh_component, visible=line.sprays(r, 0.))
    for i, p in enumerate(s.d['people']):
        s.put(p['shape'], f'Person {i}', 'People', p['at'], p['yaw'])


def glow(E, label, folder, cls, at, turn=None):
    a = E.spawn_actor_from_class(cls, unreal.Vector(*at), turn or unreal.Rotator())
    a.set_actor_label(label)
    a.set_folder_path(folder)
    T.put(a, tags=['Twin', 'TwinPaint'])
    return a


def lights(E, d):
    """One light for every row of lamps, as long and as bright as the tubes it stands for"""
    for i, (x, y, z, wide, long, lumens, pitch, yaw) in enumerate(d['lights']):
        c = glow(E, f'Lamp row {i}', 'Light', unreal.RectLight, (x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw)).get_component_by_class(unreal.RectLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        T.put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=float(lumens), source_width=float(long), source_height=float(wide), barn_door_angle=88., barn_door_length=0., attenuation_radius=1600.,
              max_draw_distance=FAR, max_distance_fade_range=1500., use_temperature=False,
              specular_scale=0. if wide > 100 else 1.)                                      # on the light arches the paint must mirror the single tubes, not one bright field
        c.set_light_color(unreal.LinearColor(1, .97, .92, 1), True)


def air(E, d, line):
    """A trace of haze in the hall; a breath of steam over the warm baths, which stand at 40 to 52 degrees Celsius"""
    c = glow(E, 'Hall haze', 'Light', unreal.ExponentialHeightFog, (0, 0, 0)).get_component_by_class(unreal.ExponentialHeightFogComponent)
    T.put(c, fog_density=.0016, fog_height_falloff=.02, enable_volumetric_fog=True, volumetric_fog_distance=5000.)
    n = 0
    for bath in ('degrease', 'phosphate'):
        a, b = d['wet'][bath]
        x = d['rows'][next(i for i, r in enumerate(d['rows']) if r[0] == 'bath_' + bath)][1]
        for q in (.2, .5, .8):
            s = glow(E, f'Steam {bath} {n}', 'Light', unreal.LocalFogVolume, (x, a + (b - a) * q, 300))
            s.set_actor_scale3d(unreal.Vector(4.2, 11., 2.2))
            T.put(s.get_component_by_class(unreal.LocalFogVolumeComponent), radial_fog_extinction=.06, height_fog_extinction=.10, height_fog_falloff=900., height_fog_offset=-.2, fog_albedo=unreal.LinearColor(.9, .92, .93, 1))
            n += 1


def camera(E, look, at):
    """The garage's development of the picture, for a brighter hall"""
    G.camera(E, look)
    v = next(a for a in E.get_all_level_actors() if a.get_actor_label() == 'Garage camera')
    v.set_actor_label('Paint shop camera')
    T.put(v, tags=['Twin', 'TwinPaint'])
    eye = glow(E, 'Twin eye', 'Visit', unreal.CameraActor, at)
    eye.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    T.put(eye.camera_component, field_of_view=75., constrain_aspect_ratio=False)


def main():
    """One line for the report"""
    d = load()
    line = twin_line.Line(d)
    L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    path = f'{T.ROOT}/Maps/{NAME}'
    with unreal.ScopedSlowTask(5, 'Building the paint shop') as job:
        job.make_dialog(True)
        job.enter_progress_frame(1, 'Materials')
        mats = twin_look.materials(d['materials'], d['surface'])
        job.enter_progress_frame(1, 'Shapes')
        have, lost = bring(d, mats)
        if T.LIB.does_asset_exist(path):
            L.load_level(path)
            E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
            E.destroy_actors([a for a in E.get_all_level_actors() if 'TwinPaint' in [str(t) for t in a.tags]])
        else:
            L.new_level(path)
        E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        s = Stage(E, d, have, mats)
        job.enter_progress_frame(1, 'Hall and machines')
        for i, (shape, x, y, z, yaw, group) in enumerate(d['rows']):
            s.put(shape, f'{shape} {i}', 'Hall/' + group, (x, y, z), yaw, moves=False)
        job.enter_progress_frame(1, 'Bodies, robots, people')
        if 'bare' in have:
            bodies(s, line)
        moving(s, line)
        job.enter_progress_frame(1, 'Light')
        lights(E, d)
        air(E, d, line)
        camera(E, d['look'], (*d['stations'][0]['at'][:2], d['stations'][0]['at'][2]))
    L.save_current_level()
    far, worst = measure(d, have)
    text = f"PAINT SHOP: {len(have)} of {len(d['shapes'])} shapes, largest difference in size {far:.3f} cm{f' ({worst})' if far > .05 else ''}; {s.n} things in the hall, {len(line.bodies)} bodies, {len(line.robots)} robots, {len(d['lights'])} rows of lamps" \
        + (f"; did not arrive: {', '.join(lost[:20])}" if lost else '') + '.'
    unreal.log('Twin: ' + text)
    return text


if __name__ == '__main__':
    main()
