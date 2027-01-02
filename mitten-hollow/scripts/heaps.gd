class_name Heaps
extends Node3D
## Autumn: heaps of leaves that somebody has raked together. Run or jump into one and it flies apart; the wind sees to it that there is another one soon.

const ABOUT := [Vector2(5.6, 21.0), Vector2(-11.5, 13.0), Vector2(11.5, 14.5), Vector2(-12.0, -10.0), Vector2(5.5, -5.5), Vector2(-9.5, 20.5), Vector2(19.0, 7.5), Vector2(-20.0, 8.0)]
const WIDE := 0.95; const BACK := 40.0        # how wide one is; how long until it is as high as before
var all: Array = []; var _leaps := {}; var _t := 0.0

func dress(on: bool) -> void:
	visible = on; set_physics_process(on); if not on: _leaps.clear(); return
	if not all.is_empty(): return
	for i in ABOUT.size():
		var q := G.days.open_spot(ABOUT[i], 1.2); var n := Node3D.new(); n.position = G.world.at(q.x, q.y); n.rotation.y = i * 1.7; add_child(n)
		n.add_child(MK.soon(func() -> MeshInstance3D: return _model(i % 3).cubes(0.07, G.season.heap_mat(), true, true))); all.append({"n": n, "p": n.position, "full": 1.0})
static func _model(k: int) -> MK:
	var m := MK.new().ball(Vector3(0, 0.02, 0), Vector3(0.92, 0.50, 0.86), G.SNOW, 20); for i in 9: var a := i * 2.4 + k; m.ball(Vector3(cos(a) * (0.50 + 0.10 * (i % 3)), 0.10 + 0.06 * sin(i * 3.0), sin(a) * (0.48 + 0.10 * (i % 2))), Vector3(0.34, 0.24, 0.32), G.SNOW, 12)
	return m
func near(p: Vector3, far: float) -> Dictionary:
	var o := {}; for h: Dictionary in all: var d := G.flat(h.p - p).length(); if d < far and h.full > 0.6: far = d; o = h
	return o
func offer(p: Player) -> Array:
	if not visible or p.mode != "free" or not p.grounded: return []
	var h := near(p.position, 2.6); return ["interact", "Jump into the leaves", leap.bind(p, h)] if not h.is_empty() else []
## From wherever they stand, right into the middle of it. Nobody misses.
func leap(k: Kid, h: Dictionary) -> void:
	var d := G.flat(h.p - k.position); if d.length() > 0.05: k.yaw = G.yaw_of(d)
	k.hop(); _leaps[k] = [h, k.position, 0.0]

func _physics_process(dt: float) -> void:
	for k: Kid in _leaps.keys():
		if not is_instance_valid(k) or not k in G.kids: _leaps.erase(k); continue
		var q: Array = _leaps[k]; q[2] += dt; var u := clampf(q[2] / 0.62, 0.0, 1.0); var at := (q[1] as Vector3).lerp(q[0].p, u); k.position.x = at.x; k.position.z = at.z; if u >= 1.0 and k.grounded: _leaps.erase(k); _into(q[0], k, true)
	for h: Dictionary in all:
		h.full = minf(1.0, h.full + dt / BACK); var f: float = smoothstep(0.0, 1.0, h.full); (h.n as Node3D).scale = Vector3(1.25 - 0.25 * f, 0.18 + 0.82 * f, 1.25 - 0.25 * f); if h.full < 0.55: continue
		for k: Kid in G.kids: if not _leaps.has(k) and k.mode == "free" and G.flat(k.position - h.p).length() < WIDE * 0.72 and (k.vel.length() > 2.2 or k.vy < -1.0): _into(h, k, k.vy < -1.0); break
		if G.dog and G.dog.vel.length() > 2.0 and G.flat(G.dog.position - h.p).length() < 0.7: _into(h, null, false); G.dog.happy = 2.0
## Whoosh.
func _into(h: Dictionary, k: Kid, sits: bool) -> void:
	h.full = 0.06 if sits else 0.28; var p: Vector3 = h.p + Vector3.UP * 0.35
	for i in (46 if sits else 24): G.fx.emit(Fx.CLUMP, p + Fx.rnd(0.45), Vector3(randf_range(-2.2, 2.2), randf_range(1.6, 4.4), randf_range(-2.2, 2.2)), randf_range(1.2, 2.6), randf_range(0.035, 0.075), 2.2, 1.5, 0.0, Stuff.bit(Stuff.LEAVES))
	G.sfx.play("whump", h.p, -8.0 if sits else -14.0, 1.2); G.sfx.play("step%d" % (randi() % 5), h.p, -2.0, 0.7)
	if k == null: return
	k.giggle = 1.6; if sits: k.plop = 1.15; k.cap.visible = true; k._capv = 1.0
	if k is Player: G.turn(k as Player, func() -> void: G.pad.buzz(0.3, 0.2, 0.12, k); G.main.task("leaves"))
	for o: Npc in G.main.npcs: if o != k and o.mode == "free" and o.position.distance_to(h.p) < 7.0 and randf() < 0.6: o.giggle = randf_range(1.0, 2.0); o.look_at_p = p
