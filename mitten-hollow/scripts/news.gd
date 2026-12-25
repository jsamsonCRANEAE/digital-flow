class_name News
extends RefCounted
## What one player is told, one thing at a time. A message stays as long as its words need (Friends.stay knows how fast you like to read), the next one
## waits its turn, and the clock stands still while a page is open or everything is hidden for a photo.
##   G.ui.toast(text, seconds)          a message at the bottom. The seconds are the least it stays
##   G.ui.toast(text, seconds, true)    an answer to what somebody just pressed, or something that cannot wait: right now
##   G.ui.banner(big, small, seconds)   a big one at the top. It goes first, too
## While a friend is telling you something, everything else waits.
## What was pushed aside before it could be read comes back. Only in a snowball fight do words go stale: there the newest one wins.

const BEFORE := 1.2              # even in a fight a line gets this long before the next takes its place
const STALE := 3.0               # and this is how long the next one is worth waiting for
const GAP := 0.2                 # a breath between two of them

var up := {}                     # what can be read right now
var row: Array = []              # what is waiting
var host: Node                   # the whole screen (UI), or one view of a split one (Pane): has toast_l, toast_p, _toast and ban, ban_a, ban_b, _ban
var who: Player; var _gap := 0.0
func _init(p: Player) -> void: who = p

static func need(t: String) -> float: return Friends.stay(t.replace("\n", " "))
func fighting() -> bool: return is_instance_valid(who) and who.in_fight and G.fight.state in ["count", "play", "rest"]
func listening() -> bool: return is_instance_valid(who) and G.friends != null and G.friends.talker == who and G.friends.who != null and not who.in_fight
func idle() -> bool: return up.is_empty() and row.is_empty()
static func _same(a: Dictionary, b: Dictionary) -> bool: return a.get("t") == b.t and a.get("big") == b.big

func post(t: String, secs: float, now := false, big := "") -> void:
	var war := fighting(); var least := secs if secs < 1.0 else need(big + " " + t if big != "" else t)      # less than a second: something that is said again and again for as long as it is true
	var it := {"t": t, "big": big, "need": least, "stay": maxf(secs, least), "was": 0.0, "war": war, "wait": 0.0, "now": now}
	if _same(up, it): _clock(maxf(_left(), it.stay)); up.stay = up.was + _left(); return
	for q: Dictionary in row: if _same(q, it): return
	if listening() and not now and big == "": row.append(it); return
	if up.is_empty() and (row.is_empty() or now or war): _show(it)
	elif up.is_empty(): row.append(it)      # the breath between two of them
	elif war and up.war and up.was < BEFORE: row.push_front(it)
	elif now or war or big != "" and up.big == "": _aside(); _show(it)
	else: row.append(it)
## Not read yet? Then it comes back.
func _aside() -> void: if not up.is_empty() and not up.war and up.need >= 1.0 and up.was < up.need * 0.8: row.push_front(up)
func _show(it: Dictionary) -> void:
	if up.get("big", "") != it.big and not up.is_empty(): _clock(0.0)
	up = it; if it.was > 0.0: it.need = maxf(it.need, it.was + 1.5); it.stay = it.need
	_clock(it.stay - it.was); _draw()
func _left() -> float: return host._ban if up.big != "" else host._toast
func _clock(x: float) -> void:
	if up.big != "": host._ban = x
	else: host._toast = x
func _draw() -> void:
	if up.big == "": host.toast_l.text = host.fit(up.t, 38); G.ui.redock(host.toast_p)
	else: host.ban_a.text = host.fit(up.big, 24); host.ban_b.text = host.fit(up.t, 44); host.ban.visible = true; host.ban.modulate.a = 0.0; G.ui.redock(host.ban)

## Whose picture is it on now? When the screen is split or whole again, the words move along.
func at(to: Node) -> News:
	if host != to: var left := _left() if not up.is_empty() and is_instance_valid(host) else 0.0; host = to; if not up.is_empty(): _clock(left); _draw()
	return self
func tick(dt: float, on: bool) -> void:
	if not on: return
	host._toast -= dt; host._ban -= dt
	for q: Dictionary in row.duplicate(): q.wait += dt; if q.war and q.wait > STALE: row.erase(q)
	if listening() and not up.is_empty() and up.big == "" and not up.now and up.was < up.need * 0.8: _aside(); _clock(0.0); up = {}
	if not up.is_empty():
		up.was += dt; if not row.is_empty() and up.was >= (BEFORE if up.war and row[0].war else up.need): _clock(minf(_left(), 0.0))
		if _left() > 0.0: return
		up = {}; _gap = GAP
	_gap -= dt; if _gap > 0.0 or row.is_empty() or listening(): return
	var war := fighting(); for q: Dictionary in row: if q.war or not war: row.erase(q); _show(q); return      # small talk waits until the snow has settled
func clear() -> void:
	row = []; up = {}; if is_instance_valid(host): host._toast = 0.0; host._ban = minf(host._ban, 0.0)
