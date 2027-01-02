class_name Fishing
extends Node3D
## Fishing, for one to four at once: the places, who lives there, the fish book, and what everybody has learned. Each of you with a rod is an Angler
## (angler.gd): "Real", with every trick there is, or "Calm", with one button and one stick. What you see: fish_show.gd. The numbers: tackle.gd, fish.gd.
##
## Where you can fish is a list of plain descriptions, so that a new place is one call, `G.fish.add({...})`:
##   id, name      "quay", "the quay"
##   live          who lives there: ["sea"], see fish.gd
##   water         the middle of the water, at its surface           room    how far the float may lie from there          deep    how deep it is, in metres
##   seats         [{"at": where you stand or sit, "yaw": where you look, "sit": true}, ...]: one for each who can fish there at the same time
##   down          true: a hole in the ice in front of each seat ("hole" in the seat: where). Without it you throw: the longer, the further out (near, far)
##   bands         three words for how deep or how far. Leave it out, and it gets those that fit
##   wide          how far a real throw may go until there is something in the way (3.5 times far), and rocks: true where a lead gets stuck
##   rod           how long the rod is on Calm (1.0), and on: a Node3D all of this is measured from, if it moves, like a boat
##   shut          true: not now
## Nobody walks there by themselves: whoever stands near a free seat is asked. What is drawn there (a pier) belongs to whoever adds the place.

const CAMP := Vector3(-28.2, World.ICE_Y, -2.7); const HOLE_R := 0.17; const RING := 0.62; const SIT := 1.57      # the camp on the ice: its middle, how wide a hole looks, and how far from the middle the holes and the seats are
const DOWN := ["just under the ice", "half way down", "down by the stones"]; const OUT := ["close by", "a good way out", "far out, where it's deep"]

var of := {}; var spots: Array[Dictionary] = []; var view: FishShow      # player -> Angler; every place there is; and the picture of it all
var seen := {}; var casts := 0; var told := false; var full: Array = []; var gone: Array = []; var _wait := {}; var _last := {}      # the fish book: kind -> {by, day, n, cm, cm_by, art}; the ones that got away; and who has been waiting longest for you
var calm := {}; var gauge := {}; var sets := {}; var learned := {}; var carrier: Player      # by the peg your coat hangs on: which way you fish, whether you like the little gauge, what is on your line, and what Otis has told you
var frozen := true; var _col := {}; var _holes := {}; var _day := 0; var _stir := 0.0; var _hint := {}; var _rare := 30.0
static var _lamp := {}

## The lantern has to be known before the light is laid out: called by World, like House.light_up.
static func light_up(wo: World) -> void: _lamp = {"p": CAMP + Vector3(0, 0.34, 0), "col": Color("ffae55"), "e": 1.25, "r": 8.0, "had": 1.25}; wo.lamps.append(_lamp)
## Round the camp, in degrees from the first stool.
static func round_(deg: float, far: float) -> Vector3: return CAMP + Vector3(0.8, 0, -0.6).rotated(Vector3.UP, -deg_to_rad(deg)) * far

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF; view = FishShow.new(); add_child(view); ice(true)

# ---------------------------------------------------------------- places
func add(s: Dictionary) -> void:
	drop(s.id); s = s.duplicate(); s.merge({"name": "the water", "live": ["pond"], "room": 2.0, "deep": 4.0, "down": false, "rod": 1.0, "on": null, "shut": false, "near": 1.6, "far": 5.0}); if not s.has("bands"): s.bands = DOWN if s.down else OUT
	spots.append(s)
func drop(id: String) -> void:
	for p: Variant in of.keys(): if of[p].spot.id == id: lose(p)
	spots = spots.filter(func(s: Dictionary) -> bool: return s.id != id)
func at_spot(id: String) -> Dictionary:
	for s in spots: if s.id == id: return s
	return {}
## Is there anywhere to fish today?
func open() -> bool: return spots.any(func(s: Dictionary) -> bool: return not s.shut)
## Which waters the fish book has pages for: those you can get to, and those you have met somebody from.
func waters() -> Array: return Fish.WATER.keys().filter(func(w: String) -> bool: return spots.any(func(s: Dictionary) -> bool: return w in s.live) or seen.keys().any(func(k: String) -> bool: return Fish.KINDS.has(k) and Fish.KINDS[k]["in"] == [w]))
static func _xf(s: Dictionary) -> Transform3D: var n: Variant = s.on; return (n as Node3D).global_transform if n != null and is_instance_valid(n) else Transform3D.IDENTITY
static func seat(s: Dictionary, i: int) -> Vector3: return _xf(s) * (s.seats[i].at as Vector3)
static func seat_yaw(s: Dictionary, i: int) -> float: return float(s.seats[i].yaw) + _xf(s).basis.get_euler().y
static func hole(s: Dictionary, i: int) -> Vector3: return _xf(s) * (s.seats[i].get("hole", s.water) as Vector3)
## Where the float of a cast comes down.
static func land(a: Angler) -> Vector3:
	var wa := a.water(); if a.spot.down: return wa + a.right() * clampf(a.side, -1.0, 1.0) * 0.05
	var o := seat(a.spot, a.i) + a.fwd().rotated(Vector3.UP, -clampf(a.side, -1.0, 1.0) * 0.55) * lerpf(a.spot.near, a.spot.far, a.power); o.y = wa.y; return wa + G.flat(o - wa).limit_length(a.spot.room)
## The pond: frozen, with a camp on it, or open, to be fished from the bank. Whoever turns the seasons says so.
func ice(on: bool) -> void:
	frozen = on; _lamp.e = float(_lamp.get("had", 1.0)) if on else 0.0
	if on:
		drop("bank"); var l := []; for k in 4: var at_ := round_(k * 90.0, SIT); l.append({"at": at_, "yaw": G.yaw_of(CAMP - at_), "sit": true, "hole": round_(k * 90.0, RING)})
		add({"id": "hole", "name": "the pond", "live": ["pond"], "water": CAMP, "room": 11.0, "deep": 4.0, "down": true, "seats": l})
		if _col.is_empty(): _col = G.world.dyn_circle(CAMP.x, CAMP.z, RING + HOLE_R + 0.05, 0.45, "solid", null)
	else:
		drop("hole"); if not _col.is_empty(): G.world.dyn.erase(_col); _col = {}
		var l := []; for deg: float in [-6.0, 6.0, 22.0, 34.0]: # four places on the near bank, a step from the water
			var dir := Vector2.from_angle(deg_to_rad(deg)); var r := 9.0; while r < 20.0 and G.world.on_pond(-36.0 + dir.x * r, 2.0 + dir.y * r): r += 0.1
			var q := Vector2(-36.0, 2.0) + dir * (r + 0.35); l.append({"at": G.world.at(q.x, q.y), "yaw": G.yaw_of(Vector3(-dir.x, 0, -dir.y)), "sit": false})
		add({"id": "bank", "name": "the pond", "live": ["pond"], "water": Vector3(-36.0, World.ICE_Y, 2.0), "room": 8.0, "near": 1.8, "far": 6.0, "rod": 1.25, "seats": l})
	view.camp(on); _tell_ice()
## Every night the holes freeze over. Whoever comes first in the morning has to drill again.
func drilled(s: Dictionary, i: int) -> bool:
	if _day != G.days.n: _day = G.days.n; _holes = {}; _tell_ice()
	return _holes.has("%s %d" % [s.id, i])
func drill(s: Dictionary, i: int) -> void: _day = G.days.n; _holes["%s %d" % [s.id, i]] = true; _stir = 1.0; _tell_ice()
func _tell_ice() -> void: # the ice has to know where it is not
	var l := PackedVector3Array(); for s in spots: if s.down: for i in (s.seats as Array).size(): if _holes.has("%s %d" % [s.id, i]): var h := hole(s, i); l.append(Vector3(h.x, h.z, HOLE_R))
	l.resize(8); G.world.ice_mat.set_shader_parameter("holes", l); G.world.ice_mat.set_shader_parameter("camp", Vector3(CAMP.x, CAMP.z, 2.0) if frozen and not _holes.is_empty() else Vector3.ZERO); if view: view.holes()

# ---------------------------------------------------------------- sitting down, getting up
func at(p: Player) -> bool: return of.has(p)
func taken(s: Dictionary, i: int) -> bool: return of.values().any(func(a: Angler) -> bool: return a.spot.id == s.id and a.i == i)
## The nearest free seat within reach: [spot, which], or nothing.
func near(p: Player) -> Array:
	var best := 1.25; var o: Array = []
	for s in spots:
		if s.shut: continue
		for i in (s.seats as Array).size(): var l := seat(s, i).distance_to(p.position); if l < best and not taken(s, i): best = l; o = [s, i]
	return o
func is_calm(p: Player) -> bool: return calm.get(str(p.peg), false)
func take(p: Player, s: Dictionary, i: int) -> void:
	if at(p) or taken(s, i): return
	p.pack_t = -1.0; p.charge = -1.0; p.crouch = false; p.mug = 0.0; if G.friends.talker == p: G.friends.stop()
	p.yaw = seat_yaw(s, i); var a := Angler.new(p, s, i, not is_calm(p), sets.get(_line_of(p, s), "")); of[p] = a; _put(a); if a.sitting(): p.sit_at(seat(s, i), G.fwd(p.yaw))
	p._sqv -= 2.0; p.reset_physics_interpolation(); p._was_at = p.position; p.look_in(p.yaw + (view.BESIDE if s.down else 0.12), -0.50 if s.down else -0.25, 1.1, 4.5); view.build(a); G.sfx.play("cushion", p.position, -7.0)
	if not told: told = true; G.ui.toast("The hooks here have no barb. That is kinder, and it means: keep the line tight.", 6.0)
	if not a.real: rumour_to(a)
func _put(a: Angler) -> void: a.p.position = seat(a.spot, a.i) + Vector3.UP * (0.02 if a.sitting() else 0.0); a.p.vel = Vector3.ZERO; a.p.yaw = seat_yaw(a.spot, a.i)      # a boat carries you along
## Up and away. Whoever was on the line lets go and swims home.
func rise(p: Player) -> void:
	if not at(p): return
	var back := -G.fwd(p.yaw); var was := p.position; lose(p); p.mode = "free"; var q := G.world.push_out(p.position + back * 0.55, 0.27); p.position = G.world.at(q.x, q.z) if absf(G.world.ground(q.x, q.z) - was.y) < 0.7 else was; p.vel = Vector3.ZERO; p._sqv += 3.0; p.cool = maxf(p.cool, 0.25)
## Gone, whatever happened to them: called to a fight, to bed, or off home. Nothing is left lying about.
func lose(p: Variant) -> void:
	if not of.has(p): return
	var a: Angler = of[p]; of.erase(p); if a.act in ["up", "hold", "water", "leap"]: view.splash(a.water(), 0.6)
	view.drop(a); if is_instance_valid(p) and not G.snap.up(p): p.lens_up = false
func clear() -> void: for p: Variant in of.keys(): lose(p)
func _fine(p: Variant) -> bool:
	if not is_instance_valid(p) or not p in G.players or G.main.state in ["title", "sleep"]: return false
	var a: Angler = of[p]; return p.mode == ("sit" if a.sitting() else "free") and not p.in_fight and p.plop <= 0.0 and not House.here(p) and not G.naughty.busy(p) and not a.spot.shut and (a.spot.on != null or G.flat(p.position - seat(a.spot, a.i)).length() < 1.0)

# ---------------------------------------------------------------- hands
## Called by Player.control instead of everything else.
func hands(p: Player, _dt: float, mv: Vector2) -> void:
	var a: Angler = of[p]; p.charge = -1.0; p.pack_t = -1.0; p._want_throw = false; p.run = false; p.idle = 0.0; a.mv = mv; a.on = p.on("throw") or p.on("interact") and not (a.real and a.act in ["down", "fight"]) and a.act != "hold"
	a.out_ = p.on("pack"); if p.hit("interact"): a.strike = true
	if p.hit("wall"): a.click = 1
	elif p.hit("run"): a.click = -1
	if p.hit("jump"): _up(a)
func _up(a: Angler) -> void:
	if a.act in ["fight", "reel", "leap"] and a.t > 0.3 and a.away < 9.0: a.away = 9.5; a.say("There is somebody on your line. Once more, and you let it go.", 2.5, true); return
	rise(a.p)
## What the buttons do. In Real this is only which button does what: when to press it is yours to find out.
func offer(p: Player) -> Array:
	if not at(p): var n := near(p); return [] if n.is_empty() or p.mode != "free" else ["interact", "Sit down and fish" if n[0].seats[n[1]].get("sit", false) else "Fish here", take.bind(p, n[0], n[1])]
	var a: Angler = of[p]; var none := Callable()
	match a.act:
		"ready": return ["pack" if a.real and a.spot.down else "throw", "Hold: let it down" if a.spot.down else ("Hold, and let go as the rod comes over" if a.real else "Hold to cast"), none, "roll", "Tackle and fish book", read.bind(p)]
		"drill": return ["throw", "Drill, or turn the stick round and round", none] if a.cut < 0.02 else ["throw", "%d cm. The ice is %d" % [roundi(a.cut * 100.0), roundi(Angler.ICE * 100.0)], none]
		"skim": return ["throw", "Scoop out the slush", none]
		"tie": return ["throw", "Hold: wet the knot, and pull it tight", none]
		"swing": return ["throw", "...", none] if a.t < Angler.BACK else ["throw", "Let go!", none]
		"down" when not a.spot.down:
			if a.s.flying: return []
			if a.s.snag: return ["interact", "It's stuck. Jerk it loose", none]
			return ["throw", {"lure": "Wind, and stop now and then", "float": "Wind in", "lead": "Take up the slack"}[a.s.bait.rig], none, "interact", "Strike", none]
		"down":
			if a.s.open or a.s.at.y > -0.4 and not a.bare: return ["pack", "Hold: let it sink", none]
			return ["throw", "Up a little", none, "interact", "Strike", none] if a.s.ground else ["interact", "Strike", none, "throw", "Wind in", none]
		"fight":
			if a._low > 0.05: return ["interact", "Wet hands, and lift it out" if a.spot.down else "The net, head first", none]
			return ["run", "Drag: looser", none, "wall", "tighter", none] if a.strain > 0.62 or a.helped > 0.0 else ["throw", "Wind", none, "pack", "Let line go", none]
		"aim": return ["throw", "Let go: %s" % a.spot.bands[a.band], none]
		"wait": return ["throw", "Jiggle the line", none, "roll", "Try another depth" if a.spot.down else "Cast again", back.bind(p)] if a.t < a.due - 2.6 else ["throw", "Wait...", none]
		"bite": return ["throw", "Now!", none]
		"reel": return ["throw", "Hold to reel in", none] + (["left" if a.pull * cos(wrapf(p.cam_yaw - p.yaw, -PI, PI)) > 0.0 else "right", "Lean the other way", none] if a.t > 1.0 and absf(a.pull) > 0.35 and a.lean < 0.2 else [])
		"leap": return ["throw", "Let go!" if not a.slack else "Beautiful!", none]
		"hold": return [] if a.t < 0.5 else ["interact", "Take the hook out", none] if not a.free_ else ["throw", "Let it swim", none] + (["interact", "Keep it for dinner", none] if a.may_keep() == "" else (["photo", "Take a picture", none] if not G.snap.cams.is_empty() else []))
	return []
func read(p: Player) -> void: G.main.hold(p, FishPage.tackle.bind(G.main.resume))
func back(p: Player) -> void: var a: Angler = of[p]; if a.act == "wait": a.go("ready"); G.sfx.play("clink", p.position, -14.0, 1.5)
## Somebody chose another way, or something else for the end of the line.
func again(p: Player) -> void: if at(p): var a: Angler = of[p]; view.drop(a); a.real = not is_calm(p); a.set_ = Tackle.set_for(sets.get(_line_of(p, a.spot), ""), not a.spot.down); a._rig(); a.go("ready"); a.was = true; view.build(a)
## What is on your line: one choice for the ice, one for open water.
static func _line_of(p: Player, s: Dictionary) -> String: return str(p.peg) + ("" if s.down else " open")
func step(dt: float) -> void:
	_stir = maxf(0.0, _stir - dt * 0.12)
	for p: Variant in of.keys():
		if not _fine(p): lose(p); continue
		var a: Angler = of[p]; _put(a); p.cozy = minf(p.cozy, 0.9); p.face = p.yaw; a.helped = maxf(0.0, a.helped - dt) if a.act == "fight" else a.helped; G.turn(p, a.step.bind(dt))
	_watch(dt); _otis(dt)
func woof(p: Player) -> void: if G.dog and G.dog.position.distance_to(p.position) < 7.0 and not House.here(G.dog): G.sfx.play("bark", G.dog.position, -9.0)      # Biscuit has an opinion about this

# ---------------------------------------------------------------- who is down there
func _hour() -> String: return Fish.hour(G.world.tod)
func _sky() -> String: return G.days.sky_of(G.days.n)
func _about(s: Dictionary, deep: int) -> Array: return Fish.about(s.live, _hour(), _sky(), deep, frozen)
## Who takes it? Somebody you have not met goes first, at the latest after one other. So it is never luck alone. With a bait, only those who like it.
func pick(s: Dictionary, band: int, p: Player, food := "", hook := 0.0) -> String:
	var l := _about(s, band); if food != "": l = l.filter(func(k: String) -> bool: return float(Tackle.FISH[k].likes.get(food, 0.0)) > 0.15 and float(Fish.KINDS[k].cm[1]) > hook * Tackle.MOUTHFUL * 1.3)
	if l.is_empty(): if food != "": return ""
	if l.is_empty(): l = _about(s, 2)
	if l.is_empty(): l = Fish.living(s.live[0]).filter(func(k: String) -> bool: return not Fish.KINDS[k].has("watch"))
	var on_way := of.values().map(func(a: Angler) -> String: return a.kind if a.p != p else ""); var fresh := l.filter(func(k: String) -> bool: return not seen.has(k)); var due := fresh.filter(func(k: String) -> bool: return int(_wait.get(k, 0)) > 0 and not k in on_way); var was: String = _last.get(p.peg, ""); var k := ""
	if not due.is_empty(): due.sort_custom(func(x: String, y: String) -> bool: return int(_wait[x]) > int(_wait[y])); k = due[0]
	else:
		var bag: Array = []; for x: String in l: for n in ceili((6.0 if x in fresh else 2.0) * (float(Tackle.FISH[x].likes.get(food, 0.0)) if food != "" else 1.0)) if x != was or l.size() == 1 else 0: bag.append(x)
		k = bag.pick_random() if not bag.is_empty() else l[0]
	for x: String in fresh: if x != k: _wait[x] = int(_wait.get(x, 0)) + 1
	_last[p.peg] = k; return k
## Mostly middling, now and then a big one.
static func size_of(k: String) -> float: var q: Array = Fish.KINDS[k].cm; var r := randf() * 0.55 + randf() * 0.25 if randf() > 0.15 else randf_range(0.7, 1.0); return lerpf(q[0], q[1], r)
## What they can hear down there: somebody running on the ice, an auger.
func noise(a: Angler) -> float:
	var n := _stir; for k: Kid in G.kids: if k != a.p and k.vel.length() > 3.0 and k.position.distance_to(a.p.position) < 6.0: n += 0.25
	return n
## Somebody here whom nobody has met, and where to look: first whoever is about right now, then later today, then another day.
func rumour(s: Dictionary, n := 0) -> String:
	var l := Fish.KINDS.keys().filter(func(k: String) -> bool: return not seen.has(k) and not (frozen and Fish.KINDS[k].has("warm")) and (Fish.KINDS[k]["in"] as Array).any(func(w: String) -> bool: return w in s.live)); if l.is_empty(): return ""
	var rank := func(k: String) -> int: var q: Dictionary = Fish.KINDS[k]; return (0 if Fish.likes(k, _hour(), _sky()) else (1 if not q.has("sky") or Fish.weather(_sky()) in q.sky else 2)) + (3 if q.has("watch") else 0)
	var best := 9; for k: String in l: best = mini(best, rank.call(k))
	l = l.filter(func(k: String) -> bool: return rank.call(k) == best); var k: String = l[n % l.size()]; var deep: String = s.bands[Fish.KINDS[k].deep[-1 if s.down else 0]]
	return "%s was here a moment ago, %s." % [Friends._cap(Fish.KINDS[k].who), deep] if best == 0 else Fish.trace(k, s.bands)
func rumour_due(a: Angler) -> bool: return a.new and G.ui.quiet()
func rumour_to(a: Angler) -> void: var h := rumour(a.spot, seen.size()); if h != "": a.say(h, 5.0)
## Some are only watched: an eel under the ice, after dark. Whoever sits there and sees it has met it.
func _watch(dt: float) -> void:
	if of.is_empty(): return
	_rare -= dt; if _rare > 0.0: return
	_rare = randf_range(50.0, 110.0); var a: Angler = of.values().pick_random(); if not a.act in ["ready", "wait", "down"]: return
	var l := Fish.KINDS.keys().filter(func(k: String) -> bool: return Fish.KINDS[k].has("watch") and (Fish.KINDS[k]["in"] as Array).any(func(w: String) -> bool: return w in a.spot.live) and Fish.likes(k, _hour(), _sky())); if l.is_empty(): return
	var k: String = l.pick_random(); view.passes(a, k); G.turn(a.p, func() -> void: a.say("%s goes by under you. %s" % [Friends._cap(Fish.a(k)), Fish.KINDS[k].watch], 8.0)); if not seen.has(k): seen[k] = {"by": a.p.kname, "day": G.days.n, "n": 0, "cm": 0.0, "cm_by": a.p.kname, "art": 2}; G.main.save_game()

# ---------------------------------------------------------------- somebody new
func met(a: Angler) -> void:
	var p := a.p; var k := a.kind; a.new = not seen.has(k); if a.new: seen[k] = {"by": p.kname, "day": G.days.n, "n": 0, "cm": 0.0, "cm_by": p.kname, "art": 0}
	var q: Dictionary = seen[k]; a.big = not a.new and a.cm > float(q.cm); q.n = int(q.n) + 1; if a.cm > float(q.cm): q.cm = snappedf(a.cm, 0.1); q.cm_by = p.kname
	q.art = maxi(int(q.art), a.art); _wait.erase(k); casts += 1; p.cheer = 0.0; p.giggle = 0.0
	G.days.about("fish", k, 1.0, p)
	for l: Dictionary in [G.days.log, G.days.mine(p)] if G.main.state == "play" else []:
		if a.cm > float(l.get("fish_cm", 0.0)): l.fish_cm = snappedf(a.cm, 0.1); l.fish_top = k
		if a.new: l.fish_new = l.get("fish_new", []) + [k]
	G.main.task("fish"); G.sfx.ui("win" if a.new else "done", -6.0, 1.0 if a.new else 1.1); G.pad.buzz(0.3, 0.3, 0.2, p); if a.new or a.art == 2: G.fx.sparkle(p.position + Vector3.UP * 0.9 + a.fwd() * 0.3, 18)
	for n: Npc in G.main.npcs: if n.mode == "free" and not n.in_fight and n.position.distance_to(p.position) < 9.0: n.cheer = 1.6
	for w: String in Fish.KINDS[k]["in"]: if w in a.spot.live and not w in full and Fish.living(w).all(func(x: String) -> bool: return seen.has(x)): full.append(w); G.ui.banner("%s has no strangers left" % Fish.WATER[w], "All %d of them have looked at you, and you at them." % Fish.living(w).size(), 7.0); G.goods.pay("goodday")
	view.card(a); G.main.save_game()
## Gone with the crumb. How large it was is only a guess, and an honest one: from how hard it pulled, give or take.
func got_away(a: Angler, f: LineSim.Fighter, how: String) -> void:
	if a.fight < 0.5 or f.kg < 0.05: return
	gone.append({"cm": snappedf(f.cm * randf_range(0.85, 1.25), 1.0), "by": a.p.kname, "day": G.days.n, "how": how, "secs": roundi(a.fight)}); gone.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.cm > y.cm); gone.resize(mini(gone.size(), 5)); G.main.save_game()
## "" if it may come home for dinner. Otherwise why not.
func may_keep(k: String, cm: float) -> String:
	var q := Fish.of(k); if q.get("made", false): return "Nobody would eat somebody like that."
	if Tackle.BACK.has(k): return Tackle.BACK[k]
	if not Tackle.KEEP.has(k): return "This one always goes home."
	if cm < Tackle.KEEP[k]: return "Under %d cm they still have growing to do." % Tackle.KEEP[k]
	if Tackle.A_DAY.has(k) and G.larder.of(k).filter(func(f: Dictionary) -> bool: return f.day == G.days.n).size() >= Tackle.A_DAY[k]: return "Three a day is enough."
	return "" if G.larder.room() > 0 else "The box is full. We only take what we eat."

# ---------------------------------------------------------------- Otis knows
## One thing at a time, when it is needed, and each of you hears it once.
const LESSONS := {"drill": "Thirty centimetres of ice. Turn it slowly. It bites by itself.", "skim": "Now the slush. Nothing sinks through porridge.", "sink": "Let it all the way down. You'll see when it lies on the bottom. The tip goes quiet.", "stop": "There's plenty of water under us. Four metres, about.", "bottom": "There. Now up again a hand or two. It's warmest down there, so that's where most of them are.",
	"jig": "Lift it a little, let it drop. And then wait. They nearly always take it while it waits.", "nibble": "Somebody is tasting. Don't move.", "strike": "Now! Up with the tip!", "early": "Too soon. It only had a taste. Hold still, and it may come back.", "late": "It has spat it out again. Next time a little sooner.", "eaten": "I think your hook is bare. Bring it up and put something new on.", "nobody": "Nobody here for that, I think. Another depth. Or another crumb.",
	"weak": "It isn't hooked very well. Keep the line tight, all the way.", "runs": "Let it run. The reel gives line by itself. That's what the drag is for.", "slack": "Wind! On a loose line the hook falls out.", "pump": "Too heavy to wind? Lift the rod. Then wind while you let it down again.", "edge": "The line rubs on the ice. Rod down, tip into the water.", "tight": "That's nearly all the line can hold. Loosen the drag a click.",
	"land": "There's its nose. Wet your hands first, or you rub its skin off.", "wet": "No barb, so the hook slips out. Ten seconds up here are fine for it. Much longer is not.", "home": "Just hold it in the water. It goes when it's ready.", "keep": "Quick and kind, and straight onto ice. And only as many as we'll eat.", "broke": "That was the line. It happens to everybody. Wet the new knot before you pull it tight.", "off": "Gone. Now it has something to tell the others.", "tie": "",
	"throw": "Look where it should go. The rod goes back, comes over, and you let go as it passes your ear.", "cast_early": "That went up like a lark. Let go a little later.", "cast_late": "Slap. Let go a little sooner.", "count": "It sinks about half a metre a second. Count, and you know how deep it is.", "move": "Now wind, not too fast, and stop now and then. They take it when it stops.", "float": "Watch the float. A nod is only a nod. When it goes and stays gone, strike.", "lead": "Take up the slack until the tip bends a little. Then watch the tip.",
	"snag": "You've hooked a stone. Jerk it loose, this way and that.", "leap": "It jumps! Rod down, and tight again as soon as it lands.", "side": "Lay the rod to the side. A fish goes where its head is pulled.", "net": "Bring it over the net, head first. Never run after it with the net."}
const TWICE := ["early", "late", "slack", "eaten", "nobody", "cast_early", "cast_late"]
func teach(a: Angler, id: String, again_ := false) -> void:
	if not a.real and not id in ["drill", "skim", "keep"]: return
	var k := str(a.p.peg); if not learned.has(k): learned[k] = {}
	var n := int(learned[k].get(id, 0)); if LESSONS[id] == "" or n >= (3 if again_ else (2 if id in TWICE else 1)) or _hint.get(k, -9.0) > a.took - (1.2 if id in ["strike", "slack", "runs", "leap"] else 2.6) and _hint.get(k, -9.0) <= a.took: return
	learned[k][id] = n + 1; _hint[k] = a.took; var o := G.friends.npc("Otis"); if o.position.distance_to(a.p.position) < 7.0 and _mentor(o): o.say(LESSONS[id], Friends.stay(LESSONS[id])); o.look_at_p = a.p.position + Vector3.UP
	else: G.ui.toast(LESSONS[id], 3.0, id in ["strike", "slack", "runs", "nibble", "edge"])
func _mentor(o: Npc) -> bool: return o.mode == "free" and not o.in_fight and G.friends.who != o and o.stun <= 0.0 and o.rascal <= 0.0
## He likes sitting by the water anyway. While somebody is learning he comes over and stands beside them.
func _otis(_dt: float) -> void:
	if of.is_empty() or G.fight.state != "off" or G.friends.eve.on(): return
	var o := G.friends.npc("Otis"); if not _mentor(o) or G.friends.wants("Otis") != "" or G.friends.wants("Juniper") == "ask": return
	var pupil := of.values().any(func(a: Angler) -> bool: return a.real and a.spot.down and (learned.get(str(a.p.peg), {}) as Dictionary).size() < 12); if pupil: o.act = "post"; o.seat = -1; o.goal = round_(24.0, 2.35); o.act_t = maxf(o.act_t, 6.0)

# ---------------------------------------------------------------- pictures of it
## Everybody with a fish in the air or in their mittens, for Snap.everybody. Whoever takes their own picture is in it, too.
func subjects(but: Player) -> Array:
	var o := []; for a: Angler in of.values():
		var b := view.body(a); if b and b.visible and a.act in ["leap", "up", "hold"]: o.append(["fish", Fish.a(a.kind), b.global_position, maxf(0.20, b.long * 0.62), b])
		if a.p == but and posing(but): o.append(["player", but.kname if but.kname != "You" else "you", but.position + Vector3.UP * 0.62, 0.8, but])
	return o
## With both hands full of fish the camera stands on the ice in front of you, and takes the picture by itself.
func posing(p: Player) -> bool: return of.has(p) and of[p].act == "hold" and G.snap.up(p)
func stand(p: Player) -> Transform3D: return view.stand(of[p])
func shoot(p: Player, dt: float) -> void: view.shoot(of[p], dt)

# ---------------------------------------------------------------- remembering
## One line for the diary, about what really came up that day.
static func page(log: Dictionary) -> String:
	var all := 0; for k: String in log.fish: all += roundi(log.fish[k])
	var top: String = log.get("fish_top", ""); var cm: float = log.get("fish_cm", 0.0); var l: Array = (log.get("fish_new", []) as Array).filter(func(k: String) -> bool: return Fish.KINDS.has(k)); var us: bool = log.get("us", false)
	var s := "Held up %s, %s long." % [Fish.a(top), Fish.long(cm)] if all < 2 else "%s up %s fish. The biggest was %s, %s." % ["We held" if us else "Held", Friends._count(all), Fish.a(top), Fish.long(cm)]
	if l.size() > 1 or l.size() == 1 and all > 1: s += " Met %s for the first time." % (Fish.a(l[0]) if l.size() == 1 else ("%s and %s" % [Fish.a(l[0]), Fish.a(l[1])] if l.size() == 2 else "%s of them" % Friends._count(l.size())))
	return s
func dump() -> Dictionary: return {"seen": seen, "casts": casts, "told": told, "full": full, "gone": gone, "wait": _wait, "calm": calm, "gauge": gauge, "sets": sets, "learned": learned, "holes": _holes, "day": _day}
func restore(d: Dictionary) -> void:
	clear(); seen = {}; var s: Dictionary = d.get("seen", {}); for k: String in s:
		var q: Dictionary = s[k]; seen[k] = q.merged({"by": "You", "day": 1, "n": 1, "cm": 0.0, "cm_by": "You", "art": 0}); seen[k].art = clampi(int(seen[k].art), 0, 2)
	casts = int(d.get("casts", 0)); told = bool(d.get("told", false)); full = (d.get("full", []) as Array).duplicate(); gone = (d.get("gone", []) as Array).filter(func(q: Dictionary) -> bool: return q.has("cm")); _wait = (d.get("wait", {}) as Dictionary).duplicate(); _last = {}; _hint = {}
	calm = (d.get("calm", {}) as Dictionary).duplicate(); gauge = (d.get("gauge", {}) as Dictionary).duplicate(); sets = (d.get("sets", {}) as Dictionary).duplicate(); learned = (d.get("learned", {}) as Dictionary).duplicate(true); _holes = (d.get("holes", {}) as Dictionary).duplicate(); _day = int(d.get("day", 0)); _tell_ice()
