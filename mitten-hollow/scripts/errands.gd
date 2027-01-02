class_name Errands
extends RefCounted
## What the film shop would like to see. Each kind of picture earns a camera; any camera will do for taking it, and nobody is in a hurry.
## The game looks at what really was in the frame: how large, whether it was sharp, and what it was doing.

const LIST := {
	"canon": {"title": "Off the ground", "ask": "Three pictures of somebody in the air. A hop will do. Fast shutters love this sort of thing.", "need": 3, "from": "Glint"},
	"nikon": {"title": "Five faces", "ask": "All five friends, one at a time. Go close enough to see what they are thinking.", "need": 5, "from": "Glint"},
	"leica": {"title": "The right moment", "ask": "Five moments nobody posed for: laughing, throwing, falling over, running, waving, hopping. Five different ones.", "need": 5, "from": "Glint"},
	"holga": {"title": "Lights after dark", "ask": "Three different lights when it is dark: the fire, the big pine, the lamps in the lane, the northern lights.", "need": 3, "from": "Glint"},
	"hassel": {"title": "Nobody there", "ask": "Four places with nobody in the picture: the pond, the big pine, Lantern Lane, and the view from the top of Grandfather Hill.", "need": 4, "from": "Glint"},
	"sx70": {"title": "Squeeze in", "ask": "One picture with four faces in it. Closer. No, closer.", "need": 1, "from": "Glint"}}
## Places that count: what they are called, where, how wide, and from how far away you can still see them.
const PLACE := {"pond": ["the pond", Vector3(-36, 0, 2), 9.0, 45.0], "pine": ["the big pine", Vector3(8.5, 3.4, -9.5), 2.6, 40.0], "lane": ["Lantern Lane", Vector3(36, 1.6, 36), 9.0, 34.0], "fire": ["the campfire", Vector3(0, 0.5, 0), 1.2, 30.0], "peak": ["the view from Grandfather Hill", Vector3.ZERO, 0.0, 0.0], "aurora": ["the northern lights", Vector3.ZERO, 0.0, 0.0]}
const LIGHTS := ["fire", "pine", "lane", "aurora"]; const STILL := ["pond", "pine", "lane", "peak"]
const MOMENT := {"laugh": "laughing", "throw": "throwing", "fall": "falling over", "run": "running", "wave": "waving", "air": "in the air"}
var got := {}                    # camera -> {what: number of the picture}
var paid := {}                   # camera -> true, once it has been picked up

static func doing(k: Node3D) -> Array:
	var o := []
	if k is Kid:
		if (k.mode == "free" and not k.grounded) or k.ride and k.ride.air: o.append("air")
		if k.giggle > 0.0 or k.cheer > 0.0: o.append("laugh")
		if k._throw < 0.45 or k.charge > 0.3: o.append("throw")
		if k.plop > 0.0 or k.stun > 0.0: o.append("fall")
		if k.wave > 0.0: o.append("wave")
		if k.mode == "free" and k.vel.length() > 3.6: o.append("run")
	elif k is FishBuild.Body:
		if k.air: o.append("air")
	elif k is Dragon:
		if k.air: o.append("air")
	elif k is Animal: o.append_array(k.doing())
	elif "vel" in k and (k.get("vel") as Vector3).length() > 2.2: o.append("run")
	return o
## Which place a picture shows, if it shows one: in the frame, near enough, and nothing much in front of it.
static func where(p: Player, xf: Transform3D, _what: Array) -> String:
	if House.here(p): return ""
	var f := -xf.basis.z; var o: Dictionary = G.snap.of[p]; var wide := deg_to_rad(Gear.fov(o.cam)) * 0.5 * maxf(1.0, (o.cam.film as Vector2).x / (o.cam.film as Vector2).y); var best := ""; var least := INF
	if Peak.on(p) and Peak.up(p.position) > 380.0 and f.z > 0.55 and f.y < 0.25: return "peak"
	for k: String in PLACE:
		var q: Array = PLACE[k]; if q[3] <= 0.0: continue
		var at: Vector3 = q[1]; at.y += G.world.ground(at.x, at.z); var d := at - xf.origin; var l := d.length(); if l > q[3] or l < 1.0: continue
		var off := maxf(0.0, f.angle_to(d) - atan(float(q[2]) / l) * 0.5); if off > wide * 0.72: continue
		if off + l * 0.004 < least: least = off + l * 0.004; best = k
	if best == "" and G.world.aurora > 0.35 and f.y > 0.22: return "aurora"
	return best

func asks(cam: String) -> Dictionary: return LIST.get(cam, {})
func count(cam: String) -> int: return mini((got.get(cam, {}) as Dictionary).size(), int(LIST[cam].need))
func ready_(cam: String) -> bool: return not G.snap.cams.has(cam) and count(cam) >= int(LIST[cam].need)
## A picture has been taken. Does it count for anything?
func look(what: Array, place: String, e: Dictionary) -> void:
	var dark: bool = G.world.night > 0.5; var faces := what.filter(func(q: Dictionary) -> bool: return q.kind in ["friend", "player", "santa", "keeper"] and q.size > 0.07); var said := []; var done := false
	for cam: String in LIST:
		if G.snap.cams.has(cam) or ready_(cam): continue
		var new := []; match cam:
			"canon": if what.any(func(q: Dictionary) -> bool: return "air" in q.doing and q.size > 0.10 and q.sharp): new = [str(e.n)]
			"nikon": for q: Dictionary in what: if q.kind == "friend" and q.size > 0.40 and q.sharp: new.append(q.name)
			"leica": for q: Dictionary in what: if q.size > 0.10: for m: String in q.doing: if MOMENT.has(m): new.append(m)
			"holga": if dark and place in LIGHTS: new = [place]
			"hassel": if place in STILL and not what.any(func(q: Dictionary) -> bool: return q.size > 0.04 and q.kind != "keeper"): new = [place]
			"sx70": if faces.size() >= 4: new = ["all"]
		var had := count(cam); if not got.has(cam): got[cam] = {}
		for k: String in new: if not got[cam].has(k) and got[cam].size() < int(LIST[cam].need): got[cam][k] = e.n
		if count(cam) == had: continue
		if ready_(cam): done = true; said.push_front("%s: that was the last one!" % LIST[cam].title)
		else: said.append("%s: %d of %d." % [LIST[cam].title, count(cam), LIST[cam].need])
	if said.is_empty(): return
	G.sfx.ui("win" if done else "point", -7.0, 1.0 if done else 1.2); G.ui.toast("\n".join(said.slice(0, 2) + (["Something is waiting for you at the film shop."] if done else [])), 5.5 if done else 3.0, true)
## What is still missing, for who wants to know.
func left(cam: String) -> String:
	if ready_(cam): return "All there. The camera is waiting for you."
	var g: Dictionary = got.get(cam, {}); var l := []
	match cam:
		"nikon": for n: String in ["Juniper", "Bram", "Wren", "Otis", "Pip"]: if not g.has(n): l.append(n)
		"leica": for m: String in MOMENT: if not g.has(m): l.append(MOMENT[m])
		"holga": for k: String in LIGHTS: if not g.has(k): l.append(PLACE[k][0])
		"hassel": for k: String in STILL: if not g.has(k): l.append(PLACE[k][0])
	return "" if l.is_empty() or g.is_empty() else "Not yet: %s." % ", ".join(l)
func dump() -> Dictionary: return {"got": got}
func restore(d: Dictionary) -> void:
	got = {}; var g: Variant = d.get("got", {}); if g is Dictionary: for c: Variant in g: if LIST.has(c) and g[c] is Dictionary: got[c] = (g[c] as Dictionary).duplicate()
