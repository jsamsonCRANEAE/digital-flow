"""What the screen shows during hands-on repair: the part in view and what holds it, the job, the tool, short help. twin_play.py supplies the facts; this file only draws them."""
import math
import sys
import unreal

WIRE = (1., .70, .06)
INK, DIM, GOOD, STOP = (.90, .90, .88), (.46, .47, .47), (.36, .72, .42), (.95, .50, .12)
BACK = (.008, .009, .010, .74)
HELP = [('W A S D', 'walk, Shift faster, C crouch'), ('Left button', 'hold: undo and take off, or put back'), ('Right button', 'look closer'), ('E', 'open, close, pick up'), ('R / F', 'hoist up, down'), ('Wheel, Q', 'choose a tool, automatic'),
        ('J / K', 'next, last job'), ('N', 'do the next step for me'), ('L', 'headlamp'), ('V', 'fault codes: meaning, parts, wire'), ('I', 'what is known about this part'), ('1 to 6', 'go to the engine bay, under the van ...'), ('H', 'hide this help'), ('Esc', 'stop')]


def wrap(d, text, size, wide):
    out = []
    for para in text.split('\n'):
        row = ''
        for w in para.split():
            if row and d.wide(f'{row} {w}', size) > wide:
                out.append(row)
                row = w
            else:
                row = f'{row} {w}'.strip()
        out.append(row)
    return out


def panel(d, x, y, w, h, edge=None):
    d.rect((*BACK,), x, y, w, h)
    if edge:
        d.rect((*edge, .95), x, y, 3 * d.k, h)


def chip(d, text, ink, x, y, size):
    """Small words in a corner, on a dark strip: the floor behind them can be bright"""
    d.rect(BACK, x - 9 * d.k, y - 5 * d.k, d.wide(text, size) + 18 * d.k, size * 1.3 * d.k + 9 * d.k)
    d.text(text, ink, x, y, size)


def fault(d, w, h, shop):
    """The fault code on the screen: its wires drawn through the van, a number at each part to look at, and what it all means"""
    k, c, all_ = d.k, shop.code, shop.codes
    wires, parts = shop.signs()
    for L in wires:
        q = [d.at(p) for p in L]
        for ink, thick in (((0, 0, 0, .55), 7), ((*WIRE, 1), 3.4)):
            for a, b in zip(q, q[1:]):
                if a and b:
                    d.line(a[0], a[1], b[0], b[1], ink, thick * k)
        for p in (q[0], q[-1]):
            if p:
                d.rect((0, 0, 0, .7), p[0] - 6 * k, p[1] - 6 * k, 12 * k, 12 * k)
                d.rect((*WIRE, 1), p[0] - 4 * k, p[1] - 4 * k, 8 * k, 8 * k)
    x0 = w - 500 * k
    for at, n, name in parts:
        p = d.at(at)
        if p and 0 < p[0] < x0 - 60 * k and 40 * k < p[1] < h - 40 * k:
            wide = d.wide(n, 18) + 14 * k
            d.rect((*BACK[:3], .85), p[0] - wide / 2, p[1] - 13 * k, wide, 26 * k)
            d.text(n, (*WIRE, 1), p[0] - wide / 2 + 7 * k, p[1] - 11 * k, 18)
    guess = any(x in all_['guess'] for x in c['wire'])
    ends = list(dict.fromkeys(all_['plugs'][x][1] for x in c['wire']))
    rows = [(f"{c['code']}  {all_['list'].index(c) + 1} of {len(all_['list'])}", WIRE, 17), *((t, INK, 23) for t in wrap(d, c['title'], 23, 430 * k)), *((t, (.70, .70, .69), 17) for t in wrap(d, c['says'], 17, 430 * k)), ('', INK, 9), ('Look at this, easy things first:', INK, 18)]
    rows += [(t, (.70, .70, .69), 17) for i, (what, part) in enumerate(c['check'], 1) for t in wrap(d, f'{i}  {what}', 17, 430 * k)]
    if ends:
        rows += [('', INK, 9), *((t, WIRE, 16) for t in wrap(d, f"Yellow: the wire from {' and '.join(ends) if len(ends) < 3 else 'each of them'} to the engine computer. {'Plug and way are estimates.' if guess else 'Its way is an estimate.'}", 16, 430 * k))]
    rows += [('', INK, 9), *((t, DIM, 15) for t in wrap(d, f"From: {all_['sources'][c['src']]}. Check it in the van's own manual. Wheel: next code. V: close.", 15, 430 * k))]
    panel(d, x0, 34 * k, 466 * k, sum(z * 1.38 for _, _, z in rows) * k + 24 * k, WIRE)
    y = 44 * k
    for t, ink, z in rows:
        if t:
            d.text(t, (*ink, 1), w - 482 * k, y, z)
        y += z * 1.38 * k


def draw(d, w, h, play):
    """d draws: rect(color, x, y, w, h), line(x0, y0, x1, y1, color, thick), text(text, color, x, y, size), wide(text, size), at(point) -> place on the screen. Sizes for a screen 1080 high"""
    k = d.k = h / 1080
    shop, cx, cy = play.shop, w / 2, h / 2
    s = play.status()
    ink = DIM if not s else GOOD if s[3] else STOP
    # the point to aim with, and round it how far the work has come
    for r, c in ((3.4, (0, 0, 0, .55)), (2.2, (*(INK if s else DIM), 1))):
        d.rect(c, cx - r * k, cy - r * k, 2 * r * k, 2 * r * k)
    if shop.busy and shop.fx.get(shop.busy):
        L = shop.fx[shop.busy]
        part = sum(f['u'] for f in L) / len(L)
        for i in range(48):
            a, b = (math.radians(-90 + 7.5 * (i + j)) for j in (0, .8))
            d.line(cx + 23 * k * math.cos(a), cy + 23 * k * math.sin(a), cx + 23 * k * math.cos(b), cy + 23 * k * math.sin(b), (*(GOOD if i < 48 * part else DIM), 1 if i < 48 * part else .5), 3.2 * k)
    # the bolts that still hold the part in view
    if s and s[3] and not shop.hand and play.target and not shop.is_off(play.target):
        for f in shop.left(play.target)[:60]:
            p = d.at(shop.bolt(f)[0])
            if p:
                for i in range(12):
                    a, b = (math.radians(30 * (i + j)) for j in (0, 1))
                    d.line(p[0] + 8 * k * math.cos(a), p[1] + 8 * k * math.sin(a), p[0] + 8 * k * math.cos(b), p[1] + 8 * k * math.sin(b), (*GOOD, .9), 1.6 * k)
    if s:
        rows = [(s[0], INK, 25), (s[1], DIM, 17), *((t, ink, 19) for t in wrap(d, s[2], 19, 660 * k))]
        wide, high = max(d.wide(t, z) for t, _, z in rows) + 44 * k, sum(z * 1.36 for _, _, z in rows) * k + 22 * k
        x, y = cx - wide / 2, h - high - 46 * k
        panel(d, x, y, wide, high, ink)
        y += 10 * k
        for t, c, z in rows:
            d.text(t, (*c, 1), cx - d.wide(t, z) / 2, y, z)
            y += z * 1.36 * k
    # the job
    if shop.job:
        L = play.list
        rows = [(shop.job['name'], INK, 23)] + ([(f'{len(L)} left. Next:' if len(L) > 1 else 'Last step:', DIM, 17)] + [(f'{a}: {b}' if i == 0 else b, INK if i == 0 else DIM, 18 if i == 0 else 17) for i, (a, b, _) in enumerate(L[:5])] if L else [('Done. Everything is back on.', GOOD, 18)])
        wide = max(d.wide(t, z) for t, _, z in rows) + 40 * k
        panel(d, 34 * k, 34 * k, wide, sum(z * 1.42 for _, _, z in rows) * k + 20 * k, GOOD)
        y = 43 * k
        for t, c, z in rows:
            d.text(t, (*c, 1), 54 * k, y, z)
            y += z * 1.42 * k
        n = shop.next()
        if n and n[1] in shop.org and not shop.busy:                                          # where the next part is
            q = d.at(shop.run_to(n[1]))
            if q and 0 < q[0] < w and 0 < q[1] < h and n[1] != play.target:
                for a, b in ((-1, -1), (1, -1)):
                    d.line(q[0], q[1], q[0] + 9 * a * k, q[1] + 13 * b * k, (*GOOD, .95), 3 * k)
                d.text(shop.name(n[1]), (*INK, .95), q[0] - d.wide(shop.name(n[1]), 16) / 2, q[1] - 36 * k, 16)
    # the tool in use
    t = shop.last or shop.held
    text = shop.tools[t]['name'] if t in shop.tools else 'Tools: automatic'
    chip(d, text, (*(INK if t else (.70, .70, .69)), 1), w - 43 * k - d.wide(text, 20), h - 66 * k, 20)
    if t and not shop.last:
        chip(d, 'Q: automatic', (.70, .70, .69, 1), w - 43 * k - d.wide('Q: automatic', 15), h - 102 * k, 15)
    if play.help:
        wide = 430 * k
        high = (len(HELP) * 25 + 20) * k
        panel(d, 34 * k, h - high - 46 * k, wide, high)
        for i, (a, b) in enumerate(HELP):
            y = h - high - 36 * k + i * 25 * k
            d.text(a, (*INK, 1), 50 * k, y, 16)
            d.text(b, (*DIM, 1), 165 * k, y, 16)
    else:
        chip(d, 'H: help', (.70, .70, .69, 1), 43 * k, h - 62 * k, 16)
    if shop.code:
        fault(d, w, h, shop)
    elif play.show_card and play.card():
        name, about = play.card()
        rows = wrap(d, about, 17, 430 * k)[:34]
        high = (34 + 23 * len(rows) + 34) * k
        panel(d, w - 500 * k, 34 * k, 466 * k, high, INK)
        d.text(name, (*INK, 1), w - 482 * k, 46 * k, 22)
        for i, t in enumerate(rows):
            d.text(t, (.70, .70, .69, 1), w - 482 * k, (82 + 23 * i) * k, 17)
    if play.text_left > 0:
        rows = wrap(d, play.text, 21, 760 * k)
        wide = max(d.wide(t, 21) for t in rows) + 48 * k
        panel(d, cx - wide / 2, 92 * k, wide, (len(rows) * 29 + 20) * k)
        for i, t in enumerate(rows):
            d.text(t, (*INK, 1), cx - d.wide(t, 21) / 2, (101 + 29 * i) * k, 21)


HUD = None
try:
    @unreal.uclass()
    class TwinHud(unreal.HUD):
        """Unreal calls receive_draw_hud once for every picture"""

        @unreal.ufunction(override=True)
        def receive_draw_hud(self, size_x, size_y):
            play = getattr(sys.modules.get('twin_play'), 'PLAY', None) or getattr(sys.modules.get('twin_visit'), 'PLAY', None)
            if play:
                try:
                    getattr(play, 'draw', draw)(Pen(self), float(size_x), float(size_y), play)
                except Exception as e:
                    if not Pen.trouble:
                        Pen.trouble = str(e)
                        unreal.log_warning(f'Twin: the screen could not be drawn: {e}')
    HUD = TwinHud
except Exception as e:                                                                          # without it one can still walk and work, only without words
    unreal.log_warning(f'Twin: no words on the screen: {e}')


class Pen:
    """Draws with Unreal's own HUD"""
    font, tall, trouble, seen, k = None, 0., '', {}, 1.

    def __init__(self, hud):
        self.hud = hud
        if not Pen.tall:
            Pen.tall = float(hud.get_text_size('Ag', Pen.font, 1.)[1]) or 12.
        self.color = lambda c: unreal.LinearColor(*c)

    def scale(self, size):
        return size * 1.2 * self.k / Pen.tall

    def rect(self, c, x, y, w, h):
        self.hud.draw_rect(self.color(c), x, y, w, h)

    def line(self, x0, y0, x1, y1, c, thick):
        self.hud.draw_line(x0, y0, x1, y1, self.color(c), thick)

    def text(self, text, c, x, y, size):
        self.hud.draw_text(text, self.color(c), x, y, Pen.font, self.scale(size), False)

    def wide(self, text, size):
        n = text, round(size * self.k, 2)
        if n not in Pen.seen:
            if len(Pen.seen) > 4000:
                Pen.seen.clear()
            Pen.seen[n] = float(self.hud.get_text_size(text, Pen.font, self.scale(size))[0])
        return Pen.seen[n]

    def at(self, p):
        v = self.hud.project(unreal.Vector(*p), True)
        return (v.x, v.y) if v.z > 0 else None
