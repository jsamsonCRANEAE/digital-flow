"""Hands-on repair: walk through the garage, aim at a part, hold the mouse button and the right tool undoes it, bolt by bolt, in the order of the shop.

Menu Sienna > Walk in the garage. It runs inside the editor's Play mode, so nothing has to be compiled. The rules are in twin_shop.py, the doors and the hoist in twin_moves.py; this file moves the
person, shows what the shop does and draws the screen (twin_screen.py)."""
import json
import math
import os
import sys
import unreal
import twin_import as T
import twin_moves as M
import twin_screen
import twin_shop as S

KEYS = dict(forward='W', back='S', left='A', right='D', fast='LeftShift', duck='C', work='LeftMouseButton', near='RightMouseButton', use='E', lamp='L', code='V', up='R', down='F', tool_next='MouseScrollUp', tool_last='MouseScrollDown', tool_auto='Q',
            job='J', job_last='K', step='N', card='I', help='H', one='One', two='Two', three='Three', four='Four', five='Five', six='Six')
REACH, WIDE, CLOSE = 260., 75., 30.
LOOK = 2.5                                                                                  # degrees for one unit of the mouse, Unreal's own habit
PLAY = None
KEPT = {}                                                                                   # sounds and font, fetched before Play starts: the editor's asset library is closed while it runs
CLICK = dict(turn=.4, impact=.42, spin=.4, pry=.3, squeeze=.36, strike=.46, cut=.34, pull=.5, heavy=1.1, hand=.1, drain=.8, drop=.15, set=.15, click=.1)


def places(world):
    return {a.get_actor_label(): a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)}


def key(name):
    return T.put(unreal.Key(), key_name=name)


class Walker:
    """Where the person stands and looks. Lengths in cm, angles in degrees, as Unreal counts them"""

    def __init__(self, walk):
        self.w, (self.x, self.y), self.eye, self.sit, self.fov = walk, walk['start'], walk['eye'], None, WIDE
        self.face(walk['face'])

    def face(self, to):
        dx, dy, dz = to[0] - self.x, to[1] - self.y, to[2] - self.eye
        self.yaw, self.pitch = math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, math.hypot(dx, dy)))

    def ahead(self):
        y, p = math.radians(self.yaw), math.radians(self.pitch)
        return math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)

    def blocked(self, x, y, lift):
        r, w = self.w['wide'], self.w
        inside = lambda b: b[0] - r < x < b[1] + r and b[2] - r < y < b[3] + r
        return any(inside(b) for b in w['solid']) or any(abs(x - a) < w['post'] + r and abs(y - b) < w['post'] + r for a, b in w['posts']) or lift < 120 and inside(w['van'])

    def ceiling(self, lift):
        b = self.w['under']
        return lift + self.w['belly'] if lift >= 50 and b[0] < self.x < b[1] and b[2] < self.y < b[3] else 900

    def under(self, lift):
        """Is somebody where the van would come down?"""
        b, r = self.w['van'], self.w['wide']
        return not self.sit and lift >= 50 and b[0] - r < self.x < b[1] + r and b[2] - r < self.y < b[3] + r

    def step(self, dt, f, s, fast, duck, lift):
        if f or s:
            self.sit = None
            n, v, y = max(1., math.hypot(f, s)), (self.w['fast'] if fast else self.w['slow']) * dt, math.radians(self.yaw)
            dx, dy = (math.cos(y) * f - math.sin(y) * s) * v / n, (math.sin(y) * f + math.cos(y) * s) * v / n
            free = self.blocked(self.x, self.y, lift)                                       # somebody who started inside a solid may walk out
            if free or not self.blocked(self.x + dx, self.y, lift):
                self.x += dx
            if free or not self.blocked(self.x, self.y + dy, lift):
                self.y += dy
            r = self.w['room']
            self.x, self.y = S.clamp(self.x, r[0], r[1]), S.clamp(self.y, r[2], r[3])
        want = self.sit[1] + (lift if self.sit[0] else 0) if self.sit else min(self.w['duck'] if duck else self.w['eye'], max(45, self.ceiling(lift) - 16))
        self.eye += (want - self.eye) * min(1., dt * 7)


class Play:
    def __init__(self, world):
        self.world, self.here = world, places(world)
        self.twin = T.load()
        self.pc = unreal.GameplayStatics.get_player_controller(world, 0)
        self.rig = M.Rig(self.here)
        self.shop = S.Shop(self.twin, self.rig.now, self.rig.goal, self)
        self.man = Walker(self.twin['shop']['walk'])
        self.keys = {k: key(v) for k, v in KEYS.items()}
        self.ways = list(self.twin['garage']['views'].items())
        self.text, self.text_left, self.help, self.show_card, self.target, self.piece, self.point, self.jump, self.list, self.list_left, self.last_code = '', 0., True, False, None, None, None, False, [], 0., 0
        self.piece_of = {}                                                                       # what an actor is: (part of the van, row in twin.json)
        for row in self.twin['levels']['Van']:
            p = self.twin['parts'][row['part']]
            for i in range(len(row['at'])):
                n = p['id'] if len(row['at']) == 1 else f"{p['id']}.{i + 1}"
                if n in self.rig.of:
                    self.piece_of[n] = self.rig.of[n], p
        self.bolts, self.heads = {}, []                                                          # (part, number) -> actor and its place in the closed van
        rest = {label: at for _, L in M.G.units(self.twin).items() for label, at in L}
        for k, L in self.shop.fx.items():
            real = self.twin['shop']['real'].get(k, {})
            for f in L:
                a, n = self.here.get(real.get(str(f['i']), '')), (k, f['i'])
                if a:
                    self.bolts[n] = a, rest[real[str(f['i'])]], None
                elif f"Bolt {k}.{f['i']}" in self.here:
                    a = self.here[f"Bolt {k}.{f['i']}"]
                    self.piece_of[a.get_actor_label()] = k, None
                    self.bolts[n] = a, (*f['at'], *S.upright(f['d'])), a.static_mesh_component
                    self.heads.append(n)
                    a.static_mesh_component.set_visibility(True)
        self.own = [k for k, v in self.shop.S.items() if v.get('own')]
        self.tools = {k: self.here.get('Tool ' + k) for k in self.shop.tools}
        self.sock, self.camera = self.here.get('Tool socket'), self.here['Twin eye']
        lamp = self.here.get('Twin headlamp')
        self.lamp, self.light = lamp, lamp and lamp.get_component_by_class(unreal.SpotLightComponent)
        self.hose = {s: [self.here.get(f'Hose {s}.{i}') for i in range(self.twin['shop']['bends'] + 1)] for s in 'rl'}
        self.shown = {}
        self.take_over()
        for k in self.own:
            self.see(k)
        self.remember()
        self.say('Walk with W A S D, look with the mouse. Aim at a part and hold the left button.', 6)

    def take_over(self):
        """The person looks through our own camera; Unreal's flying ball stays away"""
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

    # ---- what the shop asks for ------------------------------------------------------------------------------------------------
    toast = lambda self, text: self.say(text)

    def say(self, text, sec=None):
        self.text, self.text_left = text, sec or max(2.5, len(text) / 16)

    def sound(self, kind, sec=.4):
        s = KEPT.get(kind + '_short' if sec < CLICK.get(kind, 0) * .55 else kind) or KEPT.get(kind)
        if s:
            unreal.GameplayStatics.play_sound2d(self.world, s, .6)

    def view(self):
        """Eye, direction, right and up of the person"""
        m, y = self.man, math.radians(self.man.yaw)
        d, r = m.ahead(), (-math.sin(y), math.cos(y), 0.)
        return (m.x, m.y, m.eye), d, r, S.cross(d, r)

    def eye(self):
        p, d, r, u = self.view()
        return p, r, u

    def aim(self, L):
        """The bolt nearest to where the person looks"""
        p, d, _, _ = self.view()

        def far(f):
            v = S.sub(self.shop.bolt(f)[0], p)
            return S.size(S.add(v, d, -S.dot(v, d)))
        return min(L, key=far)

    # ---- one picture ------------------------------------------------------------------------------------------------------------------
    down = lambda self, k: bool(self.pc.is_input_key_down(self.keys[k]))
    hit = lambda self, k: bool(self.pc.was_input_key_just_pressed(self.keys[k]))

    def step(self, dt):
        self.text_left -= dt
        self.list_left -= dt
        if self.list_left < 0:
            self.list, self.list_left = self.plan(), .25
        shop, man, lift = self.shop, self.man, self.shop.up * self.rig.now['lift']
        near = self.down('near')
        man.fov += ((CLOSE if near else WIDE) - man.fov) * min(1., dt * 9)
        dx, dy = self.pc.get_input_mouse_delta()
        k = LOOK * man.fov / WIDE
        if shop.hand:
            self.turn_in_hand(dx, dy)
        else:
            man.yaw = (man.yaw + dx * k + 180) % 360 - 180
            man.pitch = S.clamp(man.pitch + dy * k, -83., 83.)
        man.step(dt, self.down('forward') - self.down('back'), self.down('right') - self.down('left'), self.down('fast'), self.down('duck'), lift)
        self.look_at()
        self.buttons(dt)
        stay = ()
        if self.rig.goal['lift'] < self.rig.now['lift'] and man.under(lift):                      # the first rule of a hoist
            stay = ('lift',)
            self.say('Someone stands under the van: you. Step out first.', 2)
            if not shop.task:
                self.rig.goal['lift'] = self.rig.now['lift']
        bare = 'hood' in shop.off
        if bare != self.rig.bare:
            self.rig.bare, self.jump = bare, True
            self.rig.apply()
        moved, self.jump = self.rig.step(dt, stay) or self.jump, False
        shop.step(dt, self.down('work'))
        if moved:                                                                              # what lies on a table does not ride up with the hoist
            shop.touched |= {q for q in self.rig.unit if q in shop.off or shop.away(q)}
            shop.dirty = True
        if shop.hand:
            shop.touch(shop.hand[0])
        self.present()
        self.camera.set_actor_location_and_rotation(unreal.Vector(man.x, man.y, man.eye), unreal.Rotator(roll=0, pitch=man.pitch, yaw=man.yaw), False, True)
        self.camera.camera_component.set_field_of_view(man.fov)
        if self.lamp:                                                                          # on the forehead, turned with the head
            self.lamp.set_actor_location_and_rotation(unreal.Vector(man.x, man.y, man.eye + 7), unreal.Rotator(roll=0, pitch=man.pitch, yaw=man.yaw), False, True)

    def look_at(self):
        """What the person aims at: a part, or a bolt of it"""
        p, d, _, _ = self.view()
        self.target = self.piece = self.point = None
        if self.shop.hand:
            self.target = self.shop.hand[0]
            return
        h = unreal.SystemLibrary.line_trace_single(self.world, M.V(p), M.V(S.add(p, d, REACH)), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE)
        t = h.to_tuple() if h else ()
        a = next((x for x in t if isinstance(x, unreal.Actor)), None)
        if a:
            self.target, self.piece = self.piece_of.get(a.get_actor_label(), (None, None))
            at = [x for x in t if isinstance(x, unreal.Vector)]
            self.point = (at[0].x, at[0].y, at[0].z) if at else None
        n = self.shop.busy or (self.list[0][2] if self.list else None)
        for k, near in ((n, 6), *((k, 3) for k in self.twin['shop']['feel'])):                     # and without a job, the few parts no eye can reach: spark plugs deep in their wells
            if k and k != self.target and k in self.shop.P and (k == n or self.ready(k)) and self.by_feel(k, p, d, near):
                self.target, self.piece = k, None
                return

    def ready(self, k):
        """Is this part still on, with nothing left before it?"""
        return not self.shop.is_off(k) and not self.shop.blockers(k)

    def by_feel(self, k, p, d, near):
        """The next part of the job may sit behind others: a hand gets there, an eye does not. Enough to look within a few cm of it or of one of its bolts, at arm's length"""
        shop = self.shop
        for q in [shop.run_to(k), *(shop.bolt(f)[0] for f in shop.fx[k][:40])]:
            v = S.sub(q, p)
            a = S.dot(v, d)
            if 0 < a < REACH and S.size(S.add(v, d, -a)) < near:
                return True
        return False

    def buttons(self, dt):
        shop, k = self.shop, self.target
        if self.hit('work') and not shop.hand and not shop.task and k:
            no = shop.press(k)
            if no:
                self.say(no)
                self.sound('hand', .1)
        if self.hit('use'):
            self.use(k)
        for n, w in (('up', 1), ('down', -1)):
            if self.down(n) and not shop.task:
                self.rig.goal['lift'] = S.clamp(self.rig.now['lift'] + w * .02)
        if self.hit('code'):
            shop.code = None if shop.code else shop.codes['list'][self.last_code]
        turn = self.hit('tool_next') - self.hit('tool_last')
        if turn and shop.code:                                                                  # with the codes open, the wheel goes through them
            L = shop.codes['list']
            self.last_code = (L.index(shop.code) + turn) % len(L)
            shop.code = L[self.last_code]
        elif turn:
            L = [None, *shop.tools]
            shop.held = L[(L.index(shop.held) + turn) % len(L)]
        if self.hit('tool_auto'):
            shop.held = None
        if (self.hit('job') or self.hit('job_last')) and not shop.task:
            j = shop.choose_job(1 if self.hit('job') else -1)
            self.say(f"{j['name']}: {len(shop.job_left(j))} parts to take off." if j else 'No job: take off whatever you like.')
        if self.hit('step') and not shop.task:
            if not shop.job:
                self.say('Choose a job first: J.')
            elif not shop.do_next():
                self.say(f"{shop.job['name']}: done, everything is back on.")
        if self.hit('lamp') and self.light:
            self.light.set_visibility(not self.light.get_editor_property('visible'))
            self.sound('set', .1)
        if self.hit('card'):
            self.show_card = not self.show_card
        if self.hit('help'):
            self.help = not self.help
        for i, n in enumerate(('one', 'two', 'three', 'four', 'five', 'six')):
            if self.hit(n) and i < len(self.ways):
                self.go(*self.ways[i])

    def go(self, name, w):
        """Stand where the page's six views stand"""
        if self.shop.task:
            return
        for k, v in w['set'].items():                                                           # at once: nobody should stand where the van is on its way up or down
            if k in ('hood', 'lift'):
                self.rig.now[k] = self.rig.goal[k] = float(v)
        self.rig.apply()
        self.jump = True
        m = self.man
        m.x, m.y, m.eye = w['at']
        m.sit = (name == 'Driver seat', w['at'][2])
        m.face(w['to'])
        if m.sit[0]:
            m.eye += self.shop.up * self.rig.now['lift']

    def use(self, k):
        """E: open what can be opened, pick up what lies on a table, put down what is in the hand"""
        shop = self.shop
        if shop.hand:
            q, shop.hand = shop.hand[0], None
            shop.touch(q)
            return
        if not k:
            return
        if shop.is_off(k) and shop.off[k]['t'] >= 1:
            if shop.off[k].get('hung'):
                return self.say('It hangs from a wire, its hose still on. Leave it there until the work behind it is done.')
            if max(S.sub(self.twin_box(k)[3:], self.twin_box(k)[:3])) > 90:
                return self.say(f'{shop.name(k)}: too big to turn in your hand. Walk around it.')
            shop.hand = [k, shop.motion(k), S.ONE]
            shop.hand[2] = shop.hand[1][0]
            return self.turn_in_hand(0, 0)
        h = shop.P[k].get('hinge')
        c = S.HINGE[h] if h else shop.closed(k)
        if c and c != 'lift' and not shop.gone(k):
            self.rig.goal[c] = 0. if self.rig.goal[c] > .5 else 1.
            self.sound('set', .1)
        elif c == 'lift':
            self.say('Raise the van: hold R.')
        else:
            self.say('Nothing to open here. Hold the left button to take it off.')

    def twin_box(self, k):
        return self.shop.P[k]['box']

    def turn_in_hand(self, dx, dy):
        """The part floats before the eyes; the mouse turns it"""
        shop, (p, d, r, u) = self.shop, self.view()
        k, _, q = shop.hand
        q = S.times(S.about((0., 0., 1.), math.radians(-dx * 4)), S.times(S.about(r, math.radians(-dy * 4)), q))
        b = self.twin_box(k)
        c, big = S.add(shop.org[k], S.mix(b[:3], b[3:], .5)), S.size(S.sub(b[3:], b[:3]))
        at = S.add(p, d, max(32., big * 1.15))
        shop.hand[1], shop.hand[2] = (q, S.sub(at, S.rot(q, c))), q

    def plan(self):
        """What the job still asks for: [(what to do, part, its short name)]"""
        shop = self.shop
        n = shop.next()
        if not n:
            return []
        name = lambda k: 'Engine, gearbox and front frame, together' if k == '@engine' else shop.name(k)
        if n[0] == 'off':
            return [('Take off', name(k), k) for k in shop.job_left(shop.job)]
        return [('Put back', name(k), k) for k in reversed(shop.taken) if shop.is_off(k)]

    def status(self):
        """What the screen says about the part in view: (name, what it belongs to, what to do, may it be done?)"""
        shop, k = self.shop, self.target
        if not k:
            return None
        name = shop.name(k)
        if self.piece and self.piece['name'] != name:
            top, sub = self.piece['name'], f'Part of: {name}'
        else:
            top, sub = name, shop.P[k]['group']
        if shop.hand:
            return top, sub, 'Turn it with the mouse. E puts it down.', True
        if shop.busy == k:
            L = shop.left(k)
            return top, sub, f"{len(L)} of {len(shop.fx[k])} still hold it. {shop.wants(L[0])}" if L else 'It comes off.', True
        if shop.is_off(k):
            w = shop.waiting(k)
            return (top, sub, f'Fit this first: {shop.name(w[-1])}.', False) if w else (top, sub, 'It hangs from a wire, its hose still on. Hold the left button to put it back.' if shop.off[k].get('hung') else 'Hold the left button to put it back. E picks it up.', True)
        no = shop.why_not(k)
        if no:
            return top, sub, no, False
        L = shop.left(k)
        what = {}
        for f in L:
            what[shop.wants(f)] = what.get(shop.wants(f), 0) + 1
        return top, sub, 'Hold the left button. ' + ('; '.join(f'{n} x {t}' for t, n in list(what.items())[:3]) if what else 'Nothing holds it any more.') + ('. The hose stays on: hang it from a wire.' if shop.hangs(k) else ''), True

    def card(self):
        """What is known about the part or piece in view"""
        p = self.piece or self.shop.P.get(self.target)
        if not p:
            return None
        s = self.shop.S.get(self.target, {})
        tq = self.shop.tight(self.target) if p is self.shop.P.get(self.target) else []
        more = ['\n'.join(tq)] if tq else [f"Torque: {p['torque']}"] if p.get('torque') else []
        return p['name'], '\n\n'.join([M.words(p), *more, *([s['warn']] if s.get('warn') else [])])

    # ---- show it -----------------------------------------------------------------------------------------------------------------------
    def put(self, a, p, q):
        a.set_actor_location_and_rotation(unreal.Vector(*p), unreal.Quat(*q).rotator(), False, True)

    def see(self, k):
        """Lug nuts are drawn one by one while they are on; as one part once they are off"""
        if k in self.own:
            self.rig.unit[k]['actor'].static_mesh_component.set_visibility(k in self.shop.off)

    def present(self):
        shop = self.shop
        for k in shop.touched:
            u = self.rig.unit.get(k)
            if u:
                m = shop.motion(k)
                self.put(u['actor'], S.run(m, u['zero'][:3]), S.times(m[0], u['zero'][3:]))
                self.see(k)
        for n in shop.bolts:
            if n in self.bolts:
                a, at, head = self.bolts[n]
                f = shop.fx[n[0]][n[1]]
                m, u = shop.motion(n[0]), f['u']
                d = S.rot(m[0], f['d'])
                self.put(a, S.add(S.run(m, at[:3]), d, 3 * u), S.times(S.about(d, 30 * u), S.times(m[0], at[3:])))
                if head:
                    head.set_visibility(u < 1)
        shop.touched, shop.bolts = set(), set()
        for s, L in self.hose.items():                                                          # a hose goes with a caliper on its way to the wire
            o = shop.off.get('caliper_f' + s)
            i = round(o['t'] * (len(L) - 1)) if o and o.get('hung') else 0
            if self.shown.get('hose ' + s, 0) != i:
                for n in (self.shown.get('hose ' + s, 0), i):
                    if L[n]:
                        L[n].static_mesh_component.set_visibility(n == i)
                self.shown['hose ' + s] = i
        for k, a in self.tools.items():
            t = shop.at[k]
            if a and self.shown.get(k) != t:
                self.shown[k] = t
                self.put(a, t[0], t[1])
                a.set_actor_scale3d(unreal.Vector(1, t[2], 1))
        if self.sock and self.shown.get('socket') != shop.sock:
            self.shown['socket'] = s = shop.sock
            self.sock.static_mesh_component.set_visibility(bool(s))
            if s:
                self.put(self.sock, s[0], s[1])
                self.sock.set_actor_scale3d(unreal.Vector(s[2], s[2], 1))
        shop.dirty = False

    # ---- what stays from last time --------------------------------------------------------------------------------------------------------
    file = property(lambda self: os.path.join(T.HOME, 'Saved', 'Twin', 'garage.json'))

    def remember(self):
        """The garage as it was left: what lies on the tables still lies there"""
        try:
            with open(self.file, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        self.shop.restore(d.get('taken', []))
        self.shop.job = next((dict(j) for j in self.shop.jobs if j['id'] == d.get('job')), None)
        self.rig.now.update({k: v for k, v in d.get('now', {}).items() if k in self.rig.now})
        self.rig.goal.update(self.rig.now)
        self.rig.apply()

    def keep(self):
        os.makedirs(os.path.dirname(self.file), exist_ok=True)
        with open(self.file, 'w', encoding='utf-8') as f:
            json.dump(dict(taken=self.shop.leave(), job=self.shop.job and self.shop.job['id'], now=self.rig.now), f)


HANDLE, WAIT = None, 0.


def tick(dt):
    """Runs after every picture, as long as the editor plays"""
    global PLAY, HANDLE, WAIT
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if PLAY is None:
            WAIT += min(dt, .1)                                                                       # loading may take one very long picture
            if world and unreal.GameplayStatics.get_player_controller(world, 0):
                PLAY = Play(world)
            elif WAIT < 30:
                return
            else:
                M.say('Sienna', 'Play did not start. Press Play at the top of the editor to see why, then try again.')
        if world and PLAY:
            return PLAY.step(min(dt, .05))
        if PLAY:
            PLAY.keep()
    except Exception as e:
        import traceback
        unreal.log_warning('Twin: hands-on repair stopped. ' + traceback.format_exc())
        M.say('Sienna', f'Hands-on repair stopped: {e}\nThe message log has the details; please send them.')
    stop()


def stop():
    global PLAY, HANDLE, WAIT
    if HANDLE is not None:
        unreal.unregister_slate_post_tick_callback(HANDLE)
    PLAY, HANDLE, WAIT = None, None, 0.


def start(fresh=False):
    """fresh: put everything back first"""
    global HANDLE
    if getattr(sys.modules.get('twin_visit'), 'HANDLE', None) is not None:
        return M.say('Sienna', 'You are still in the paint shop. Press Esc there first.')
    if HANDLE is not None or not M.rig():
        return
    M.home_now()                                                                                    # the van in the editor stays whole; Play works on a copy
    file = os.path.join(T.HOME, 'Saved', 'Twin', 'garage.json')
    if fresh and os.path.exists(file):
        os.remove(file)
    for k in T.load()['shop']['sounds']:
        if T.LIB.does_asset_exist(f'{T.ROOT}/Sounds/{k}'):
            KEPT[k] = T.LIB.load_asset(f'{T.ROOT}/Sounds/{k}')
    twin_screen.Pen.font = T.LIB.load_asset('/Engine/EngineFonts/Roboto')
    HANDLE = unreal.register_slate_post_tick_callback(tick)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
