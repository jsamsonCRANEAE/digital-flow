extends RefCounted
## A red dragon: the egg on the hill, riding, flying between the pines and over the roofs, landing, and two on its back.
## groups: dragon_egg,dragon_save dragon_fly dragon_wild dragon_two dragon_follow dragon_pines
var T: Node

func start(met := true) -> void: T.fresh(); T._hands(); G.dragon.restore({"met": met, "title": "Rowan" if met else "", "offered": met, "rides": 3}); G.dragon._hint = 9999.0; T.play(); G.main.using_pad = false
func end() -> void:
	for a: String in G.main.acts: Input.action_release(a)
	for p in G.players: G.dragon.off(p)
	G.dragon.restore({}); G.dragon.position = G.dragon.spot(); T.tidy(); T.play(); T._hands_off()
func sky(x: float, z: float, h: float, yaw := 0.0) -> void: var d := G.dragon; d.position = G.world.at(x, z, h); d.air = true; d._air_t = 2.0; d.yaw = yaw; d.vy = 0.0; d.reset_physics_interpolation()

func t_dragon_egg() -> void:
	start(false); var d := G.dragon; var p := G.player; await T.sim(0.5); T.ok(not d.met and d._nest != null and not d.body.visible, "an egg on Big Hill"); T.ok(G.world.push_out(d.spot(), 0.1).distance_to(d.spot()) > 0.3 and absf(d.spot().y - G.world.ground(d.spot().x + 1.0, d.spot().z)) < 0.8, "in a nest, on level ground (%.1f m up)" % d.spot().y)
	G.days.n = 3; d._hint = 0.0; await T.sim(0.5); G.ui.hush(); d._hint = 0.0; await T.sim(0.8); T.ok("smoke" in G.ui.toast_l.text, "you are told about the smoke (%s)" % G.ui.toast_l.text); var s := d.spot(); p.position = G.world.at(s.x + 1.2, s.z); await T.sim(0.4); var o: Array = G.main.options(); T.ok(o.size() > 1 and o[1].begins_with("Warm the egg"), "warm it (%s)" % str(o.slice(0, 2)))
	(o[2] as Callable).call(); var small := 9.0; var t := 0.0
	while not d.met and t < 12.0: await T.sim(1.0 / 60.0); t += 1.0 / 60.0; if d.body.visible: small = minf(small, d.grow)
	T.ok(d.met and small < 0.32 and d.grow == 1.0, "it hatches small and is grown up %.1f seconds later" % t); T.ok(d._nest == null and G.world.dyn.all(func(c: Dictionary) -> bool: return c.kind != "nest"), "the nest is gone"); T.ok(G.ui.ban_a.text == "A dragon", "and says who it is"); await T.sim(0.5); p.position = G.world.push_out(d.position + Basis(Vector3.UP, d.yaw) * Vector3(1.0, 0, 0.1), 0.3); await T.sim(0.2); o = d.offer(p); T.ok(o.size() > 1 and o[1] == "Climb on the dragon", "and lets you climb on at once (%s)" % str(o.slice(0, 2))); end()
func t_dragon_save() -> void:
	start(); var d := G.dragon; d.christen("Cinder"); var s: Dictionary = d.dump(); d.restore({}); T.ok(not d.met and d.called() == "the dragon", "a new start: no dragon"); d.restore(s); T.ok(d.met and d.title == "Cinder" and d.rides == 3 and d.body.visible, "back from the save: Cinder"); var st := Store.new(); var path := "user://dragon_test.cfg"; st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "dragon": s}}); T.ok(Store.new().open(path).day.dragon == s, "through the save file and back"); DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	T.ok(Dragon.NAMES.all(func(q: Array) -> bool: return q[0].length() <= 14), "every name fits"); end()

func t_dragon_fly() -> void: # with the keys, like anybody
	start(); var d := G.dragon; var p := G.player; d.position = G.world.at(0, 28); d.yaw = 0.0; T.at(1.1, 28.1, 0.0); await T.sim(0.3); T.key(KEY_E, true); await T.sim(0.1); T.key(KEY_E, false); await T.sim(0.6); T.ok(d.rider == p and p.mode == "ride", "E: up you get"); T.ok(G.main.options()[4] == "Fly!", "and there is a word for what comes next"); T.key(KEY_W, true); await T.sim(1.2); T.ok(d.sp > 1.5 and not d.air, "it walks (%.1f m/s)" % d.sp); T.key(KEY_W, false)
	G.days.today = ["fly"]; T.key(KEY_SPACE, true); await T.sim(2.0); T.key(KEY_SPACE, false); T.ok(G.days.done("fly"), "that was the idea for today"); T.ok(d.air and d._height() > 5.0, "hop, and you fly: %.1f m up after two seconds" % d._height()); await T.sim(1.5); var h: float = d.position.y; await T.sim(2.0); T.ok(absf(d.position.y - h) < 0.6, "let go, and it keeps its height (%.2f m)" % (d.position.y - h)); T.key(KEY_W, true); await T.sim(2.0); T.ok(d.sp > 7.0, "forward (%.1f m/s)" % d.sp); T.key(KEY_SHIFT, true); await T.sim(2.0); T.ok(d.sp > 11.0, "and fast (%.1f m/s)" % d.sp); T.key(KEY_SHIFT, false); T.key(KEY_W, false)
	var y := d.yaw; T.key(KEY_D, true); await T.sim(1.0); T.key(KEY_D, false); T.ok(absf(wrapf(d.yaw - y, -PI, PI)) > 0.8, "it turns (%.0f degrees in a second)" % rad_to_deg(absf(wrapf(d.yaw - y, -PI, PI)))); T.key(KEY_SPACE, true); await T.sim(12.0); T.key(KEY_SPACE, false); T.ok(d._height() > 38.0 and d._height() < Dragon.TOP + 1.0, "there is a top to the sky (%.0f m)" % d._height()); await T.sim(1.0); T.key(KEY_R, true); await T.sim(0.1); T.key(KEY_R, false); T.ok(d._fire > 0.0 or d._cool > 0.0, "a warm breath")
	T.key(KEY_E, true); await T.sim(0.1); T.key(KEY_E, false); var t := 0.0
	while d.air and t < 20.0: await T.sim(0.1); t += 0.1
	T.ok(not d.air and d.rider == p, "E: it comes down by itself, in %.0f seconds, and you still sit on it" % t); T.ok(absf(d.position.y - G.world.ground(d.position.x, d.position.z)) < 0.05, "on the snow"); await T.sim(0.5); T.key(KEY_E, true); await T.sim(0.1); T.key(KEY_E, false); await T.sim(0.2); T.ok(d.rider == null and p.mode == "free" and absf(p.position.y - G.world.ground(p.position.x, p.position.z)) < 0.1, "E: and down"); T.ok(G.days.mine().get("flown", 0.0) > 60.0, "the diary knows how far (%d m)" % G.days.mine().get("flown", 0.0)); end()

## Two minutes of somebody pressing everything: never through a tree or a roof, never under the snow, never out of the hollow.
func t_dragon_wild() -> void:
	start(); var d := G.dragon; var p := G.player; var f := FileAccess.open_compressed(Rays.DAT, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); f.get_buffer(256 * 16); var g := f.get_buffer(Rays.GRID.x * Rays.GRID.y * Rays.GRID.z * 2); var full := func(a: Vector3) -> bool: var q := Vector3i(((a - Rays.ORIGIN) / 0.25).floor()); return q.x >= 0 and q.y >= 0 and q.z >= 0 and q.x < Rays.GRID.x and q.y < Rays.GRID.y and q.z < Rays.GRID.z and g[(q.z * Rays.GRID.y * Rays.GRID.x + q.y * Rays.GRID.x + q.x) * 2] != 0
	d.position = G.world.at(0, 28); d.mount(p); sky(0, 28, 6.0); var bad := 0; var all := 0; var deep := 0.0; var out := 0.0; var where := []; seed(int(OS.get_environment("DRAGON_SEED")) if OS.has_environment("DRAGON_SEED") else 5); var keys := ["up", "down", "left", "right", "jump", "crouch", "run"]; var jump := 0.0; var leap := ""; var was := d.position; var lands := 0
	for i in 120:
		for a: String in keys: Input.action_release(a)
		for a: String in keys: if randf() < {"up": 0.7, "run": 0.3, "crouch": 0.32, "jump": 0.22}.get(a, 0.25): Input.action_press(a)
		p.cam_yaw += randf_range(-0.9, 0.9)
		for k in 60:
			await T.sim(1.0 / 60.0); all += 1; var far := d.position.distance_to(was) - maxf(d.vel.length(), 6.0) / 60.0
			if far > jump:
				jump = far; leap = "%s to %s, %s" % [was.snappedf(0.01), d.position.snappedf(0.01), "in the air" if d.air else "on the ground"]
			was = d.position; deep = maxf(deep, G.world.ground(d.position.x, d.position.z) - d.position.y); out = maxf(out, Vector2(d.position.x, d.position.z).distance_to(World.within(d.position.x, d.position.z)))
			if d.air and d._height() > 0.8 and (full.call(d.position + Vector3(0, 0.75, 0)) or full.call(d.position + Vector3(0, 1.3, 0))): bad += 1; if where.size() < 5: where.append(d.position.snappedf(0.1))
		if not d.air: lands += 1; if d.rider and randf() < 0.6: d._take_off()
	for a: String in keys: Input.action_release(a)
	T.ok(bad < all * 0.004, "its body was inside something for %d of %d moments %s" % [bad, all, str(where)]); T.ok(deep < 0.05 and out < 0.1, "never under the snow, never outside (%.2f, %.2f)" % [deep, out]); T.ok(jump < 0.35, "and no sudden jumps (%.2f m: %s)" % [jump, leap]); T.ok(d.rider == p and lands > 0, "you are still on it, after %d landings" % lands); end()

## Wherever pines stand so close together that their branches touch: into the gap, from twelve sides and at three heights.
func t_dragon_pines() -> void:
	start(); var d := G.dragon; var p := G.player; var f := FileAccess.open_compressed(Rays.DAT, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); f.get_buffer(256 * 16); var g := f.get_buffer(Rays.GRID.x * Rays.GRID.y * Rays.GRID.z * 2); var full := func(a: Vector3) -> bool: var q := Vector3i(((a - Rays.ORIGIN) / 0.25).floor()); return q.x >= 0 and q.y >= 0 and q.z >= 0 and q.x < Rays.GRID.x and q.y < Rays.GRID.y and q.z < Rays.GRID.z and g[(q.z * Rays.GRID.y * Rays.GRID.x + q.y * Rays.GRID.x + q.x) * 2] != 0
	d.position = G.world.at(0, 28); d.mount(p); sky(0, 28, 6.0); var gaps := []; var tr := G.world.trees
	for i in tr.size(): # the middle of every three that touch, where somebody could fly
		var near := tr.filter(func(o: Dictionary) -> bool: return Vector2(o.pos.x - tr[i].pos.x, o.pos.z - tr[i].pos.z).length() < o.wide + tr[i].wide + 1.2); if near.size() < 3: continue
		var m := Vector2.ZERO; for o: Dictionary in near: m += Vector2(o.pos.x, o.pos.z) / near.size()
		if World.within(m.x, m.y) == m and not gaps.any(func(q: Vector2) -> bool: return q.distance_to(m) < 3.0): gaps.append(m)
	gaps.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_to(Vector2(-55.0, -10.4)) < b.distance_to(Vector2(-55.0, -10.4))); gaps = gaps.slice(0, 4); var bad := 0; var all := 0; var jump := 0.0; var worst := Vector3.ZERO
	for m: Vector2 in gaps: for k in 12: for h: float in [1.4, 3.2, 7.0]:
		var way := Vector3(cos(k * TAU / 12.0), 0, sin(k * TAU / 12.0)); var from := Vector3(m.x, 0, m.y) + way * (7.0 if h < 7.0 else 0.15 * k);      # from the sides, and straight down
		var w := World.within(from.x, from.z); if w.distance_to(Vector2(from.x, from.z)) > 0.1: continue
		sky(from.x, from.z, h); d.yaw = G.yaw_of(-way); p.cam_yaw = d.yaw; d.sp = 7.0 if h < 7.0 else 1.0; d.vy = 0.0; Input.action_release(p.act("crouch")); var was := d.position
		if h > 3.0: Input.action_press(p.act("crouch"))      # sinking into it from above
		for i in 110:
			if i < 60: p.cam_yaw = G.yaw_of(Vector3(m.x - d.position.x, 0, m.y - d.position.z))
			await T.sim(1.0 / 60.0); all += 1; var j := d.position.distance_to(was) - maxf(d.vel.length(), 6.0) / 60.0; was = d.position
			if i > 2 and j > jump:
				jump = j; worst = d.position
			if d.air and d._height() > 0.8 and i > 4 and (full.call(d.position + Vector3(0, 0.75, 0)) or full.call(d.position + Vector3(0, 1.3, 0))): bad += 1
	Input.action_release(p.act("crouch")); T.ok(gaps.size() > 0, "%d places where three pines touch" % gaps.size()); T.ok(bad < all * 0.01, "flying in from every side: inside the branches for %d of %d moments" % [bad, all]); T.ok(jump < 0.35, "and no sudden jumps (%.2f m, at %s)" % [jump, worst.snappedf(0.1)]); T.ok(d.rider == p, "you are still on it"); end()
func t_dragon_two() -> void:
	T.fresh(); T._hands(); await T.crew(3); var d := G.dragon; d.restore({"met": true, "title": "Rowan", "offered": true, "rides": 5}); d.position = G.world.at(0, 28); d.yaw = 0.0; var P := G.players; P[0].position = G.world.at(1.1, 28.1); P[1].position = G.world.at(-1.1, 28.2); await T.sim(0.3); d.mount(P[0]); await T.sim(0.5); var o := d.offer(P[1]); T.ok(o.size() > 1 and o[1] == "Climb up behind %s" % P[0].kname, "there is room behind (%s)" % str(o.slice(0, 2))); (o[2] as Callable).call(); await T.sim(0.3); T.ok(d.second == P[1] and P[1].mode == "pillion" and d.offer(P[2]).is_empty(), "two is all it carries")
	d._take_off(); d.vy = 5.0; await T.sim(1.5); T.ok(d.air and P[1].position.distance_to(P[0].position) < 0.8 and P[1].position.y > 3.0, "both are up there (%.1f m)" % P[1].position.y); G.main._drop(P[0]); await T.sim(0.2); T.ok(d.rider == P[1] and P[1].mode == "ride" and P[0].mode == "free" and P[0].position.y < 1.0, "the first one goes in: the second has the reins"); G.party.leave(P[1]); await T.sim(0.3); T.ok(d.rider == null and G.players.size() == 2, "and then nobody"); await T.sim(6.0); T.ok(not d.air, "it finds its way down by itself")
	d.position = G.world.at(0, 28); d.air = false; d.mount(G.players[0]); G.main.start_fight(); await T.sim(0.5); T.ok(d.rider == null and G.players[0].in_fight and G.players[0].mode == "free", "a snowball fight is on foot"); G.fight.leave(); d.mount(G.players[0]); d._take_off(); await T.sim(1.0); G.main._morning(); T.ok(d.rider == null and not d.air and G.players.all(func(p: Player) -> bool: return p.mode == "free" and absf(p.position.y - G.world.ground(p.position.x, p.position.z)) < 0.2), "and in the morning everybody starts from the snow"); end()
func t_dragon_follow() -> void:
	start(); var d := G.dragon; var p := G.player; d.position = G.world.at(0, 28); T.at(3, 28, 0.0); await T.sim(1.0); p.position = G.world.at(20, 24); var t := 0.0; var up := 0.0
	while (d.air or G.flat(d.position - p.position).length() > 8.0) and t < 20.0: await T.sim(0.1); t += 0.1; up = maxf(up, d._height())
	T.ok(not d.air and G.flat(d.position - p.position).length() < 8.0 and up > 1.0, "you walk off, and it flies after you (%.0f s, %.1f m up)" % [t, up]); var o := G.balls.spawn(p, d.position + Vector3(0, 1.0, 4.0), Vector3(0, 1, -9)); await T.sim(1.0); T.ok(d.met, "a snowball does it no harm"); o = null
	d.position = G.world.at(World.ARENA.x, World.ARENA.y); d.air = false; G.main.start_fight(); t = 0.0; await T.sim(0.5); while (d.air or absf(d.position.x - World.ARENA.x) < 16.0) and t < 15.0: await T.sim(0.1); t += 0.1
	T.ok(not d.air and absf(d.position.x - World.ARENA.x) >= 16.0, "it leaves the snowball field to you, and watches from the edge (%.0f s, %s)" % [t, d.position.snappedf(0.1)]); G.fight.leave(); end()

func look(from: Vector3, to: Vector3, fov := 48.0) -> void: var c := Camera3D.new(); c.fov = fov; c.far = 420; T.add_child(c); c.global_position = from; c.look_at(to); c.make_current(); c.reset_physics_interpolation(); G.ui.visible = false; G.main.photo = true
func s_dragon_side() -> void: T.fresh(); G.world.set_time(0.19); G.dragon.restore({"met": true}); T.play(); var d := G.dragon; d.position = G.world.at(4, 8.6); d.yaw = PI / 2 + 0.25; d.t = 60.0; T.at(2.0, 10.4, 0.6); d.pal = G.player; await T.sim(1.0); look(d.position + Vector3(-0.6, 1.9, 5.2), d.position + Vector3(-0.2, 0.95, 0)); await T.frames(8)
func s_dragon_face() -> void: T.fresh(); G.world.set_time(0.19); G.dragon.restore({"met": true}); T.play(); var d := G.dragon; d.position = G.world.at(4, 8.6); d.yaw = PI; d.t = 60.0; T.at(5.6, 11.0, 0.0); d.pal = G.player; await T.sim(1.0); look(d.position + Vector3(-1.5, 1.8, 3.9), d.position + Vector3(0, 1.2, 0)); await T.frames(8)
func s_dragon_fly() -> void: T.fresh(); G.world.set_time(0.20); G.dragon.restore({"met": true, "rides": 9}); T.play(); var d := G.dragon; d.position = G.world.at(-14, 24); d.mount(G.player); d.position = G.world.at(-14, 24, 9.0); d.air = true; d._air_t = 2.0; d.yaw = -0.6 + PI * 0.0; G.main.drive = true; Input.action_press("up"); Input.action_press("jump"); G.player.cam_yaw = -0.6; G.player.cam_pitch = -0.20; await T.sim(1.1); G.ui.hush(); await T.frames(6)
func s_dragon_air() -> void: await s_dragon_fly(); var d := G.dragon; await T.sim(0.2); T.get_tree().paused = true; look(d.position + Basis(Vector3.UP, d.yaw) * Vector3(4.6, 1.0, -4.0), d.position + Vector3(0, 0.9, 0), 55.0); await T.frames(2)
func s_dragon_egg() -> void: T.fresh(); G.world.set_time(0.37); G.dragon.restore({}); T.play(); var s := G.dragon.spot(); T.at(s.x + 1.3, s.z + 0.6, 0.0); G.player.yaw = G.yaw_of(s - G.player.position); await T.sim(3.0); look(s + Vector3(1.6, 1.5, 3.4), s + Vector3(0.3, 0.45, 0)); await T.frames(8)
func s_pic_two() -> void:
	T.fresh(); await T.crew(2); G.world.set_time(0.20); G.dragon.restore({"met": true, "title": "Rowan", "offered": true, "rides": 9}); T.play(); var d := G.dragon; d.position = G.world.at(-6, 26); d.mount(G.players[0]); d.mount(G.players[1]); d.position = G.world.at(-6, 26, 11.0); d.air = true; d._air_t = 2.0; d.yaw = -0.5; d.sp = 8.0; d.vy = 1.0; G.main.drive = true; Input.action_press("up"); G.players[0].cam_yaw = -0.5; await T.sim(0.9); T.get_tree().paused = true; look(d.position + Basis(Vector3.UP, d.yaw) * Vector3(-3.8, 1.5, -3.6), d.position + Vector3(0, 1.0, 0), 58.0); await T.frames(4)
func s_pic_puff() -> void:
	T.fresh(); G.world.set_time(0.40); G.dragon.restore({"met": true, "title": "Rowan", "offered": true, "rides": 9}); T.play(); var d := G.dragon; d.position = G.world.at(3, 9.5); d.yaw = PI / 2 + 0.4; d.t = 60.0; T.at(0.4, 9.3, 0.0); G.player.yaw = -PI / 2; d.pal = G.player; await T.sim(1.0); d._breathe(); await T.sim(0.32); look(d.position + Vector3(-1.4, 1.5, 4.8), d.position + Vector3(-1.2, 1.0, 0), 50.0); await T.frames(4)
func s_pic_lane() -> void:
	T.fresh(); G.world.set_time(0.62); G.dragon.restore({"met": true, "title": "Rowan", "offered": true, "rides": 9}); T.play(); await T.sim(1.0); var d := G.dragon; d.position = G.world.at(16, 40); d.mount(G.player); d.position = G.world.at(16, 40, 10.0); d.air = true; d._air_t = 2.0; d.yaw = -PI / 2; d.sp = 8.0; G.main.drive = true; Input.action_press("up"); G.player.cam_yaw = -PI / 2; await T.sim(1.0); T.get_tree().paused = true; look(d.position + Vector3(-5.2, 2.4, 2.6), d.position + Vector3(3.0, -0.4, -0.8), 60.0); await T.frames(4)
