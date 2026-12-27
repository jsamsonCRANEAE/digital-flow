"""Open, raise and take apart the van in the editor. The menu Sienna calls this; nothing has to be compiled.

go('hood') opens or closes, go('lift', 1) sends to a position between 0 and 1, back() puts everything home, view('Engine bay') goes there, card() shows what is known about the selected part,
take() takes the selected part off or puts it back, in the shop's order. Every place is worked out from twin.json, never from where a part happens to stand, so nothing can creep."""
import math
import os
import unreal
import twin_garage as G
import twin_import as T
import twin_look

SPEED = dict(hood=1.3, hatch=1.1, doors=1.4, slides=1.1, lift=.32, apart=.45)                 # shares of the whole way in a second
HINGE = dict(hood=['hood'], hatch=['hatch'], doors=['door_r', 'door_l'], slides=['slide_r', 'slide_l'])
RANK = {'Glass & lights': 0, 'Body': 0, 'Wheels': .1, 'Interior': .35, 'Electrical': .55, 'Cooling': .55, 'Brakes': .3, 'Fuel & exhaust': .5, 'Suspension & steering': .4, 'Transmission': .75, 'Engine': .8}
ease = lambda t: t * t * (3 - 2 * t)
clamp = lambda x: min(1., max(0., x))
V = lambda v, k=1.: unreal.Vector(*(x * k for x in v))
RIG = None


def turn(axis, degrees):
    a = math.radians(degrees) / 2
    return unreal.Quat(*(x * math.sin(a) for x in axis), math.cos(a)).rotator()


class Rig:
    """The van in the open level, everything at home"""

    def __init__(self, here=None):
        """here: the actors by name; without it, those of the level that is open in the editor"""
        self.twin, here = T.load(), here or {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
        if 'Move van' not in here:
            raise RuntimeError('The level Van is not open, or it has not been built yet. Choose Sienna > Open the van, or run BUILD_TWIN.bat.')
        self.here, self.garage, self.bare = here, self.twin['garage'], False                        # bare: the hood lies on the floor, and its light with it
        self.hood_light = [here[k] for s in self.garage['strips'] if s.get('on') for k in ('Light ' + s['id'], 'Garage ' + s['id']) if k in here]
        P = {p['id']: p for p in self.twin['parts'] if p['set'] == 'van'}
        self.now, self.goal, self.off, self.unit, self.of = dict.fromkeys(SPEED, 0.), dict.fromkeys(SPEED, 0.), {}, {}, {}
        for k, L in G.units(self.twin).items():
            single = len(L) == 1 and L[0][0] == k
            a = here.get(k if single else f'Move part {k}')
            if a:
                h = self.twin['hinges'].get(P[k].get('hinge') or '', {}).get('at', (0, 0, 0))
                self.unit[k] = dict(actor=a, home=[x - y for x, y in zip(L[0][1][:3], h)] if single else [-y for y in h], zero=L[0][1] if single else (0, 0, 0, 0, 0, 0, 1), part=P[k])
                self.of.update({label: k for label, _ in L})
        self.apply()

    def turned(self, about, home, axis, degrees):
        """A part that turns round a point which is not its own"""
        q = unreal.Quat(*(x * math.sin(math.radians(degrees) / 2) for x in axis), math.cos(math.radians(degrees) / 2))
        v = q.rotate_vector(V([a - b for a, b in zip(home, about)]))
        return [v.x + about[0], v.y + about[1], v.z + about[2]]

    def apply(self):
        s, H, g = self.now, self.twin['hinges'], self.garage
        self.here['Move van'].set_actor_location(unreal.Vector(0, 0, g['lift'] * s['lift']), False, True)
        for k, L in HINGE.items():
            for h in L:
                d, a = H[h], self.here[f'Move {h}']
                if 'slide' in d:                                                          # out first, then back along the side
                    a.set_actor_relative_location(unreal.Vector(d['slide'][0] * s[k], d['slide'][1] * min(1., 4 * s[k]), 0), False, True)
                else:
                    a.set_actor_relative_rotation(turn([float(c == d['axis']) for c in 'XYZ'], d['degrees'] * s[k]), False, True)
        for k, m in self.unit.items():
            t = clamp(1.4 * s['apart'] - .4 * RANK.get(m['part']['group'], .5))
            t = max(ease(t), ease(self.off[k][0]) if k in self.off else 0.)
            at, f = m['home'], g['follow'].get(k)
            if f:
                w = f['turn'][3] * (ease(s[f['by']]) if f['by'] == 'hood' else s[f['by']])
                at = self.turned(f['about'], at, f['turn'][:3], w)
                m['actor'].set_actor_relative_rotation(turn(f['turn'][:3], w), False, True)
            m['actor'].set_actor_relative_location(V([a + b * t for a, b in zip(at, m['part']['apart'])]), False, True)
        for a in self.hood_light:
            G.show(a, s['hood'] > .25 and not self.bare)
        out = 170 * min(1., 2.5 * s['apart'])
        for p in g['parts']:
            a = self.here.get('Garage ' + p['id'])
            if a and 'move' in p:
                a.set_actor_location(unreal.Vector(0, p['move']['side'] * out, g['lift'] * s['lift'] if p['move']['up'] else 0), False, True)

    def step(self, dt, stay=()):
        """One picture further. True while something still moves. stay: what must not move now"""
        busy = False
        for k, v in SPEED.items():
            d = self.goal[k] - self.now[k]
            if d and k not in stay:
                self.now[k] = self.goal[k] if abs(d) <= v * dt else self.now[k] + math.copysign(v * dt, d)
                busy = True
        for k, (t, to) in list(self.off.items()):
            if t != to:
                self.off[k] = (to if abs(to - t) <= 1.2 * dt else t + math.copysign(1.2 * dt, to - t), to)
                busy = True
            elif not to:
                del self.off[k]
                busy = True
        if busy:
            self.apply()
        return busy


HANDLE = None


def tick(dt):
    global HANDLE
    try:
        busy = RIG is not None and RIG.step(min(dt, .1))
    except Exception as e:                                           # the level was closed while something moved
        unreal.log_warning(f'Twin: stopped moving, {e}')
        busy = False
    if not busy and HANDLE is not None:
        unreal.unregister_slate_post_tick_callback(HANDLE)
        HANDLE = None


def start():
    global HANDLE
    if HANDLE is None:
        HANDLE = unreal.register_slate_post_tick_callback(tick)


def say(title, text):
    unreal.EditorDialog.show_message(title, text, unreal.AppMsgType.OK)


def rig():
    """The rig of the open level; built again when another level was opened in between"""
    global RIG
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        say('Sienna', 'You are walking in the garage. Press Esc first; then this works again.')
        return None
    if RIG is None or RIG.here['Move van'] not in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        RIG = None
        try:
            RIG = Rig()
        except RuntimeError as e:
            say('Sienna', str(e))
    return RIG


def go(what, to=None):
    r = rig()
    if not r:
        return
    r.goal[what] = float(to) if to is not None else 0. if r.goal[what] > .5 else 1.
    if what == 'apart' and r.goal['apart']:                          # taken apart from the closed van, like on the page
        r.goal.update(dict.fromkeys(HINGE, 0.))
    start()


def back():
    r = rig()
    if r:
        r.goal.update(dict.fromkeys(SPEED, 0.))
        r.off = {k: (t, 0.) for k, (t, _) in r.off.items()}
        start()


def home_now():
    """At once, without the way there: before measuring and before saving"""
    r = rig()
    if r:
        r.now.update(dict.fromkeys(SPEED, 0.)), r.goal.update(dict.fromkeys(SPEED, 0.)), r.off.clear()
        r.apply()


def view(name):
    r = rig()
    if not r:
        return
    w = r.garage['views'][name]
    for k, x in w['set'].items():
        go(k, x)
    d = [b - a for a, b in zip(w['at'], w['to'])]
    look = unreal.Rotator(roll=0, pitch=math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), yaw=math.degrees(math.atan2(d[1], d[0])))
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(V(w['at']), look)
    return V(w['at']), look


def chosen():
    """The selected actor's part: (row in twin.json, actor)"""
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_selected_level_actors():
        t = [str(x) for x in a.tags]
        if t[:1] == ['Twin'] and len(t) > 1 and t[1] != 'TwinGarage':
            mesh = a.static_mesh_component.get_editor_property('static_mesh').get_path_name()                          # the bench and the van use some names twice
            both = [p for p in T.load()['parts'] if p['id'] == t[1]]
            return next((p for p in both if T.folder(p['file']) + '/' in mesh), both[0]), a
    say('Sienna', 'Click a part of the van first.')
    return None, None


def words(p):
    """What is known about a part, for people"""
    L = [p['about'], f"What backs its size: {p['source']}."]
    if p.get('numbers'):
        L.append('Toyota part number: ' + '; '.join(p['numbers'][:4]) + '. From a dealer catalog; have the shop check it against your VIN.')
    for s in p['sizes'][:8]:
        unit = f" {s['unit']}" if s.get('unit') else ''
        L.append(f"{s['what']}: model {s['model']}{unit}, " + (f"published {s['book']}{unit}" if s.get('book') not in (None, '') else 'not published') + (f" ({s['source']})" if s.get('source') else '') + '.')
    if p.get('verdict'):
        L.append(f"Inspection: {p['verdict']}." + (f" To correct: {p['to_fix']}" if p.get('to_fix') else ''))
    if p.get('note'):
        L.append(p['note'])
    return '\n\n'.join(x for x in L if x)


def card():
    p, _ = chosen()
    if p:
        say(p['name'], words(p))


def take():
    """Take the selected part off, or put it back. As in the shop, what is in the way comes first."""
    p, a = chosen()
    r = rig() if p else None
    if not r:
        return
    k = r.of.get(a.get_actor_label())
    if not k:
        return
    name = lambda L: ', '.join(r.unit[q]['part']['name'] for q in L[:6]) + (' and more' if len(L) > 6 else '')
    gone = {q for q, (_, to) in r.off.items() if to}
    if k in gone:
        wait = [q for q in gone if k in r.unit[q]['part']['after']]
        if wait:
            return say('Not yet', f'Put these back first: {name(wait)}.')
        r.off[k] = (r.off[k][0], 0.)
    else:
        wait = [q for q in r.unit[k]['part']['after'] if q in r.unit and q not in gone]
        if wait:
            return say('Not yet', f'Take these off first: {name(wait)}.')
        r.off[k] = (r.off.get(k, (0., 0.))[0], 1.)
    start()


def age(w):
    """0: clean and lightly used, 1: 23 years of hard use. Dust, dull paint and rust, as on the page"""
    r = rig()
    if r:
        for k in r.of:
            if k in r.here:
                r.here[k].static_mesh_component.set_default_custom_primitive_data_float(twin_look.AGE, float(w))


def pictures():
    """Six pictures for the report, in Saved/Twin, from the same places and with the same lens as the ray-traced ones in the folder Preview. Wait until Unreal has finished its shaders."""
    r = rig()
    if not r:
        return
    folder = os.path.join(T.HOME, 'Saved', 'Twin')
    os.makedirs(folder, exist_ok=True)
    E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    eye = E.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 0))
    T.put(eye.camera_component, field_of_view=r.garage['lens'], constrain_aspect_ratio=False)
    left, wait = list(r.garage['views']), [0., '']

    def next_(dt):
        wait[0] -= dt
        if wait[0] > 0:
            return
        if wait[1]:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, os.path.join(folder, wait[1].replace(' ', '_') + '.png'), eye)
            wait[:] = [3., '']
        elif left:
            wait[:] = [9., left.pop(0)]                              # time for the hood and the hoist, and for the light to settle
            at, turn = view(wait[1])
            eye.set_actor_location_and_rotation(at, turn, False, True)
        else:
            unreal.unregister_slate_post_tick_callback(handle)
            E.destroy_actors([eye])
            back()
            say('Sienna', f'Six pictures are in {folder}')
    handle = unreal.register_slate_post_tick_callback(next_)
