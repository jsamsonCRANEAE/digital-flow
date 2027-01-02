class_name Whale
extends Swimmer
## A humpback, far out. First there is only breath, standing over the water like a small cloud. Then a back, which goes on for a long time. Then the tail,
## as if it was waving. It comes by several times a day, whether anybody looks or not, and nobody ever has to have been there.
## Its place: {"from": where it comes up, "to": which way it goes}

const LENGTH := 12.6; const SPEED := 2.5; const BREATHS: Array[float] = [9.0, 24.0, 39.0]; const LAST := 54.0; const BEND := 3.4      # metres along its way: where it breathes, where it goes down, and how sharply
var start := Vector3.ZERO; var s := 0.0; var show := false; var _blown := 0; var _tail := 0.0; var fluke: Node3D; var _drip := 0.0
func make(l: SeaLife, q: Dictionary) -> Animal:
	super.make(l, q); kind = "whale"; called = "a whale"; tall = 5.0; mid = 0.8; room = 8.0; sees = 520.0; start = l.O + (q.from as Vector3); start.y = l.O.y; yaw = G.yaw_of((q.to as Vector3) - (q.from as Vector3)); _build(); body.visible = false; return self
func _build() -> void:
	var c := Color("46525f"); var dark := Color("343d49"); var pale := Color("cdd3d4"); var v := 0.16
	var R := [0.62, 1.02, 1.25, 1.26, 1.06, 0.78, 0.50]; var L := 1.72
	for i in R.size():
		var n := joint(body, Vector3.ZERO); parts.append([n, i * L]); var r: float = R[i]
		part(n, "whale%d" % i, v, func() -> MK:
			var m := MK.new().of(MK.LEATHER).ball(Vector3.ZERO, Vector3(r, r * 0.92, L * 0.98), c, 18).ball(Vector3(0, r * 0.20, 0), Vector3(r * 0.86, r * 0.78, L * 0.96), dark, 16)
			if i < 4: m.ball(Vector3(0, -r * 0.30, 0), Vector3(r * 0.84, r * 0.72, L * 0.94), pale, 15)
			if i == 0: # a chin, and the knobs humpbacks have on their heads
				m.ball(Vector3(0, -0.10, -L * 0.62), Vector3(0.50, 0.34, 0.80), c, 13); for k in 7: m.ball(Vector3((k % 3 - 1) * 0.28, 0.42 - absf(k % 3 - 1.0) * 0.10, -1.3 + k * 0.28), Vector3.ONE * 0.10, c.lightened(0.16), 6)
			if i == 4: m.ball(Vector3(0, r * 1.02, 0.1), Vector3(0.14, 0.34, 0.62), dark, 9)
			return m)
		if i == 2: for e: float in [-1.0, 1.0]: var f := joint(n, Vector3(e * 1.0, -0.55, 0.0)); f.rotation = Vector3(0, e * -0.7, e * -0.35); part(f, "whale_fin%d" % int(e), v, func() -> MK: return MK.new().of(MK.LEATHER).ball(Vector3(e * 1.6, 0, 0), Vector3(1.9, 0.16, 0.42), c, 10).ball(Vector3(e * 1.7, -0.10, 0), Vector3(1.7, 0.12, 0.38), pale, 9))
	fluke = joint(body, Vector3.ZERO); parts.append([fluke, R.size() * L]); part(fluke, "whale_fluke", 0.13, func() -> MK:
		var m := MK.new().of(MK.LEATHER).cyl(Vector3(0, 0, -1.2), Vector3(0, 0, 0.3), 0.38, 0.24, c, 10)
		for e: float in [-1.0, 1.0]: m.ball(Vector3(e * 0.95, 0, 0.62), Vector3(1.15, 0.13, 0.50), dark, 13, 0, 0, Vector3(0, e * -0.38, 0)).ball(Vector3(e * 1.05, -0.09, 0.60), Vector3(0.80, 0.08, 0.34), pale, 10, 0, 0, Vector3(0, e * -0.38, 0))
		return m)

func wake() -> void: show = false; body.visible = false
func come(strayed := 0.0) -> void: if not show: show = true; s = 0.0; _blown = 0; _tail = 0.0; body.visible = true; position = start + Basis(Vector3.UP, yaw) * Vector3(strayed, 0, 0); _base = position; _lay(0.0); reset_physics_interpolation()
var _base := Vector3.ZERO
func doing() -> Array: return ["tail"] if _tail > 0.3 else (["back"] if show else [])
## Its way: [along, up]. Up for breath three times, then over and straight down; whatever comes behind goes the same way.
static func way(d: float) -> Vector2:
	var y := -3.0; for b in BREATHS: y += 2.95 * exp(-pow((d - b) / 4.2, 2.0))
	if d < LAST: return Vector2(d, y + 3.05 * smoothstep(LAST - 9.0, LAST, d))
	var a := minf((d - LAST) / BEND, 1.35); var q := Vector2(LAST + BEND * sin(a), 0.05 - BEND * (1.0 - cos(a))); var left := d - LAST - 1.35 * BEND; return q + (Vector2(cos(1.35), -sin(1.35)) * left if left > 0.0 else Vector2.ZERO)
## The tail goes another way: it swings up over the place where the rest went down, stands there for a moment, and follows.
static func way_of_tail(d: float) -> Vector2:
	if d < LAST - 2.0: return way(d)
	var u := smoothstep(LAST - 2.0, LAST + 1.6, d); return Vector2(lerpf(d, LAST + 1.2, u), lerpf(way(d).y, 2.5, u) - maxf(0.0, d - LAST - 1.6))
func step(dt: float) -> void:
	if not show: return
	var end := s - LENGTH; tick(dt); s += SPEED * (1.0 - 0.62 * smoothstep(LAST - 1.5, LAST + 1.0, end) * (1.0 - smoothstep(LAST + 2.5, LAST + 5.0, end))) * dt; _lay(dt)
	for i in BREATHS.size(): if _blown == i and s > BREATHS[i] - 1.6: _blown += 1; _blow()
	if s > LAST + LENGTH + 9.0: show = false; body.visible = false
func _lay(dt: float) -> void:
	var f := G.fwd(yaw); var place := func(d: float) -> Vector3: var q := way(d); return _base + f * q.x + Vector3.UP * (q.y + 0.35 * Sea.level(0.0, 0.0, Sea.clock))
	position = _base + f * minf(s, LAST); position.y = _base.y; var end := s - LENGTH; _tail = smoothstep(LAST - 1.0, LAST + 1.0, end) * (1.0 - smoothstep(LAST + 3.6, LAST + 5.0, end))
	# it turns on its way down, as they do, and so the tail is not seen from its edge
	var eye := G.eyes()[0]; for c in G.eyes(): if c.is_inside_tree() and c.global_position.distance_to(position) < eye.global_position.distance_to(position): eye = c
	var turn := wrapf(G.yaw_of(position - eye.global_position) - yaw, -PI / 2, PI / 2) if eye.is_inside_tree() else 0.0
	for i in parts.size():
		var twist := 0.0; var d: float = s - parts[i][1]; var a: Vector3 = place.call(d); var dir: Vector3 = (place.call(d + 0.9) as Vector3) - (place.call(d - 0.9) as Vector3); dir = dir.normalized()
		if i >= 5 and d > LAST - 2.0: # the last thing it shows
			var q := way_of_tail(d); a = _base + f * q.x + Vector3.UP * q.y; var k := smoothstep(LAST - 2.5, LAST + 1.0, d) * 1.45; dir = f * cos(k) + Vector3.DOWN * sin(k); twist = turn * 0.85 * smoothstep(LAST - 2.0, LAST + 1.0, d) * (0.5 if i == 5 else 1.0)
		set_part(parts[i][0], a, dir, 0.0, twist)
	_drip -= dt; if _tail > 0.25 and _drip < 0.0: _drip = 0.05; var e := fluke.global_transform * Vector3(randf_range(-1.8, 1.8), 0, 0.7); G.fx.emit(Fx.CLUMP, e, Vector3(0, -0.5, 0), 1.0, 0.14, 7.0, 0.3, 0.0, Color(0.86, 0.95, 0.98))
	if dt > 0.0 and fmod(_t, 1.1) < dt: var i := randi() % 4; var q: Vector3 = (parts[i][0] as Node3D).global_position; if q.y > _base.y - 1.4: Sea.ring(q, 2.2)
## The cloud over a whale is breath. You see it first and hear it afterwards.
func _blow() -> void:
	var at_ := (parts[0][0] as Node3D).global_position + Vector3.UP * 0.9; for i in 34: G.fx.emit(Fx.SMOKE, at_ + Fx.rnd(0.25), Vector3(randf_range(-0.5, 0.5), randf_range(3.0, 8.5), randf_range(-0.5, 0.5)) + G.fwd(yaw) * 0.5, randf_range(2.2, 4.2), randf_range(0.5, 0.9), 0.5, 1.1, 2.2, Color(0.95, 0.97, 1.0, 0.62))
	Sea.ring(at_, 2.5); var far := G.eye_far(at_); await get_tree().create_timer(minf(far / 343.0, 1.5), false).timeout
	if is_inside_tree(): G.sfx.play("whale" if G.sfx.bank.has("whale") else "whoof", at_ if far < 40.0 else (at_ - G.cam.global_position).normalized() * 40.0 + G.cam.global_position, -8.0, 1.0 if G.sfx.bank.has("whale") else 0.5)
