class_name HarbourPlay
extends Node3D
## What you can sit on, swing on, slide down and look through in the harbour town: benches, two swings, the seesaw, the slide, three telescopes.
## One press gets you on, the same button that stands you up anywhere gets you off. The swing and the seesaw want the stick: any way will do.
## Alone everything works; two on the seesaw work better. It sits in the Place as things.play; while somebody is on something, Player.control asks hands().

const ROPE := 1.98; const TILT := 0.31; const SWAY := 0.95; const CLIMB := 1.5; const DOWN := 1.35; const ZOOM := 12.0      # metres; how far the seesaw goes; how far a swing goes; seconds; degrees
const CHUTE := [Vector3(0, 1.60, 0.20), Vector3(0, 1.56, 0.58), Vector3(0, 1.30, 0.95), Vector3(0, 0.75, 1.65), Vector3(0, 0.34, 2.25), Vector3(0, 0.20, 2.75), Vector3(0, 0.0, 3.25)]
static var me: HarbourPlay
var pl: Place; var live: HarbourLive; var of := {}      # player -> {what, i, t}
var swing := [[0.0, 0.0], [0.0, 0.0]]; var saw := [0.27, 0.0]; var _frame: Transform3D; var _foot: Transform3D; var _chute: Transform3D; var _glass: Array = []; var _bench: Array = []; var _held := {}

static func begin(place: Place) -> void: var h := HarbourPlay.new(); h.name = "Play"; h.pl = place; h.live = place.things.get("live"); h.top_level = true; place.things.play = h; place.add_child(h)
func _enter_tree() -> void: me = self
func _exit_tree() -> void:
	for p: Variant in of.keys(): if is_instance_valid(p): _off(p)
	if me == self: me = null
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; process_priority = 20      # after the player's own camera, so that a telescope has the last word
	var at := func(n: String) -> Array: return Harbour.THINGS.filter(func(q: Array) -> bool: return q[0] == n).map(func(q: Array) -> Transform3D: return Harbour.thing(q))
	_frame = at.call("swingframe")[0]; _foot = at.call("seesawfoot")[0]; _chute = at.call("slide")[0]; _glass = at.call("telescope"); _bench = at.call("bench")
static func on(p: Player) -> bool: return me != null and me.of.has(p)

# ---------------------------------------------------------------- getting on
func _taken(what: String, i: int) -> bool: return of.values().any(func(q: Dictionary) -> bool: return q.what == what and q.i == i)
func _by(p: Player, at: Vector3, near: float) -> bool: return G.flat(p.position - pl.O - at).length() < near and absf(p.position.y - at.y) < 1.2
static func offer(place: Place, p: Player) -> Array:
	var h: HarbourPlay = place.things.get("play"); if h == null: return []
	if h.of.has(p): return ["jump", {"swing": "Jump off", "seesaw": "Hop off", "glass": "Let go"}[h.of[p].what], Callable()] if h.of[p].what != "slide" and h.of[p].t > 0.8 else []
	if p.mode != "free" or p.in_fight: return []
	for i in 2: if h._by(p, h._frame * Vector3([-0.75, 0.75][i], 0, 0.35), 1.0) and not h._taken("swing", i): return ["interact", "Swing", h.take.bind(p, "swing", i)]
	for i in 2: if h._by(p, h._foot * Vector3([-1.45, 1.45][i], 0, 0), 1.0) and not h._taken("seesaw", i): return ["interact", "Sit on the seesaw", h.take.bind(p, "seesaw", i)]
	if h._by(p, h._chute * Vector3(0, 0, -1.5), 0.9) and not h._taken("slide", 0): return ["interact", "Climb up and slide", h.take.bind(p, "slide", 0)]
	for i in h._glass.size(): if h._by(p, h._glass[i] * Vector3(0, 0, -0.65), 0.75) and not h._taken("glass", i): return ["interact", "Look through the telescope", h.take.bind(p, "glass", i)]
	for t: Transform3D in h._bench: # two to a bench
		if G.flat(p.position - pl_at(place, t.origin)).length() > 1.35: continue
		var l := [-0.40, 0.40]; l.sort_custom(func(a: float, b: float) -> bool: return G.flat(p.position - pl_at(place, t * Vector3(a, 0, 0))).length() < G.flat(p.position - pl_at(place, t * Vector3(b, 0, 0))).length())
		for x: float in l: var s := pl_at(place, t * Vector3(x, 0, 0.10)); if not G.players.any(func(o: Player) -> bool: return o != p and o.mode == "sit" and o.position.distance_to(s) < 0.5): return ["interact", "Sit down", func() -> void: p.sit_at(s, t.basis.z)]
	return []
static func pl_at(place: Place, v: Vector3) -> Vector3: return place.O + v
func take(p: Player, what: String, i: int) -> void:
	of[p] = {"what": what, "i": i, "t": 0.0, "low": false, "yaw": 0.0, "was": null}; p.vel = Vector3.ZERO; p.charge = -1.0; var q: Dictionary = of[p]
	match what:
		"swing": p.mode = "sit"; p.cozy = 0.0; p.yaw = G.yaw_of(_frame.basis.z); swing[i][1] += 0.35; _hold("swing", i)
		"seesaw": p.mode = "sit"; p.cozy = 0.0; p.yaw = G.yaw_of(_foot.basis.x * (1.0 if i == 0 else -1.0)); _hold("seesaw", 0)
		"slide": p.mode = "climb"; p.yaw = G.yaw_of(_chute.basis.z); p.act_out("reach_up")
		"glass": p.mode = "peer"; p.yaw = G.yaw_of(_glass[i].basis.z); q.yaw = p.yaw; p.cam_yaw = p.yaw; p.cam_pitch = 0.0; q.was = p.cam.attributes; p.cam.attributes = null; q.look = Vector2(p.yaw, 0.0); p.act_out("peek")
	G.sfx.play("board0", p.position, -10.0, 1.1)
func _hold(n: String, i: int) -> MeshInstance3D:
	var k := "%s%d" % [n, i]; if not _held.has(k) and live and live.of.has(n): _held[k] = live.take(n, i)
	return _held.get(k)
func _let(n: String, i: int) -> void: var k := "%s%d" % [n, i]; if _held.has(k): live.give_back(_held[k]); _held.erase(k)

# ---------------------------------------------------------------- what the stick does
func hands(p: Player, dt: float, mv: Vector2) -> void:
	var q: Dictionary = of[p]; var go := clampf(mv.length(), 0.0, 1.0) if mv.length() > 0.25 else 0.0; if go > 0.0: p.idle = 0.0
	match q.what:
		"swing": # with the swing, never against it: whichever way you push, it helps
			var s: Array = swing[q.i]; var high := acos(clampf(cos(s[0]) - s[1] * s[1] * ROPE / (2.0 * 9.8), -1.0, 1.0)); if high < SWAY * maxf(go, 0.16): s[1] += (1.0 if s[1] >= 0.0 else -1.0) * (0.35 + 1.5 * go) * dt
		"seesaw": # a kick when your end is down
			var side := -1.0 if q.i == 0 else 1.0; var low: bool = saw[0] * side < -TILT * 0.72; if low and go > 0.0 and absf(saw[1]) < 0.4: saw[1] = side * 1.55; G.sfx.play("step%d" % (randi() % 5), p.position, -8.0); G.pad.tick(p)
	if q.what != "slide" and q.t > 0.8 and (p.hit("jump") or q.what == "glass" and go > 0.5): _jump(p)
## Off. From a swing that is going forward you fly a little, and land on sand.
func _jump(p: Player) -> void:
	var q: Dictionary = of[p]; var s := 0.0; if q.what == "swing": s = swing[q.i][1] * ROPE * cos(swing[q.i][0])
	_off(p); if s > 1.2: p.vel = _frame.basis.z * minf(s, 4.0) * 0.8; p.vy = 2.0 + s * 0.35; p.grounded = false; p.giggle = 1.5; G.sfx.play("hehe%d" % (randi() % 3), p.position, -6.0, 1.0 / p.size)
func _off(p: Player) -> void:
	var q: Dictionary = of[p]; of.erase(p); if q.what == "glass" and is_instance_valid(p.cam): p.cam.attributes = q.was
	if p.mode not in ["sit", "climb", "peer"] or not Places.there(p): return
	p.mode = "free"; p.vy = 0.0; p.grounded = true
	if q.what == "seesaw": var s := _foot * Vector3(-1.45 if q.i == 0 else 1.45, 0, 0.75); p.position = pl.O + s      # to the side: the plank is still moving
	var at := G.world.push_out(p.position, 0.27); var y := G.world.ground(at.x, at.z); p.position = Vector3(at.x, maxf(at.y, y) if q.what == "swing" else y, at.z); p.grounded = p.position.y < y + 0.1; p._sqv += 3.0; p.reset_physics_interpolation()

# ---------------------------------------------------------------- every step
func _physics_process(dt: float) -> void:
	for p: Variant in of.keys(): # whoever went home, to bed or switched off
		if not is_instance_valid(p) or not p in G.players: of.erase(p)
		elif not Places.there(p) or (p as Player).in_fight or (p as Player).mode not in ["sit", "climb", "peer"]: _off(p)
	for i in 2:
		var s: Array = swing[i]; var busy := _taken("swing", i); if not busy and not _held.has("swing%d" % i): continue
		var was: float = s[1]; s[1] += (-9.8 / ROPE * sin(s[0]) - s[1] * (0.05 if busy else 0.95)) * dt; s[0] = clampf(s[0] + s[1] * dt, -1.15, 1.15); var m := _hold("swing", i); if m: m.transform = (live._rest[m] as Transform3D) * Transform3D(Basis(Vector3.RIGHT, -s[0]), Vector3.ZERO)
		if was * s[1] < 0.0 and absf(s[0]) > 0.16: G.sfx.play("creak", pl.O + Harbour.at(45.5, 19.9, 2.2), -17.0 + 9.0 * minf(absf(s[0]), 1.0), randf_range(0.92, 1.08))      # the rope, each time it turns round
		if not busy and absf(s[0]) < 0.03 and absf(s[1]) < 0.05: _let("swing", i); s[0] = 0.0; s[1] = 0.0
	var load_ := float(_taken("seesaw", 0)) - float(_taken("seesaw", 1)); if load_ != 0.0 or _held.has("seesaw0"): # the heavier end goes down; two of you are in balance, until somebody kicks
		saw[1] += (load_ * 2.6 - saw[1] * 0.35) * dt; saw[0] += saw[1] * dt; if absf(saw[0]) > TILT: saw[0] = clampf(saw[0], -TILT, TILT); if absf(saw[1]) > 0.5: G.sfx.play("knock", pl.O + _foot.origin, -9.0, randf_range(0.92, 1.05))
		if absf(saw[0]) >= TILT: saw[1] = 0.0
		var m := _hold("seesaw", 0); if m: m.transform = (live._rest[m] as Transform3D) * Transform3D(Basis(Vector3.BACK, saw[0]), Vector3.ZERO)
	for p: Player in of.keys():
		var q: Dictionary = of[p]; q.t += dt; p.vel = Vector3.ZERO
		match q.what:
			"swing": var a: float = swing[q.i][0]; p.position = pl.O + _frame * Vector3([-0.75, 0.75][q.i], 2.52 - ROPE * cos(a) - 0.36, ROPE * sin(a)); if absf(swing[q.i][1]) > 1.9 and absf(a) < 0.05 and randf() < 0.25: p.giggle = 1.2
			"seesaw": var x: float = [-1.45, 1.45][q.i]; p.position = pl.O + _foot * Vector3(x * cos(saw[0]), 0.56 + x * sin(saw[0]) - 0.28, 0.0)
			"slide": _slide(p, q)
func _slide(p: Player, q: Dictionary) -> void:
	if q.t < CLIMB: var u := smoothstep(0.0, 1.0, q.t / CLIMB); p.position = pl.O + _chute * Vector3(0, 0.12 + 1.48 * u, lerpf(-1.30, -0.35, u)); return
	if p.mode != "sit": p.mode = "sit"; p.cozy = 0.0; p.giggle = 1.6; G.sfx.play("whoosh", p.position, -8.0, randf_range(0.95, 1.08)); G.sfx.play("hehe%d" % (randi() % 3), p.position, -5.0, 1.0 / p.size)
	var w := clampf((q.t - CLIMB) / DOWN, 0.0, 1.0); w = w * w * (1.6 - 0.6 * w) * (CHUTE.size() - 1); var k := mini(int(w), CHUTE.size() - 2); p.position = pl.O + _chute * ((CHUTE[k] as Vector3).lerp(CHUTE[k + 1], w - k) + Vector3(0, -0.10 * (1.0 - w / (CHUTE.size() - 1)), 0))
	if q.t >= CLIMB + DOWN: _off(p); p.cheer = 1.0; G.sfx.play("step2", p.position, -3.0, 0.8); G.pad.buzz(0.25, 0.2, 0.1, p)
func _process(_dt: float) -> void: # an eye at the far end of the telescope
	for p: Player in of.keys():
		var q: Dictionary = of[p]; if q.what != "glass": continue
		var t: Transform3D = _glass[q.i]; var was: Vector2 = q.look; var now := Vector2(was.x + wrapf(p.cam_yaw - was.x, -PI, PI) * 0.22, was.y + (p.cam_pitch - was.y) * 0.22); now = Vector2(q.yaw + clampf(wrapf(now.x - q.yaw, -PI, PI), -1.1, 1.1), clampf(now.y, -0.5, 0.35)); q.look = now; p.cam_yaw = now.x; p.cam_pitch = now.y; p.yaw = now.x      # what is a flick of the stick elsewhere is a long way in here
		p.cam.fov = ZOOM; p.cam.global_transform = Transform3D(Basis(Vector3.UP, now.x) * Basis(Vector3.RIGHT, now.y), pl.O + t * Vector3(0, 1.34, 0.0) + Basis(Vector3.UP, now.x) * Vector3(0, 0, -0.75))
