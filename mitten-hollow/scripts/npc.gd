class_name Npc
extends Kid
## Friends with their own afternoon plans - and, when the bell rings, rivals with a decent arm.

var act := "idle"; var act_t := 0.0; var goal := Vector3.ZERO; var seat := -1
var hello := 0.0; var stuck := 0.0; var _last := Vector3.ZERO; var _side := 1.0
var foe: Kid; var prey: Player; var burst := 0; var rascal := 0.0; var cover: Dictionary = {}; var _dodge := 0.0; var _dodge_dir := Vector3.ZERO; var _seen := {}
var lines: Array = []; var _hailed := false      # said hello today
var skate_a := 0.0

# error (m), hide min, hide max, windup, dodge chance, throws per peek
const LV := [[0.92, 1.7, 3.1, 0.98, 0.10, 1], [0.62, 1.2, 2.6, 0.78, 0.25, 2], [0.54, 0.9, 2.1, 0.60, 0.42, 3]]
const ALLY := [0.60, 1.1, 2.5, 0.70, 0.35, 2]
## Everybody fights like themselves. Times the numbers above: error, hiding, wind-up; then extra dodge, extra throws, how often they
## run for what lands in the middle, and how often they catch.
const STYLE := {"Juniper": [0.80, 1.0, 0.95, 0.0, 0, 0.35, 0.22], "Bram": [1.0, 0.85, 1.25, -0.15, 0, 0.75, 0.10], "Wren": [0.62, 1.55, 1.10, 0.05, -1, 0.10, 0.12], "Otis": [1.15, 1.10, 1.0, 0.30, 0, 0.25, 0.30], "Pip": [1.25, 0.55, 0.80, 0.12, 1, 0.90, 0.06]}
var _mark := Vector3.INF
func _style() -> Array: return STYLE.get(kname, STYLE.Juniper)
## How this friend fights today: their own way, and a little harder when their side is behind.
func _level() -> Array:
	var lv: Array = (ALLY if team == 0 and not G.fight.even else LV[G.cfg.difficulty]).duplicate(); var st := _style(); var h := G.fight.behind(); var k := 1.0 if h < 0 else (0.58 if h == team else 1.6)
	lv[0] *= st[0] * k; lv[1] *= st[1] * lerpf(1.0, k, 0.6); lv[2] *= st[1] * lerpf(1.0, k, 0.6); lv[3] *= st[2]; lv[4] = clampf(lv[4] + st[3], 0.0, 0.8); lv[5] = maxi(1, lv[5] + st[4]); return lv
const SPOTS := [Vector2(-4, 6), Vector2(5, 6), Vector2(9, 1), Vector2(-6, -1), Vector2(5.5, -5.5), Vector2(-12, 5), Vector2(1, 14.0), Vector2(11, 9.5), Vector2(-18, 0), Vector2(16, -1), Vector2(-11, -10), Vector2(2, -13.5)]

func say(t: String, d := 3.0) -> void: G.ui.say(self, t, d)
func pick(a: Array) -> Variant: return a[randi() % a.size()] if a else null     # empty when every friend is busy

func think(dt: float) -> void:
	wish = Vector3.ZERO; run = false; crouch = false; face = NAN; look_at_p = Vector3.INF
	act_t -= dt; hello = maxf(0.0, hello - dt)
	if in_fight: _fight(dt); return
	if mode == "sled": return      # a passenger
	if stun > 0.0 or plop > 0.0: return
	if rascal > 0.0: _tease(dt); return
	var fr := G.friends; var pl := fr.talker if fr.who == self and fr.talker else G.player
	if fr.who == self: act_t += dt; charge = -1.0; look_at_p = pl.position + Vector3.UP * pl.size; face = G.yaw_of(pl.position - position); return      # all yours
	if fr._show > 0 and kname == "Wren": face = G.yaw_of(G.world.bell.position - position); look_at_p = G.world.bell.position; return
	if mode == "free" and pl.mode != "sled" and (fr.near.has(self) or fr.ready(self) and position.distance_to(pl.position) < 3.4): act_t += dt; charge = -1.0; face = G.yaw_of(pl.position - position); _greet(); return      # stops to hear you out
	if G.fight.fan == self: # four a side leaves one over: a front row seat by the bell
		if _go(goal, 0.6, true): face = -PI / 2; look_at_p = Vector3(World.ARENA.x, 1.0, World.ARENA.y)
		return
	match act:
		"post" when seat < 0:
			if mode == "angel": pass
			elif _go(goal, 0.6, position.distance_to(goal) > 6.0 and kname in ["Pip", "Wren"]):
				if fr.wants(kname) == "sky": lie_down()
				elif position.distance_to(pl.position) < 14.0: face = G.yaw_of(pl.position - position); if hello <= 0.0 and randf() < dt * 0.3: wave = 1.2
		"practice":
			if _go(goal, 0.6):
				face = G.yaw_of(G.world.bell.position - position); look_at_p = G.world.bell.position
				if charge < 0.0:
					if randf() < dt * 0.45: charge = 0.0
				else:
					charge = minf(1.0, charge + dt / 0.9)
					if charge >= 1.0: fr.lob(self, Vector3.ZERO if fr.finished(kname) and randf() < 0.35 else Vector3([-0.8, 0.8].pick_random(), randf_range(0.7, 1.4) * [-1, 1].pick_random(), randf_range(-1.2, 1.2)))
		"fire", "post":
			if mode != "sit":
				if _go(goal, 0.75):
					mode = "sit"; position = Vector3(goal.x, G.world.ground(goal.x, goal.z) + 0.02, goal.z); vel = Vector3.ZERO; yaw = G.yaw_of(-goal); face = NAN
					if randf() < 0.5: mug = 18.0
			else:
				look_at_p = Vector3(0, 0.8, 0)
				if randf() < dt * 0.05: G.fx.emit(Fx.NOTE, head.global_position + Vector3(0.2, 0.3, 0), Vector3(0.1, 0.4, 0), 1.8, 0.16, 0, 0.4, 0, Color(1, 0.85, 0.5)); G.sfx.play("hum", position, -14.0, randf_range(0.9, 1.15))
		"skate":
			skate_a += dt * 0.42 * _side
			var c := Vector3(-36 + cos(skate_a) * 7.0, 0, 2 + sin(skate_a) * 5.0)
			_go(c, 0.3, position.distance_to(c) > 9.0)
		"angel":
			if mode == "free" and act_t > 1.0: lie_down()
		"cocoa":
			if _go(goal, 0.7): face = G.yaw_of(-position); if mug <= 0.0 and act_t > 6.0: mug = 14.0
		"chat":
			if foe and _go(foe.position + G.flat(position - foe.position).normalized() * 1.2, 0.6): face = G.yaw_of(foe.position - position); if randf() < dt * 0.25: _small_talk()
		_: if _go(goal, 0.8): if randf() < dt * 0.15: wave = 1.2
	if act_t <= 0.0: _new_plan()
	_greet()

func _new_plan() -> void:
	if mode == "angel": get_up()
	if mode == "sit": mode = "free"; position += G.flat(position).normalized() * 0.15; _sqv += 3.0
	seat = -1; charge = -1.0; if G.friends.plan(self): return
	var r := randf()
	if r < 0.30:
		var taken := []
		for k in G.kids: if k is Npc and k != self and k.act in ["fire", "post"]: taken.append(k.seat)
		var open := range(G.world.seats.size()).filter(func(i: int) -> bool: return not taken.has(i) and G.far(G.world.seats[i]) > 0.8)
		if not open.is_empty(): seat = pick(open); act = "fire"; goal = G.world.seats[seat]; act_t = randf_range(22, 45); return
	if r < 0.46: act = "skate"; act_t = randf_range(25, 45); _side = 1.0 if randf() < 0.5 else -1.0; skate_a = randf() * TAU; return
	if r < 0.56: act = "angel"; act_t = 6.5; return
	if r < 0.68: act = "cocoa"; var a := randf_range(-0.7, 0.7); goal = Vector3(World.COCOA.x, 0, World.COCOA.y) + Vector3(2.0 + a, 0, 1.6 - a); act_t = 22.0; return
	if r < 0.82: act = "chat"; foe = pick(G.kids.filter(func(k: Kid) -> bool: return k != self and k is Npc and k.mode == "free")); act_t = 12.0; if foe: return
	act = "stroll"; var s: Vector2 = pick(SPOTS); goal = Vector3(s.x + randf_range(-1, 1), 0, s.y + randf_range(-1, 1)); act_t = randf_range(9, 18)

func _small_talk() -> void:
	var r := randf()
	if r < 0.4: wave = 1.0
	elif r < 0.75: giggle = 1.6; foe.giggle = 1.2
	else: act_out("point", true)

func _greet() -> void:
	var d := G.player.position.distance_to(position)
	if d < 4.0 and G.main.state == "play" and G.friends.who == null:
		look_at_p = G.player.position + Vector3.UP
		if hello <= 0.0 and mode != "angel" and G.main._guide != 1:      # small talk waits for the first lesson
			hello = randf_range(35, 60); wave = 1.4
			var y := G.friends.hello(kname); if y == "": y = G.days.SAY[G.days.sky_of(G.days.n)][kname] if G.days.n > 1 and not _hailed else G.friends._chat(self)
			say(y, maxf(2.4 + y.length() * 0.03, Friends.stay(y))); Said.keep(kname, y); hail()
			G.sfx.play(pick(["hum", "hehe0"]), position, -8.0, look.pitch)

func hail() -> void: if not _hailed: _hailed = true; G.main.task("hello")

## Walk toward g; nudge sideways when something is in the way. True on arrival.
func _go(g: Vector3, near := 0.6, hurry := false) -> bool:
	var d := G.flat(g - position)
	if d.length() < near: stuck = 0.0; return true
	var dir := d.normalized()
	if position.distance_to(_last) < 0.012: stuck += 0.05
	else: stuck = maxf(0.0, stuck - 0.012)
	_last = position
	if stuck > 0.25: dir = dir.rotated(Vector3.UP, _side * 1.35)
	if stuck > 2.2: _side = -_side; stuck = 0.3
	# gentle look-ahead around the fire, trunks and huts
	for a: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5]:
		var t := dir.rotated(Vector3.UP, a * _side)
		var q := position + t * 0.8 + Vector3.UP * 0.4
		if G.world.touch(q, 0.28 * size).is_empty(): dir = t; break
	wish = dir * (1.0 if hurry else 0.72); run = hurry
	return false

func bonk(dir: Vector3, big := false) -> void:
	if mode == "sit" or mode == "angel": mode = "free"; seat = -1; act_t = 0.1
	super.bonk(dir, big); if mode == "sled": giggle = 1.5; return
	G.sfx.play(pick(["oof0", "oof1", "hehe0", "hehe1", "hehe2"]), position, -3.0, look.pitch)
	if not in_fight:
		rascal = randf_range(6.0, 10.0); burst = randi_range(2, 3); ammo = maxi(ammo, 2); act_t = 0.5
		if randf() < 0.75: say(pick(["Hey! Ha ha!", "Oh, it's ON!", "Right in the pom-pom!", "You'll pay for that!", "Bonked!", "Sneaky!", "Brrr! Down my collar!", "Nice shot!"]), 2.2)

func _tease(dt: float) -> void:
	rascal -= dt
	var pl := prey if prey else G.player; var d := G.flat(pl.position - position); var dist := d.length()
	face = G.yaw_of(d); look_at_p = pl.chest()
	if ammo <= 0: start_pack(); return
	if dist > 11.0: _go(pl.position, 9.0, true); face = NAN; return
	if dist < 4.0: wish = -d.normalized() * 0.8
	if burst <= 0 or not pl.mode in ["free", "roll"]: rascal = 0.0; act_t = 0.1; cheer = 1.0; return
	if pack_t < 0.0 and charge < 0.0 and randf() < dt * 1.6: charge = 0.0
	if charge >= 0.0:
		charge = minf(1.0, charge + dt / 0.9)
		if charge >= 1.0: burst -= 1; _lob(pl, 0.75, 12.5)

func _lob(t: Kid, err: float, sp: float) -> void: _lob_at(t.chest(), t.vel, err, sp)
func _lob_at(aim: Vector3, going: Vector3, err: float, sp: float) -> void:
	var from := hand()
	var tof := G.flat(aim - from).length() / (sp * 0.93)
	aim += G.flat(going) * tof * 0.75 + Vector3(randfn(0, err), randfn(0, err * 0.45), randfn(0, err))
	var v := Balls.solve(from, aim, sp)
	throw_at(v if v != Vector3.ZERO else (aim - from).normalized() * sp + Vector3.UP * 3.0)

# ---------------------------------------------------------------- snowball fight
func enter_fight() -> void:
	if mode == "angel" or mode == "sit": mode = "free"
	act = "cover"; act_t = randf_range(0.1, 0.8); mug = 0.0; rascal = 0.0; _mark = Vector3.INF; _dodge = 0.0; ammo = 3; cover = {}; foe = null; charge = -1.0; _seen.clear()

func leave_fight() -> void: act = "stroll"; act_t = randf_range(2.0, 7.0); goal = position; cover = {}; charge = -1.0; crouch = false

func _fight(dt: float) -> void:
	if G.fight.state != "play": face = G.yaw_of(Vector3(World.ARENA.x, 0, World.ARENA.y) - position) if G.fight.state == "count" else NAN; charge = -1.0; return
	if plop > 0.0 or stun > 0.0: charge = -1.0; return
	if G.fight.kind == "waves": _defend(dt); return
	var lv := _level()
	# sidestep snowballs that are about to land on us
	_dodge -= dt
	if _dodge > 0.0: wish = _dodge_dir; run = true; return
	if not crouch:
		for b in G.balls.live:
			if b.team == team or _seen.has(b): continue
			var rel := chest() - b.p as Vector3; var tt := G.flat(rel).dot(G.flat(b.v)) / maxf(1.0, G.flat(b.v).length_squared())
			if tt > 0.05 and tt < 0.55 and G.flat(b.p + b.v * tt - chest()).length() < 0.55:
				_seen[b] = true
				if randf() < _style()[6] * [0.0, 0.7, 1.4][G.cfg.difficulty] and ammo < max_ammo() and G.fwd(yaw).dot(-G.flat(b.v).normalized()) > 0.3: reach_out(0.6); wish = Vector3.ZERO; return
				if randf() < lv[4]: _dodge = 0.32; _dodge_dir = G.flat(b.v).normalized().rotated(Vector3.UP, PI / 2 * (1 if randf() < 0.5 else -1)); charge = -1.0; act = "hide"; act_t = 0.7; return
	if _seen.size() > 40: _seen.clear()
	match act:
		"cover":
			if cover.is_empty() or not cover.ref.alive or cover.owner != self: cover = G.fight.claim_cover(self)
			if cover.is_empty(): act = "peek"; act_t = 0.4; return
			if _go(cover.pos, 0.45, true): act = "hide"; act_t = randf_range(lv[1], lv[2])
			elif act_t < -6.0: act = "hide"; act_t = 0.6
		"fetch": # something landed in the middle, and somebody has to have it
			if G.fight.drop.is_empty() or act_t < -7.0: act = "cover"; cover = {}; act_t = 0.0; return
			_go(G.fight.drop.p, 0.3, true)
		"hide":
			crouch = true
			foe = G.fight.pick_foe(self)
			if foe: face = G.yaw_of(foe.position - position)
			if ammo < lv[5] + 1: start_pack()
			if act_t <= 0.0 and not G.fight.drop.is_empty() and G.fight.drop.t > 1.5 and special == "" and randf() < _style()[5] * 0.6: act = "fetch"; act_t = 0.0; return
			if act_t <= 0.0 and ammo > 0 and pack_t < 0.0 and (foe or G.fight.kind == "guard"): act = "peek"; burst = mini(ammo, randi_range(1, lv[5])); act_t = 0.12; _mark = G.fight.mark(self)
		"peek":
			if foe == null or foe.plop > 0.0: foe = G.fight.pick_foe(self)
			if _mark != Vector3.INF and ammo > 0: _peek_at(dt, lv); return
			if foe == null or ammo <= 0: act = "hide"; act_t = 0.5; charge = -1.0; return
			var d := G.flat(foe.position - position); face = G.yaw_of(d); look_at_p = foe.chest()
			wish = Basis(Vector3.UP, yaw) * Vector3(sin(_t * 1.3) * 0.25, 0, -0.25 if d.length() > 13.0 else 0.0)
			if act_t <= 0.0:
				if charge < 0.0: charge = 0.0
				charge = minf(1.0, charge + dt / lv[3])
				if charge >= 1.0:
					var you := foe is Player      # at you they aim better and throw slower: something to see, to dodge, and to catch
					_lob(foe, lv[0] * (0.7 + d.length() / 22.0) * (0.55 if you else 1.0), clampf(d.length() * 1.05, 11.0, 15.0 if you else 19.0)); burst -= 1; act_t = randf_range(0.2, 0.5)
					if burst <= 0: act = "cover" if randf() < 0.35 else "hide"; act_t = randf_range(lv[1], lv[2]); if act == "cover": cover = {}

## A few throws at the other side's snowman, over everybody's heads.
func _peek_at(dt: float, lv: Array) -> void:
	var d := G.flat(_mark - position); face = G.yaw_of(d); look_at_p = _mark; wish = Basis(Vector3.UP, yaw) * Vector3(sin(_t * 1.3) * 0.25, 0, -0.35 if d.length() > 16.0 else 0.0)
	if act_t > 0.0: return
	charge = minf(1.0, maxf(charge, 0.0) + dt / lv[3]); if charge < 1.0: return
	_lob_at(_mark, Vector3.ZERO, lv[0] * (0.35 + d.length() / 34.0), clampf(d.length() * 0.95, 11.0, 20.0)); burst -= 1; act_t = randf_range(0.2, 0.5)
	if burst <= 0: _mark = Vector3.INF; act = "cover" if randf() < 0.35 else "hide"; act_t = randf_range(lv[1], lv[2]); if act == "cover": cover = {}

## Side by side at the kettle, against anything with a carrot.
func _defend(dt: float) -> void:
	var w := G.fight.waves; var m := w.nearest_to(position); var i := G.fight.warm_team.find(self); var post := w.post(i)
	if m == null or m.position.distance_to(position) > 3.0: _go(post, 0.7, position.distance_to(post) > 3.0)
	if m == null:
		charge = -1.0; if ammo < 4: start_pack()
		return
	var lv: Array = LV[1]; var st := _style(); var d := G.flat(m.position - position); face = G.yaw_of(d); look_at_p = m.middle()
	if ammo <= 0: start_pack(); charge = -1.0; return
	if pack_t >= 0.0 or act_t > 0.0 or d.length() > 15.0: return
	charge = minf(1.0, maxf(charge, 0.0) + dt / (lv[3] * st[2] * 1.15)); if charge < 1.0: return
	_lob_at(m.middle(), m.going, 0.55 * st[0] * (0.7 + d.length() / 22.0), clampf(d.length() * 1.05, 11.0, 19.0)); act_t = randf_range(1.5, 2.8)      # they help. You are the one who saves the cocoa
