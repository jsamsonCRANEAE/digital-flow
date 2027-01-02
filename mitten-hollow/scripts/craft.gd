class_name Craft
extends Node3D
## What hands do in a kitchen, one movement at a time: peeling, chopping, stirring, turning something in hot butter. Everything here happens in the
## place's own directions: +z is where the cook stands, -z is away from them, y = 0 is what the thing stands on. Who does it, and when: cook.gd.
## One button and one stick. The button does the thing (keep it down, and it goes on by itself); the stick makes it nicer, and is never needed.

## Something to eat on its way from the crate to the plate.
class Item:
	var id := ""; var parts: Array[MeshInstance3D] = []; var mats: Array[ShaderMaterial] = []; var form := "whole"; var at := ""; var bit: Heat.Bit; var bits: Array = []; var fish := {}; var spin := 0.0; var on_top: Array[MeshInstance3D] = []; var dish: MeshInstance3D; var gone := false
	func tint(what: String, v: Variant) -> void: for m in mats: m.set_shader_parameter(what, v)
	func raw_() -> void: bit = Heat.Bit.new(maxf(1.0, Foods.FISH[Foods.kind(fish.get("kind", "white"))][1]))
	func look(flip := false) -> void:
		if bit: tint("done", bit.far()); tint("brown", Vector2(bit.brown[1], bit.brown[0]) if not flip else Vector2(bit.brown[0], bit.brown[1]))
	func drop() -> void:
		for n in parts + on_top + ([dish] if dish else []): if is_instance_valid(n): n.queue_free()
		parts.clear(); on_top.clear(); dish = null; gone = true
## A pan, a pot, a bowl, an oven dish: what stands there and what is in it.
class Vessel:
	var place := ""; var node: MeshInstance3D; var more: Array[Node3D] = []; var r := 0.12; var floor_ := 0.012; var level := 0.0; var col := Color("f4efe2"); var disc: MeshInstance3D; var disc_mat: ShaderMaterial; var swim: Array = []; var turn := 0.0; var pan: Heat.Pan; var broth: Heat.Broth; var up := 0.0; var lit := false; var mash: MeshInstance3D; var mash_mat: ShaderMaterial; var bob := 0.0; var pops := 0.0; var glow: MeshInstance3D; var home := Vector3.ZERO
	func drop() -> void:
		for n: Node3D in [node, disc, mash, glow] + more: if is_instance_valid(n): n.queue_free()
		for q: Dictionary in swim: if is_instance_valid(q.n): q.n.queue_free()
		swim.clear(); more.clear()

var _fly: Array = []             # whatever is in the air just now
var fireside := Vector3.ZERO      # how much the embers light up what is made just now
var fast := false                # putting a dish back together from a save: everything is at once where it belongs
var _t := 0.0

# ---------------------------------------------------------------- small helpers
## How loud each of them is in a kitchen: what goes on and on stays in the background.
const OWN := {"sizzle": -12.0, "bubble": -13.0, "stir": -9.0, "drop_in": -6.0, "turn": -7.0, "oven": -6.0, "munch": -7.0, "pinch": 0.0, "gong": -2.0}
## Plays a sound if the game has it, and the closest one it has if not.
static func hear(n: String, at: Vector3, db := 0.0, pitch := 1.0) -> void:
	var q: Array = {"chop": ["board1", 1.7, -6.0], "slice": ["scoop", 1.9, -10.0], "peel": ["scoop", 2.2, -8.0], "sizzle": ["crumble", 2.3, -18.0], "drop_in": ["crunch", 1.6, -8.0], "bubble": ["sip", 0.7, -16.0], "pour": ["sip", 0.9, -4.0], "stir": ["clink", 0.8, -18.0], "knead": ["pack", 0.75, -4.0], "pinch": ["scoop", 2.6, -14.0], "turn": ["whoof", 1.5, -8.0], "pan": ["clink", 0.55, -8.0], "plate": ["clink", 1.25, -6.0], "oven": ["door", 0.8, -10.0], "iron": ["clink", 0.42, -4.0], "wrap": ["crumble", 1.5, -8.0], "flakes": ["shimmer", 1.2, -10.0], "taste": ["sip", 1.0, -4.0], "munch": ["crunch", 1.2, -8.0], "gong": ["bell", 1.5, -2.0], "pop": ["click", 1.3, -18.0]}.get(n, ["click", 1.0, 0.0])
	if G.sfx == null: return
	if G.sfx.bank.has(n): G.sfx.play(n, at, db + OWN.get(n, -4.0), pitch)
	else: G.sfx.play(q[0], at, db + q[2], pitch * q[1] * randf_range(0.95, 1.05))
func put(key: String, make: Callable, mat: Material = null, s := Foods.S) -> MeshInstance3D:
	var n := Foods.put(key, make, s, mat); add_child(n); return n
func ware(k: String) -> MeshInstance3D: var n := Ware.put(k); add_child(n); return n
## From where it is to there, in a while. In an arc if it has to get out of something first.
func send(n: Node3D, to: Transform3D, secs: float, high := 0.0, wait := 0.0, then := Callable(), spin := 0.0) -> void:
	for i in range(_fly.size() - 1, -1, -1): if _fly[i].n == n: _fly.remove_at(i)
	if fast or secs <= 0.0:
		n.global_transform = to; n.reset_physics_interpolation(); if then.is_valid(): then.call()
		return
	_fly.append({"n": n, "a": n.global_transform, "b": to, "t": -wait, "s": secs, "h": high, "then": then, "spin": spin})
func flying(n: Node3D) -> bool: return _fly.any(func(q: Dictionary) -> bool: return q.n == n)
func _step_fly(dt: float) -> void:
	for i in range(_fly.size() - 1, -1, -1):
		var q: Dictionary = _fly[i]; if not is_instance_valid(q.n): _fly.remove_at(i); continue
		q.t += dt; if q.t < 0.0: continue
		var u := clampf(q.t / q.s, 0.0, 1.0); var k := u if q.h > 0.0 else smoothstep(0.0, 1.0, u); var a: Transform3D = q.a; var b: Transform3D = q.b
		var at: Vector3 = a.origin.lerp(b.origin, k) + Vector3.UP * (4.0 * u * (1.0 - u) * q.h); var bs := Basis(a.basis.get_rotation_quaternion().slerp(b.basis.get_rotation_quaternion(), k)) * Basis.from_scale(a.basis.get_scale().lerp(b.basis.get_scale(), k))
		if q.spin != 0.0: bs = bs * Basis(Vector3(1, 0.3, 0.2).normalized(), (1.0 - u) * q.spin)
		(q.n as Node3D).global_transform = Transform3D(bs, at)
		if u >= 1.0: _fly.remove_at(i); (q.n as Node3D).global_transform = b; if (q.then as Callable).is_valid(): q.then.call()
static func _rnd(i: int, k := 0) -> float: return fposmod(sin(i * 12.9898 + k * 78.233) * 43758.5453, 1.0)

func item(id: String, fish := {}) -> Item:
	var it := Item.new(); it.id = id; it.fish = fish; return it
func _part(it: Item, key: String, make: Callable, raw := Color.WHITE, done := 1.0) -> MeshInstance3D:
	var m := Foods.skin(raw, done); m.set_shader_parameter("fireside", fireside); var n := put(key, make, m); it.parts.append(n); it.mats.append(m); return n
func _clear(it: Item) -> void:
	for n in it.parts + it.on_top: if is_instance_valid(n): n.queue_free()
	it.parts.clear(); it.mats.clear(); it.on_top.clear()

# ---------------------------------------------------------------- what swims in a pot
func vessel(place: String, xf: Transform3D, fire: bool) -> Vessel:
	var v := Vessel.new(); v.place = place; var what: String = {"pan": "pan", "pot": "cauldron" if fire else "pot", "bowl": "bowl", "bowl2": "deep", "dish": "dish"}[place]; v.node = ware(what); v.node.global_transform = xf; v.node.reset_physics_interpolation()
	v.r = {"pan": 0.13, "pot": 0.235 if fire else 0.142, "bowl": 0.105, "bowl2": 0.07, "dish": 0.15}[place]; v.floor_ = {"pan": 0.009, "pot": 0.05 if fire else 0.02, "bowl": 0.018, "bowl2": 0.012, "dish": 0.014}[place]
	if place in ["pan", "pot"] and not fire: v.glow = ware("plate_hot"); v.home = xf.origin + Vector3.UP * 0.004
	if place == "pan": v.pan = Heat.Pan.new()
	elif place == "pot": v.broth = Heat.Broth.new()
	return v
func _surface(v: Vessel) -> void:
	if v.disc == null: v.disc_mat = Foods.skin(Color.WHITE, 0.0, false); v.disc = put("f_disc", Foods.form.bind("disc"), v.disc_mat)
	v.disc.visible = v.level > 0.001
## Something runs into it: how much higher, which colour, and how strongly that colour comes through.
func fill(v: Vessel, much: float, c: Color, strong := 0.5) -> void:
	var was := v.level; v.level = minf(v.level + much, 0.19 if v.r > 0.2 else {"pot": 0.125, "bowl": 0.05, "bowl2": 0.03, "pan": 0.016, "dish": 0.03}[v.place]); v.col = c if was < 0.002 else v.col.lerp(c, strong); _surface(v)
func float_(v: Vessel, n: MeshInstance3D, i: int, secs := 0.45, high := 0.10) -> void:
	var a := _rnd(i, 3) * TAU; var rad := v.r * 0.84 * sqrt(0.08 + 0.92 * _rnd(i, 5)); var q := {"n": n, "a": a, "r": rad, "b": _rnd(i, 7) * TAU, "in": fast, "tilt": Vector3(_rnd(i, 8) - 0.5, _rnd(i, 9) * 6.0, _rnd(i, 11) - 0.5) * (1.0 if v.level > 0.01 else 0.5), "lie": _rnd(i, 13) * 0.02}; v.swim.append(q)
	if not fast: send(n, _swim_at(v, q), secs, high, 0.05 * (i % 7), func() -> void: q["in"] = true; if v.pan and v.pan.t > 90.0: hear("sizzle", v.node.global_position, 4.0), 5.0)
func _swim_at(v: Vessel, q: Dictionary) -> Transform3D:
	var y: float = v.floor_ + 0.012 + q.lie if v.level < 0.012 else v.level + v.floor_ - 0.004 + 0.003 * sin(v.bob * 2.3 + q.b); return v.node.global_transform * Transform3D(Basis.from_euler(Vector3(q.tilt.x * (0.9 if v.level > 0.012 else 0.5), q.tilt.y, PI / 2 + q.tilt.z * 0.7)), Vector3(cos(q.a) * q.r, y, sin(q.a) * q.r))
## Every picture: what swims goes round, the soup shivers, bubbles and steam come up as it gets hot.
func _step_vessel(v: Vessel, dt: float, near: bool) -> void:
	v.turn = G.damp(v.turn, 0.0, 1.1 if v.level > 0.01 else 6.0, dt); v.bob += dt * (1.0 + (v.broth.boils() * 2.5 if v.broth else 0.0))
	for q: Dictionary in v.swim: if q["in"] and is_instance_valid(q.n): q.a += v.turn * dt * (1.15 - 0.4 * q.r / v.r); (q.n as Node3D).global_transform = _swim_at(v, q)
	if v.disc and v.disc.visible: v.disc.global_transform = v.node.global_transform * Transform3D(Basis(Vector3.UP, v.bob * 0.1 + v.turn * 0.2) * Basis.from_scale(Vector3(v.r / 0.146, 1, v.r / 0.146) * Vector3(1.0 + 0.02 * v.level, 1, 1.0 + 0.02 * v.level)), Vector3(0, v.floor_ + v.level, 0)); v.disc_mat.set_shader_parameter("raw", v.col)
	for n in v.more: if is_instance_valid(n) and not flying(n): n.global_transform = v.node.global_transform * (n.get_meta("rel", Transform3D()) as Transform3D)
	if v.mash: v.mash.global_transform = v.node.global_transform * Transform3D(Basis(Vector3.UP, v.turn * 0.1).scaled(Vector3(v.r / 0.15, 1.0, v.r / 0.15)), Vector3(0, v.floor_, 0))
	if v.glow: v.glow.visible = v.lit; v.glow.global_transform = Transform3D(v.node.global_basis.orthonormalized(), v.home); if near and v.lit: v.glow.scale.y = 1.0 + 0.15 * sin(_t * 9.0)
	if not near: return
	var hot := v.broth.boils() if v.broth else (clampf((v.pan.t - 70.0) / 70.0, 0.0, 1.0) * (1.0 if not v.swim.is_empty() or v.level > 0.0 else 0.25) if v.pan else 0.0); if hot <= 0.02: return
	v.pops -= dt * hot; if v.pops < 0.0:
		v.pops = randf_range(0.05, 0.16); var a := randf() * TAU; var p := v.node.global_transform * Vector3(cos(a) * v.r * sqrt(randf()), v.floor_ + v.level + 0.01, sin(a) * v.r * sqrt(randf()))
		G.fx.emit(Fx.SMOKE, p, Vector3(randf_range(-0.05, 0.05), randf_range(0.25, 0.45), randf_range(-0.05, 0.05)), randf_range(1.1, 1.9), 0.05, -0.05, 0.5, 0.17, Color(1, 1, 1, 0.55 * hot))
		if v.broth and v.level > 0.01: G.fx.emit(Fx.RING, p, Vector3(0, 0.02, 0), 0.28, 0.012, 0.0, 0.5, 0.035, Color(v.col.lightened(0.35), 0.8)); if randf() < 0.35: hear("bubble", p, -2.0, randf_range(0.8, 1.3))

# ---------------------------------------------------------------- the same for a fire or a hot plate
## How hot the pan gets where it is. At home a plate that is just right, and the cook lifts the pan off it; over the embers it is the chain that goes up and down.
static func plate_heat(up: float, fire: bool, high: float) -> float: return Heat.pan_at(high - 0.56 + up) if fire else 152.0 / (1.0 + pow(up / 0.07, 1.6)) + 18.0
