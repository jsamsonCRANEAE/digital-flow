extends RefCounted
## What the player sees: pictures for the art director, and numbers for feet, faces and stillness. art_alive only prints: how quiet a minute without anybody is.
## groups: art_slide art_turn art_hits art_talk art_face art_teams art_opening art_group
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
	Engine.time_scale = 1.0; T.fresh(); G.cfg.game = 0; G.world.set_time(tod); G.cfg.time = 3 if tod > 0.45 else 0; G.fight.begin(); await T.sim(4.4); for w in G.builds.walls: w.visible = false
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
	var F := Vector3.FORWARD; var R := Vector3.RIGHT; var worst := [0.0, ""]
	for c: Array in [["walk", F, false, NAN, false], ["run", F, true, NAN, false], ["sneak", F, false, NAN, true], ["walk, half stick", F * 0.5, false, NAN, false], ["aim and step sideways", R, false, 0.0, false], ["aim and step to the left", -R, false, 0.0, false], ["aim and step back", -F, false, 0.0, false], ["aim and walk diagonally", (F + R).normalized(), false, 0.0, false]]:
		T.at(8, 42, 0); p.run = c[2]; p.crouch = c[4]; p.charge = -1.0; var go := func() -> void: p.wish = c[1]; p.face = c[3]; if not is_nan(c[3]): p.charge = 0.6
		await T.sim(0.9, go); var o := await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 1.6, go); var part: float = o[0] / 1000.0 / maxf(o[1], 0.01) / maxf(p.vel.length(), 0.1)
		if part > worst[0] and c[0] != "sneak": worst = [part, c[0]]
		print("    you, %-24s slides %4.0f mm a second on the ground, %.2f m/s at worst (moving %.1f m/s)" % [c[0], o[0] / maxf(o[1], 0.01), o[2], p.vel.length()])
	p.charge = -1.0; T.ok(worst[0] < 0.45, "no way of walking slides half as far as you go (%s: %.0f%%)" % [worst[1], worst[0] * 100.0])
	p.run = false; p.crouch = false; p.charge = -1.0
	for c: Array in [["walk", false], ["run", true]]:
		T.at(8, 42, 0); p.wish = Vector3.ZERO; await T.sim(0.4); p.run = c[1]; var o := await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 0.35, func() -> void: p.wish = F); print("    you, start to %-14s slides %4.0f mm in the first 0.35 s" % [c[0], o[0]])
		await T.sim(0.8, func() -> void: p.wish = F); o = await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 0.6, func() -> void: p.wish = Vector3.ZERO); print("    you, stop from %-13s slides %4.0f mm until you stand" % [c[0], o[0]])
	p.run = false
func t_art_turn() -> void: # turning on the spot: do the boots step, or does the child spin like a chess piece?
	T.fresh(); var p := G.player; G.dog.position = G.world.at(-25, 30); G.dog.mode = "x"; T.at(8, 42, 0); await T.sim(0.5); var x: Npc = G.main.npcs[0]; var fl := func() -> float: return G.world.ground(p.position.x, p.position.z) + p.lift
	for deg: float in [45.0, 90.0, 180.0]:
		T.at(8, 42, 0); p.charge = 0.5; p.face = 0.0; await T.sim(0.7, func() -> void: p.charge = 0.5; p.face = 0.0); var up := [0.0]; var to := deg_to_rad(deg); var o := await _slip([p.leg_l, p.leg_r], Kid.SOLE, fl, 0.8, func() -> void: p.charge = 0.5; p.face = to; up[0] = maxf(up[0], maxf(p.leg_l.position.y, p.leg_r.position.y) - 0.34)); print("    turning %3.0f degrees on the spot with an arm back: boots slide %.0f mm, lifted at most %.0f mm" % [deg, o[0], up[0] * 1000.0]); T.ok(o[0] < 90.0, "turning %.0f degrees on the spot, the boots step (%.0f mm of sliding)" % [deg, o[0]])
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
	T.ok(absf(poses[0].x - poses[1].x) > 0.8, "knocked over from behind is flat on the tummy, in the face is on the seat")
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
	print("    trees that dropped their snow by themselves: %d" % near)      # a number to look at, not a check: a hollow that breathes comes after 4.0
## While a friend tells you something: how big are they in the picture, is anything in the way, and is there room for the words?
func t_art_talk() -> void:
	var least := 1.0; var hidden := 0; var p := G.player
	for n in ["Juniper", "Bram", "Wren", "Otis", "Pip"]:
		var x: Npc = await T._meet(n, 1); await T._go_on(x, 1); await T.wait(1.8); var c: Camera3D = G.player.cam; p = G.player
		var a := c.global_transform.affine_inverse() * (x.position + Vector3.UP * 0.7 * x.size); var fr := 1.35 * x.size / (2.0 * -a.z * tan(deg_to_rad(c.fov / 2.0))); var y := absf(a.y) + 0.65 * x.size
		var wide := G.ui.get_viewport().get_visible_rect().size; var b := G.ui.bubbles[x].p as Control; var top := c.unproject_position(x.position + Vector3.UP * 1.30 * x.size).y
		var seen := not G.world.blocked(c.global_position, x.position + Vector3.UP * x.size); var gap := ((p.position - c.global_position).cross(-c.global_basis.z)).length()
		if not seen or b.position.y + b.size.y > top + 14.0 or b.position.y < 0.0: hidden += 1
		print("    %-8s %.0f%% of the picture's height, %.1f m from the camera, words end %.0f px above the hat, %s" % [n, fr * 100.0, -a.z, top - b.position.y - b.size.y, "in plain sight" if seen else "SOMETHING IN BETWEEN"]); least = minf(least, fr); G.friends.stop(); await T.wait(1.0)
		if n == "Pip": T.ok(Chat.of(p) == 0.0 and absf(c.fov - 58.0) < 3.0, "after the talk it is your own view again (%.0f degrees)" % c.fov)
	T.ok(least > 0.40, "whoever tells you a story fills at least 40%% of the picture's height (%.0f%%)" % (least * 100.0)); T.ok(hidden == 0, "nothing in between, and the words stand clear of the hat (%d wrong)" % hidden)
	# your own hand on the camera, a calm picture, and the others at the table
	var j: Npc = await T._meet("Juniper", 1); await T._go_on(j, 1); await T.wait(1.4); T.ok(Chat.of(G.player) > 0.99, "the camera is there"); for i in 12: G.player.look_input(Vector2(0.04, 0.0)); await T.frames(1)
	await T.wait(1.2); T.ok(Chat.of(G.player) == 0.0 and G.friends.who == j, "look round, and it is yours again while the friend goes on talking"); G.friends.stop()
	var was: bool = G.cfg.calm; G.cfg.calm = true; j = await T._meet("Juniper", 1); await T.wait(0.5); await T._go_on(j, 1); await T.frames(3); var q := G.player.cam.global_transform; await T.wait(0.8); var d := q.origin.distance_to(G.player.cam.global_position); T.ok(Chat.of(G.player) == 1.0 and d < 0.02, "calm picture: one cut, and then it holds still (%.0f mm)" % (d * 1000.0)); G.friends.stop(); await T.frames(3); T.ok(Chat.of(G.player) == 0.0, "and one cut back"); G.cfg.calm = was
	await T.crew(2); j = G.friends.npc("Juniper"); j.act = "idle"; j.act_t = 99.0; j.mode = "free"; j.position = G.world.at(3.0, 9.0); j.goal = j.position; G.friends.st.Juniper = {"i": 1, "s": "open", "day": 4, "v": 0}; G.players[0].position = G.world.at(3.3, 10.8); G.players[1].position = G.world.at(-4.0, 14.0); await T.wait(0.6); var o := G.players[1].cam.global_transform.origin; G.turn(G.players[0], func() -> void: G.friends.talk(j)); await T.wait(1.5)
	T.ok(Chat.of(G.players[0]) > 0.99 and Chat.of(G.players[1]) == 0.0 and o.distance_to(G.players[1].cam.global_position) < 0.4, "two of you: only the view of whoever is talking moves"); G.friends.stop(); T.tidy()
## Mouths move while somebody speaks, and are still again afterwards.
func t_art_face() -> void:
	T.fresh(); var x: Npc = G.main.npcs[0]; x.act = "idle"; x.act_t = 99.0; x.mode = "free"; x.giggle = 0.0; x.cheer = 0.0; x.stun = 0.0; x.plop = 0.0; x.charge = -1.0; x.mug = 0.0; G.friends.stop(); x.mien.talk = 0.0; var seen := [{}, 0, Face.SMILE]; await T.sim(0.2); T.ok(x.mien.shape == Face.SMILE, "a smile to begin with"); x.say("I have been up since before the snow stopped falling.", 4.0)
	await T.sim(1.4, func() -> void: seen[0][x.mien.shape] = 1; if x.mien.shape != seen[2]: seen[1] += 1; seen[2] = x.mien.shape)
	T.ok(seen[0].size() >= 3 and seen[1] >= 8, "the mouth moves while they speak (%d shapes, %d changes)" % [seen[0].size(), seen[1]]); await T.sim(3.0); T.ok(x.mien.shape == Face.SMILE, "and rests when they are done")
	var p := G.player; p.bonk(Vector3.FORWARD); await T.sim(0.1); T.ok(p.mien.shape == Face.OOF and p.mien.brows[0].position.y > p.mien._home, "a snowball: oof, and the brows go up")
func s_art_tpip() -> void: await _talk("Pip")
func s_art_tfire() -> void: # by the fire, both sitting
	var x: Npc = await T._meet("Bram", 1); var w := G.world.seats; x.seat = 4; x.act = "fire"; x.goal = w[4]; x.act_t = 99.0; x.mode = "sit"; x.position = w[4] + Vector3.UP * 0.02; x.yaw = G.yaw_of(-w[4]); G.player.position = w[5]; G.player.sit_at(w[5], -w[5]); await T.wait(0.8); await T._go_on(x, 1); await T.wait(1.7)
func s_art_tsplit() -> void:
	await T.crew(4); T._cap(true); G.world.set_time(0.12); var j := G.friends.npc("Wren"); j.act = "idle"; j.act_t = 99.0; j.mode = "free"; j.position = G.world.at(3.0, 9.0); j.goal = j.position; G.friends.st.Wren = {"i": 1, "s": "open", "day": 4, "v": 0}; T._look(G.players[0], 3.3, 10.8, 0.1); T._look(G.players[1], -4.0, 12.0, -0.6); T._look(G.players[2], 8.0, 13.0, 0.5); T._look(G.players[3], -2.0, 16.0, 0.2); await T.wait(0.6); G.turn(G.players[0], func() -> void: G.friends.talk(j)); await T.wait(1.6)
# ---------------------------------------------------------------- teams at a glance
## The same moment twice, with and without everything that says whose side somebody is on: what is different is what you can see of it.
func _both(n: String, d: float, tod: float) -> void:
	await _duel(d, tod); T._cap(false); await T.frames(3); await T.snap(n + "_a")
	for k: Kid in G.kids:
		k.ring.visible = false; var m := k.get_node_or_null("Mark") as Node3D
		if m: m.visible = false
	for b in G.balls.live: b.node.visible = false
	for k: Kid in G.kids: k.set_process(false); k.set_physics_process(false)
	G.main.set_physics_process(false); await T.frames(2); await T.snap(n + "_b"); T._cap(true); Engine.time_scale = 1.0; G.main.set_physics_process(true)
func s_fart_teams() -> void:
	for q: Array in [["t3d", 3.0, 0.16], ["t3n", 3.0, 0.64], ["t12d", 12.0, 0.16], ["t12n", 12.0, 0.64], ["t25d", 25.0, 0.16], ["t25n", 25.0, 0.64]]: await _both("art_" + q[0], q[1], q[2])
func t_art_teams() -> void:
	T.fresh(); G.cfg.game = 0; G.fight.begin(); await T.sim(4.4); var f := G.fight; var a: Kid = f.warm_team[0]; var w: Kid = f.warm_team[1]; var c: Kid = f.cool_team[0]
	var grey := func(m: Mesh) -> String:
		var v: PackedVector3Array = m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]; var far := 0.0
		for q in v: far = maxf(far, Vector2(q.x, q.z).length())
		return "%d corners, %.2f m wide" % [v.size(), far]
	T.ok(a.ring.mesh != c.ring.mesh and a.ring.mesh == w.ring.mesh, "each side has a ring of its own shape (%s; %s)" % [grey.call(a.ring.mesh), grey.call(c.ring.mesh)])
	var snow := func(k: Kid) -> bool: return k.head.get_node("Band").visible and k.head.get_node("Band/Snow").visible
	T.ok(f.warm_team.all(func(k: Kid) -> bool: return k.head.get_node("Band").visible and not snow.call(k)) and f.cool_team.all(snow), "plain hat bands here, snow on the bands there")
	T.at(World.ARENA.x - 12.0, 0.0, -PI / 2); c.crouch = false; var sees := func(p: Player, k: Kid) -> bool: var m := k.get_node_or_null("Mark") as Sprite3D; return m != null and m.visible and (m.layers & (1 << (10 + p.seat))) != 0
	c.set_physics_process(false); await T.frames(2); c.crouch = false; Badge.keep(c); Badge.keep(w); T.ok(sees.call(G.player, c) and not sees.call(G.player, w), "a rival wears a mark for you, a friend on your side does not"); c.crouch = true; Badge.keep(c); T.ok(not sees.call(G.player, c), "whoever ducks has no mark")
	var night: float = G.world.night; G.world.night = 0.0; var day := Badge.tone(1); G.world.night = 1.0; T.ok(day.get_luminance() < 0.45 and Badge.tone(1).get_luminance() > 0.55, "deep blue on snow by day, light blue at night"); G.world.night = night
	G.player.ammo = 3; G.player.throw_at(Vector3(4, 5, 0)); var b: Balls.Ball = G.balls.live[-1]; T.ok(b.node.get_node("Rim").visible, "a snowball in a fight has a dark rim"); f.leave(); await T.sim(0.3)
	T.ok(G.kids.all(func(k: Kid) -> bool: return not k.ring.visible and (k.head.get_node_or_null("Band") == null or not k.head.get_node("Band").visible) and (k.get_node_or_null("Mark") == null or not k.get_node("Mark").visible)), "and afterwards everybody is dressed as before"); G.player.ammo = 3; G.player.throw_at(Vector3(4, 5, 0)); T.ok(not G.balls.live[-1].node.get_node("Rim").visible, "no rim outside a fight"); G.balls.clear()
	var was: bool = G.cfg.rivals; G.cfg.rivals = true; await T.crew(4); G.fight.begin(); await T.sim(0.4); await T.frames(3); var good := 0
	for n in G.split.panes: if Badge.NAMES[n.who.team] in n.tag_l.text and n.who.kname in n.tag_l.text: good += 1
	T.ok(good == 4, "a shared screen: every corner says who you are and whose side you are on (%s)" % [G.split.panes.map(func(n: Pane) -> String: return n.tag_l.text)]); var right := true
	for p in G.players: for k: Kid in f.warm_team + f.cool_team: Badge.keep(k); if k != p and sees.call(p, k) == (k.team == p.team): right = false
	T.ok(right, "and everybody sees marks over their own rivals only"); G.fight.leave(); await T.frames(3); T.ok(G.split.panes.all(func(n: Pane) -> bool: return n.tag_l.text == n.who.kname), "after the match it is just your name again"); G.cfg.rivals = was; T.tidy()
## Each new movement in a row of pictures from the side.
func _strip(n: String, sec: float, each: Callable, count := 6) -> void: # an eye of its own, so that the game goes on as always
	var eye := Camera3D.new(); eye.fov = 40.0; G.main.add_child(eye); eye.make_current()
	await T.film("art_" + n, sec, count, func() -> void: each.call(); var q := G.player.position; eye.global_transform = Transform3D(Basis(), q + Vector3(-1.9, 1.0, -2.3)).looking_at(q + Vector3.UP * 0.55); eye.reset_physics_interpolation())
	G.player.cam.make_current(); eye.queue_free()
func s_fart_moves() -> void:
	T.play(); G.world.set_time(0.12); G.main.photo = true; var p := G.player; for n: Npc in G.main.npcs: n.position = G.world.at(-30, 40)
	G.dog.mode = "x"; G.dog.position = G.world.at(-30, 38); var go := func(w: Vector3) -> Callable: return func() -> void: p.wish = w; p.face = 0.0
	for c: Array in [["side", Vector3.RIGHT], ["back", Vector3.BACK]]: T.at(0, 30, 0.0); await T.sim(0.8, go.call(c[1])); await _strip(c[0], 0.34, go.call(c[1]))
	for c: Array in [["f", 0.0], ["b", PI], ["l", -PI / 2], ["r", PI / 2]]: # where it comes from, seen from the front left
		T.at(0, 30, 0.0); p.wish = Vector3.ZERO; p.face = NAN; p.plop = 0.0; await T.sim(1.0); p.bonk(Vector3.BACK.rotated(Vector3.UP, c[1])); p.stun = 0.0; p._shot = null; p.plop = 1.15; await _strip("fall" + c[0], 1.05, func() -> void: p.wish = Vector3.ZERO)
# ---------------------------------------------------------------- the opening
func _dawn(calm := false) -> void: # a brand-new save, straight from the title
	T.at(3.6, 4.4, 0.7); G.player.cam_yaw = 0.6; G.main.to_title(); await T.frames(2); G.cfg.erase("met"); G.cfg.calm = calm; Opening.force = true; await T.frames(2); G.main.start_play(); await T.frames(2)
func t_art_opening() -> void:
	T.fresh(); var had: Variant = G.cfg.get("met"); var calm: bool = G.cfg.calm; await _dawn(); var m := G.main; T.ok(m.state == "opening", "a new save begins up on Big Hill (%s)" % G.cam.global_position); T.ok(G.cam.global_position.y > 15.0, "high above the village"); T.ok(not G.ui.hud.visible and m.lesson.hold, "with nothing in the way, and the first lesson waits")
	var p := G.player; var o := {"t": 0.0, "low": INF, "in": 0, "jump": 0.0, "last": G.cam.global_position, "stood": p.position, "far": 0.0}
	while m.state == "opening" and o.t < 12.0:
		await T.frames(1); o.t += 1 / 60.0; var c := G.cam.global_position; o.low = minf(o.low, c.y - G.world.ground(c.x, c.z)); if not G.world.touch(c, 0.3).is_empty(): o.in += 1
		o.jump = maxf(o.jump, c.distance_to(o.last)); o.last = c
	T.ok(o.t > 6.0 and o.t < 9.2, "%.1f seconds later it is your own view" % o.t); T.ok(o.low > 0.6 and o.in == 0, "never through the snow or a tree (%.1f m at the lowest, %d pictures inside something)" % [o.low, o.in]); T.ok(p.stun > 0.0 or p.cap.visible, "and a friend's snowball has landed on your hat"); var pip := G.friends.npc("Pip"); T.ok(G.ui.bubbles.has(pip), "Pip says good morning")
	var c0 := G.cam.global_position; await T.frames(3); T.ok(c0.distance_to(G.cam.global_position) < 0.5, "no jump at the end (%.0f cm)" % (c0.distance_to(G.cam.global_position) * 100.0)); T.ok(m.state == "play" and G.world.stage < 0.0 and G.ui.hud.visible and not m.lesson.hold, "the day begins, and the first lesson with it")
	m.to_title(); await T.frames(3); m.start_play(); await T.frames(3); T.ok(m.state == "play", "only once")
	await _dawn(); await T.sim(1.0); var e := InputEventKey.new(); e.keycode = KEY_K; e.physical_keycode = KEY_K; e.pressed = true; Input.parse_input_event(e); await T.frames(3); T.ok(m.state == "play" and Opening.now == null and G.world.stage < 0.0, "any button skips it"); var q := e.duplicate(); q.pressed = false; Input.parse_input_event(q); await T.sim(1.0); T.ok(m.state == "play" and p.vel.length() < 0.1, "and does nothing else")
	await _dawn(true); T.ok(m.state == "play", "a calm picture: no flight at all"); G.cfg.calm = calm; Opening.force = false
	if had == null: G.cfg.erase("met")
	else: G.cfg.met = had
	G.friends.npc("Pip").act_t = 0.1
func s_fart_opening() -> void:
	G.cfg.erase("met"); Opening.force = true; await _dawn(); var i := 0
	for at: float in [0.3, 1.6, 2.9, 4.0, 5.0, 6.0, 6.8, 7.2, 8.0]:
		while Opening.now and Opening.now.t < at - 0.35: await T.frames(1)
		if at > 7.9: await T.sim(0.4)
		T._cap(false); await T.frames(3); await T.snap("art_open_%d" % i); T._cap(true); i += 1
	Opening.force = false
# ---------------------------------------------------------------- the picture at the end of a match
func _won() -> void: T.fresh(); G.cfg.game = 0; G.cfg.time = 0; G.world.set_time(0.16); G.fight.begin(); await T.sim(4.4); T.at(World.ARENA.x - 3.0, 6.5, -PI / 2, -0.1); G.fight.wins = [1, 1]; G.fight.score = [7, 6]; G.player.tally = {"catch": 3, "bonk": 4}; G.fight.on_hit(G.player, G.fight.cool_team[0])
func t_art_group() -> void:
	await _won(); var p := G.player; var f := G.fight; T.ok(f.state == "end", "the match is over"); var at := p.position; await T.sim(0.6); T.ok(Group.last == 0, "the last bonk has a moment of its own"); await T.sim(2.6)
	var close := f.warm_team.filter(func(k: Kid) -> bool: return k.position.distance_to(p.position) < 2.2).size() + f.cool_team.filter(func(k: Kid) -> bool: return k.position.distance_to(p.position) < 2.2).size()
	T.ok(Group.last >= 5 and close >= 5 and p.position.distance_to(at) < 0.3, "then everybody stands round you, and you stayed where you were (%d of them)" % close); await T.frames(2); var c := G.player.cam; var toward := (c.global_position - p.position).normalized(); T.ok(G.fwd(p.yaw).dot(G.flat(toward).normalized()) > 0.8, "the camera looks you in the face")
	var card := Rect2(G.ui.prize_p.position, G.ui.prize_p.size); var hid := 0; for k: Kid in f.warm_team + f.cool_team: if c.is_position_in_frustum(k.position + Vector3.UP) and card.has_point(c.unproject_position(k.position + Vector3.UP * k.size)): hid += 1
	T.ok(card.position.x >= 10.0 and card.size.x > 300.0, "the prizes can be read (%s)" % card); T.ok(hid == 0, "nobody's face is behind the card (%d are)" % hid); T.ok(f.warm_team.all(func(k: Kid) -> bool: return k.cheer > 0.0), "and the winners cheer"); f.again(); await T.sim(0.3); T.ok(f.state == "count", "one button plays it again")
	await _won(); p.wish = Vector3.FORWARD; await T.sim(1.6, func() -> void: p.wish = Vector3.FORWARD); T.ok(Group.last == 0, "whoever walks off is not called back for a picture"); p.wish = Vector3.ZERO; f.leave(); await T.sim(0.2)
func s_art_group() -> void: await _won(); await T.sim(3.4)
