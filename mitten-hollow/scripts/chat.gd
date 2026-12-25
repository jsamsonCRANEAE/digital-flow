class_name Chat
extends RefCounted
## While a friend tells you something you see them: the camera comes round to their face, with your shoulder at the edge of the picture,
## and everything behind them goes soft. Look round or walk off and it is your own view again. On a shared screen only the view of whoever
## is talking moves. With a calm picture it is a cut, never a swing. player.gd calls shoot() last thing, when your own camera has settled.

const LENS := 36.0; const SHARE := 0.46      # how much of the picture's height the friend fills
const WAYS := {"Juniper": ["tell_nod", "tell_open", "tell_open"], "Bram": ["tell_shrug", "tell_nod", "tell_open"], "Wren": ["tell_big", "tell_open", "point"], "Otis": ["tell_close", "tell_shrug", "tell_open"], "Pip": ["tell_big", "tell_close", "tell_big"]}
static var _on := {}                         # player -> {n, k, at, look, gone, moved, was, me, t}

## How far the camera has gone over to the talk, 0 to 1; and how far away the friend is then.
static func of(p: Player) -> float: return smoothstep(0.0, 1.0, _on[p].k) if _on.has(p) else 0.0
static func gap(p: Player) -> float: return (_on[p].at as Vector3).distance_to(_on[p].look) if _on.has(p) else 4.0
## You looked round, or walked: the camera is yours for the rest of this talk.
static func touched(p: Player, d: Vector2) -> void: if _on.has(p): _on[p].moved += d.length(); if _on[p].moved > 0.30: _on[p].gone = true

static func shoot(p: Player, dt: float) -> void:
	var f := G.friends; var n: Npc = f.who if f and f.who and f.talker == p and f.kind != "evening" and p.mode in ["free", "sit"] and not p.in_fight else null
	if n == null and _on.is_empty(): return
	for q: Variant in _on.keys(): if not is_instance_valid(q): _on.erase(q)
	if n and (not _on.has(p) or _on[p].n != n or _on[p].over):
		var v := _view(p, n); if v.is_empty(): _on.erase(p); return
		_on[p] = {"n": n, "k": _on[p].k if _on.has(p) else 0.0, "at": v.at, "look": v.look, "to": v, "gone": false, "moved": 0.0, "was": n.position, "me": p.position, "t": 0.0, "over": false}
	if not _on.has(p): return
	var o: Dictionary = _on[p]; o.t += dt; o.over = n == null; if p.wish.length() > 0.3: o.gone = true
	var on: bool = n != null and not o.gone
	if on and ((o.was as Vector3).distance_to(n.position) > 0.35 or (o.me as Vector3).distance_to(p.position) > 0.6 or fmod(o.t, 0.8) < dt and _behind(n, o.to.at)): # somebody shifted: look for a better place, and go there gently
		o.was = n.position; o.me = p.position; var v := _view(p, n); if not v.is_empty(): o.to = v
	o.k = (1.0 if on else 0.0) if G.cfg.calm else move_toward(o.k, 1.0 if on else 0.0, dt / (1.0 if on else 0.8))
	if o.k <= 0.0: if o.over: _on.erase(p)
	if not _on.has(p) or o.k <= 0.0: return
	if G.cfg.calm: o.at = o.to.at; o.look = o.to.look
	else: o.at = G.dampv(o.at, o.to.at, 2.5, dt); o.look = G.dampv(o.look, o.to.look, 2.5, dt)
	var e := smoothstep(0.0, 1.0, o.k); var at: Vector3 = o.at; if not G.cfg.calm: at += (o.look - o.at as Vector3).cross(Vector3.UP).normalized() * sin(o.t * 0.35) * 0.05
	var t := p.cam.global_transform.interpolate_with(Transform3D(Basis(), at).looking_at(o.look), e); t.origin.y = maxf(t.origin.y, G.world.ground(t.origin.x, t.origin.z) + 0.25)
	p.cam.global_transform = t; p.cam.fov = lerpf(p.cam.fov, LENS, e)

## Where to stand: a little to one side of the friend's face, nothing in between, you at the edge of the picture and not in the way.
static func _view(p: Player, n: Npc) -> Dictionary:
	var s := G.split; var size := Vector2(s.ports[p.seat].size) if s.on and p.seat < s.ports.size() else p.get_viewport().get_visible_rect().size; var a := size.x / maxf(size.y, 1.0) if size.y > 200.0 else 1.78
	var half := tan(deg_to_rad((Split.fov_for(LENS, a) if s.on else LENS) * 0.5)); var tall := (1.35 if n.mode == "free" else 1.08) * n.size; var d := tall / (2.0 * half * SHARE); var to := G.flat(p.position - n.position)
	var faced := to.normalized() if n.mode == "free" and to.length() > 0.1 else G.fwd(n.yaw); var foot := n.position + Vector3.DOWN * (0.22 if n.mode == "sit" else 0.0); var best := {}; var least := 4.0; var now := G.flat(p.cam.global_position - n.position).normalized()
	for side: float in [1.0, -1.0]: for deg: float in [46.0, 38.0, 55.0, 64.0, 30.0, 74.0]:
		var dir := faced.rotated(Vector3.UP, side * deg_to_rad(deg)); var at := foot + dir * d + Vector3.UP * tall * 0.86; at.y = maxf(at.y, G.world.ground(at.x, at.z) + 0.45)
		var eye := n.position + Vector3.UP * n.size * (1.0 if n.mode == "free" else 0.75)
		if p._cam_hit(at) or not G.world.touch(at, 0.25).is_empty() or G.world.blocked(at, eye - (eye - at).normalized() * 0.4): continue
		var x := -dir.cross(Vector3.UP); var cost := absf(deg - 46.0) / 45.0 + 0.35 * absf(now.angle_to(dir)) / PI; var mine := 0.0
		for k: Node3D in G.kids + [G.dog, G.uni, G.cat]: # who else is in the picture, and where
			if k == n: continue
			var r := k.position - n.position; var deep := r.dot(dir); var off := r.dot(x) * d / maxf(d - deep, 0.4)      # as wide as it looks at the friend's distance
			if k == p: mine = signf(r.dot(x)); if (at - k.position).length() < 1.25: cost += 1.5
			if deep > -0.2 and deep < d + 0.2 and absf(off) < (0.62 if k != p else 0.56) * maxf(1.0, d / maxf(d - deep, 0.4)) * 0.75: cost += 2.0
		if not s.on and mine > 0.0: cost += 0.12      # the list hangs on the left: better you there than your friend
		if cost < least: least = cost; best = {"at": at, "look": foot + Vector3.UP * tall * 0.82 + x * mine * minf(0.17 * half * a * d, 0.5)}
	return best

## Has somebody on four legs sat down in front of them?
static func _behind(n: Npc, at: Vector3) -> bool: return [G.dog, G.uni, G.cat].any(func(k: Node3D) -> bool: var q := Geometry2D.get_closest_point_to_segment(Vector2(k.position.x, k.position.z), Vector2(n.position.x, n.position.z), Vector2(at.x, at.z)); return q.distance_to(Vector2(k.position.x, k.position.z)) < 0.42 and G.flat(k.position - n.position).length() > 0.3)

## Mittens talk, too: each friend in their own way. Now and then you nod.
static func gesture(n: Npc, line: String, mood: String) -> void:
	if mood in ["!", "~"] or n.mug > 0.0 or n.mode not in ["free", "sit"]: return
	var w: Array = WAYS.get(n.kname, WAYS.Juniper); if line.ends_with("?") and randf() < 0.5: n.act_out("tell_shrug", true)
	elif randf() < 0.75: n.act_out(w[randi() % w.size()], true)
	var p := G.friends.talker; if p and p.mode == "free" and p.mug <= 0.0 and randf() < 0.3: p.act_out("tell_nod", true)
