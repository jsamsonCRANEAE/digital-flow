extends Node
## Developer harness: `-- --shot=name,name --out=dir` takes scripted screenshots, `-- --test=name` runs logic checks.
var args: PackedStringArray; var out := "user://"

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in args: if a.begins_with("--out="): out = a.substr(6)
	for a in args:
		if a.begins_with("--shot="): _shots(a.substr(7).split(","))
		elif a.begins_with("--test="): _tests(a.substr(7).split(","))

func wait(s: float) -> void: await get_tree().create_timer(s).timeout
func frames(n: int) -> void: for i in n: await get_tree().process_frame
var spin := 0.0
func _process(_dt: float) -> void: if spin != 0.0 and G.player: G.player.cam_yaw += spin
func snap(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(n + ".png")); print("shot ", n)
func at(x: float, z: float, yaw: float, pitch := -0.16) -> void:
	var p := G.player; if G.main.sled.rider: G.main.sled.dismount()
	p.charge = -1.0; p.mug = 0.0; G.builds.set_down(p) if p.mode == "roll" else null; p.mode = "free"; p.position = G.world.at(x, z); p.yaw = yaw; p.cam_yaw = yaw; p.cam_pitch = pitch; p.vel = Vector3.ZERO; p._focus = Vector3.ZERO

func _shots(names: PackedStringArray) -> void:
	if args.has("--lite"): get_viewport().msaa_3d = Viewport.MSAA_DISABLED; RenderingServer.directional_shadow_atlas_set_size(2048, true)
	for a in args: if a.begins_with("--rt="): var v := a.substr(5).split_floats(","); G.rays.set_tier(Vector4(v[0], v[1], v[2], v[3]))
	for a in args: if a.begins_with("--quality="): G.cfg.quality = int(a.substr(10)); G.pace.apply()
	for a in args: if a.begins_with("--k="): G.pace.k = float(a.substr(4)); G.pace.apply(); print("    drawn at ", get_viewport().scaling_3d_scale)
	if args.has("--nolens"): G.rays.lens.enabled = false
	for a in args: if a.begins_with("--env="): for q in a.substr(6).split(","): G.world.env.set(q.split(":")[0], str_to_var(q.split(":")[1]))
	get_viewport().disable_3d = true   # only the frames we keep are worth drawing on a software GPU
	await wait(0.9)
	for n in names:
		spin = 0.0; await call("s_" + n); if n.begins_with("f") and n != "face" and n != "fightmenu" or n == "inkcost": continue
		get_viewport().disable_3d = false; await frames(3); await snap(n); get_viewport().disable_3d = true
	get_tree().quit()
func s_title() -> void: await wait(2.5)
func s_wardrobe() -> void: G.ui.show_wardrobe(); await wait(2.5)
func play() -> void: G.fight.leave(); G.main.photo = false; G.main._guide = 0; G.main.start_play(); G.main._guide = 0
## A brand-new game, whatever the test before this one left behind.
func fresh() -> void:
	var d := G.days; d.restore({"n": 1, "sow": 7, "today": [], "got": {}, "good": false, "log": {}, "book": [], "left": {}, "gifts": [], "gift": "", "gift_at": Vector2.INF, "found": false, "finds": [], "told": false, "tod": Days.MORNING, "hurry": -1.0})
	d.place(true); G.world.air = d.sky(); G.main.done = {}; G.main.bot = true; G.main.drive = false; G.cfg.time = 0
	for q: Builds.Pile in G.builds.piles.duplicate(): G.world.dyn.erase(q.col); G.builds.piles.erase(q); q.queue_free()
	play(); G.ui.refresh_list()
func s_green() -> void: play(); at(5.5, 7.0, 0.65); await wait(1.5)
func s_face() -> void:
	play(); at(3.0, 6.0, 0.7); G.main.photo = true; await wait(1.0)
	G.main.state = "x"; var p := G.player; p.look_at_p = Vector3.INF
	for i in 3: var n := G.main.npcs[i]; n.position = G.world.at(3.9 + i * 0.75, 6.2); n.set_meta("x", 1); n.mode = "free"; n.act = "idle"; n.act_t = 99; n.yaw = PI + 0.7; n.goal = n.position
	G.cam.global_transform = Transform3D(Basis(), p.position + Vector3(-0.2, 1.15, 0) + Basis(Vector3.UP, 0.7) * Vector3(0.6, 0, 3.4)).looking_at(p.position + Vector3(0.9, 0.7, 0.1)); G.cam.fov = 40
	p.yaw = 0.7 + PI; await wait(0.4)
func s_throw() -> void:
	play(); at(6, 9, 0.5, -0.05); G.player.ammo = 4; await wait(0.6); G.player.charge = 0.7; G.player.face = 0.5; await wait(0.5)
func s_night() -> void: G.world.set_time(0.64); G.cfg.time = 3; play(); at(7.0, 8.5, 0.75, 0.02); await wait(1.5)
func s_dusk() -> void: G.world.set_time(0.37); G.cfg.time = 2; play(); at(-9.0, 13.0, -0.6, -0.08); await wait(1.5)
func s_arena() -> void: play(); G.fight.begin(); await wait(6.5)
func s_clash() -> void: # a staged moment in a fight: one of us throwing, one of them hit
	play(); G.fight.begin(); await wait(5.0); var p := G.player; G.fight.time = 100.0; at(28.5, 0.6, -PI / 2, -0.12)
	for i in 3: var n := G.main.npcs[2 + i]; n.position = G.world.at(33.5 + i * 0.9, -1.6 + i * 1.7); n.act = "peek"; n.act_t = 9.0; n.crouch = false
	await sim(0.5); p.charge = 1.0; p.face = -PI / 2; await sim(0.25)
	var f := G.main.npcs[3]; p.ammo = 3; p.throw_at(Balls.solve(p.hand(), f.chest(), 18.0)); await sim(0.32)
func s_inflight() -> void: await s_clash(); var f := G.main.npcs[4]; G.player.ammo = 3; G.player.throw_at(Balls.solve(G.player.hand(), f.chest() + Vector3(0, 0.6, 0.5), 17.0)); G.main.npcs[1].throw_at(Balls.solve(G.main.npcs[1].hand(), f.chest(), 15.0)); await sim(0.14)
func s_spread() -> void: play(); at(30.5, 6.0, -PI / 2 - 0.5, -0.2); G.fight.begin(); at(27.0, 7.0, -PI / 2 + 0.35, -0.2); await sim(0.75)
func s_nclash() -> void: G.world.set_time(0.64); G.cfg.time = 3; await s_clash()
func s_inkcost() -> void: # what the ink costs, same view, alternating
	await s_clash(); get_viewport().disable_3d = false; get_tree().paused = true; var sum := [0.0, 0.0]
	for r in 6: for k in 2: G.cfg.ink = k; await frames(2); var t0 := Time.get_ticks_usec(); await frames(4); RenderingServer.force_sync(); sum[k] += (Time.get_ticks_usec() - t0) / 24000.0
	print("    shot inkcost: off %.0f ms, soft %.0f ms a frame here" % sum); G.cfg.ink = 1; get_tree().paused = false
func s_wind() -> void: await s_clash(); G.player.ammo = 3; G.player.charge = 1.0; for i in 20: G.player.charge = 1.0; G.player.face = -PI / 2; await get_tree().physics_frame
func film(n: String, sec: float, count: int, each := Callable()) -> void: # frames of one move, from the side
	for i in count: await sim(maxf(0.02, sec / count - 0.034), each); get_viewport().disable_3d = false; await sim(0.034, each); await snap("%s_%02d" % [n, i]); get_viewport().disable_3d = true
func _side(x := 0.0, z := 30.0) -> Player: play(); G.main.photo = true; at(x, z, 0.0, -0.10); G.player.cam_yaw = -PI / 2 + 0.35; G.player.look_at_p = Vector3.INF; return G.player
func s_fwalk() -> void:
	var p := _side(); var go := func() -> void: p.wish = Vector3.FORWARD; p.cam_yaw = -PI / 2 + 0.35
	await sim(0.8, go); await film("walk", 0.42, 7, go)
func s_frun() -> void:
	var p := _side(); p.run = true; var go := func() -> void: p.wish = Vector3.FORWARD
	await sim(0.8, go); await film("run", 0.4, 7, go)
func s_fthrow() -> void:
	var p := _side(); p.ammo = 3; await sim(0.3); p.charge = 0.0; var up := func() -> void: p.charge = minf(1.0, p.charge + 0.045)
	await film("throwa", 0.42, 3, up); p.throw_at(Vector3(0, 3, -15)); await film("throwb", 0.4, 6)
func s_fpack() -> void: var p := _side(); p.ammo = 0; await sim(0.3); p.start_pack(); await film("pack", 0.5, 6)
func s_fplop() -> void: var p := _side(); await sim(0.3); p.plop = 1.15; await film("plop", 1.15, 7)
func s_fjump() -> void: var p := _side(); await sim(0.3); p.hop(); await film("jump", 1.0, 7)
func s_fmisc() -> void: var p := _side(); await sim(0.3); p.mug = 6.0; p._sip = 4.1; await film("sip", 1.6, 4); p.mug = 0.0; p.cheer = 2.0; await sim(0.3); await film("cheer", 0.7, 3)
func s_fduck() -> void:
	var p := _side(); await sim(0.3); p.crouch = true; await film("duck", 0.5, 3); var go := func() -> void: p.wish = Vector3.FORWARD
	await film("sneak", 0.5, 4, go)
func s_fdog() -> void: # the camera follows Biscuit
	var p := _side(0.0, 40.0); G.dog.position = G.world.at(0.0, 45.0); G.dog.happy = 0.0; p.run = true; var go := func() -> void: p.wish = Vector3.FORWARD; G.dog.happy = 0.0
	await sim(0.9, go); G.main.state = "x"; var look := func() -> void:
		var q := G.dog.position; go.call(); G.cam.global_transform = Transform3D(Basis(), q + Vector3(-2.3, 0.75, -0.5)).looking_at(q + Vector3(0, 0.3, 0)); G.cam.fov = 45; G.cam.reset_physics_interpolation()
	await film("dog", 0.5, 6, look)
func s_aurora() -> void: G.world.set_time(0.62); G.cfg.time = 3; play(); at(-14.0, 3.5, -0.9, 0.16); await wait(1.2)
func s_pond() -> void: play(); at(-22.5, 5.0, 1.35, -0.2); await wait(1.5)
func s_hill() -> void: play(); at(4.0, -51.0, PI, -0.18); await wait(1.2)
func s_turn() -> void: # a quick look round, for judging motion blur (run at 60 fps)
	play(); at(2.0, 14.0, 0.0); await wait(0.6); get_viewport().disable_3d = false
	for i in 4: G.player.cam_yaw += 0.05; await get_tree().process_frame
	spin = 0.05
func s_rush() -> void:
	play(); at(4.0, -52.0, PI); G.main.sled.mount(G.player); var t := 0.0
	while G.player.sled and G.player.sled.vel < 11.5 and t < 9.0: await get_tree().physics_frame; t += 1 / 60.0; G.main.bot_steer = clampf((G.player.position.x - 4.0) * 0.15, -1, 1)
	print("sled at %.1f m/s, z %.1f" % [G.player.sled.vel if G.player.sled else -1.0, G.player.position.z])
func s_sled() -> void: play(); at(4.0, -52.0, PI); G.main.sled.mount(G.player); await wait(2.8)
func s_snowman() -> void:
	play(); at(-3.0, 9.0, 2.2, -0.12); G.builds.restore([[-1.2, 11.4, 2.3 - PI + 0.7, 0.55, 0.42, 0.32], [0.9, 10.6, -0.6, 0.5, 0.4, 0.3], [-3.4, 12.4, 0.3, 0.6, 0.45, 0.33]]); await wait(1.2)
func s_pause() -> void: play(); at(5.5, 7.0, 0.65); await wait(0.5); G.main.pause(); await wait(0.5)
func s_settings() -> void: G.ui.show_settings(G.ui.show_title); await wait(0.6)
func s_padkeys() -> void: G.cfg.buttons = 2; G.pad.refresh(); play(); G.main.using_pad = true; G.ui.show_controls(G.ui.show_title)
func s_padset() -> void: G.cfg.buttons = 0; G.pad.refresh(); play(); G.ui.hud.visible = false; G.main.state = "pause"; G.main.using_pad = true; G.ui.show_settings(G.ui.show_title); await frames(3)
func s_padtitle() -> void: G.main.using_pad = true; G.ui.show_title(); await wait(2.0); G.ui.pad_l.text = "Controller ready: Xbox Wireless Controller"
func s_padlost() -> void: play(); at(5.5, 7.0, 0.65); await wait(0.5); G.main.using_pad = true; G.ui.show_pause("Lost touch with your controller. Switch it back on,\nor carry on with the keyboard and mouse."); G.main.state = "pause"; await frames(3)
func s_padprompt() -> void:
	G.cfg.buttons = 2; G.pad.refresh(); play(); G.main.using_pad = true; var b := G.world.bell.position; at(b.x + 1.2, b.z, 0.9); G.dog.position = G.world.at(0, 20); await wait(0.8); G.main.using_pad = true; await frames(2)
func _day(n: int, sky: String, tod := 0.0, gift := "") -> void: # any day, any weather
	var d := G.days; play(); d.turn(); d.n = n; if gift != "": d.gift = gift; d.gift_at = Vector2.INF
	G.main._morning(); G.world.air = Days.SKY[sky]; G.world.set_time(tod if tod > 0.0 else Days.MORNING); G.ui.refresh_list(); await wait(0.6)
func s_wake() -> void: await _day(2, "soft", 0.92, "tracks"); await wait(1.0)
func s_wakehome() -> void: await _day(2, "clear", 0.94, "snowman"); var c := G.days.home * Vector3(0.6, 0, 11.5); at(c.x, c.z, G.days.out_yaw() + PI, -0.1); await wait(1.0)
func s_wsoft() -> void: await _day(6, "soft", 0.06); at(5.5, 7.0, 0.65); await wait(1.2)
func s_wclear() -> void: await _day(3, "clear", 0.06); at(5.5, 7.0, 0.65); await wait(1.2)
func s_wthick() -> void: await _day(4, "thick", 0.06); at(5.5, 7.0, 0.65); await wait(1.2)
func s_wmist() -> void: await _day(5, "mist", 0.96); at(5.5, 7.0, 0.65); await wait(1.2)
func s_wwind() -> void: await _day(6, "wind", 0.06); at(5.5, 7.0, 0.65); await wait(1.2)
func s_gift(k: String, back := 3.4) -> void: # seen from the green, looking home
	await _day(3, "clear", 0.06, k); var g := G.days.gift_at; var f := -g.normalized() * back; at(g.x + f.x, g.y + f.y, G.yaw_of(Vector3(-f.x, 0, -f.y)), -0.28); await wait(0.9)
func s_gtracks() -> void: await _day(3, "clear", 0.06, "tracks"); var a: Vector3 = G.days.steps[1]; var b: Vector3 = G.days.steps[6]; at(a.x, a.z, G.yaw_of(b - a), -0.35); await wait(0.9)
func _pressed(q: Array[Vector3]) -> float: # how deep the prints at these places are, read back from the canvas
	await frames(3); var im := G.trails.get_texture().get_image(); var o := 0.0
	for s in q: var u := G.trails._uv(s); o += im.get_pixelv(Vector2i(u)).r / q.size()
	return o
func s_ftrail() -> void: # `f` = no picture, only numbers
	await _day(3, "clear", 0.06, "tracks"); await wait(0.6); var q := G.days.steps.duplicate(); var a := await _pressed(q); G.days.found = true; G.trails.fresh(); await frames(4); var b := await _pressed(q); G.trails.dab(q[4], 0.2, 1.0); var c := await _pressed([q[4]] as Array[Vector3])
	print("    shot trail: %d prints %.2f deep, %.2f after a night of snow, a new one %.2f" % [q.size(), a, b, c])
func s_gsteps() -> void: # the trail from above and behind, no writing in the way
	await _day(3, "clear", 0.06, "tracks"); G.main.photo = true; var q := G.days.steps; var a: Vector3 = q[1]; var b: Vector3 = q[7]; print("    shot steps from %s to %s, player %s" % [a, b, G.player.position]); G.player.position = G.world.at(a.x, a.z); await wait(0.8)
	G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), G.world.at(a.x, a.z, 3.2) + (a - b).normalized() * 2.0).looking_at(G.world.at(b.x, b.z)); await frames(3)
func s_gparcel() -> void: await s_gift("tracks", 2.2)
func s_gangels() -> void: await s_gift("angels", 5.0); G.player.cam_pitch = -0.6; await wait(0.3)
func s_gheap() -> void: await s_gift("heap", 2.4)
func s_gcocoa() -> void: await s_gift("cocoa", 2.0)
func s_gfort() -> void: await s_gift("fort", 5.0)
func s_gstars() -> void:
	await _day(3, "clear", 0.64, "stars"); at(-14.0, 3.5, -0.9, 0.16); await wait(0.6); for i in 3: G.days.shoot()
	await wait(0.35)
func s_bed() -> void:
	play(); var c := G.days.door(); at(c.x, c.z, 0); await wait(0.5); var m := G.main; for k in ["cocoa", "dog", "snowman", "sled"]: m.done[k] = 1
	G.days.log = {"by": {"Wren": 4.0}, "near": {"Bram": 90.0}, "sled": 12.6, "pets": 3.0, "walked": 1240.0}; m.stats = {"fights": 2, "wins": 1, "hits": 31}; m.using_pad = true; m.state = "pause"; G.ui.show_bed(m.resume); await frames(4)
func s_diary() -> void:
	await s_bed(); G.days.good = true; G.days.turn(); G.days.found = true; G.days.gift = "tracks"; G.days.log = {"trinket": "a button shaped like a star", "fight": [10, 7], "skated": 260.0}; for k: String in G.days.today.slice(0, 4): G.days.got[k] = 9
	G.days.finds = ["a button shaped like a star"]; G.days.good = true; G.ui.show_diary(G.ui.show_title); await frames(4)
func s_night2() -> void: play(); G.ui.night_text(4, "Big, fat flakes"); G.ui.dim(1.0, 0.2); await wait(1.2)
func s_title2() -> void: G.days.turn(); G.world.air = G.days.sky(); G.main.using_pad = true; G.ui.show_title(); await wait(1.5)
func s_goodday() -> void:
	await _day(3, "clear", 0.06); at(5.5, 7.0, 0.65); for k: String in G.days.today.slice(0, 3): G.main.task(Days.item(k)[1], 9)
	await wait(1.0)
func s_counter() -> void: play(); at(5.5, 7.0, 0.65); G.cfg.fps = true; get_viewport().disable_3d = false; await wait(1.3)
func s_controls() -> void: G.ui.show_controls(G.ui.show_title); await wait(0.6)
func s_fightmenu() -> void: G.ui.show_fight(G.ui.show_title); await wait(0.6)
func s_dog() -> void: play(); at(2.0, 7.0, 0.9, -0.3); G.dog.position = G.world.at(1.0, 6.4); await wait(0.6); G.dog.do_pet(); await wait(0.9)
func s_sit() -> void: G.world.set_time(0.64); G.cfg.time = 3; play(); at(3, 5, 0); var s := G.world.seats[7]; G.player.sit_at(s, -s); G.player.mug = 60.0; G.player.cam_yaw = G.yaw_of(-s) + 2.4; G.player.cam_pitch = -0.12; await wait(2.0)

# ---------------------------------------------------------------- logic checks (run headless, faster than real time)
var fails := 0
func ok(c: bool, n: String) -> void: print(("  pass  " if c else "  FAIL  ") + n); if not c: fails += 1
func _tests(names: PackedStringArray) -> void:
	await frames(5)
	for n in names: print("[", n, "]"); await call("t_" + n)
	print("RESULT ", "ok" if fails == 0 else "%d failed" % fails); get_tree().quit(0 if fails == 0 else 1)
func sim(sec: float, each := Callable()) -> void:
	var n := int(sec * 60)
	for i in n: await get_tree().physics_frame; if each.is_valid(): each.call()

func t_nothing() -> void: pass
func t_solve() -> void:
	for i in 40:
		var a := Vector3(0, 1, 0); var b := Vector3(randf_range(-14, 14), randf_range(0, 2), randf_range(-14, 14)); var v := Balls.solve(a, b, 18.0); var t := G.flat(b - a).length() / G.flat(v).length()
		var p := a + v * t + Vector3.DOWN * 0.5 * Balls.GRAV * t * t
		if p.distance_to(b) > 0.05: ok(false, "ballistic solve %s" % b); return
	ok(true, "ballistic solver lands on target (40 random shots)")
func hold(a: String, sec: float) -> void: Input.action_press(a); await sim(sec); Input.action_release(a); await sim(0.05)
func t_input() -> void: # everything through real input actions, like a person would
	play(); G.main.drive = true; var p := G.player; at(0, 30, 0); await sim(0.2); var z := p.position.z
	await hold("up", 1.0); ok(p.position.z < z - 2.0, "W walks forward (%.1f m)" % (z - p.position.z)); var x := p.position.x; await hold("right", 0.8); ok(p.position.x > x + 1.2, "D walks right")
	z = p.position.z; Input.action_press("run"); await hold("down", 1.0); Input.action_release("run"); ok(p.position.z > z + 3.5, "Shift runs (%.1f m)" % (p.position.z - z))
	Input.action_press("jump"); await sim(0.2); Input.action_release("jump"); ok(not p.grounded, "Space hops"); await sim(1.0); ok(p.grounded, "and lands")
	p.ammo = 0; await hold("pack", 1.7); ok(p.ammo >= 3, "holding right click keeps packing (%d)" % p.ammo)
	var a := p.ammo; Input.action_press("throw"); await sim(0.5); ok(p.charge > 0.5, "holding left click winds up"); Input.action_release("throw"); await sim(0.1); ok(p.ammo == a - 1 and G.balls.live.size() >= 1, "letting go throws")
	Input.action_press("throw"); await sim(0.04); Input.action_release("throw"); await sim(0.15); ok(p.ammo == a - 2, "a quick click throws too")
	p.ammo = 0; Input.action_press("throw"); await sim(1.0); Input.action_release("throw"); await sim(0.1); ok(p.ammo == 0 and p.charge < 0.0, "empty mittens scoop first, then throw")
	await hold("crouch", 0.3); ok(not p.crouch, "duck lets go again")
	at(0, 30, 0); p.ammo = 4; var n := G.builds.walls.size(); await hold("wall", 0.1); ok(G.builds.walls.size() == n + 1 and p.ammo == 1, "Q builds a wall")
	at(6, 34, 0); await sim(0.3); await hold("roll", 0.1); ok(p.mode == "roll", "F starts a snowball"); var nb := _balls_down(); await hold("up", 2.5); await hold("roll", 0.1); ok(p.mode == "free" and _balls_down() == nb + 1, "F sets it down")
	at(-3, 28, 0); await sim(0.3); await hold("angel", 0.1); ok(p.mode == "angel", "X flops down"); await sim(2.6); await hold("up", 0.2); ok(p.mode == "free" and G.main.is_done("angel"), "moving gets up, angel counted")
	at(4.8, -52.4, PI); p.position.x = 4.9; G.dog.position = G.world.at(4, -40); await sim(0.3); await hold("interact", 0.1); ok(p.mode == "sled", "E climbs on the sled and stays on"); await sim(0.5); ok(p.mode == "sled", "still aboard half a second later")
	await sim(1.5); await hold("interact", 0.1); ok(p.mode == "free", "E hops off, and does not climb straight back on"); await sim(0.3); ok(p.mode == "free", "really off")
	var s := G.world.seats[6]; for k in G.main.npcs: k.mode = "free"; k.act = "stroll"; k.act_t = 60; k.goal = Vector3(-6, 0, 9)
	at(s.x * 1.12, s.z * 1.12, G.yaw_of(-s)); G.dog.position = G.world.at(20, 20); await sim(0.2); await hold("interact", 0.1); ok(p.mode == "sit", "E sits by the fire"); await sim(1.2); await hold("jump", 0.1); ok(p.mode == "free", "Space stands up")
	var hut := Vector3(World.COCOA.x, 0, World.COCOA.y) + Basis(Vector3.UP, 0.93) * Vector3(0, 0, 1.9); at(hut.x, hut.z, 0.9); G.dog.position = G.world.at(20, 20); await sim(0.2); await hold("interact", 0.1); ok(p.mug > 0.0, "E takes a mug of cocoa")
	var b := G.world.bell.position; at(b.x + 1.2, b.z, 0); G.dog.position = G.world.at(0, 20); await sim(0.2); Input.action_press("interact"); await frames(3); Input.action_release("interact"); ok(G.main.state == "pause" and G.ui._menu_name == "fight", "E rings the bell and asks how rough"); G.main.start_fight(); await sim(0.3); ok(G.fight.state == "count", "and the fight begins"); G.main.drive = false
func t_soak() -> void: # REAL-TIME: a fight with sound on at a genuine frame pace (run without --fixed-fps)
	G.sfx.quiet = false; G.sfx.fire.play()
	for p: AudioStreamPlayer in G.sfx.music.values() + G.sfx.loops.values(): p.play()
	play(); G.cfg.difficulty = 2; G.fight.begin(); var names := G.sfx.bank.keys(); var t0 := Time.get_ticks_msec(); var n := 0; var f := 0
	while Time.get_ticks_msec() - t0 < 40000:
		await get_tree().process_frame; f += 1
		for i in 2: G.sfx.play(names[randi() % names.size()], G.player.position + Fx.rnd(6.0), -6.0, randf_range(0.8, 1.2)); n += 1
		if G.fight.state == "off": G.fight.begin()
	ok(true, "%d sounds over 40 s at %d frames/s, mixer happy" % [n, f / 40])
func t_world() -> void:
	ok(G.world.baked.get("fingerprint", 0) == G.world.fingerprint(), "baked models match the code (if not: tools/bake.sh)")
	var bad := 0
	for m in Main.MITTENS:
		var p := G.world.at(m.x, m.y); var q := G.world.push_out(p, 0.3)
		if p.distance_to(q) > 0.85: bad += 1; print("    buried mitten ", m, " pushed ", q)
	ok(bad == 0, "all eight mittens are reachable"); ok(G.world.on_ice(-36, 2), "pond is frozen"); ok(G.world.ground(4, -53) > 11.0, "Big Hill is big (%.1f m)" % G.world.ground(4, -53)); ok(absf(G.world.ground(36, 0)) < 0.5, "arena is level")
func t_tasks() -> void:
	play(); var p := G.player
	at(5, 6, 0.4); p.ammo = 0; p.start_pack(); await sim(0.7); ok(p.ammo == 1, "packing makes a snowball")
	var n := G.main.npcs[3]; n.act = "idle"; n.act_t = 99; n.position = G.world.at(5, 12); at(5, 17, 0.0); p.ammo = 3; await sim(0.1); n.goal = n.position
	var h0 := int(G.main.stats.hits); p.throw_at(Balls.solve(p.hand(), n.chest(), 16.0)); await sim(1.0); ok(G.main.stats.hits == h0 + 1, "a snowball can bonk a friend"); ok(n.rascal > 0.0 or n.burst > 0, "...who will want revenge")
	var tr: Dictionary = G.world.trees[0]; for t: Dictionary in G.world.trees: if t.pos.distance_to(Vector3(0, 0, 30)) < tr.pos.distance_to(Vector3(0, 0, 30)): tr = t
	var spot: Vector3 = tr.pos + Vector3(0, 0, 5); at(spot.x, spot.z, 0); p.position.y = G.world.ground(spot.x, spot.z); p.ammo = 3; p.throw_at(Balls.solve(p.hand(), tr.pos + Vector3.UP * 1.6, 15.0)); await sim(1.0); ok(G.main.count("trees") == 1, "a hit pine drops its snow")
	at(-2, 24, 0); G.dog.position = G.world.at(-1.4, 24); await sim(0.1); G.dog.do_pet(); ok(G.main.is_done("dog"), "Biscuit has been petted")
	at(0, 28, 0); await sim(0.1); p.lie_down(); ok(p.mode == "angel", "flop!"); await sim(2.5); p.get_up(); G.main.task("angel"); ok(p.mode == "free", "up again")
	var s := G.world.seats[5]; p.sit_at(s, -s); p.mug = 30.0; await sim(3.5); ok(G.main.is_done("cocoa"), "cocoa by the fire counts"); p.stand_up(); await sim(0.3); ok(p.mode == "free" and G.world.push_out(p.position, 0.2).distance_to(p.position) < 0.3, "standing up does not trap you")
func t_snowman() -> void:
	play(); var p := G.player; at(0, 36, 0); await sim(0.1); G.main.done.erase("snowman"); var had := G.builds.piles.size(); var saved := G.builds.dump().size(); var mine: Builds.Pile = null
	for i in 3:
		at(0.0 + (6.0 if i else 0.0), 36.0, PI / 2 if i else 0.0); p.yaw = PI / 2 if i else 0.0; G.builds.start_roll(p); ok(p.mode == "roll", "rolling ball %d" % (i + 1))
		if i == 0: await sim(4.0, func() -> void: p.wish = Vector3(0, 0, -1))
		else:
			var tgt := mine.position
			await sim(4.0, func() -> void: if G.flat(p.roll.node.position - tgt).length() > 0.7 + mine.radii[0]: p.wish = G.flat(tgt - p.position).normalized() else: p.wish = Vector3.ZERO)
		p.wish = Vector3.ZERO; G.builds.set_down(p); await sim(0.8); if i == 0: mine = G.builds.piles.back()
	ok(G.builds.piles.size() == had + 1 and mine.done and mine.radii.size() == 3, "three balls make one finished snowman"); ok(G.main.is_done("snowman"), "and the list knows")
	var d := G.builds.dump(); ok(d.size() == saved + 1 and d.back().size() == 6, "snowman can be saved")
	at(20, 30, 0); p.ammo = 6; G.builds.place_wall(p); ok(p.ammo == 3, "a wall costs three snowballs"); var w: Builds.Wall = G.builds.walls.back(); ok(not w.fort, "wall stands"); for i in 6: w.hurt()
	await sim(0.8); ok(not is_instance_valid(w) or not w.alive, "and crumbles after six hits")
func t_sled() -> void:
	play(); var p := G.player; at(4, -52, PI); G.main.sled.mount(p); var top := 0.0; var t := 0.0
	while p.mode == "sled" and t < 40.0:
		await get_tree().physics_frame; t += 1 / 60.0; top = maxf(top, p.sled.vel if p.sled else 0.0)
		if p.sled: G.main.bot_steer = clampf((p.position.x - 4.0) * -0.15 * -1.0, -1, 1) * -1.0; if p.position.z > -8.0: p.sled.dismount()
	print("    top speed %.1f m/s, %.1f s, ended at %s" % [top, t, p.position]); ok(top > 7.0 and top < 19.5, "the run is quick but not scary"); ok(G.main.is_done("sled"), "sledding counts")
func t_skate() -> void:
	play(); var p := G.player; at(-36, 2, 0); var a := [0.0]
	await sim(26.0, func() -> void: a[0] += 1 / 60.0 * 0.9; p.wish = Vector3(cos(a[0]), 0, sin(a[0]))); p.skated = maxf(p.skated, 0.0); print("    skated %.0f m, at %s" % [p.skated, p.position]); ok(p.skated > 25.0, "gliding on the pond"); ok(G.world.on_ice(p.position.x, p.position.z) or p.position.distance_to(Vector3(-36, 0, 2)) < 18, "still near the pond")
func t_fight0() -> void: await _fight(0)
func t_fight1() -> void: await _fight(1)
func t_fight2() -> void: await _fight(2)
func _fight(lv: int) -> void:
	G.cfg.difficulty = lv; play(); G.fight.begin(); var p := G.player; var throws := [0]; var cd := [0.0]; ok(G.fight.state == "count", "countdown starts")
	var len := 0.0; var far := 0.0
	while G.fight.state in ["count", "play"] and len < 170.0:
		await get_tree().physics_frame; len += 1 / 60.0; cd[0] -= 1 / 60.0
		if G.fight.state != "play": continue
		if p.can_act() and p.pack_t < 0.0: # a so-so human: pops up, throws every couple of seconds, misses a bit
			if p.ammo == 0: p.start_pack()
			elif cd[0] <= 0.0: var f: Kid = G.fight.pick_foe(p); if f: cd[0] = randf_range(1.6, 2.8); p.yaw = G.yaw_of(f.position - p.position); var v := Balls.solve(p.hand(), f.chest() + Vector3(randfn(0, 0.5), randfn(0, 0.25), randfn(0, 0.5)), 18.0); if v != Vector3.ZERO: p.throw_at(p._assist(v)); throws[0] += 1
		for n in G.main.npcs: far = maxf(far, Vector2(n.position.x - 36, n.position.z).length())
	print("    level %d: %d-%d in %.0fs, player landed %d/%d, farthest rival drift %.1f m" % [lv, G.fight.score[0], G.fight.score[1], len, G.fight.mine, throws[0], far])
	ok(G.fight.state == "end", "fight reaches an ending"); ok(G.fight.score[0] + G.fight.score[1] >= 5, "snow was thrown"); ok(far < 26.0, "nobody wanders off"); ok(G.main.is_done("fight"), "fight counts")
	await sim(8.5); ok(G.fight.state == "off" and not p.in_fight, "everyone goes back to playing")
func t_fight0b() -> void: await _fight(0)
func t_fight1b() -> void: await _fight(1)
func t_fight1c() -> void: await _fight(1)
func t_fight2b() -> void: await _fight(2)
func t_roam() -> void:
	play(); at(3, 6, 0); var seen := {}; var worst := 0.0; var t0 := Time.get_ticks_usec(); var n := 60 * 100
	for i in n:
		await get_tree().physics_frame
		for k in G.main.npcs:
			seen[k.act] = true; if is_nan(k.position.x): ok(false, "NaN position"); return
			worst = maxf(worst, absf(k.position.y - G.world.ground(k.position.x, k.position.z)) if k.mode == "free" and k.grounded else 0.0)
	print("    activities seen: ", seen.keys(), "  |  %.2f ms per simulated tick" % ((Time.get_ticks_usec() - t0) / 1000.0 / n)); ok(seen.size() >= 4, "friends keep busy"); ok(worst < 0.4, "boots stay on the snow (%.2f)" % worst)
func t_finale() -> void:
	play(); at(3, 5, 0)
	for t: Array in Main.TASKS: G.main.task(t[0], t[2])
	ok(G.main.finale, "finishing the list starts the finale"); await sim(26.0); ok(G.world.lanterns.size() > 20, "lanterns rise (%d)" % G.world.lanterns.size()); ok(G.world.night > 0.9, "and night has fallen (%.2f)" % G.world.night)
# ---------------------------------------------------------------- motion and ink
const KID_CLIPS := "idle idle_cold idle_look idle_kick walk run sneak crouch skate push pack windup aim throw hit plop duck jump land sit sip hold sled sled_whee angel wave cheer point laugh"
const DOG_CLIPS := "idle trot gallop sit dig hop petted shake bark beg"
func t_moves() -> void: # the Blender data itself
	for q: Array in [["kid", Moves.kid, KID_CLIPS, Moves.KID], ["dog", Moves.dog, DOG_CLIPS, Moves.DOG]]:
		var lost := []; var rough := []; var wild := []
		for n: String in q[2].split(" "):
			if not q[1].has(n): lost.append(n); continue
			var c: Moves.Clip = q[1][n]; if c.w != q[3] or c.n < 8: lost.append(n)
			for x in c.d: if is_nan(x) or absf(x) > 6.3: wild.append(n); break
			if c.loop: # the seam must be no bigger a step than the busiest step inside the clip
				for ch in c.w:
					var top := 0.0; for i in c.n - 1: top = maxf(top, absf(c.d[(i + 1) * c.w + ch] - c.d[i * c.w + ch]))
					var seam := absf(c.d[ch] - c.d[(c.n - 1) * c.w + ch]); if seam > top * 1.25 + 0.004: rough.append("%s:%d" % [n, ch]); break
		ok(lost.is_empty(), "%s: every move is there %s" % [q[0], lost]); ok(rough.is_empty(), "%s: loops close without a jerk %s" % [q[0], rough]); ok(wild.is_empty(), "%s: no broken numbers %s" % [q[0], wild])
	ok(absf(Moves.kid.plop.secs - 1.15) < 0.01 and Moves.kid.walk.metres > 0.8, "timings match the game"); var a: Moves.Clip = Moves.kid.windup; var b: Moves.Clip = Moves.kid.aim
	ok(absf(a.at(1.0, Moves.AR) - b.at(0.0, Moves.AR)) < 0.15, "a full wind-up flows into the held aim")
func W_(p: Kid) -> String:
	var s := ""
	for q: String in p.W: if p.W[q] > 0.0: s += "%s %.2f " % [q, p.W[q]]
	return s
func _limbs(k: Kid) -> Array: return [k.arm_l.rotation, k.arm_r.rotation, k.leg_l.rotation, k.leg_r.rotation, k.head.rotation, Vector3(k.body.rotation.x, 0, k.body.rotation.z)]
func t_motion() -> void: # push a child through every state in random order: nothing may snap, except the arm of a throw
	play(); at(5, 24, 0); var p := G.player; await sim(0.3); var was := [_limbs(p)]; var worst := [0.0, ""]; var now := ["start"]; var skip := [0]; var steps := [0, 0]; var foot := [p._foot]
	var watch := func() -> void:
		var l := _limbs(p)
		for i in l.size():
			var d: float = (l[i] - was[0][i]).length()
			if d > 0.9 and skip[0] <= 0: print("      %.2f rad  %s part %d %s -> %s jump %.2f/%.2f shot %s thr %.2f ch %.2f W " % [d, now[0], i, was[0][i], l[i], p._jump_u, p._jump_at, p._shot.name if p._shot else "-", p._throw, p.charge], W_(p))
			if d > worst[0] and skip[0] <= 0: worst[0] = d; worst[1] = "%s, part %d" % [now[0], i]
		was[0] = l; skip[0] -= 1; if p._foot != foot[0]: foot[0] = p._foot; steps[0] += 1
	var acts := ["walk", "run", "stop", "duck", "hop", "pack", "wind", "wave", "cheer", "laugh", "mug", "walk", "look", "stop", "roll", "angel", "bonk", "plop"]
	for r in 60:
		var a: String = acts[randi() % acts.size()]; now[0] = a; if p.position.length() > 60.0 or p.position.x > 14.0 or p.position.x < -6.0: at(5, 24, 0); skip[0] = 3; await sim(0.1, watch)
		match a:
			"walk", "run": p.run = a == "run"; p.wish = Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU)
			"stop": p.wish = Vector3.ZERO
			"duck": p.crouch = not p.crouch
			"hop": p.hop()
			"pack": p.ammo = 2; p.start_pack()
			"wind": p.charge = 0.0 if p.can_act() else -1.0
			"wave": p.wave = 0.8
			"cheer": p.cheer = 0.8
			"laugh": p.giggle = 0.8
			"mug": p.mug = 1.5
			"look": p.look_at_p = p.position + Vector3(randf_range(-3, 3), 1, randf_range(-3, 3))
			"roll": if p.can_act() and p.grounded: G.builds.start_roll(p)
			"angel": p.lie_down()
			"bonk": p.bonk(Vector3.RIGHT * 5.0)
			"plop": if p.plop <= 0.0: p.plop = 1.15
		await sim(randf_range(0.1, 0.7), func() -> void: p.charge = minf(1.0, p.charge + 0.03) if p.charge >= 0.0 else -1.0; watch.call())
		if p.charge >= 0.0: now[0] = "throw"; skip[0] = 4; p.ammo = 2; p.throw_at(Vector3(0, 3, -9)); await sim(0.3, watch)
		if p.mode == "roll" and randf() < 0.6: G.builds.set_down(p)
		if p.mode == "angel": await sim(0.5, watch); p.get_up()
	print("    fastest change in one step: %.2f rad (%s), %d footfalls" % [worst[0], worst[1], steps[0]]); ok(worst[0] < 1.0, "no pose snaps between any two states")
var _toes := {}
func _sole(legs: Array) -> float: # the lowest point of any boot or paw, from its real shape
	var low := INF
	for l: Node3D in legs:
		var m := l.get_child(0) as MeshInstance3D
		if not _toes.has(m):
			var seen := {}; for v: Vector3 in m.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]: if v.y < -0.20: seen[v] = 1
			_toes[m] = seen.keys()
		var x := m.global_transform; for v: Vector3 in _toes[m]: low = minf(low, x.origin.y + x.basis.x.y * v.x + x.basis.y.y * v.y + x.basis.z.y * v.z)
	return low
func t_feet() -> void: # somebody who walks must be standing on something, whatever else they are doing
	play(); var p := G.player; var worst := 0.0; var where := ""
	for c: Array in [["walk", 1.4], ["run", 1.2], ["sneak", 1.6], ["sneak from standing", 0.8], ["wave and walk", 1.2], ["wind up and walk", 1.2], ["laugh and walk", 1.2], ["stop", 0.6], ["pack", 0.6]]:
		var n: String = c[0]; at(8, 42, 0); p.vel = Vector3.ZERO; p.crouch = false; p.run = n == "run"; p.charge = -1.0; p.wave = 0.0; p.giggle = 0.0; var go := func() -> void: p.wish = Vector3.FORWARD if n != "pack" else Vector3.ZERO
		await sim(0.5); if n != "pack" and n != "sneak from standing": await sim(0.6, go)
		if n.begins_with("sneak"): p.crouch = true; if n == "sneak": await sim(0.5, go)
		if n == "pack": p.pack_t = 0.0
		var hi := [0.0, 0.0, 0]; await sim(c[1], func() -> void:
			if n != "stop": go.call()
			if n.begins_with("wave"): p.wave = 1.0
			if n.begins_with("laugh"): p.giggle = 1.0
			if n.begins_with("wind"): p.charge = 0.6
			var h := _sole([p.leg_l, p.leg_r]) - G.world.ground(p.position.x, p.position.z) - p.lift; hi[2] += 1; hi[0] = maxf(hi[0], h); hi[1] += maxf(0.0, h))
		print("    %-20s soles at most %3.0f mm up, %3.0f on average" % [n, hi[0] * 1000.0, hi[1] / hi[2] * 1000.0])
		if n != "run" and hi[0] > worst: worst = hi[0]; where = n
	p.crouch = false; p.charge = -1.0; ok(worst < 0.045, "boots stay on the snow while walking (%d mm, %s)" % [worst * 1000.0, where])
	var d := G.dog
	for c: Array in [["trots", false, 1.5], ["gallops", true, 3.6]]:
		var hi := [0.0, 0.0, 0]; at(8, 42, 0); p.run = c[1]; d.position = G.world.at(8.0, 45.0); d.vel = Vector3.ZERO; d.mode = "follow"; d.happy = 0.0
		await sim(1.2, func() -> void: p.wish = Vector3.FORWARD); var from := d.position
		await sim(1.2, func() -> void: p.wish = Vector3.FORWARD; d.happy = 0.0; hi[2] += 1; var h := _sole(d.legs) - G.world.ground(d.position.x, d.position.z) - d._y; hi[0] = maxf(hi[0], h); hi[1] += maxf(0.0, h))
		var v := G.flat(d.position - from).length() / 1.2; print("    Biscuit %s: %.1f m/s, paws at most %.0f mm up, %.0f on average" % [c[0], v, hi[0] * 1000.0, hi[1] / hi[2] * 1000.0])
		ok(v > c[2] and hi[1] / hi[2] < 0.045, "Biscuit really %s, and on the snow" % c[0])
func t_dog() -> void: # Biscuit's whole job
	play(); var p := G.player; var d := G.dog; p.crouch = false
	for run: bool in [true, false]:
		p.run = run; at(8, 42, 0); d.mode = "follow"; d.pet = 0.0; d.vel = Vector3.ZERO; d.position = G.world.at(8.0, 48.0); var from := d.position; var z0 := p.position.z
		await sim(3.0, func() -> void: p.wish = Vector3.FORWARD); var gap := G.flat(p.position - d.position).length()
		ok(gap < 6.0 and G.flat(d.position - from).length() > 6.0, "Biscuit follows you when you %s (you %.1f m, %.1f m behind)" % ["run" if run else "walk", z0 - p.position.z, gap])
	p.wish = Vector3.ZERO; await sim(3.0); ok(d.vel.length() < 0.3 and G.flat(p.position - d.position).length() < 3.6, "and sits down when you stop")
	var q := p.position + Vector3(6, 0, -6); d.ball_landed(q); var near := [99.0, false]; await sim(5.0, func() -> void: near[0] = minf(near[0], G.flat(d.position - q).length()); near[1] = near[1] or d.mode == "dig"); ok(near[0] < 0.7 and near[1], "chases a snowball and digs for it (%.1f m)" % near[0]); ok(d.mode == "follow", "then gives up and comes back")
	d.do_pet(); await sim(1.0); ok(d.pet > 0.0 and d.vel.length() < 0.3, "stays put to be petted"); await sim(2.5)
	at(4.9, -52.4, PI); d.position = p.position + Vector3(0.5, 0, 0.5); await sim(0.05); var o: Array = G.main.options(); ok(o.size() > 1 and o[1] == "Climb on the sled", "and never takes the E key from the sled")
	at(8, 42, 0); d.position = p.position + Vector3(0.6, 0, 0.6); await sim(0.05); o = G.main.options(); ok(o.size() > 1 and o[1] == "Pet Biscuit", "but can be petted anywhere else")
	G.fight.begin(); await sim(12.0); var w := G.flat(d.position - Vector3(World.ARENA.x - 18.5, 0, 2.5)).length(); ok(w < 2.0, "watches snowball fights from the bell (%.1f m)" % w); G.fight.leave()
func t_dogdig() -> void: # and digs as near as he can when something stands where the ball came down
	fresh(); var d := G.dog; G.builds.restore([[10.0, 34.0, 0.6, 0.5, 0.4, 0.3]]); at(6, 38, 0); await sim(0.2)
	var hw := G.days.home * Vector3(-2.0, 0, 3.0); var spots := {"a snowman": Vector2(10, 34), "the big pine": World.BIG_PINE, "a cabin": Vector2(hw.x, hw.z), "open snow": Vector2(9, 40)}
	for k: String in spots:
		var q := G.world.at(spots[k].x, spots[k].y)
		for a: float in [0.4, 2.5, 4.6]:
			var r := 9.0; var s := G.world.push_out(G.world.at(q.x + sin(a) * r, q.z + cos(a) * r), 0.3); at(s.x, s.z + 1.5, 0); d.position = s; d.vel = Vector3.ZERO; d.mode = "follow"; d.pet = 0.0; d.ball_landed(q); var got := [false, 0.0, 0.0]
			await sim(7.0, func() -> void: if not got[0]: got[1] += 1.0 / 60.0; if d.mode == "dig": got[0] = true; got[2] = G.flat(d.position - q).length())
			ok(got[0], "%s: digs after %.1f s, %.1f m from it" % [k, got[1], got[2]])
func t_dogroute() -> void: # from anywhere in the village he finds his way to the bell, and back to you
	play(); var d := G.dog; G.fight.begin(); var bell := Vector3(World.ARENA.x - 18.5, 0, 2.5); var late := []; var n := 0; var longest := 0.0; seed(7)
	for i in 24:
		var q := G.world.at(randf_range(-26, 14), randf_range(-26, 44))
		if G.world.on_ice(q.x, q.z) or not G.world.touch(q + Vector3.UP * 0.3, 0.4).is_empty(): continue
		n += 1; d.mode = "follow"; d.vel = Vector3.ZERO; d.position = q; d._stuck = 0.0; var t := 0.0; G.fight.time = 100.0; G.fight.score = [0, 0]      # once a fight is won he rightly comes back to you
		while t < 25.0 and G.flat(d.position - bell).length() > 1.6: await sim(0.25); t += 0.25
		longest = maxf(longest, t); if t >= 25.0: late.append([q.snapped(Vector3.ONE * 0.1), d.position.snapped(Vector3.ONE * 0.1)])
	ok(G.fight.state == "play", "the fight went on all the while"); ok(n > 10 and late.is_empty(), "Biscuit finds the bell from %d places (slowest %.0f s) %s" % [n, longest, late])
# ---- a pretend controller: raw events, exactly as the engine hands them on from a real one
var dev := 3
func _jb(b: int, down: bool) -> void: var e := InputEventJoypadButton.new(); e.device = dev; e.button_index = b as JoyButton; e.pressed = down; e.pressure = 1.0 if down else 0.0; Input.parse_input_event(e)
func _ja(a: int, v: float) -> void: var e := InputEventJoypadMotion.new(); e.device = dev; e.axis = a as JoyAxis; e.axis_value = v; Input.parse_input_event(e)
func press(b: int) -> void: _jb(b, true); await frames(4); _jb(b, false); await frames(4)
func push(a: int, v: float, sec: float) -> void: _ja(a, v); await sim(sec); _ja(a, 0.0); await sim(0.05)
func _lit() -> String: var f := get_viewport().gui_get_focus_owner(); return (f as Button).text if f is Button else ("slider" if f is HSlider else str(f))
func t_pad() -> void: # somebody on the sofa: nothing but a controller, and not even controller number 0
	var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; var p := G.player; G.cfg.met = true; await sim(0.3)
	# title, settings, wardrobe
	await press(JOY_BUTTON_DPAD_DOWN); ok(m.using_pad and _lit() == "Go outside", "the first press lights up a button (%s)" % _lit())
	for i in 3: await press(JOY_BUTTON_DPAD_DOWN)
	await press(JOY_BUTTON_A); ok(G.ui._menu_name == "settings" and _lit() == "slider", "A opens Settings"); var vol: float = G.cfg.music; await press(JOY_BUTTON_DPAD_LEFT); ok(G.cfg.music < vol, "left turns the music down"); await press(JOY_BUTTON_DPAD_RIGHT)
	await press(JOY_BUTTON_B); ok(G.ui._menu_name == "title", "B goes back")
	_ja(JOY_AXIS_LEFT_Y, 1.0); await frames(3); _ja(JOY_AXIS_LEFT_Y, 0.0); await frames(3); ok(_lit() == "Snowball fight", "the stick moves through menus too (%s)" % _lit())
	G.ui.show_wardrobe(); await frames(4); for i in 2: await press(JOY_BUTTON_DPAD_UP)
	var scarf: int = G.cfg.scarf; await press(JOY_BUTTON_DPAD_RIGHT); await press(JOY_BUTTON_A); ok(G.cfg.scarf != scarf, "a scarf can be picked"); var s2: int = G.cfg.scarf; await press(JOY_BUTTON_DPAD_RIGHT); await press(JOY_BUTTON_A); ok(G.cfg.scarf == s2 + 1, "and then the one next to it"); await press(JOY_BUTTON_B)
	await press(JOY_BUTTON_DPAD_DOWN) if _lit() != "Go outside" else await frames(1); while _lit() != "Go outside": await press(JOY_BUTTON_DPAD_UP)
	await press(JOY_BUTTON_A); ok(m.state == "play" and p.grounded, "A on Go outside starts the day, without a hop")
	# walking, looking, throwing
	at(8, 42, 0); await sim(0.3); var z := p.position.z; await push(JOY_AXIS_LEFT_Y, -1.0, 1.0); var walk := z - p.position.z; ok(walk > 2.0, "left stick walks (%.1f m)" % walk)
	at(8, 42, 0); await sim(0.3); z = p.position.z; await push(JOY_AXIS_LEFT_Y, -0.55, 1.0); ok(z - p.position.z < walk * 0.75 and z - p.position.z > 0.4, "half a push strolls (%.1f m)" % (z - p.position.z))
	at(8, 42, 0); await sim(0.3); z = p.position.z; await press(JOY_BUTTON_LEFT_STICK); _ja(JOY_AXIS_LEFT_Y, -1.0); await sim(0.1); await press(JOY_BUTTON_LEFT_STICK); await sim(1.0); ok(p.run and z - p.position.z > walk * 1.2, "clicking the stick runs (%.1f m)" % (z - p.position.z)); _ja(JOY_AXIS_LEFT_Y, 0.0); await sim(0.1); ok(not p.run, "until you stop")
	at(8, 42, 0); z = p.position.z; _jb(JOY_BUTTON_LEFT_SHOULDER, true); await push(JOY_AXIS_LEFT_Y, -1.0, 0.5); ok(p.position.z < z - 1.2, "so does holding the shoulder button"); _jb(JOY_BUTTON_LEFT_SHOULDER, false)
	var y := p.cam_yaw; await push(JOY_AXIS_RIGHT_X, 1.0, 0.4); ok(p.cam_yaw < y - 0.5, "right stick looks right"); var cp := p.cam_pitch; await push(JOY_AXIS_RIGHT_Y, -1.0, 0.2); ok(p.cam_pitch > cp + 0.1, "and up")
	await press(JOY_BUTTON_A); ok(not p.grounded, "A hops"); await sim(1.0); _jb(JOY_BUTTON_B, true); await sim(0.2); ok(p.crouch, "B ducks"); _jb(JOY_BUTTON_B, false); await sim(0.2); ok(not p.crouch, "and lets go")
	p.ammo = 0; await push(JOY_AXIS_TRIGGER_LEFT, 1.0, 1.7); ok(p.ammo >= 3, "left trigger packs (%d)" % p.ammo); var a := p.ammo
	_ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await sim(0.5); ok(p.charge > 0.5, "right trigger winds up"); _ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await frames(3); ok(p.ammo == a - 1, "and throws"); ok(Input.get_joy_vibration_strength(dev).x > 0.1, "with a small rumble"); await sim(0.3)
	p.ammo = 4; var n := G.builds.walls.size(); await press(JOY_BUTTON_RIGHT_SHOULDER); await sim(0.2); ok(G.builds.walls.size() == n + 1, "right shoulder builds a wall")
	at(6, 34, 0); await sim(0.3); await press(JOY_BUTTON_Y); ok(p.mode == "roll", "Y starts a snowball"); var nb := _balls_down(); await push(JOY_AXIS_LEFT_Y, -1.0, 2.0); await press(JOY_BUTTON_Y); ok(p.mode == "free" and _balls_down() == nb + 1, "Y sets it down")
	at(-3, 28, 0); await sim(0.3); await press(JOY_BUTTON_DPAD_DOWN); ok(p.mode == "angel", "d-pad down makes a snow angel"); await sim(2.6); await push(JOY_AXIS_LEFT_Y, -1.0, 0.2); await sim(0.5)
	var list := G.ui.list_open; await press(JOY_BUTTON_BACK); ok(G.ui.list_open != list, "View folds the list"); await press(JOY_BUTTON_DPAD_UP); ok(G.ui.list_open == list, "so does d-pad up"); await press(JOY_BUTTON_DPAD_RIGHT); ok(m.photo, "d-pad right hides everything"); await press(JOY_BUTTON_DPAD_RIGHT)
	at(4.8, -52.4, PI); p.position.x = 4.9; G.dog.position = G.world.at(20, -30); await sim(0.3); ok(G.ui.prompt_k.text == "X", "the prompt says X"); await press(JOY_BUTTON_X); ok(p.mode == "sled", "X climbs on the sled"); var sy: float = m.sled.yaw; _ja(JOY_AXIS_LEFT_X, 1.0); await push(JOY_AXIS_LEFT_Y, -1.0, 1.5); _ja(JOY_AXIS_LEFT_X, 0.0); ok(m.sled.vel > 1.0 and m.sled.yaw < sy - 0.2, "the stick pushes off and steers"); m.sled.dismount()
	# pause and back
	at(8, 42, 0); await sim(0.3); await press(JOY_BUTTON_START); ok(m.state == "pause" and _lit() == "Back to the snow", "Menu pauses"); await press(JOY_BUTTON_A); await sim(0.1); ok(m.state == "play" and p.grounded, "A goes back to the snow, without a hop")
	await press(JOY_BUTTON_START); _jb(JOY_BUTTON_B, true); await frames(4); await sim(0.2); ok(m.state == "play" and not p.crouch, "B does too, without ducking"); _jb(JOY_BUTTON_B, false); await sim(0.1); _jb(JOY_BUTTON_B, true); await sim(0.1); ok(p.crouch, "the next B ducks again"); _jb(JOY_BUTTON_B, false)
	# the bell
	var b := G.world.bell.position; at(b.x + 1.2, b.z, 0); G.dog.position = G.world.at(0, 20); await sim(0.2); await press(JOY_BUTTON_X); ok(G.ui._menu_name == "fight", "X rings the bell"); await press(JOY_BUTTON_A); ok(G.fight.state != "off" and m.state == "play", "A starts the fight"); await sim(4.0)
	# the battery dies in the middle of it
	Input.joy_connection_changed.emit(dev, false); await frames(3); ok(m.state == "pause" and "Lost touch" in _texts(), "a controller that drops out pauses the fight and says so")
	Input.joy_connection_changed.emit(1, true); dev = 1; await frames(3); ok("is back" in _texts() and _lit() == "Back to the snow", "it may come back under another number"); await press(JOY_BUTTON_A); ok(m.state == "play", "and goes on"); G.fight.leave()
	# who is holding what
	at(8, 42, 0); var mm := InputEventMouseMotion.new(); mm.relative = Vector2(2, 0); mm.screen_relative = Vector2(2, 0); Input.parse_input_event(mm); await frames(2); ok(m.using_pad, "a bumped mouse changes nothing"); for i in 20: Input.parse_input_event(mm.duplicate())
	await frames(2); ok(not m.using_pad, "a real push does"); m._notification(NOTIFICATION_APPLICATION_FOCUS_OUT); await press(JOY_BUTTON_A); ok(m.state == "pause", "presses meant for another window are ignored"); m._notification(NOTIFICATION_APPLICATION_FOCUS_IN); m.resume()
	# names
	ok(Pad.brand_of("Xbox Wireless Controller", 0x045E) == Pad.XBOX and Pad.brand_of("DualSense Wireless Controller", 0x054C) == Pad.SONY and Pad.brand_of("Nintendo Switch Pro Controller", 0) == Pad.NINTENDO and Pad.brand_of("Some Gamepad", 0x2DC8) == Pad.XBOX, "brands are told apart")
	G.cfg.buttons = 2; G.pad.refresh(); m.using_pad = true; ok(m.key("jump") == "Cross" and m.key("throw") == "R2", "PlayStation names"); G.cfg.buttons = 3; G.pad.refresh(); ok(m.key("jump") == "B" and m.key("interact") == "Y", "Nintendo names, by place")
	await press(JOY_BUTTON_START); await press(JOY_BUTTON_A); ok(m.state == "play", "on a Nintendo pad the lower button is back"); await press(JOY_BUTTON_START); await press(JOY_BUTTON_B); ok(m.state == "play", "and the right one, printed A, accepts"); G.cfg.buttons = 0; G.pad.refresh()
	G.cfg.rumble = 0; Input.stop_joy_vibration(dev); G.pad.buzz(1, 1, 0.2); ok(Input.get_joy_vibration_strength(dev) == Vector2.ZERO, "Rumble: Off is off"); G.cfg.rumble = 1; m.bot = true; m.drive = false
func t_padreach() -> void: # no button in any menu may be out of reach of a d-pad
	G.main.using_pad = true; play()
	for q: Array in [["title", G.ui.show_title], ["pause", G.ui.show_pause], ["fight", G.ui.show_fight.bind(G.ui.show_title)], ["controls", G.ui.show_controls.bind(G.ui.show_title)], ["settings", G.ui.show_settings.bind(G.ui.show_title)], ["wardrobe", G.ui.show_wardrobe], ["bed", G.ui.show_bed.bind(G.ui.show_title)], ["diary", G.ui.show_diary.bind(G.ui.show_title)]]:
		(q[1] as Callable).call(); await frames(5); var all: Array[Control] = []
		for c: Control in G.ui.menu.find_children("*", "Control", true, false): if c.focus_mode == Control.FOCUS_ALL and c.is_visible_in_tree() and not c.is_queued_for_deletion(): all.append(c)
		var first := get_viewport().gui_get_focus_owner(); var seen := {first: 1}; var todo := [first]
		while first and not todo.is_empty():
			var c: Control = todo.pop_back()
			for s: Side in [SIDE_TOP, SIDE_BOTTOM, SIDE_LEFT, SIDE_RIGHT]:
				if c is HSlider and s in [SIDE_LEFT, SIDE_RIGHT]: continue       # these move the knob
				var n := c.find_valid_focus_neighbor(s); if n and not seen.has(n): seen[n] = 1; todo.append(n)
		var miss := all.filter(func(c: Control) -> bool: return not seen.has(c)).map(func(c: Control) -> String: return c.text if c is Button else str(c)); ok(first != null and miss.is_empty(), "%s: all %d controls within reach %s" % [q[0], all.size(), miss])
## Big snowballs standing in the snow, alone or stacked: a new one close to another goes on top of it.
func _balls_down() -> int:
	var n := 0
	for q in G.builds.piles: n += q.radii.size()
	return n
func _list() -> String: return " ".join(G.ui.list_box.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text))
func _texts() -> String:
	var o := ""
	for l in G.ui.menu.find_children("*", "Label", true, false): if not l.is_queued_for_deletion(): o += (l as Label).text + " "
	return o
# ---------------------------------------------------------------- tomorrow
func t_days() -> void: # go to bed, wake up, and find a different day
	var m := G.main; var d := G.days; var p := G.player; var w := G.world; fresh(); ok(d.n == 1 and d.sky_of(1) == "soft", "the first day is the one we know")
	await frames(3); ok(_list().contains("Sip cocoa by the fire") and G.ui.list_p.size.y > 200.0, "its list is on the screen")
	m.task("dog"); G.ui._toast = -1.0; m.task("dog"); m.task("ding"); m.task("hello"); ok(m.count("dog") == 1 and G.ui._toast < 0.0 and not m.done.has("ding") and not m.done.has("hello"), "nothing is ticked off twice")
	at(8, 40, 0); await sim(0.2); m.task("cocoa"); m.task("sled"); p.start_pack(); G.builds.place_wall(p); var small := func() -> int: return G.builds.walls.filter(func(x: Builds.Wall) -> bool: return not x.fort).size()
	var own: int = small.call(); G.builds.restore([[10.0, 34.0, 0.4, 0.5, 0.4, 0.3]])
	var q := Builds.Pile.new(); q.position = w.at(12, 36); G.builds.add_child(q); q.radii.append(0.4); q.col = w.dyn_circle(12, 36, 0.4, 0.8, "snowman", q); G.builds.piles.append(q); var solid := w.dyn.size()
	w.trees[0].snow = 0.0; w._busy_trees.append(w.trees[0]); m.npcs[1].bonk(Vector3.FORWARD); m.sled.position = w.at(3, -20)
	var c := d.door(); at(c.x, c.z, 0); await sim(0.3); var o := m.options(); ok(not o.is_empty() and o[1] == "Go to bed", "the door offers a bed"); o[2].call(); await frames(3); ok(G.ui._menu_name == "bed" and "Cocoa" not in _texts() and "Sip cocoa by the fire" in _texts(), "bedtime shows the day so far")
	var said := _texts(); var ahead: String = Days.FORECAST[d.sky_of(2)]; ok(ahead in said, "and tomorrow's weather"); m.sleep(); await sim(0.6); ok(m.state == "sleep" and G.ui.veil.color.a > 0.3, "eyes close"); await sim(5.2)
	ok(m.state == "play" and d.n == 2 and G.ui.veil.color.a < 0.01, "and open on day 2"); ok(Days.FORECAST[d.sky_of(d.n)] == ahead, "the forecast was right"); ok(absf(w.tod - Days.MORNING) < 0.01 and w.night < 0.5, "it is morning (%.3f)" % w.tod)
	ok(p.position.distance_to(d.door()) < 3.5 and p.mode == "free", "you stand outside your door"); ok(w.push_out(p.position, 0.27).distance_to(p.position) < 0.01, "not stuck in it"); ok(p.position.distance_to(G.dog.position) < 4.0, "Biscuit waited for you")
	ok(d.book.size() == 1 and "Sled down Big Hill" in d.book[0].did, "yesterday is in the diary"); ok(d.today.size() == 5 and d.got.is_empty(), "five new ideas %s" % [d.today]); ok(d.today.all(func(k: String) -> bool: return Days.item(k)[2] in _list()), "all on the screen"); ok(m.is_done("cocoa"), "the first list is not forgotten")
	ok(G.builds.piles.size() >= 1 and G.builds.piles[0].done and G.builds.piles.all(func(x: Builds.Pile) -> bool: return x.done) and w.dyn.size() < solid + 1, "snowmen stay, half ones melt"); ok(own == 1 and small.call() == (4 if d.gift == "fort" else 0), "small walls are gone"); ok(w.trees[0].snow == 1.0 and m.sled.position.distance_to(m.sled.home) < 0.1, "trees are white and the sled is back on the hill")
	# a good day
	await sim(6.0); for k: String in d.today.slice(0, 3): var it := Days.item(k); m.task(it[1], it[3]); await sim(0.2)
	ok(d.ticks() >= 3 and d.good, "three things make a good day"); ok(G.ui.ban_a.text == "A good day", "and it says so"); m.sleep(); await sim(6.0); ok(d.n == 3 and d.book[1].good and d.book[1].did.size() >= 3, "the diary agrees")
	# night waits
	w.set_time(Days.LATE - 0.001); await sim(6.0); var t0 := w.tod; await sim(3.0); ok(is_equal_approx(w.tod, t0) and w.night > 0.95, "the night waits for you (%.4f)" % w.tod); ok(d.told, "somebody mentions the bed")
	w.set_time(0.2); t0 = w.tod; await sim(1.0); ok(w.tod > t0, "by day the clock runs"); m.pause(); t0 = w.tod; await sim(1.0); ok(w.tod == t0, "but not behind a menu"); m.resume()
func t_reload() -> void: # close the game with a surprise still out there, and open it again
	var d := G.days; fresh(); d.turn()
	for k: String in Days.GIFTS:
		d.gift = k; d.found = false; d.gift_at = Vector2.INF; G.main._morning(); var was := d.dump().duplicate(true); var at0 := d.gift_at; var men := G.builds.dump(); var n := men.size(); var t0 := Time.get_ticks_usec(); d.gift_at = Vector2.ZERO
		G.builds.night(); await frames(2); for q: Builds.Pile in G.builds.piles.duplicate(): G.world.dyn.erase(q.col); G.builds.piles.erase(q); q.queue_free()
		d.restore(was); G.builds.restore(men); d.place(true); await frames(2)
		ok(d.gift_at == at0 and G.builds.piles.size() == n and d.props.size() == (1 if k in ["tracks", "heap", "cocoa"] else 0), "%s is back where it was, once (%d snowmen, %.0f ms)" % [k, n, (Time.get_ticks_usec() - t0) / 1000.0])
func t_bedtime() -> void: # leaves a real save behind: run it, then the game itself, with XDG_DATA_HOME somewhere else
	var m := G.main; m.bot = false; play(); G.days.sow = 5; for i in 2: G.days.turn()
	m._morning(); m.sleep(true); await sim(12.0); ok(false, "still awake")
func t_months() -> void: # sixty days in a row: variety, fairness, and nothing in the way
	var m := G.main; var d := G.days; var w := G.world; fresh(); var seen := {}; var skies: Array = [d.sky_of(1)]; var where := {}; var lists := {}; var bad: Array = []; var same := 0; var trinkets := {}
	for i in 60:
		var was := d.today.duplicate(); d.turn(); m._morning(); await frames(2)
		skies.append(d.sky_of(d.n)); lists[str(d.today)] = 1
		for k: String in d.today: seen[k] = int(seen.get(k, 0)) + 1; if k in was: same += 1
		if d.today.size() != 5 or d.today.any(func(k: String) -> bool: return Days.item(k).is_empty()): bad.append(d.today)
		where[d.gift] = int(where.get(d.gift, 0)) + 1
		if d.gift in ["lanterns", "stars"]: d.found = true; d.gifts.erase(d.gift); continue
		var g := Vector3(d.gift_at.x, 0, d.gift_at.y); if d.gift_at == Vector2.INF or w.on_ice(g.x, g.z) or g.distance_to(Vector3(World.HOME.x, 0, World.HOME.y)) > 58.0 or g.length() < 5.0: bad.append([d.gift, d.gift_at])
		if d.gift == "tracks": if d.steps.size() < 10: bad.append(["few steps", d.steps.size()])
		at(d.gift_at.x, d.gift_at.y + 0.5, 0); await sim(0.4); if not d.found: bad.append(["not found", d.gift, d.gift_at])
		if d.log.has("trinket"): trinkets[d.log.trinket] = 1
	ok(bad.is_empty(), "nothing broken in 60 days %s" % [bad.slice(0, 4)]); ok(where.size() == 8, "every surprise turns up %s" % where); ok(seen.size() >= 21, "so does every idea (%d of %d)" % [seen.size(), Days.POOL.size()]); ok(lists.size() >= 55, "%d different lists" % lists.size()); ok(same == 0, "nothing two days running (%d)" % same)
	var twice := 0; for i in skies.size() - 1: if skies[i] == skies[i + 1]: twice += 1
	ok(twice == 0, "never the same weather twice in a row"); for k: String in Days.SKY: if skies.slice(0, 5).count(k) != 1: bad.append(k)
	ok(bad.is_empty(), "all five kinds in the first five days %s" % [skies.slice(0, 6)]); ok(d.finds.size() == trinkets.size() and d.finds.size() >= 6, "%d different trinkets" % d.finds.size()); ok(d.book.size() == 60, "sixty pages"); ok(G.builds.piles.size() <= 13, "snowmen do not pile up (%d)" % G.builds.piles.size())
func t_ideas() -> void: # each idea on a short list can really be done, by doing it
	var m := G.main; var d := G.days; var p := G.player; var w := G.world; fresh(); d.n = 2; var all := Days.POOL.map(func(q: Array) -> String: return q[0]); d.today = all; m.save_path = "user://probe_test.cfg"
	var toss := func(to: Vector3, sp := 15.0) -> void: p.ammo = 3; p.throw_at(Balls.solve(p.hand(), to, sp)); await sim(1.3)
	at(3, 4, 0); for x: Npc in m.npcs: x.act = "idle"; x.act_t = 999; x.goal = x.position; x.hello = 99.0
	for i in 5: var x: Npc = m.npcs[i]; at(0, 28, 0); x.position = w.at(1.5, 27.0); x.goal = x.position; x.hello = 0.0; await sim(0.2); x.position = w.at(-14 + i * 2, 30); x.goal = x.position
	ok(d.done("hello"), "say hello"); for i in 3: var x: Npc = m.npcs[i]; at(8, 34, 0); x.position = w.at(8, 28); x.goal = x.position; x.rascal = 0.0; await sim(0.1); await toss.call(x.chest()); x.position = w.at(-14 + i * 2, 30); x.goal = x.position; x.rascal = 0.0; x.burst = 0
	ok(d.done("bonk"), "bonk three friends (%s)" % [d.log.get("by")]); var b := w.bell.position; at(b.x - 5.0, b.z, 0); await sim(0.1); await toss.call(b + Vector3.DOWN * 0.2); ok(d.done("ding"), "ring the bell with a snowball"); var bp := w.at(World.BIG_PINE.x, World.BIG_PINE.y, 1.4); at(bp.x + 7.0, bp.z, 0); await sim(0.1); await toss.call(bp); ok(d.done("bigpine"), "hit the big pine")
	at(0, 5.5, 0); await sim(0.1); await toss.call(w.at(0, 0, 0.3), 11.0); ok(d.done("hiss"), "make the fire hiss"); for i in 5: m.task("trees")
	ok(d.done("trees"), "five pines"); at(8, 42, 0); for i in 3: p.ammo = 3; p.cam_yaw = i * 1.4; await sim(0.1); G.builds.place_wall(p)
	ok(d.done("fort"), "three walls"); at(6, 38, 0); G.builds.start_roll(p); p.roll.r = 0.61; G.builds.set_down(p); ok(d.done("bigball"), "a very big snowball"); at(6, 38, 0); G.dog.position = w.at(7, 38); for i in 3: G.dog.mode = "follow"; G.dog.pet = 0.0; G.dog.ball_landed(w.at(9 + i, 34)); await sim(4.5)
	ok(d.done("fetch"), "three for Biscuit"); at(World.HILL_TOP.x + 1.5, World.HILL_TOP.y + 1.0, 0); await sim(0.5); ok(d.done("view"), "the view"); at(-27.8, -32.6, 0); await sim(0.5); ok(d.done("bench"), "the quiet bench is there")
	var s := w.seats[5]; m.npcs[0].mode = "free"; m.npcs[0].act = "fire"; m.npcs[0].seat = 2; m.npcs[0].goal = w.seats[2]; m.npcs[0].position = w.seats[2] * 1.2; m.npcs[0].act_t = 99; p.sit_at(s, -s); await sim(5.0); ok(d.done("company"), "company by the fire"); p.stand_up()
	w.set_time(0.6); at(-3, 28, 0); await sim(0.2); p.lie_down(); await sim(2.6); ok(d.done("stars"), "under the stars"); p.get_up(); w.set_time(0.1); at(-30, 2, 0); m.drive = true; m.bot = true
	for i in 5: p.skated = 61.0; p.skating = true; p.after(0.016)
	ok(d.done("skate") and d.done("glide"), "a long, long skate"); var rest := d.today.filter(func(k: String) -> bool: return not d.done(k)); rest.sort(); ok(rest == ["angel", "cocoa", "dog", "family", "fight", "sled", "snowman"], "all but those with tests of their own %s" % [rest])
func t_dayspad() -> void: # to bed and through the diary with nothing but a controller
	fresh(); var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; m.using_pad = true; G.cfg.met = true; m.start_play(); var c := G.days.door(); at(c.x, c.z, 0); G.dog.position = G.world.at(0, 8); await sim(0.4)
	await press(JOY_BUTTON_X); ok(G.ui._menu_name == "bed" and _lit() == "Sleep until morning", "X at the door opens bedtime"); await press(JOY_BUTTON_B); ok(m.state == "play", "B: not yet"); await sim(0.3); await press(JOY_BUTTON_X); await press(JOY_BUTTON_A); await press(JOY_BUTTON_A); await press(JOY_BUTTON_START); await sim(6.5); ok(m.state == "play" and G.days.n == 2, "A sleeps, once (day %d)" % G.days.n)
	await press(JOY_BUTTON_START); await press(JOY_BUTTON_DPAD_DOWN); await press(JOY_BUTTON_A); ok(G.ui._menu_name == "diary", "the diary opens from the pause menu (%s)" % _lit()); await press(JOY_BUTTON_DPAD_UP); await press(JOY_BUTTON_A); ok("Day 1" in _texts() and _lit() == "Later", "an earlier page (%s)" % _lit()); await press(JOY_BUTTON_A); ok("Day 2" in _texts(), "and back"); await press(JOY_BUTTON_B); ok(G.ui._menu_name == "pause", "B closes it"); await press(JOY_BUTTON_B)
	# the save knows what day it is
	var d := G.days; m.task("snowman"); var was := d.dump().duplicate(true); m.save_game(); m._load(); d.n = 9; d.today = []; d.book = []; d.got = {}; d.sow = 1; d.restore(m._saved_day); ok(d.n == 2 and d.today == was.today and d.book.size() == 1 and d.sow == was.sow and d.got == was.got and d.gift == was.gift and d.gift_at == was.gift_at and d.left == was.left, "the save remembers the day"); ok(absf(G.world.tod - was.tod) < 0.001, "and the hour")
	var f := FileAccess.open("user://probe_test.cfg", FileAccess.WRITE); f.store_string("[settings]\ncoat=1\ntime=3\n[day]\ndone={\"dog\": 1}\nfinale=true\n"); f.close(); d.n = 1; m._load(); d.gift_at = Vector2.INF; m.save_game(); d.gift_at = Vector2.ZERO; var o2 := ConfigFile.new(); o2.load(m.save_path); ok(o2.get_value("day", "days").gift_at == Vector2.INF, "even a surprise without a place"); f = FileAccess.open("user://probe_test.cfg", FileAccess.WRITE); f.store_string("[settings]\ntime=3\n[day]\nfinale=true\n"); f.close(); m._load()
	ok(G.cfg.time == 0 and m._saved_day.tod == 0.64, "a finished 3.1 game is freed from its endless night"); G.cfg.time = 0; m.bot = true; m.drive = false; DirAccess.remove_absolute("user://probe_test.cfg")
func t_stride() -> void: # the print lands where and when the boot does
	play(); var p := G.player
	for run: bool in [false, true]:
		at(8, 42, 0); p.run = run; p.wish = Vector3.FORWARD; p.yaw = 0.0; var last := [p._foot, 0, 0.0]; var off := []; var z0 := [0.0]
		await sim(1.0, func() -> void: p.wish = Vector3.FORWARD); z0[0] = p.position.z; last[0] = p._foot
		await sim(1.6, func() -> void:
			p.wish = Vector3.FORWARD
			if p._foot != last[0]: last[0] = p._foot; last[1] += 1; var f: float = p._pose.v[Moves.LL if p._foot < 0 else Moves.LR]; var o: float = p._pose.v[Moves.LR if p._foot < 0 else Moves.LL]; off.append(f - o))
		var ahead := 0; for x: float in off: if x > 0.15: ahead += 1
		print("    %s: %d steps in %.1f m" % ["run" if run else "walk", last[1], z0[0] - p.position.z]); ok(last[1] >= 4 and ahead == off.size(), "%s: at every footprint that boot is the one in front (%d of %d)" % ["run" if run else "walk", ahead, off.size()])
	# weaving about at changing speeds: every half stride must put down the other boot
	at(8, 42, 0); p.vel = Vector3.ZERO; p.crouch = false; p.run = false; p.wish = Vector3.ZERO; await sim(0.3); var half := [floori(p._phase * 2.0), p._foot, 0, 0, 0]; var k := [0]
	await sim(6.0, func() -> void:
		k[0] += 1; p.run = k[0] % 120 < 60; p.wish = Vector3(sin(k[0] * 0.05), 0, cos(k[0] * 0.017)).normalized() * (0.6 + 0.4 * sin(k[0] * 0.09))
		var h := floori(p._phase * 2.0)
		if h != half[0]:
			var way := signi(h - half[0]); if half[3] > 0 and p._foot == half[1] and way == half[4]: half[2] += 1      # back over the same print is the same boot
			half[4] = way; half[0] = h; half[1] = p._foot; half[3] += 1)
	ok(half[3] > 15 and half[2] == 0, "boots alternate left and right, weaving about (%d steps, %d wrong)" % [half[3], half[2]])
func t_smooth() -> void: # run with --fixed-fps 240: four pictures per simulation step, and every one of them must move
	play(); var p := G.player; at(5, 40, 0); p.wish = Vector3.FORWARD; await wait(0.8); var was := p.shown(); var small := INF; var big := 0.0; var n := 0
	for i in 240: await get_tree().process_frame; p.wish = Vector3.FORWARD; var q := p.shown(); var d := Vector2(q.x - was.x, q.z - was.z).length(); was = q; small = minf(small, d); big = maxf(big, d); n += 1
	var fps := Engine.get_frames_per_second(); print("    distance between pictures: %.1f to %.1f mm" % [small * 1000.0, big * 1000.0]); ok(small > big * 0.5 and big < 3.6 / 200.0, "movement is even between simulation steps (%d pictures)" % n)
func t_ink() -> void:
	play(); at(30, 0, 0); await sim(0.5); ok(G.ink.fight <= 0.0 and not G.ink.bold(), "quiet days are only lightly inked"); G.cfg.ink = 1; G.fight.begin(); var g := G.ink; await sim(1.5); ok(g.fight >= 1.0 and g.radius > 12.0 and g.radius < 200.0, "the bell sends the ink out across the snow (%.0f m after 1.5 s)" % g.radius)
	g.hit(G.cam.global_position + Vector3(0, 0, -6), Vector3.FORWARD, 0, true); await sim(0.05); ok(g.stars.any(func(s: Dictionary) -> bool: return s.n.visible) and g.words.any(func(s: Dictionary) -> bool: return s.n.visible), "a hit draws a star and a word"); await sim(1.0); ok(not g.stars.any(func(s: Dictionary) -> bool: return s.n.visible), "and it clears away")
	G.cfg.ink = 0; g.hit(G.cam.global_position + Vector3(0, 0, -6), Vector3.FORWARD, 0, true); await sim(0.05); ok(not g.stars.any(func(s: Dictionary) -> bool: return s.n.visible), "Ink: Off draws none of it"); G.cfg.ink = 1
	G.fight.leave(); await sim(3.4); ok(g.fight <= 0.0, "and it fades when the fight is over")
func t_outfit() -> void: # changing clothes must not hold up a frame
	var p := G.player; var worst := 0.0; var n := p.get_child_count()
	for i in 8: G.cfg.coat = i; var t0 := Time.get_ticks_usec(); G.main.dress_player(); worst = maxf(worst, (Time.get_ticks_usec() - t0) / 1000.0); await sim(0.02 if i % 2 else 0.5)
	var t := 0; while p._job >= 0 and t < 200: await sim(0.05); OS.delay_msec(5); t += 1
	await sim(0.1); print("    longest hold-up %.0f ms" % worst); ok(worst < 60.0 and p._job < 0 and p._worn == null and p.get_child_count() == n, "quick changes leave exactly one outfit"); ok((p.head.get_child(0) as MeshInstance3D).mesh != null and p.look.coat == G.COATS[7], "and it is the last one picked"); G.cfg.coat = 0
func t_menus() -> void:
	for m: Callable in [G.ui.show_title, G.ui.show_wardrobe, func() -> void: G.ui.show_settings(G.ui.show_title), func() -> void: G.ui.show_controls(G.ui.show_title), func() -> void: G.ui.show_fight(G.ui.show_title)]: m.call(); await frames(3)
	for h in G.HATS.size(): G.cfg.hat = h; G.main.dress_player(); await frames(2)
	play(); await frames(3); G.main.pause(); ok(get_tree().paused, "pause stops the world"); G.main.resume(); ok(not get_tree().paused and G.main.state == "play", "resume restarts it"); G.main.to_title(); ok(G.main.state == "title", "back to title"); G.cfg.hat = 0

# ---------------------------------------------------------------- baking (tools/bake.sh)
func t_bake() -> void:
	var w := G.world; var o := {}; var t0 := Time.get_ticks_msec(); var tris := {}
	var gr := []; gr.resize(121)
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(i: int) -> void: gr[i] = w.ground_arrays(i % 11, i / 11), 121))
	for i in 121: o["ground_%d_%d" % [i % 11, i / 11]] = gr[i]; tris["ground"] = int(tris.get("ground", 0)) + gr[i][Mesh.ARRAY_INDEX].size() / 3
	var cells := {}; var todo := []
	for p: Dictionary in w.parts: if not cells.has(p.key): cells[p.key] = Vox.new(); o[p.key] = []; todo.append(p)
	var res := []; res.resize(todo.size())
	var g := WorkerThreadPool.add_group_task(func(i: int) -> void: cells[todo[i].key].sample(todo[i].mk, todo[i].s); res[i] = cells[todo[i].key].arrays(todo[i].s), todo.size())
	WorkerThreadPool.wait_for_group_task_completion(g)
	for i in todo.size(): o[todo[i].key] = res[i]; tris[todo[i].key] = res[i][Mesh.ARRAY_INDEX].size() / 3
	var n := 0
	for p: Dictionary in w.parts: if p.rt: _cells(n, cells[p.key], p.s, p.xf, false); n += 1
	for t: Dictionary in w.trees: _cells(n, cells["pine%d_0" % t.k], 0.125, t.xf, true); n += 1
	var tops := PackedInt32Array(); var ice := PackedByteArray()
	for j in 512: for i in 512: var x := -64.0 + (i + 0.5) * 0.25; var z := -70.0 + (j + 0.5) * 0.25; tops.append(roundi(w.top(x, z) * 1000.0)); ice.append(int(w.on_ice(x, z)))
	FileAccess.open(out.path_join("ground.i32"), FileAccess.WRITE).store_buffer(tops.to_byte_array()); FileAccess.open(out.path_join("ice.u8"), FileAccess.WRITE).store_buffer(ice)
	o["fingerprint"] = w.fingerprint()
	var f := FileAccess.open_compressed("res://baked/hollow.dat", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); f.store_var(o); f.close()
	print("    triangles: ", tris); print("    baked %d models in %.1f s" % [o.size(), (Time.get_ticks_msec() - t0) / 1000.0])
func _cells(n: int, v: Vox, s: float, xf: Transform3D, solid: bool) -> void:
	var b := PackedFloat32Array([s, 1.0 if solid else 0.0])
	for i in v.pos.size():
		var p := xf * ((Vector3(v.pos[i]) + Vector3.ONE * 0.5) * s); var c := Color.hex(v.col[i] & 0xffffffff)
		if v.sno[i] > 0.05 and not v.at.has(v.pos[i] + Vector3i.UP): c = c.lerp(Color(0.90, 0.92, 0.96), 0.8 * v.sno[i])
		b.append_array([p.x, p.y, p.z, c.r, c.g, c.b, v.emi[i]])
	FileAccess.open(out.path_join("%04d.cells" % n), FileAccess.WRITE).store_buffer(b.to_byte_array())
func t_save() -> void: # write a day to disk, forget everything, read it back
	play(); var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false
	G.builds.restore([[10.0, 34.0, 0.4, 0.5, 0.4, 0.3]]); m.done = {"cocoa": 1, "trees": 3, "mitt_mask": 5, "mittens": 2}; m.stats = {"fights": 4, "wins": 3, "hits": 41}
	G.cfg.merge({"coat": 3, "hat": 2, "quality": 3, "blur": 2, "lens": false, "music": 0.25, "tuned": Vector2(0.7, 1)}, true); m.save_game()
	m.done = {}; m.stats = {}; m._saved_men = []; G.cfg.merge({"coat": 0, "hat": 0, "quality": 0, "blur": 0, "lens": true, "music": 1.0}, true); G.cfg.erase("tuned"); m._load(); m.bot = true
	ok(m.done.get("trees") == 3 and m.done.get("mitt_mask") == 5, "the list is remembered"); ok(m.stats.get("wins") == 3, "so are the wins"); var there := G.builds.dump(); var same := there.size() >= 1 and m._saved_men.size() == there.size()
	if same: for i in there.size(): for j in 6: same = same and absf(m._saved_men[i][j] - there[i][j]) < 0.001
	ok(same, "and every snowman stands where you left it (%d)" % there.size())
	ok(G.cfg.coat == 3 and G.cfg.hat == 2 and G.cfg.quality == 3 and G.cfg.blur == 2 and G.cfg.lens == false and is_equal_approx(G.cfg.music, 0.25) and G.cfg.tuned == Vector2(0.7, 1), "clothes and settings come back"); DirAccess.remove_absolute("user://probe_test.cfg")
	var f := FileAccess.open("user://probe_test.cfg", FileAccess.WRITE); f.store_string("[settings]\ncoat=1\nquality=1\n[day]\ndone={\"dog\": 1}\n"); f.close(); m.bot = false; m._load(); m.bot = true; ok(m.done.get("dog") == 1 and G.cfg.coat == 1, "an older save still opens"); DirAccess.remove_absolute("user://probe_test.cfg")
func t_plants() -> void:
	var n := 0; var bad := []; var by := {}
	for q: Array in G.world.plants:
		n += 1; by[q[0]] = int(by.get(q[0], 0)) + 1; var p: Vector3 = q[1]
		if Vector2(p.x, p.z).length() < 7.4 or G.world.on_ice(p.x, p.z) or absf(p.y - G.world.top(p.x, p.z)) > 0.1 or Vector2(p.x - 4.1, p.z - 8.5).length() < 2.5: bad.append(q)
	print("    ", by, "  first few out of place: ", bad.slice(0, 6)); ok(n > 500, "%d plants" % n); ok(bad.is_empty(), "none on the ice, in the fire circle or in front of the mirror")
func s_post() -> void: play(); at(0, 14, 0.0); await wait(0.4)
func s_pine() -> void:
	var t: Dictionary = G.world.trees[0]
	for q: Dictionary in G.world.trees: if Vector2(q.pos.x, q.pos.z).distance_to(Vector2(10, 26)) < Vector2(t.pos.x, t.pos.z).distance_to(Vector2(10, 26)): t = q
	play(); at(t.pos.x, t.pos.z - 1.6, 0.0); await wait(0.4)
func s_count() -> void: # what a frame costs in triangles, and who is asking for them
	play(); at(0, 14, 0.0); get_viewport().disable_3d = false; await frames(3); var vp := get_viewport().get_viewport_rid()
	print("    window ", get_viewport().get_visible_rect().size, " real ", DisplayServer.window_get_size())
	for q: Array in [["seen", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE], ["shadow", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]]:
		print("    %s: %.2f M triangles, %d draws, %d objects" % [q[0], RenderingServer.viewport_get_render_info(vp, q[1], RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.viewport_get_render_info(vp, q[1], RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), RenderingServer.viewport_get_render_info(vp, q[1], RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME)])
	var by := {}; var todo: Array[Node] = [get_tree().root]
	while todo:
		var n: Node = todo.pop_back(); todo.append_array(n.get_children()); var me: Mesh = null; var k := 1
		if n is MeshInstance3D: me = n.mesh
		elif n is MultiMeshInstance3D: me = n.multimesh.mesh; k = n.multimesh.visible_instance_count if n.multimesh.visible_instance_count >= 0 else n.multimesh.instance_count
		if me == null or not (n as Node3D).is_visible_in_tree(): continue
		var tri := 0; for i in me.get_surface_count(): var arr := me.surface_get_arrays(i); tri += (arr[Mesh.ARRAY_INDEX].size() if arr[Mesh.ARRAY_INDEX] != null else arr[0].size()) / 3
		var m: Material = me.surface_get_material(0) if me.get_surface_count() else null; if (n as GeometryInstance3D).material_override: m = (n as GeometryInstance3D).material_override
		var key: String = (n.get_parent().get_script().get_global_name() if n.get_parent().get_script() else n.get_parent().get_class()) + "/" + (m.shader.resource_path.get_file() if m is ShaderMaterial else "-") + ("/multi" if n is MultiMeshInstance3D else "")
		if not by.has(key): by[key] = [0, 0]
		by[key][0] += tri * k; by[key][1] += k
	var ks := by.keys(); ks.sort_custom(func(a: String, b: String) -> bool: return by[a][0] > by[b][0])
	for k: String in ks.slice(0, 14): print("      %-44s %9d triangles in %d" % [k, by[k][0], by[k][1]])
func s_live() -> void: # let the frame-rate keeper run for real, then keep the picture it settled on
	play(); at(0, 14, 0.0); get_viewport().disable_3d = false; G.cfg.quality = 2; G.cfg.smooth = true; G.pace.relief = 0; G.pace.k = 1.0; G.pace.apply(); G.main.bot = false; G.main.save_path = "user://probe_live.cfg"
	var t0 := Time.get_ticks_msec(); var last := ""; var n := 0
	while Time.get_ticks_msec() - t0 < 45000:
		await get_tree().process_frame; n += 1; var s := "scale %.2f, rays given up %d, drawn at %.2f" % [G.pace.k, G.pace.relief, get_viewport().scaling_3d_scale]
		if s != last: last = s; print("    %5.1f s  %s  (%.0f ms on the graphics side)" % [(Time.get_ticks_msec() - t0) / 1000.0, s, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())])
	print("    %d frames, average reading %.0f ms, still holding %.1f s" % [n, G.pace._ema, G.pace._hold]); G.main.bot = true
func t_alone() -> void: # everyone else is sitting down: wanting to chat must turn into something else
	play(); await sim(0.1); var n: Npc = G.main.npcs[0]; var was := {}; var seen := {}
	for k in G.kids: if k != n and k != G.player: was[k] = k.mode; k.mode = "sit"
	for i in 300: n.mode = "free"; n._new_plan(); seen[n.act] = int(seen.get(n.act, 0)) + 1
	print("    ", seen); ok(not seen.has("chat"), "nobody chats with thin air"); ok(int(seen.get("stroll", 0)) > 50, "they go for a stroll instead")
	for k: Kid in was: k.mode = was[k]
func t_rig() -> void: # write the real models out for Blender (blender/rig.json)
	play(); var o := {"unit": "metres, Godot axes: +Y up, -Z forward, +X the character's right", "kids": [], "dog": [], "sled": []}
	for k in G.kids: o.kids.append({"name": k.kname, "size": k.size, "nodes": _dump(k.body, k)})
	o.dog = _dump(G.dog.body, G.dog); o.sled = _dump(G.main.sled, null)
	var f := FileAccess.open(out.path_join("rig.json"), FileAccess.WRITE); f.store_string(JSON.stringify(o)); f.close(); ok(o.kids.size() == G.kids.size(), "rig written: %d kids" % o.kids.size())
func _dump(n: Node3D, owner_: Node, path := "", at_ := []) -> Array:
	var names := {}; if owner_: for q in ["body", "head", "arm_l", "arm_r", "leg_l", "leg_r", "eyes", "cap", "ball_mi", "mug_mi", "tail1", "tail2", "tail", "tongue"]: if q in owner_ and owner_.get(q) is Node: names[owner_.get(q)] = q
	if owner_ is Dog: for i in 4: names[owner_.legs[i]] = ["leg_fl", "leg_fr", "leg_bl", "leg_br"][i]
	if owner_ is Dog: for i in 2: names[owner_.ears[i]] = ["ear_l", "ear_r"][i]
	var id: String = names.get(n, path + "/%d" % at_.size()); var xf := n.transform if n != (owner_.get("body") if owner_ else null) else Transform3D()
	var e := {"id": id, "parent": path, "pos": [xf.origin.x, xf.origin.y, xf.origin.z], "rot_yxz": [n.rotation.x, n.rotation.y, n.rotation.z] if n is MeshInstance3D else [0, 0, 0], "visible": n.visible}
	if n is MeshInstance3D and n.mesh:
		var a: Array = n.mesh.surface_get_arrays(0); var v := []; var c := []; var g := []; var tint := Color.WHITE; var m := n.mesh.surface_get_material(0) as ShaderMaterial; if m and m.get_shader_parameter("tint") != null: tint = m.get_shader_parameter("tint")
		for q: Vector3 in a[Mesh.ARRAY_VERTEX]: v.append_array([snappedf(q.x, 0.0001), snappedf(q.y, 0.0001), snappedf(q.z, 0.0001)])
		for i in a[Mesh.ARRAY_COLOR].size(): var q: Color = a[Mesh.ARRAY_COLOR][i]; c.append((Color(q.r * tint.r, q.g * tint.g, q.b * tint.b)).to_html(false)); g.append(snappedf(a[Mesh.ARRAY_TEX_UV2][i].x, 0.01) if a[Mesh.ARRAY_TEX_UV2] != null else 0.0)
		e.verts = v; e.colors_srgb = c; e.glow = g; e.tris = Array(a[Mesh.ARRAY_INDEX]) # clockwise front faces, as Godot wants them
	at_.append(e)
	for ch in n.get_children(): if ch is Node3D and ch != (owner_.get("ring") if owner_ is Kid else null): _dump(ch, owner_, id, at_)
	return at_
func t_pace() -> void: # the frame-rate keeper, fed made-up graphics cards
	for c: Array in [["quick card", 6.0, 1.0, 0], ["middling card", 21.0, 0.0, 0], ["slow card", 90.0, 0.0, 1]]:
		var p := Pace.new(); p.level = 2; var last := 0.0
		for i in 60 * 40: var ms: float = c[1] * p.k * p.k * pow(0.45, p.relief) + 0.8; last = ms; p.decide(ms, maxf(1 / 60.0, ms / 1000.0))
		print("    %s: scale %.2f, relief %d, %.1f ms" % [c[0], p.k, p.relief, last]); ok(last < 17.5, c[0] + " ends up smooth"); ok(p.relief >= c[3], "and rays are only dropped when needed" if c[3] == 0 else "after giving up some rays"); if c[2] == 1.0: ok(p.k == 1.0 and p.relief == 0, "without losing any quality")
		p.free()
	var p2 := Pace.new(); p2.level = 2; var flips := 0; for i in 60 * 60: if p2.decide(13.0 + 1.5 * sin(i * 0.05), 1 / 60.0): flips += 1
	ok(flips == 0, "a steady card is left alone"); flips = 0
	for i in 60 * 30: if p2.decide(700.0 if i % 400 == 399 else 13.0, 1 / 60.0): flips += 1
	ok(flips == 0, "a single hitch now and then changes nothing"); p2.free()
	var p3 := Pace.new(); p3.level = 2; var secs := 0.0; while secs < 120.0 and p3.relief < 2: secs += 0.35; p3.decide(350.0, 0.35)
	print("    a very slow card gives up its rays after %.0f s" % secs); ok(secs < 20.0, "a very slow card is helped quickly"); p3.free()
func t_cost() -> void: # how long the things you do mid-game may stall a frame
	play(); var p := G.player; at(20, 30, 0); await sim(0.1)
	var us := func(f: Callable) -> float: var t := Time.get_ticks_usec(); f.call(); return (Time.get_ticks_usec() - t) / 1000.0
	p.ammo = 6; var a: float = us.call(func() -> void: G.builds.place_wall(p)); var b: float = us.call(func() -> void: G.builds.restore([[10.0, 34.0, 0.0, 0.5, 0.4, 0.3]])); var c: float = us.call(G.main.dress_player); var d: float = us.call(func() -> void: G.world.release_lanterns(36))
	print("    wall %.1f ms, whole snowman %.1f ms, new coat %.1f ms, lanterns %.1f ms" % [a, b, c, d]); ok(a < 16.0, "a wall goes up without a stutter")
func t_grid() -> void: # python wrote the raw grid; store it the way the game reads it
	var f := FileAccess.open_compressed("res://baked/grid.dat", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); f.store_buffer(FileAccess.get_file_as_bytes(out.path_join("grid.raw"))); f.close(); ok(true, "ray grid stored")
