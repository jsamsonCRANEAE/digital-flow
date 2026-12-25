"""Visit the paint shop at work: walk on both floors, stand at any of the 20 stations, ride through the whole line in the driver's seat of a body, and slow the shop down or speed it up.

Menu Sienna > Walk through the paint shop. Runs inside the editor's Play mode like twin_play.py, whose keys and habits it shares. Where everything is at a given second is worked out by twin_line.py;
this file only moves the actors that twin_paint.py has placed."""
import math
import unreal
import twin_import as T
import twin_line
import twin_look
import twin_moves as M
import twin_paint
import twin_play
import twin_screen
from twin_play import key, places

KEYS = dict(forward='W', back='S', left='A', right='D', fast='LeftShift', duck='C', near='RightMouseButton', ride='T', faster='X', slower='Z', stop='P', next='J', last='K', card='I', help='H', up='R', down='F')
RATES = (0., .25, 1., 10., 60.)
SLOW, FAST, EYE, DUCK, WIDE, CLOSE = 150., 420., 162., 95., 75., 30.                          # cm a second; eye heights in cm; angles of view in degrees
LOOK, REACH, NEAR = 2.5, 1500., 5500.
CLASS = dict(documented='documented', industry='industry of the time', worked_out='worked out', designed='our own design')
HELP = [('W A S D', 'walk, Shift faster, C crouch'), ('Right button', 'look closer'), ('J / K', 'next, last station'), ('T', "ride along in the driver's seat, or get out"), ('X / Z', 'shop faster, slower'), ('P', 'stop the line, start it'),
        ('I', 'what is known about this place'), ('H', 'hide this help'), ('Esc', 'stop')]
PLAY = None


class Visit:
    def __init__(self, world, ride=False):
        self.world, self.here = world, places(world)
        self.d = twin_paint.load()
        self.line = twin_line.Line(self.d)
        self.pc = unreal.GameplayStatics.get_player_controller(world, 0)
        self.keys = {k: key(v) for k, v in KEYS.items()}
        self.camera = self.here['Twin eye']
        self.mats = dict(KEPT)
        g = self.here.get
        n = len(self.line.bodies)
        self.bodies = [(g(f'Body {k}'), g(f'Sealer {k}'), g(f'Carrier {k}')) for k in range(n)]
        self.movers = [g(f'Mover {i}') for i in range(len(self.line.movers))]
        self.own = [k for k in range(n) if 'mover' not in self.line.bodies[k]]                # bodies with a way of their own
        self.change = [k for k in range(n) if len(self.line.bodies[k]['looks']) > 1]             # bodies that get a new coat within the beat
        self.worn = {k: self.line.coat(k, 0.) for k in self.change}
        self.empty = [(g(f'Empty {kind} {i}'), rows, down) for kind, name, down in (('hanger', 'hangers', 0.), ('dolly', 'dollies', self.d['seat'])) for i, rows in enumerate(self.d[name])]
        self.lifts = [(g(f'Lift {i}'), q) for i, q in enumerate(self.d['tables'])]
        self.robots = [([g(f'Robot {i} {p}') for p in ('turn', 'upper', 'fore', 'bell' if r['tool'] == 'bell' else 'nozzle')], g(f'Robot {i} spray'), r) for i, r in enumerate(self.line.robots)]
        self.people = [(g(f'Person {i}'), p) for i, p in enumerate(self.d['people'])]
        self.zones = None
        self.shown, self.picked, self.turnn = {}, None, 0
        self.t, self.rate, self.was = 0., 2, 2
        self.riding, self.s = False, 0.
        self.x, self.y, self.z, self.high, self.yaw, self.pitch, self.fov = 0., 0., 0., EYE, 0., 0., WIDE
        self.text, self.text_left, self.help, self.show_card = '', 0., True, True
        self.told, self.page, self.pages = None, 0, 1                                          # the facts on the screen, a few at a time
        self.station, self.now, self.look_left, self.aimed = 0, None, 0., None
        self.go(0)
        self.take_over()
        if ride:
            self.board(0.)
        self.say('The paint shop, late 2002. J takes you to the next station, T lets you ride along.', 6)

    def take_over(self):
        self.pc.set_ignore_move_input(True)
        self.pc.set_ignore_look_input(True)
        ball = self.pc.get_controlled_pawn()
        if ball:
            ball.set_actor_hidden_in_game(True)
            ball.set_actor_enable_collision(False)
        self.pc.set_view_target_with_blend(self.camera, 0.)
        unreal.WidgetLibrary.set_input_mode_game_only(self.pc)
        if twin_screen.HUD:
            self.pc.client_set_hud(twin_screen.HUD)

    down = lambda self, k: bool(self.pc.is_input_key_down(self.keys[k]))
    hit = lambda self, k: bool(self.pc.was_input_key_just_pressed(self.keys[k]))

    def say(self, text, sec=None):
        self.text, self.text_left = text, sec or max(2.5, len(text) / 16)

    # ---- where the person is
    def face(self, to, eye):
        self.yaw = math.degrees(math.atan2(to[1] - eye[1], to[0] - eye[0]))
        self.pitch = math.degrees(math.atan2(to[2] - eye[2], math.hypot(to[0] - eye[0], to[1] - eye[1])))

    def go(self, i):
        """Stand at a station"""
        self.station = i % len(self.d['stations'])
        q = self.d['stations'][self.station]
        x, y, z = q['at']
        f = self.line.stand(x, y, z - EYE, 60.)
        self.x, self.y, self.z, self.high, self.riding = x, y, z - EYE if f is None else f, EYE, False
        self.face(q['to'], (x, y, z))
        self.now = q['step']

    def board(self, s):
        """Into the driver's seat of the body that entered s seconds ago"""
        self.riding, self.s = True, s
        self.t = s % self.line.beat
        self.yaw, self.pitch = 0., -4.                                                        # from here on they count from the van's own direction
        self.say("You sit in the driver's seat. X makes the line faster, T gets you out.", 5)

    def leave(self):
        """Out of the body, onto the nearest floor"""
        p = self.line.ride(self.s)
        self.riding = False
        side = twin_line.out(p, p[3], (0, 190))
        f = self.line.free(side[0], side[1], p[2] - 62) or self.line.free(side[0], side[1], 0., 1500.)
        if f:
            self.x, self.y, self.z = f
            self.high = EYE
            self.face((p[0], p[1], p[2] + 70), (self.x, self.y, self.z + EYE))
        else:
            self.go(self.station)

    def walk(self, dt):
        f, s = self.down('forward') - self.down('back'), self.down('right') - self.down('left')
        if f or s:
            n, v, a = max(1., math.hypot(f, s)), (FAST if self.down('fast') else SLOW) * dt, math.radians(self.yaw)
            dx, dy = (math.cos(a) * f - math.sin(a) * s) * v / n, (math.sin(a) * f + math.cos(a) * s) * v / n
            near = [self.line.body(k, self.t) for k in self.close]
            stuck = self.line.hit(self.x, self.y, self.z, near)
            for mx, my in ((dx, 0.), (0., dy)):
                step = self.line.stand(self.x + mx, self.y + my, self.z)
                if step is not None and (stuck or not self.line.hit(self.x + mx, self.y + my, step, near)):
                    self.x, self.y, self.z = self.x + mx, self.y + my, step
        want = DUCK if self.down('duck') else EYE
        self.high += (want - self.high) * min(1., dt * 7)
        self.eye_z = getattr(self, 'eye_z', self.z + self.high)
        self.eye_z += (self.z + self.high - self.eye_z) * min(1., dt * 9) if abs(self.z + self.high - self.eye_z) < 120 else self.z + self.high - self.eye_z      # stairs are climbed smoothly
        return self.x, self.y, self.eye_z

    # ---- one picture
    def step(self, dt):
        self.text_left -= dt
        self.buttons()
        rate = RATES[self.rate]
        if self.riding:
            self.s += dt * rate
            if self.s >= self.line.end:
                self.s = self.line.end - 1
                self.leave()
                self.say('Painted: red over tan, about nine hours after the weld shop. From here it goes to assembly.', 8)
            self.t = self.s % self.line.beat
        else:
            self.t = (self.t + dt * rate) % self.line.beat
        near = self.down('near')
        self.fov += ((CLOSE if near else WIDE) - self.fov) * min(1., dt * 9)
        dx, dy = self.pc.get_input_mouse_delta()
        k = LOOK * self.fov / WIDE
        self.yaw = (self.yaw + dx * k + 180) % 360 - 180
        self.pitch = min(83., max(-83., self.pitch + dy * k))
        self.turnn += 1
        if self.riding:
            p = self.line.ride(self.s)
            eye, yaw, pitch = self.line.eye(p), p[3] + self.yaw, self.pitch + p[4] * math.cos(math.radians(self.yaw))
        else:
            if self.turnn % 15 == 1 or not hasattr(self, 'close'):
                self.close = [k for k in range(len(self.line.bodies)) if math.dist(self.line.body(k, self.t)[:3], (self.x, self.y, self.z)) < 900 + 40 * rate]
            eye, yaw, pitch = self.walk(dt), self.yaw, self.pitch
        self.at, self.dir = eye, (math.cos(math.radians(pitch)) * math.cos(math.radians(yaw)), math.cos(math.radians(pitch)) * math.sin(math.radians(yaw)), math.sin(math.radians(pitch)))
        self.move(eye)
        self.camera.set_actor_location_and_rotation(unreal.Vector(*eye), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False, True)
        self.camera.camera_component.set_field_of_view(self.fov)
        self.look_left -= dt
        if self.look_left < 0:
            self.look_left = .2
            self.look()

    def buttons(self):
        if self.hit('next') or self.hit('last'):
            self.go(self.station + (1 if self.hit('next') else -1))
        if self.hit('ride'):
            if self.riding:
                self.leave()
            else:
                n = self.line.near(self.x, self.y, self.z + 62) or (0, 0.)
                self.board(max(0., math.floor(n[1] / self.line.beat) * self.line.beat + self.t))      # the body that is here right now
        if self.hit('faster') or self.hit('slower'):
            self.rate = min(len(RATES) - 1, max(0, self.rate + (1 if self.hit('faster') else -1)))
            self.say(self.pace())
        if self.hit('stop'):
            self.rate, self.was = (self.was or 2, self.rate) if self.rate == 0 else (0, self.rate)
            self.say(self.pace())
        if self.hit('card'):
            if self.show_card and self.page + 1 < self.pages:
                self.page += 1
            else:
                self.show_card, self.page = not self.show_card, 0
        if self.hit('help'):
            self.help = not self.help

    def pace(self):
        r = RATES[self.rate]
        return 'The line stands still.' if not r else f"{'Real time' if r == 1 else f'{r:g} times real time'}: one body every {self.line.beat / r:.3g} seconds."

    def put(self, a, at, yaw, pitch):
        a.set_actor_location_and_rotation(unreal.Vector(*at), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False, True)

    def show(self, a, on):
        if a and self.shown.get(a) != on:
            self.shown[a] = on
            a.static_mesh_component.set_visibility(on)

    def move(self, eye):
        """Everything near the person moves with every picture, what is far away takes turns"""
        L, t, n = self.line, self.t, self.turnn
        near = lambda x, y: abs(x - eye[0]) < NEAR and abs(y - eye[1]) < NEAR
        due = lambda i: (i + n) % 12 == 0
        for i, m in enumerate(L.movers):
            if self.movers[i]:
                self.put(self.movers[i], (m[0] * t / L.beat, m[1] * t / L.beat, 0.), 0., 0.)
        for k in self.own:
            if due(k) or near(*L.bodies[k]['track'][0][1:3]):
                x, y, z, yaw, pitch = L.body(k, t)
                body, seal, under = self.bodies[k]
                for a in (body, seal):
                    if a:
                        self.put(a, (x, y, z), yaw + 180, -pitch)
                if under:
                    self.put(under, (x, y, z - (0 if L.bodies[k]['on'] == 'hanger' else self.d['seat'])), yaw, pitch)
        for k in self.change:
            c = L.coat(k, t)
            if c != self.worn[k]:
                self.worn[k] = c
                self.paint(k, c)
        for i, (a, rows, down) in enumerate(self.empty):
            if a and (due(i) or near(*rows[0][1:3])):
                p = L.carrier(rows, t)
                self.show(a, bool(p))
                if p:
                    self.put(a, (p[0], p[1], p[2] - down), p[3], p[4])
        for i, (a, q) in enumerate(self.lifts):
            if a:
                z, w = L.table(q, t)
                self.put(a, (*q['at'], z), -90 + w, 0.)
        for i, (parts, cone, r) in enumerate(self.robots):
            if near(*r['at'][:2]) and (len(r['keys']) > 1 or i not in self.shown):
                limbs = L.limbs(r, t)
                self.shown[i] = True
                for a, (at, yaw, pitch) in zip(parts, limbs):
                    if a:
                        self.put(a, at, yaw, pitch)
                if cone:
                    on = L.sprays(r, t)
                    self.show(cone, on)
                    if on:
                        self.put(cone, *limbs[3])
        for i, (a, p) in enumerate(self.people):                                               # nobody stands like a statue: a slow turn from the hips, each in their own rhythm
            if a and near(*p['at'][:2]) and (i + n) % 2 == 0:
                w = 2 * math.pi * (t + p['phase']) / L.beat
                self.put(a, p['at'], p['yaw'] + 3.5 * math.sin(4 * w) + 2 * math.sin(7 * w), 0.)

    def paint(self, k, state):
        body, seal, _ = self.bodies[k]
        if body and self.mats:
            if self.zones is None:
                want = self.d['shapes']['bare']['mats']
                names = [str(q.get_editor_property('material_slot_name')).lower() for q in body.static_mesh_component.get_editor_property('static_mesh').get_editor_property('static_materials')]
                self.zones = [(i, twin_paint.ZONES.index(x if x in twin_paint.ZONES else want[i])) for i, x in enumerate(names)]
            for i, z in self.zones:
                body.static_mesh_component.set_material(i, self.mats[self.d['skins'][state][z]])
        self.show(seal, bool(self.d['skins'][state][5]))

    def look(self):
        """What the person looks at glows along its edges, and says what it is"""
        a = None
        if not self.riding:
            to = [e + d * REACH for e, d in zip(self.at, self.dir)]
            h = unreal.SystemLibrary.line_trace_single(self.world, unreal.Vector(*self.at), unreal.Vector(*to), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE)
            a = next((x for x in (h.to_tuple() if h else ()) if isinstance(x, unreal.Actor)), None)
        name = a.get_actor_label() if a else ''
        shape = next((str(x) for x in list(a.tags)[2:3]), '') if a else ''
        card = self.d.get('cards', {}).get(shape.replace('_see', '').replace('_lit', ''))
        if name.startswith(('Body ', 'Sealer ')):
            k = int(name.split()[1])
            self.aimed = f'Sienna number {k + 1} of {len(self.line.bodies)}', f'{twin_line.COAT[self.line.coat(k, self.t)].capitalize()}. {twin_line.clock(k * self.line.beat + self.t)} after the weld shop.', []
            a = None                                                                          # built of small blocks, a body has edges everywhere: a glow would change its color
        elif card:
            self.aimed = card['name'], card['about'], card['facts']
        else:
            self.aimed, a = None, None
        if a is not self.picked:
            for x, on in ((self.picked, 0.), (a, 1.)):
                if x:
                    x.static_mesh_component.set_custom_primitive_data_float(twin_look.PICK, on)
            self.picked = a
        if self.riding:
            self.now = self.line.step(self.s)
        else:
            n = self.line.near(self.x, self.y, self.z + 62)
            self.now = self.line.step(n[1]) if n else None

    def under_water(self):
        """In the driver's seat, is the eye below the surface of a bath?"""
        if self.riding and self.at[2] < 246:
            for q, (a, b) in self.d['wet'].items():
                if q in ('degrease', 'phosphate', 'ed') and min(a, b) < self.at[1] < max(a, b) and self.line.ride(self.s)[2] < 330:
                    return q
        return None

    # ---- the screen
    def draw(self, d, w, h, _):
        k = d.k = h / 1080
        S, INK, DIM, GOOD = twin_screen, twin_screen.INK, twin_screen.DIM, twin_screen.GOOD
        q = self.under_water()
        if q:                                                                                  # one sees no farther than a hand in these
            d.rect((*self.d['materials'][dict(degrease='w_wash', phosphate='w_phos', ed='w_ed')[q]]['c'], .93), 0, 0, w, h)
        step = self.line.steps.get(self.now)
        if step:
            n = self.line.order.index(step['id']) + 1
            rows = [(f'{n} of {len(self.line.order)}', DIM, 15), (step['name'], INK, 24)] + [(t, (.72, .72, .71), 17) for t in S.wrap(d, step['about'], 17, 470 * k)]
            if self.riding:
                coat = [c for a, c in self.d['states'] if a <= self.s][-1]
                rows += [(f'{twin_line.clock(self.s)} after the weld shop: {twin_line.COAT[coat]}', GOOD, 17)]
            self.block(d, 34 * k, 34 * k, rows, GOOD)
        if self.show_card:
            what = self.aimed if self.aimed and self.aimed[2] else (step['name'], '', step['facts']) if step else None
            if what:
                rows = [(what[0], INK, 21)] + [(t, (.72, .72, .71), 16) for t in (S.wrap(d, what[1], 16, 430 * k) if what[1] else [])]
                if self.told is not what[2]:
                    self.told, self.page = what[2], 0
                pages, high = [[]], sum(z * 1.42 for _, _, z in rows)
                for i, (text, cls, src) in enumerate(what[2]):
                    one = [(t, (.72, .72, .71), 16) for t in S.wrap(d, text, 16, 430 * k)] + [(t, GOOD if cls == 'documented' else DIM, 14) for t in S.wrap(d, CLASS[cls] + (f': {src}' if src else ''), 14, 430 * k)] + [('', DIM, 5)]
                    if pages[-1] and high + sum(z * 1.42 for p in pages[-1] for _, _, z in p) + sum(z * 1.42 for _, _, z in one) > 560:
                        pages.append([])
                    pages[-1].append(one)
                self.pages = len(pages)
                self.page = min(self.page, self.pages - 1)
                rows += [r for p in pages[self.page] for r in p]
                if self.pages > 1:
                    rows.append((f'Page {self.page + 1} of {self.pages}. I: next', DIM, 14))
                wide = max(d.wide(t, z) for t, _, z in rows) + 40 * k
                self.block(d, w - 34 * k - wide, 34 * k, rows, INK, wide)
        if self.aimed:
            top, sub = self.aimed[0], self.aimed[1]
            rows = [(top, INK, 23)] + [(t, DIM, 17) for t in S.wrap(d, sub, 17, 640 * k)[:3]]
            wide = max(d.wide(t, z) for t, _, z in rows) + 44 * k
            self.block(d, w / 2 - wide / 2, h - 46 * k - (sum(z * 1.42 for _, _, z in rows) + 20) * k, rows, INK, wide)
        if not self.riding:
            d.rect((*INK, 1), w / 2 - 2 * k, h / 2 - 2 * k, 4 * k, 4 * k)
        r = RATES[self.rate]
        text = 'Line stopped' if not r else 'Real time' if r == 1 else f'{r:g} x'
        d.text(text, (*(INK if r == 1 else GOOD), 1), w - 34 * k - d.wide(text, 20), h - 62 * k, 20)
        if self.help:
            high = (len(HELP) * 25 + 20) * k
            S.panel(d, 34 * k, h - high - 46 * k, 430 * k, high)
            for i, (a, b) in enumerate(HELP):
                d.text(a, (*INK, 1), 50 * k, h - high - 36 * k + i * 25 * k, 16)
                d.text(b, (*DIM, 1), 165 * k, h - high - 36 * k + i * 25 * k, 16)
        else:
            d.text('H: help', (*DIM, 1), 34 * k, h - 62 * k, 16)
        if self.text_left > 0:
            rows = [(t, INK, 21) for t in S.wrap(d, self.text, 21, 760 * k)]
            wide = max(d.wide(t, z) for t, _, z in rows) + 48 * k
            self.block(d, w / 2 - wide / 2, 92 * k, rows, None, wide)

    def block(self, d, x, y, rows, edge, wide=None):
        k = d.k
        wide = wide or max(d.wide(t, z) for t, _, z in rows) + 40 * k
        twin_screen.panel(d, x, y, wide, (sum(z * 1.42 for _, _, z in rows) + 20) * k, edge)
        y += 9 * k
        for t, c, z in rows:
            d.text(t, (*c, 1), x + 20 * k, y, z)
            y += z * 1.42 * k


KEPT = {}                                                                                   # the coats, fetched before Play starts: the editor's asset library is closed while it runs
HANDLE, WAIT, RIDE = None, 0., False


def tick(dt):
    global PLAY, WAIT
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if PLAY is None:
            WAIT += min(dt, .1)
            if world and unreal.GameplayStatics.get_player_controller(world, 0):
                PLAY = Visit(world, RIDE)
            elif WAIT < 30:
                return
            else:
                M.say('Sienna', 'Play did not start. Press Play at the top of the editor to see why, then try again.')
        if world and PLAY:
            return PLAY.step(min(dt, .05))
    except Exception as e:
        import traceback
        unreal.log_warning('Twin: the visit stopped. ' + traceback.format_exc())
        M.say('Sienna', f'The visit stopped: {e}\nThe message log has the details; please send them.')
    stop()


def stop():
    global PLAY, HANDLE, WAIT
    if HANDLE is not None:
        unreal.unregister_slate_post_tick_callback(HANDLE)
    PLAY, HANDLE, WAIT = None, None, 0.


def start(ride=False):
    global HANDLE, RIDE
    path = f'{T.ROOT}/Maps/{twin_paint.NAME}'
    if HANDLE is not None:
        return
    if twin_play.HANDLE is not None:
        return M.say('Sienna', 'You are still in the garage. Press Esc there first.')
    if not T.LIB.does_asset_exist(path):
        return M.say('Sienna', 'The paint shop is not built yet. Run BUILD_TWIN.bat once more; it takes the van, the garage and the paint shop together.')
    RIDE = ride
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(path)
    d = twin_paint.load()
    for m in {x for s in d['skins'].values() for x in s[:5]}:
        KEPT[m] = T.LIB.load_asset(f'{twin_look.ROOT}/MI_{m}')
    twin_screen.Pen.font = T.LIB.load_asset('/Engine/EngineFonts/Roboto')
    HANDLE = unreal.register_slate_post_tick_callback(tick)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
