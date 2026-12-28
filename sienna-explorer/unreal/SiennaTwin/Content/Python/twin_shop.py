"""The mechanic simulator, without Unreal in it: what holds a part, which tool fits, what has to come off first, where the part goes. The rules, bolts and jobs are the web page's
(web/js/shop.js, web/assets/service.json). twin_play.py shows it and hands it the mouse; tests/test_play.py plays every job through.

Lengths in cm, axes as in Unreal. A motion is a pair (turn, shift): where a point of the closed van on the ground is now."""
import math

ONE = (0., 0., 0., 1.)
STILL = (ONE, (0., 0., 0.))
HINGE = dict(hood='hood', hatch='hatch', door_r='doors', door_l='doors', slide_r='slides', slide_l='slides')        # which hinge moves with which control
SAY = dict(hood='the hood', hatch='the rear hatch', doors='the front doors', slides='the sliding doors')
TURNS = dict(turn=5, impact=9, spin=6)
TIME = dict(turn=.75, impact=.42, spin=.62, pry=.30, squeeze=.36, strike=.46, cut=.34, pull=.5, heavy=1.1, hand=.34, drain=.8)
SOCKET = ('ratchet', 'breaker', 'impact', 'torque')
OFF_ONLY = {'hammer', 'puller', 'prybar', 'fork', 'trim', 'filter', 'cutter'}                         # these take things off; what they undo goes back on by hand
HIGH = ('Wheels', 'Brakes', 'Suspension & steering')                                                                # work on these with the wheels off the ground
CELL = 5.
ease = lambda t: t * t * (3 - 2 * t)
clamp = lambda x, a=0., b=1.: min(b, max(a, x))
add = lambda a, b, k=1.: (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])
dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
size = lambda a: math.sqrt(dot(a, a))
mix = lambda a, b, k: tuple(x + (y - x) * k for x, y in zip(a, b))


def unit(a):
    n = size(a) or 1.
    return a[0] / n, a[1] / n, a[2] / n


def times(a, b):
    """Turn b first, then a"""
    x, y, z, w = a
    X, Y, Z, W = b
    return w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z


def rot(q, v):
    u = cross(q[:3], v)
    u = (2 * u[0], 2 * u[1], 2 * u[2])
    c = cross(q[:3], u)
    return v[0] + q[3] * u[0] + c[0], v[1] + q[3] * u[1] + c[1], v[2] + q[3] * u[2] + c[2]


def about(axis, a):
    s = math.sin(a / 2)
    return axis[0] * s, axis[1] * s, axis[2] * s, math.cos(a / 2)


back = lambda q: (-q[0], -q[1], -q[2], q[3])


def slerp(a, b, k):
    c = sum(x * y for x, y in zip(a, b))
    if c < 0:
        b, c = tuple(-x for x in b), -c
    if c > .9995:
        q = mix(a, b, k)
    else:
        w = math.acos(min(1., c))
        q = tuple((x * math.sin((1 - k) * w) + y * math.sin(k * w)) / math.sin(w) for x, y in zip(a, b))
    n = math.sqrt(sum(x * x for x in q))
    return tuple(x / n for x in q)


def frame(x, y, z):
    """The turn whose axes are x, y and z"""
    t = x[0] + y[1] + z[2]
    if t > 0:
        s = 2 * math.sqrt(t + 1)
        q = ((y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4)
    elif x[0] > y[1] and x[0] > z[2]:
        s = 2 * math.sqrt(1 + x[0] - y[1] - z[2])
        q = (s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s)
    elif y[1] > z[2]:
        s = 2 * math.sqrt(1 + y[1] - x[0] - z[2])
        q = ((y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s)
    else:
        s = 2 * math.sqrt(1 + z[2] - x[0] - y[1])
        q = ((z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s)
    return q


def upright(d):
    """The turn that puts a bolt's own axis, z, along d"""
    x = unit(cross((0., 1., 0.) if abs(d[1]) < .9 else (1., 0., 0.), d))
    return frame(x, cross(d, x), d)


def wide(b):
    """How much bigger than 10 mm across the flats a bolt head is drawn"""
    try:
        return float(b['size']) / 10 if b.get('kind') in ('hex', 'nut', 'lug', 'flare') else 1.
    except ValueError:
        return 1.2


run = lambda m, p: add(rot(m[0], p), m[1])                                             # a point through a motion
after = lambda a, b: (times(a[0], b[0]), run(a, b[1]))                                 # motion b, then motion a
undo = lambda m: (back(m[0]), rot(back(m[0]), (-m[1][0], -m[1][1], -m[1][2])))
near = lambda q, p: (q, sub(p, rot(q, p)))                                             # a turn round the point p


class Shop:
    """now, goal: the van's controls (hood, doors, slides, hatch, lift: 0 to 1), shared with twin_moves.Rig. io: toast(text), sound(kind, seconds), eye() -> (place, right, up), aim(bolts) -> the one meant"""

    def __init__(self, twin, now, goal, io):
        self.twin, self.now, self.goal, self.io = twin, now, goal, io
        d = self.data = twin['shop']
        self.P = {p['id']: p for p in twin['parts'] if p['set'] == 'van'}
        self.S, self.tools, self.jobs, self.engine = d['parts'], d['tools'], d['jobs'], d['engine']
        self.codes, self.code = d['codes'], None                                               # fault codes, and the one on the screen
        self.up, self.follow = twin['garage']['lift'], twin['garage']['follow']
        self.org = {k: tuple(p['at'][0][:3]) for k, p in self.P.items()}
        self.host = {k: s.get('rides') for k, s in self.S.items()}
        self.fx = {}
        for k, p in self.P.items():
            L = self.fx[k] = []
            for n, g in enumerate(p['fasteners']):
                for c in g['at']:
                    L.append(dict(part=k, i=len(L), group=n, tool=g['tool'], size=g.get('size') or '', kind=g.get('kind'), tq=g.get('tq') or self.S[k].get('tq'), at=add(self.org[k], c), d=unit(g['dir']), u=0.))
        self.home = {k: (tuple(t['home'][:3]), tuple(t['home'][3:]), 1.) for k, t in self.tools.items()}
        self.reset()

    def reset(self):
        self.off, self.taken, self.drained, self.pull = {}, [], set(), False             # off: how a part came off and where it is now; taken: in the order they came off
        self.host = {k: s.get('rides') for k, s in self.S.items()}
        for L in self.fx.values():
            for f in L:
                f['u'] = 0.
        self.at = dict(self.home)                                                        # where each tool is
        self.sock, self.task, self.wait, self.kind, self.idle, self.held, self.job, self.hand, self.busy, self.last = None, None, 0., None, 0., None, None, None, None, None
        self.dirty, self.touched, self.bolts = True, set(), set()                        # touched: parts whose place has to be shown anew; bolts: the same for (part, number)

    # ---- facts about a part ------------------------------------------------------------------------------------------
    name = lambda self, k: self.P[k]['name']
    is_off = lambda self, k: bool(self.off.get(k, {}).get('goal'))

    def gone(self, k):
        """Off itself, or gone along with something that came off"""
        h = k
        while h:
            if self.is_off(h):
                return True
            h = self.host.get(h)
        return self.pull and self.is_off('block') and k in self.engine['parts']

    def away(self, k):
        """Does it ride on something that is off, or on its way?"""
        h = self.host.get(k)
        while h:
            if h in self.off:
                return True
            h = self.host.get(h)
        return False

    def hangs(self, k):
        """A brake caliper that only has to make room hangs from a wire, its hose still on. In a job about the caliper itself, or without a job, it comes off for good"""
        return bool(self.S[k].get('hang') and self.job and self.job['parts'][0] != '*' and k not in self.job['parts'])

    tied = lambda self, f: bool(self.S[f['part']].get('hang')) and f['group'] == len(self.P[f['part']]['fasteners']) - 1          # the hose

    def left(self, k):
        hang = self.hangs(k)
        return [f for f in self.fx[k] if f['u'] < 1 and not (hang and self.tied(f))]

    def blockers(self, k):
        n = self.P[k]['after']
        if self.pull and self.is_off('block') and k in self.engine['parts']:
            n = [q for q in n if q in self.engine['parts']]
        return [q for q in n if not self.gone(q)]

    def waiting(self, k):
        """What has to go back on first: it needed this part out of the way"""
        return [q for q in self.taken if q != k and self.is_off(q) and k in self.P[q]['after'] and not self.S[q].get('bench')]

    def chain(self, ids):
        """Everything that has to come off for these parts, in order"""
        ids, out, todo = list(ids), set(), list(ids)
        while todo:
            k = todo.pop()
            if k in out or self.is_off(k) or self.gone(k) and k not in ids:
                continue
            out.add(k)
            todo += self.blockers(k)
        return sorted(out, key=lambda k: -1 if k == 'battery_cables' else self.P[k]['order'])      # the battery is cut off before anything else is touched

    def job_left(self, j):
        L = list(self.P) if j['parts'][0] == '*' else self.engine['needs'] if j['parts'][0] == '@engine' else j['parts']
        L = [k for k in self.chain(L) if not self.gone(k) or self.S[k].get('bench')]
        return L + (['@engine'] if j['id'] == 'engine' and not self.pull else [])

    def signs(self):
        """Of the fault code on the screen: its wires as lines through the van where it is now, and the parts to look at, by number"""
        up = (0., 0., self.up * self.now['lift'])
        wires = [[add(p, up) for p in self.codes['wires'][w]] for w in self.code['wire']]
        parts = {}
        for i, (_, k) in enumerate(self.code['check'], 1):
            parts.setdefault(k, []).append(str(i))
        return wires, [(self.run_to(k), ', '.join(n), self.name(k)) for k, n in parts.items() if k in self.P and k != 'harness_engine']

    def tight(self, k):
        """What a part is tightened to, in words: one line when all its bolts agree, else one for each size"""
        say, m = lambda q: f'{q[1]:g} N\u00b7m' + (f' plus {q[2]} degrees' if len(q) > 2 else ''), {}
        L = [f for f in self.fx[k] if f['kind'] in ('hex', 'nut', 'lug', 'flare')]
        if not any(f['tq'] for f in L):
            return [f"Tighten to {say(self.S[k]['tq'])}."] if self.S[k].get('tq') else []
        for f in L:
            w = {'nut': 'nut', 'flare': 'line nut'}.get(f['kind'], 'bolt'), '12-point' if f['size'] == '12pt' else f"{f['size']} mm", tuple(f['tq'] or ())
            m[w] = m.get(w, 0) + 1
        return [f'Tighten to {say(q)}.' if len(m) == 1 else f"{n} {a}{'s' if n > 1 else ''}, {b}: {say(q) if q else 'not in our books'}" for (a, b, q), n in m.items()]

    def wants(self, f):
        """The tool for a bolt, in words"""
        t, s = self.tools.get(f['tool'], {}).get('name', 'By hand'), f['size']
        return t if f['tool'] == 'hand' or not s else f"{t}, {s + ' mm' if s.isdigit() else '12-point' if s == '12pt' else s}"

    def closed(self, k):
        """What has to be opened or raised to get at a part; None when nothing"""
        if self.gone(k) or k in self.off:
            return None
        for h in self.S[k].get('open', []):
            if self.now.get(h, 1) < .9 and not self.is_off(h):
                return h
        return 'lift' if self.P[k]['group'] in HIGH and self.now['lift'] * self.up < 38 else None

    def why_not(self, k):
        """Why this part cannot come off yet, in words; None when it can"""
        b = self.blockers(k)
        if b:
            return f'First take off: {self.name(b[0])}.'
        c = self.closed(k)
        if c:
            return 'Raise the van first: hold R.' if c == 'lift' else f'Open {SAY[c]} first: look at it and press E.'
        wrong = next((f for f in self.left(k) if not self.fits(f)), None)
        return f"{self.tools[self.held]['name']} does not fit. This takes: {self.wants(wrong)}." if wrong else None

    fits = lambda self, f: not self.held or f['tool'] in (self.held, 'hand')

    # ---- where things are ----------------------------------------------------------------------------------------------
    def base(self, k):
        """The motion of a part that is on the van, with its door, the hood and the hoist"""
        m, f, h = STILL, self.follow.get(k), self.P[k].get('hinge')
        if f:
            s = self.now[f['by']]
            m = near(about(f['turn'][:3], math.radians(f['turn'][3] * (ease(s) if f['by'] == 'hood' else s))), f['about'])
        if h:
            d, s = self.twin['hinges'][h], self.now[HINGE[h]]
            m = after((ONE, (d['slide'][0] * s, d['slide'][1] * min(1., 4 * s), 0.)) if 'slide' in d else near(about([float(c == d['axis']) for c in 'XYZ'], math.radians(d['degrees'] * s)), d['at']), m)
        return m[0], add(m[1], (0., 0., self.up * self.now['lift']))

    def motion(self, k):
        """Where a part is now: on the van, riding on something that came off, on its way to the table, or in the hand"""
        if self.hand and self.hand[0] == k:
            return self.hand[1]
        m, h = self.base(k), self.host.get(k)
        if h and (h in self.off or self.away(h)):
            m = after(after(self.motion(h), undo(self.base(h))), m)
        o = self.off.get(k)
        if not o or o['t'] <= 0:
            return m
        t, cut, lead, q, p = o['t'], o['cut'], .3 if o['first'] else 0., m[0], run(m, self.org[k])
        a, b, d = ease(clamp((t / cut - lead) / (1 - lead))), ease(clamp((t - cut) / (1 - cut))), rot(q, o['d'])
        mid = add(p, d, o['r'])
        if o['first']:                                                                  # a short move that frees it, then the way out
            f = rot(q, o['first'])
            mid, p = add(mid, f), add(p, f, ease(clamp(t / cut / .3)))
        if o['spin']:
            q = times(about(d, a * o['spin']), q)
        if b > 0:
            to = run(m, add(self.org[k], o['hung'])) if o.get('hung') else o['spot']               # a table stands on the floor; a hung part goes up with the van
            p, q = add(mix(mid, to, b), (0., 0., math.sin(b * math.pi) * o['arc'])), slerp(q, ONE, b)
        else:
            p = add(p, d, o['r'] * a)
        return q, sub(p, rot(q, self.org[k]))

    def bolt(self, f):
        """Place, direction and turn of a bolt head; it winds out by up to 3 cm"""
        m = self.motion(f['part'])
        d = rot(m[0], f['d'])
        q = times(m[0], upright(f['d']))
        return add(run(m, f['at']), d, 3 * f['u']), d, times(about(d, 30 * f['u']), q) if f['u'] else q

    def run_to(self, k):
        """The middle of a part, where it is now"""
        b = self.P[k]['box']
        return run(self.motion(k), add(self.org[k], mix(b[:3], b[3:], .5)))

    def grip(self, f, roll=0., gap=0.):
        """How a tool sits on a bolt: its handle toward the free side of the person holding it"""
        p, d, _ = self.bolt(f)
        eye, right, up = self.io.eye()
        h = add(add(tuple(.8 * x for x in right), up, -.35), unit(sub(eye, p)), .7)
        h = add(h, d, -dot(h, d))
        if size(h) < .01:
            h = cross(d, (0., 0., 1.) if abs(d[2]) < .9 else (1., 0., 0.))
        h = rot(about(d, roll), unit(h))
        return add(p, d, .1 + gap), frame(h, cross(d, h), d)

    def show(self, tool, p, q, wide=1.):
        self.at[tool] = (p, q, wide)
        self.dirty = True

    def socket(self, f, tool, twist=0.):
        """The socket between tool and bolt, as wide as the bolt"""
        p, q, _ = self.at[tool]
        k = f['size'] if f['kind'] in ('hex', 'lug') and f['size'].isdigit() else '12'
        self.sock = (p, times(q, about((0., 0., 1.), twist)), int(k) / 10) if tool in SOCKET else None

    # ---- the clock: one job at a time, written as steps that say how long they take ---------------------------------------
    def start(self, steps, kind='auto', on=None):
        """kind 'hold': goes on only while the mouse button is held; 'auto': by itself"""
        if self.task:
            return False
        self.task, self.wait, self.kind, self.idle, self.busy = steps, 0., kind, 0., on
        return True

    def step(self, dt, held=False):
        """One picture further. True while something moves"""
        moving = False
        for k, o in list(self.off.items()):
            d = o['goal'] - o['t']
            if d:
                o['t'] = o['goal'] if abs(d) <= o['v'] * dt else o['t'] + math.copysign(o['v'] * dt, d)
                moving = True
                self.touch(k)
            if not o['t'] and not o['goal']:
                del self.off[k]
        if not self.task:
            return moving
        if self.kind == 'hold' and not held:
            self.idle += dt
            if self.idle > .5 and self.last and self.at[self.last] != self.home[self.last]:          # let go: the tool goes back to the wall, the bolts stay as they are
                self.task.close()
                t, self.task = self.last, None
                self.start(self.put_away(t))
            elif self.idle > .5:
                self.task.close()
                self.task = None
            return moving
        self.idle = 0.
        left = dt
        for _ in range(400):
            if self.wait > left:
                self.wait -= left
                break
            left -= self.wait
            try:
                self.wait = next(self.task) or 0.
            except StopIteration:
                self.task, self.wait, self.busy, self.sock, self.dirty = None, 0., None, None, True
                break
        return True

    def touch(self, k):
        """A part moved, and with it whatever rides on it"""
        self.touched.add(k)
        self.dirty = True
        for q, h in self.host.items():
            if h == k and q not in self.touched:
                self.touch(q)

    def tween(self, sec, f):
        t = 0.
        while t < sec:
            f(ease(clamp(t / sec)))
            yield 1 / 60
            t += 1 / 60
        f(1.)

    def fetch(self, f, tool, sec):
        a, qa, _ = self.at[tool]
        self.last = tool
        self.io.sound('hand', .1)

        def go(k):
            p, q = self.grip(f, 0., 5 * (1 - k) + .4)
            self.show(tool, mix(a, p, k), slerp(qa, q, k))
            self.socket(f, tool)
        yield from self.tween(sec, go)

    def put_away(self, tool, sec=.35):
        self.sock = None
        a, qa, _ = self.at[tool]
        h, qh, _ = self.home[tool]
        yield from self.tween(sec, lambda k: self.show(tool, mix(a, h, k), slerp(qa, qh, k)))
        self.at[tool] = self.home[tool]
        self.last = None

    def turn(self, f, tool, on, sec):
        """Undo or do up one bolt"""
        kind = self.tools[tool]['kind'] if tool != 'hand' else 'hand'
        n, s, u0 = TURNS.get(kind, 0), 1 if on else -1, f['u']
        self.io.sound(kind, sec)
        key = f['part'], f['i']

        def wind(k):
            f['u'] = u0 * (1 - k) if on else u0 + (1 - u0) * k
            self.bolts.add(key)
            self.dirty = True
        if kind == 'heavy':                                                              # the jack or crane rolls in and takes the weight
            w, (a, qa, _) = self.bolt(f)[0], self.at[tool]
            to, q1 = ((w[0] - 75, w[1], 0.), (0., 0., 1., 0.)) if tool == 'crane' else ((w[0], w[1], 0.), ONE)
            self.last = tool

            def roll(k):
                self.show(tool, mix(a, to, k), slerp(qa, q1, k))
                wind(k)
            yield from self.tween(sec, roll)
            return

        def go(k):
            wind(k)
            if tool == 'hand':
                return
            r = lift = tilt = 0.
            if kind == 'turn':
                r = -s * (abs((k * n % 1) * 2 - 1) - .5) * 1.15                          # back and forth, as far as the engine bay allows
            elif kind == 'impact':
                r = math.sin(k * 90) * .012
            elif kind == 'spin':
                r = s * k * n
            elif kind == 'pry':
                tilt = math.sin(k * math.pi) * .5
            elif kind == 'strike':
                lift = abs(math.cos(k * math.pi)) * 11
            elif kind == 'cut':
                lift = (1 - math.sin(k * math.pi)) * 3
            p, q = self.grip(f, r, lift)
            self.show(tool, p, times(q, about((0., 1., 0.), tilt)) if tilt else q, 1 - .16 * math.sin(k * math.pi) if kind == 'squeeze' else 1.)
            self.socket(f, tool, s * k * n)
        yield from self.tween(sec, go)
        self.io.sound('click' if on and tool == 'torque' else 'set' if on else 'drop', .1)

    def drain(self, what):
        if not what or what in self.drained:
            return
        cart, title, note = self.data['fluids'][what]
        self.io.toast(title + ('. ' + note if note else ''))
        a, qa, _ = self.at[cart]
        to = (-160., -60., 0.) if cart == 'acm' else (190., -40., 0.) if what == 'fuel' else (0., -10., 0.) if self.now['lift'] * self.up > 90 else (-155., -40., 0.)
        yield from self.tween(.7, lambda k: self.show(cart, mix(a, to, k), qa))
        self.io.sound('drain', .8)
        yield .8
        yield from self.tween(.6, lambda k: self.show(cart, mix(to, a, k), qa))
        self.at[cart] = self.home[cart]
        self.drained.add(what)

    # ---- taking off and putting back ------------------------------------------------------------------------------------------
    def loosen(self, k, choose):
        """Undo what still holds a part, one bolt after the other"""
        n = len(self.fx[k])
        quick, last = .3 if n > 16 else .5 if n > 8 else .75 if n > 4 else 1., None
        while self.left(k):
            L = self.left(k)
            f = (self.io.aim(L) if choose else None) or L[0]
            t = f['tool']
            if last and last != t:
                yield from self.put_away(last, .2)
            if t != 'hand' and self.tools[t]['kind'] != 'heavy':
                yield from self.fetch(f, t, .16 * quick + .04 if last == t else .42)
            last = t if t != 'hand' else None
            yield from self.turn(f, t, False, TIME[self.tools[t]['kind'] if t != 'hand' else 'hand'] * quick)
        return last

    def take_off(self, k, choose=False):
        if self.is_off(k):
            return
        hang = self.hangs(k)
        if not hang:
            yield from self.drain(self.S[k].get('prep'))
        last = yield from self.loosen(k, choose)
        self.pull_out(k, **(self.wire(k) if hang else {}))
        if last:
            yield from self.put_away(last, .3)

    def wire(self, k):
        h = tuple(self.S[k]['hang'])
        return dict(hung=h, spot=add(self.org[k], h), arc=0.)

    def pull_out(self, k, quiet=False, **how):
        s = self.S[k]
        o = dict(goal=1., t=self.off.get(k, {}).get('t', 0.), v=.85, d=unit(s['d']), r=max(s['r'], 6.) + 5 if s.get('r') else 26., cut=.38, arc=35., spin=14. if s.get('self') else 0., first=tuple(s['first']) if s.get('first') else None)
        self.off[k] = o | dict(spot=how.get('spot') or self.find_spot(k)) | how
        if k not in self.taken:
            self.taken.append(k)
        self.touch(k)
        if not quiet:
            self.io.sound('set', .1)

    def tool_back(self, f):
        """The tool that does a bolt up again: Toyota's torque asks for the torque wrench, and what only takes things off is no use here"""
        t, q = f['tool'], f['tq']
        return 'torque' if q and q[1] >= 15 and t in ('impact', 'ratchet', 'breaker') else 'hand' if t in OFF_ONLY else 'ratchet' if t == 'impact' else t

    def put_back(self, k):
        o = self.off.get(k)
        if not o:
            return
        o['goal'] = 0.
        whole = k == 'block' and self.pull                                                  # engine, gearbox and front frame go in as one, held by the frame's bolts
        if whole:
            while 'block' in self.off:
                yield .03
            self.pull = False
            for q in self.engine['parts']:
                self.host[q] = self.S[q].get('rides')
        while k in self.off:
            yield .03
        self.taken = [q for q in self.taken if q != k]
        L = [f for q in self.engine['free'] if not self.is_off(q) for f in self.fx[q]] if whole else self.fx[k]
        n, last = len(L), None
        quick = .22 if n > 16 else .4 if n > 8 else .6 if n > 4 else .8
        for f in reversed(L):
            if not f['u']:                                                                  # never undone: the hose of a caliper that hung from a wire
                continue
            t = self.tool_back(f)
            if f['tool'] == 'cutter':
                f['u'] = 0.
                self.bolts.add((f['part'], f['i']))
                continue
            if last and last != t:
                yield from self.put_away(last, .2)
            if t != 'hand' and self.tools[t]['kind'] != 'heavy':
                yield from self.fetch(f, t, .12 * quick + .03 if last == t else .35)
            last = t if t != 'hand' else None
            yield from self.turn(f, t, True, TIME[self.tools[t]['kind'] if t != 'hand' else 'hand'] * quick)
        if last:
            yield from self.put_away(last, .25)

    def engine_out(self):
        """Engine, gearbox and front frame come down together, as in Toyota's manual: the jack takes the weight, the frame's bolts come out, and it all goes down and forward"""
        E, x, y = self.engine, self.org['block'][0], self.org['block'][1]
        self.goal['lift'] = 130 / self.up
        while abs(self.now['lift'] - self.goal['lift']) > 1e-6:
            yield .05
        for k in E['free']:
            if not self.is_off(k):
                last = yield from self.loosen(k, False)
                if last and last != 'tjack':
                    yield from self.put_away(last, .3)
        a, qa, _ = self.at['tjack']
        self.last = 'tjack'
        self.io.sound('heavy', 1.1)
        yield from self.tween(1.2, lambda k: self.show('tjack', mix(a, (x, y, 0.), k), slerp(qa, ONE, k)))
        self.pull = True
        for k in E['parts']:
            if k != 'block' and not self.host.get(k):
                self.host[k] = 'block'
        self.pull_out('block', first=tuple(E['first']), d=(0., 0., -1.), r=E['down'], cut=.55, arc=0., v=.3, spot=(-305., -y, 90.))
        self.io.sound('heavy', 1.1)
        while self.off['block']['t'] < 1:
            self.show('tjack', (run(self.motion('block'), self.org['block'])[0], y, 0.), ONE)
            yield .02
        self.show('tjack', (-305., -y, 0.), ONE)
        self.last = None

    # ---- the garage as it was left -------------------------------------------------------------------------------------------
    def leave(self):
        """The parts that are off, in the order they came off. Nothing while the engine hangs out of the van"""
        return [] if self.pull else [k + '~' if self.off[k].get('hung') else k for k in self.taken if self.is_off(k)]      # ~ : it hangs from its wire

    def restore(self, ids):
        for x in ids:
            k, hang = x.rstrip('~'), x.endswith('~')
            if k in self.P and not self.off.get(k) and not self.blockers(k):
                for f in self.fx[k]:
                    f['u'] = 0. if hang and self.tied(f) else 1.
                    self.bolts.add((k, f['i']))
                self.pull_out(k, quiet=True, **(self.wire(k) if hang else {}))
                self.off[k]['t'] = 1.
                self.touch(k)

    # ---- what the person asks for ------------------------------------------------------------------------------------------------
    def press(self, k):
        """The mouse button goes down on a part. Gives a sentence when it cannot be done"""
        if self.task:
            return None
        if self.is_off(k):
            return self.want_back(k)
        no = self.why_not(k)
        if no:
            return no
        self.start(self.take_off(k, True), 'hold', k)

    def want_back(self, k):
        w = self.waiting(k)
        if w:
            return f'Fit this first: {self.name(w[-1])}.'
        h = self.host.get(k)
        if self.S[k].get('bench') and h and self.is_off(h) is False and h in self.off:
            return 'One moment.'
        self.start(self.put_back(k), 'auto', k)

    def next(self):
        """The next thing to do in the chosen job: ('off' or 'back', part); None when it is done"""
        if not self.job:
            return None
        L = self.job_left(self.job) if not self.job.get('done') else []
        if L:
            return 'off', L[0]
        self.job['done'] = True
        L = [k for k in reversed(self.taken) if self.is_off(k) and not self.waiting(k)]
        return ('back', L[0]) if L else None

    def do_next(self):
        """Do the next step of the job without the person"""
        n = self.next()
        if n and not self.task:
            self.start(self.by_itself(*n), 'auto', None if n[1] == '@engine' else n[1])
        return n

    def by_itself(self, way, k):
        if k == '@engine':
            yield from self.engine_out()
            return
        if way == 'back':
            yield from self.put_back(k)
            return
        while self.closed(k):
            c = self.closed(k)
            self.goal[c] = 80 / self.up if c == 'lift' else 1.
            yield .05
        yield from self.take_off(k)

    def choose_job(self, step=1):
        i = next((i for i, j in enumerate(self.jobs) if self.job and j['id'] == self.job['id']), -1 if step > 0 else len(self.jobs)) + step
        self.job = dict(self.jobs[i]) if 0 <= i < len(self.jobs) else None
        return self.job

    # ---- laying parts out ------------------------------------------------------------------------------------------------------------
    def hull(self, k):
        """The box of a part together with whatever still rides on it, about its own middle"""
        b = list(self.P[k]['box'])
        for q, h in self.host.items():
            if h == k and not self.is_off(q):
                e, c = self.P[q]['box'], sub(self.org[q], self.org[k])
                b = [min(b[i], e[i] + c[i]) for i in range(3)] + [max(b[i + 3], e[i + 3] + c[i]) for i in range(3)]
        return b

    def find_spot(self, k):
        """A free place on a table or on the floor: small parts on the tables, big ones on the floor, on top of others only when there is no room"""
        b = self.hull(k)
        w, l, h = b[3] - b[0], b[4] - b[1], b[5] - b[2]
        small, put, best, pad = max(w, l) < 62 and h < 55, [], None, 2.5
        for q, o in self.off.items():
            if q != k:
                e, s = self.hull(q), o['spot']
                put.append((e[0] + s[0], e[3] + s[0], e[1] + s[1], e[4] + s[1], e[5] + s[2]))
        cells = []
        for z in self.data['zones']:
            x0, x1, y0, y1, z0, table = z
            over = max(0., w - (x1 - x0)) + max(0., l - (y1 - y0))
            fixed = over * .08 + (0. if table == small else 5. if table else .9)
            for i in range(max(1, int((x1 - x0 - w) / CELL) + 1)):
                for j in range(max(1, int((y1 - y0 - l) / CELL) + 1)):
                    x, y = x0 + i * CELL, y0 + j * CELL
                    cells.append((fixed + .0005 * math.hypot(x + w / 2 - 320, y + l / 2), x, y, z0))
        cells.sort()
        for cost, x, y, z0 in cells:                                                           # cheapest first; stop when even an empty place further on would cost more
            if best and cost >= best[0]:
                break
            top = max([z0] + [p[4] for p in put if p[0] < x + w + pad and p[1] > x - pad and p[2] < y + l + pad and p[3] > y - pad])
            cost += (top - z0) * .06 + (4. if top + h > 260 else 0.)
            if not best or cost < best[0]:
                best = cost, x, y, top
        return best[1] - b[0], best[2] - b[1], best[3] + .4 - b[2]
