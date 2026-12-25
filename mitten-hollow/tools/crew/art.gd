extends RefCounted
## What the player sees: pictures for the art director, and numbers for feet, faces and stillness. Audit round; some of these fail on purpose.
## groups: art_slide art_turn art_alive art_hits art_talk
var T: Node

# ---------------------------------------------------------------- pictures
func _free(from: Vector3, to: Vector3, fov := 50.0) -> void:
	G.main.photo = true; G.main.state = "x"; G.ui.hud.visible = false; G.cam.global_transform = Transform3D(Basis(), from).looking_at(to); G.cam.fov = fov; await T.frames(3)
## The very first thing a new player sees after "Go outside".
func s_art_first() -> void: G.cfg.erase("met"); G.main.start_play(); await T.wait(1.6)
func s_art_first2() -> void: G.cfg.erase("met"); G.main.start_play(); G.player.wish = Vector3(0, 0, 0); await T.sim(60.0)
func s_art_square() -> void: T.play(); G.world.set_time(0.12); await T.wait(1.0); await _free(G.world.at(13.0, 17.0, 3.4), Vector3(-3.5, 0.6, -4.0), 52.0)
func s_art_squaren() -> void: T.play(); G.cfg.time = 3; G.world.set_time(0.64); await T.wait(1.0); await _free(G.world.at(13.0, 17.0, 3.4), Vector3(-3.5, 0.6, -4.0), 52.0)
func s_art_over() -> void: T.play(); G.world.set_time(0.37); G.cfg.time = 2; await T.wait(0.8); await _free(Vector3(0.0, 17.0, -46.0), Vector3(0, 0.0, 0.0), 58.0)
## A talk as it is now, and how big the friend's face is in it.
func s_art_tsize() -> void:
	for n in ["Juniper", "Bram", "Wren", "Otis", "Pip"]:
		var x: Npc = await T._meet(n, 1); await T._go_on(x, 1); await T.wait(1.6); var c := G.cam; var s := c.get_viewport().get_visible_rect().size; var a := c.unproject_position(x.position); var b := c.unproject_position(x.position + Vector3.UP * 1.35 * x.size); var y := c.unproject_position(G.player.position + Vector3.UP * 1.35).y; print("    shot size %s: %.0f px tall (%.0f%% of the picture), you %.0f px, %.1f m away" % [n, a.y - b.y, 100.0 * (a.y - b.y) / s.y, c.unproject_position(G.player.position).y - y, c.global_position.distance_to(x.position)]); G.friends.stop()
func s_art_top() -> void: T.play(); T.at(2.0, -52.5, PI, -0.12); G.world.set_time(0.30); await T.wait(1.0)
func s_art_forest() -> void: T.play(); T.at(-40.0, 27.0, 2.2, -0.05); G.world.set_time(0.10); await T.wait(1.0)
func s_art_edge() -> void: T.play(); T.at(-47.0, -38.0, 0.9, -0.02); G.world.set_time(0.06); await T.wait(1.0)
func s_art_edge2() -> void: T.play(); T.at(0.0, 50.0, PI, -0.02); G.world.set_time(0.20); await T.wait(1.0)
func s_art_noon() -> void: T.play(); T.at(9.0, 26.0, 0.25, -0.10); G.world.set_time(0.06); await T.wait(1.0)
func s_art_night2() -> void: T.play(); G.cfg.time = 3; G.world.set_time(0.64); T.at(-20.0, 22.0, -1.0, -0.06); await T.wait(1.0)
func s_art_lanein() -> void: T.play(); G.cfg.time = 3; G.world.set_time(0.64); T.at(30.5, 34.0, -PI / 2 + 0.5, 0.05); await T.wait(1.0)
func s_art_stable() -> void: T.play(); T.at(43.5, 36.6, -PI / 2, 0.0); G.world.set_time(0.12); await T.wait(1.0)
func s_art_photo() -> void: T.play(); T.at(5.5, 7.0, 0.65); G.world.set_time(0.12); await T.wait(0.6); G.main.photo = true; await T.wait(0.6)
func _talk(n: String, k := 1) -> void: var x: Npc = await T._meet(n, 1); await T._go_on(x, k); await T.wait(1.6)
func s_art_tjun() -> void: await _talk("Juniper")
func s_art_tbram() -> void: await _talk("Bram")
func s_art_twren() -> void: await _talk("Wren")
func s_art_totis() -> void: await _talk("Otis")
## Five friends in a row, daylight, from chest height: faces, clothes, how alike they are.
func s_art_row() -> void:
	T.play(); G.world.set_time(0.12); var a: Array[Kid] = [G.player]; for n in G.main.npcs: a.append(n)
	for i in 6: a[i].set_physics_process(false); a[i].mode = "free"; a[i].position = G.world.at(-7.0 + i * 0.85, 31.0); a[i].yaw = PI; a[i].reset_physics_interpolation(); if a[i] is Npc: a[i].act = "idle"; a[i].act_t = 99.0
	G.dog.position = G.world.at(-9, 40); await T.wait(0.5); await _free(G.world.at(-4.9, 34.4, 1.2), G.world.at(-4.9, 31.0, 0.75), 46.0)
# ---- fights: a rival at 3 m and 25 m, a friend beside you, a ball on its way
func _duel(d: float, tod: float, over := false) -> void:
	T.fresh(); G.cfg.game = 0; G.world.set_time(tod); G.cfg.time = 3 if tod > 0.45 else 0; G.fight.begin(); await T.sim(4.4); for w in G.builds.walls: w.visible = false
	var ax: float = World.ARENA.x - 12.5; T.at(ax, 0.0, -PI / 2, -0.10)
	for i in 3: var n: Npc = G.fight.cool_team[i]; n.set_physics_process(false); n.position = G.world.at(ax + d, [0.6, -2.6, 3.4][i]); n.yaw = PI / 2; n.reset_physics_interpolation()
	var m: Npc = G.fight.warm_team[1]; m.set_physics_process(false); m.position = G.world.at(ax + d * 0.8, 2.0); m.yaw = -PI / 2; m.reset_physics_interpolation(); G.fight.warm_team[2].position = G.world.at(ax - 6.0, -8.0)
	G.balls.clear(); await T.sim(0.4); var f: Npc = G.fight.cool_team[0]; f.ammo = 3; f.throw_at(Balls.solve(f.hand(), G.player.chest() + Vector3(0, 0.9, 0.9), 11.0 if d < 5.0 else (14.0 if d < 20.0 else 19.0))); await T.sim(0.10 if d < 5.0 else (0.45 if d < 20.0 else 1.0))
	Engine.time_scale = 0.001; _report()
func _report() -> void: # where things are in the picture, so that they can be measured afterwards
	var c := G.cam; var s := G.ui.get_viewport().get_visible_rect().size
	for b in G.balls.live: print("    shot at ball %s %.1f m, %.1f px wide" % [c.unproject_position(b.p), c.global_position.distance_to(b.p), 0.19 / c.global_position.distance_to(b.p) / tan(deg_to_rad(c.fov / 2)) * s.y / 2])
	for k: Kid in G.kids: if k.in_fight and not c.is_position_behind(k.position): var top := c.unproject_position(k.position + Vector3.UP * 1.35); var low := c.unproject_position(k.position); print("    shot at %s team %d %s, %.0f px tall, %.1f m of %s" % [k.kname, k.team, top, low.y - top.y, c.global_position.distance_to(k.position), s])
func s_art_f3d() -> void: await _duel(3.0, 0.16)
func s_art_f3n() -> void: await _duel(3.0, 0.64)
func s_art_f25d() -> void: await _duel(25.0, 0.16)
func s_art_f25n() -> void: await _duel(25.0, 0.64)
func s_art_f12d() -> void: await _duel(12.0, 0.16)
func s_art_f12n() -> void: await _duel(12.0, 0.64)
func _four(tod: float) -> void:
	G.cfg.rivals = true; await T.crew(4); T._cap(true); G.world.set_time(tod); G.cfg.time = 3 if tod > 0.45 else 0; G.fight.begin(); await T.sim(6.0)
	for p in G.players: var o := G.fight.pick_foe(p); if o: p.cam_yaw = G.yaw_of(o.position - p.position); p.yaw = p.cam_yaw; p.charge = 0.6
	await T.sim(0.2); G.cfg.rivals = false
func s_art_q4d() -> void: await _four(0.16)
func s_art_q4n() -> void: await _four(0.64)
func s_art_bliz() -> void: T.fresh(); G.world.set_time(0.16); G.fight.begin(); await T.sim(4.4); G.player.blizzard = 5.0; await T.sim(0.8)
func s_art_giant() -> void: T.fresh(); G.world.set_time(0.16); G.fight.begin(); await T.sim(4.4); var p := G.player; T.at(28.0, 1.0, -PI / 2, -0.08); p.special = "giant"; p.ammo = 3; await T.sim(0.2); p.charge = 1.0; await T.sim(0.1); p.throw_at(Vector3(11, 5, 0)); await T.sim(0.30)
## The same view now, and after a minute in which nobody touches anything: what has changed is in the pictures.
func s_fart_still() -> void:
	T.play(); T.at(4.5, 9.0, 0.45, -0.08); G.world.set_time(0.12); await T.sim(2.0)
	for i in 5: T._cap(false); await T.frames(3); await T.snap("art_still%d" % i); T._cap(true); await T.sim(13.0)
func s_art_ink() -> void: T.play(); T.at(34.0, -8.0, 0.2, -0.05); G.fight.begin(); await T.sim(5.5) # cross-hatching far away
func s_art_hillface() -> void: T.play(); T.at(4.0, -14.0, 0.0, 0.10); G.world.set_time(0.12); await T.wait(1.0)

# ---------------------------------------------------------------- numbers
## How far the boot that carries the weight slides over the snow. `each` steers; the first `skip` seconds do not count.
func _slip(legs: Array, pts: Array, floor_: Callable, sec: float, each: Callable, near := 0.012) -> Array: # [mm slid, seconds on the ground, worst m/s]
	var box := [{}]; var o := [0.0, 0.0, 0.0]
	await T.sim(sec, func() -> void:
		if each.is_valid(): each.call()
		var g: float = floor_.call(); var now := {}
		for i in legs.size():
			var x: Transform3D = (legs[i] as Node3D).global_transform
			for j in pts.size():
				var q := x * (pts[j] as Vector3); now[i * 8 + j] = q
		var was: Dictionary = box[0]; var low := INF; var key := -1
		for k: int in now: if now[k].y < low: low = now[k].y; key = k
		if low - g < near and was.has(key) and was[key].y - g < near * 1.5:
			var d := Vector2(now[key].x - was[key].x, now[key].z - was[key].z).length(); o[0] += d * 1000.0; o[1] += 1.0 / 60.0; o[2] = maxf(o[2], d * 60.0)
		box[0] = now)
	return o
func t_art_slide() -> void:
	T.fresh(); var p := G.player; for n: Npc in G.main.npcs: n.position = G.world.at(-30, 40); n.act = "idle"; n.act_t = 999.0; n.goal = n.position
	G.dog.position = G.world.at(-25, 30); G.dog.mode = "x"; G.cat.position = G.world.at(-20, 30)
	var fl := func() -> float: return G.world.ground(p.position.x, p.position.z) + p.lift
	var F := Vector3.FORWARD; var R := Vector3.RIGHT
	for c: Array in [["walk", F, false, NAN, false], ["run", F, true, NAN, false], ["sneak", F, false, NAN, true], ["walk, half stick", F * 0.5, false, NAN, false], ["aim and step sideways", R, false, 0.0, false], ["aim and step back", -F, false, 0.0, false], ["aim and walk diagonally", (F + R).normalized(), false, 0.0, false]]:
		T.at(8, 42, 0); p.run = c[2]; p.crouch = c[4]; p.charge = -1.0; var go := func() -> void: p.wish = c[1]; p.face = c[3]; if not is_nan(c[3]): p.charge = 0.6
		await T.sim(0.9, go); var o := await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 1.6, go); print("    you, %-24s slides %4.0f mm a second on the ground, %.2f m/s at worst (moving %.1f m/s)" % [c[0], o[0] / maxf(o[1], 0.01), o[2], p.vel.length()])
	p.run = false; p.crouch = false; p.charge = -1.0
	for c: Array in [["walk", false], ["run", true]]:
		T.at(8, 42, 0); p.wish = Vector3.ZERO; await T.sim(0.4); p.run = c[1]; var o := await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 0.35, func() -> void: p.wish = F); print("    you, start to %-14s slides %4.0f mm in the first 0.35 s" % [c[0], o[0]])
		await T.sim(0.8, func() -> void: p.wish = F); o = await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 0.6, func() -> void: p.wish = Vector3.ZERO); print("    you, stop from %-13s slides %4.0f mm until you stand" % [c[0], o[0]])
	p.run = false
func t_art_turn() -> void: # turning on the spot: do the boots step, or does the child spin like a chess piece?
	T.fresh(); var p := G.player; G.dog.position = G.world.at(-25, 30); G.dog.mode = "x"; T.at(8, 42, 0); await T.sim(0.5); var x: Npc = G.main.npcs[0]; var fl := func() -> float: return G.world.ground(p.position.x, p.position.z) + p.lift
	for deg: float in [45.0, 90.0, 180.0]:
		T.at(8, 42, 0); p.charge = -1.0; p.face = NAN; await T.sim(0.5); var up := [0.0]; var to := deg_to_rad(deg); var o := await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 0.8, func() -> void: p.charge = 0.5; p.face = to; up[0] = maxf(up[0], maxf(p.leg_l.position.y, p.leg_r.position.y) - 0.34)); print("    turning %3.0f degrees on the spot with an arm back: boots slide %.0f mm, lifted at most %.0f mm" % [deg, o[0], up[0] * 1000.0])
	p.charge = -1.0; p.face = NAN; x.mode = "free"; x.act = "idle"; x.act_t = 99.0; x.position = G.world.at(4, 42); x.goal = x.position; x.yaw = 0.0; await T.sim(0.5); G.friends.who = null
	var fx := func() -> float: return G.world.ground(x.position.x, x.position.z) + x.lift
	var up2 := [0.0]; x.yaw = PI; var o2 := await _slip([x.leg_l, x.leg_r], Kid.SOLE, fx, 1.0, func() -> void: x.wish = Vector3.ZERO; x.face = 0.0; up2[0] = maxf(up2[0], maxf(x.leg_l.position.y, x.leg_r.position.y) - 0.34)); print("    a friend turning round to you: boots slide %.0f mm, lifted at most %.0f mm" % [o2[0], up2[0] * 1000.0])
	T.ok(up2[0] > 0.02 or o2[0] < 60.0, "a friend who turns round lifts a boot (%.0f mm of sliding)" % o2[0])
	# four-legged ones, walking and turning
	var d := G.dog; d.mode = "follow"
	for c: Array in [["trots", false], ["gallops", true]]:
		T.at(8, 42, 0); p.run = c[1]; d.position = G.world.at(8, 45); d.vel = Vector3.ZERO; await T.sim(1.2, func() -> void: p.wish = Vector3.FORWARD; d.happy = 0.0)
		var o := await _slip(d.legs, [Vector3(0, -0.273, -0.015)], func() -> float: return G.world.ground(d.position.x, d.position.z), 1.2, func() -> void: p.wish = Vector3.FORWARD; d.happy = 0.0, 0.03); print("    Biscuit %-8s slides %.0f mm a second on the ground (moving %.1f m/s)" % [c[0], o[0] / maxf(o[1], 0.01), d.vel.length()])
	p.run = false; var u := G.uni; u.met = true; u.position = G.world.at(8, 42); u.yaw = 0.0; u.mount(p)
	for c: Array in [["walks", 0.35, false], ["trots", 1.0, false], ["gallops", 1.0, true]]:
		u.position = G.world.at(8, 44); u.yaw = 0.0; u.sp = 0.0; p.run = c[2]; await T.sim(1.6, func() -> void: p.wish = Vector3.FORWARD * float(c[1])); u.position = G.world.at(8, 44); u.reset_physics_interpolation(); await T.sim(0.1, func() -> void: p.wish = Vector3.FORWARD * float(c[1]))
		var o := await _slip(u.legs, [Vector3(0, -0.44, -0.004)], func() -> float: return G.world.ground(u.position.x, u.position.z), 1.0, func() -> void: p.wish = Vector3.FORWARD * float(c[1]), 0.03); print("    the unicorn %-8s slides %.0f mm a second on the ground (moving %.1f m/s)" % [c[0], o[0] / maxf(o[1], 0.01), u.sp])
	u.sp = 0.0; p.wish = Vector3.ZERO; await T.sim(1.0); var o3 := await _slip(u.legs, [Vector3(0, -0.44, -0.004)], func() -> float: return G.world.ground(u.position.x, u.position.z), 1.0, func() -> void: p.wish = Vector3.RIGHT * 0.2, 0.03); print("    the unicorn turning from standing: slides %.0f mm" % o3[0]); u.dismount()
## Does the picture tell you where a snowball came from? The pose after a hit from the front, the back and both sides.
func t_art_hits() -> void:
	T.fresh(); var p := G.player; G.dog.position = G.world.at(-25, 30); G.dog.mode = "x"; var poses := []
	for a: float in [0.0, 90.0, 180.0, 270.0]:
		T.at(8, 42, 0); p.stun = 0.0; p._shot = null; p.charge = -1.0; p.wish = Vector3.ZERO; await T.sim(1.6); seed(5); p.bonk(Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(a))); await T.sim(0.16); var v: PackedFloat32Array = p._done.duplicate(); v.append(p.body.rotation.x); v.append(p.body.rotation.z); poses.append(v)
	var most := 0.0; for i in range(1, 4): for j in poses[0].size(): most = maxf(most, absf(poses[i][j] - poses[0][j]))
	print("    0.16 s after a hit from four sides: the largest difference in any joint is %.3f rad" % most); T.ok(most > 0.12, "a hit from behind looks different from a hit in the face")
	var x: Npc = G.main.npcs[2]; poses = []
	for a: float in [0.0, 180.0]:
		x.mode = "free"; x.stun = 0.0; x.plop = 0.0; x.position = G.world.at(4, 42); x.yaw = 0.0; x.set_team(1, true); x.bonk(Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(a))); await T.sim(0.5); poses.append(x.body.rotation); x.set_team(1, false); x.plop = 0.0; x.stun = 0.0; await T.sim(1.5)
	print("    a friend who is knocked over in a fight leans %.2f / %.2f (hit from behind / in the face)" % [poses[0].x, poses[1].x])
## One minute with nobody at the controls, seen from the start: how often does anything at all happen in the picture?
func t_art_alive() -> void:
	T.fresh(); T.at(4.5, 9.0, 0.45, -0.08); var seen := {}; var last := {}; var quiet := [0.0, 0.0]; var p := G.player; var shots := {}
	var hit := func(k: String) -> void: seen[k] = int(seen.get(k, 0)) + 1; quiet[1] = maxf(quiet[1], quiet[0]); quiet[0] = 0.0
	await T.sim(60.0, func() -> void:
		quiet[0] += 1 / 60.0
		for k: Kid in G.kids:
			var eye := G.cam.is_position_in_frustum(k.position + Vector3.UP * 0.6) and G.cam.global_position.distance_to(k.position) < 40.0
			var s := "%s|%s|%s|%s|%s" % [k.mode, k._shot.name if k._shot else "", k.wave > 0.0, k.giggle > 0.0, k.cheer > 0.0]
			if last.get(k, "") != s:
				if last.has(k) and eye: hit.call("%s: %s" % ["you" if k == p else "friend", s.replace("|false", "")])
				last[k] = s
		if p._shot: shots[p._shot.name] = 1
		for t: Dictionary in G.world._busy_trees: hit.call("a tree drops its snow"))
	var ks := seen.keys(); ks.sort(); for k: String in ks: print("    %3d x %s" % [seen[k], k])
	print("    longest while with no new movement among six children: %.0f s; your own fidgets: %s" % [quiet[1], shots.keys()])
	var near := 0; for c: Array in [[G.world, "_busy_trees"]]: near += (c[0].get(c[1]) as Array).size()
	T.ok(near > 0 or seen.has("a tree drops its snow"), "in a minute some snow falls off a tree by itself")
## While a friend tells you something: how big are they in the picture, and do you stand in front of them?
func t_art_talk() -> void:
	var least := 1.0
	for n in ["Juniper", "Bram", "Wren", "Otis", "Pip"]:
		var x: Npc = await T._meet(n, 1); await T._go_on(x, 1); await T.wait(1.8); var c := G.cam; var p := G.player; var a := c.global_transform.affine_inverse() * (x.position + Vector3.UP * 0.7 * x.size); var b := c.global_transform.affine_inverse() * (p.position + Vector3.UP * 0.7)
		var h := func(k: float, z: float) -> float: return 1.35 * k / (2.0 * -z * tan(deg_to_rad(c.fov / 2.0)))
		var fr: float = h.call(x.size, a.z); var me: float = h.call(1.0, b.z); var gap := absf(a.x / -a.z - b.x / -b.z); var both := 0.27 / -a.z + 0.27 / -b.z
		print("    %-8s %.0f%% of the picture's height, the head %.0f%%; you %.0f%%; %.1f m from the camera; %s" % [n, fr * 100.0, fr * 100.0 * 0.46 / 1.35, me * 100.0, -a.z, "you cover %.0f%% of them" % (100.0 * minf(1.0, (both - gap) / (0.54 / -a.z))) if both > gap else "clear of you"]); least = minf(least, fr); G.friends.stop()
	T.ok(least > 0.40, "whoever tells you a story fills at least 40%% of the picture's height (%.0f%%)" % (least * 100.0))
