extends Node
## Developer harness: `-- --shot=name,name --out=dir` takes scripted screenshots, `-- --test=name` runs logic checks.
var args: PackedStringArray; var out := "user://"

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in args: if a.begins_with("--out="): out = a.substr(6)
	for a in args:
		if a.begins_with("--shot="): _shots(a.substr(7).split(","))
		elif a.begins_with("--test="): _tests(a.substr(7).split(","))

## A check or a picture by name: in here, or in one of the files in tools/crew (each `extends RefCounted` with `var T`, which is this harness).
func _find(n: String) -> void:
	if has_method(n): await call(n); return
	for f in ResourceLoader.list_directory("res://tools/crew"):
		if not f.ends_with(".gd"): continue
		var x: Object = load("res://tools/crew/" + f).new(); if not x.has_method(n): continue
		x.set("T", self); await x.call(n); return
	ok(false, "nobody has written %s" % n)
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
	for a in args: if a.begins_with("--msaa="): get_viewport().msaa_3d = int(a.substr(7)) as Viewport.MSAA
	for a in args: if a.begins_with("--k="): G.pace.k = float(a.substr(4)); G.pace.apply(); print("    drawn at ", get_viewport().scaling_3d_scale)
	if args.has("--nolens"): G.rays.lens.enabled = false
	for a in args: if a.begins_with("--env="): for q in a.substr(6).split(","): G.world.env.set(q.split(":")[0], str_to_var(q.split(":")[1]))
	get_viewport().disable_3d = true   # only the frames we keep are worth drawing on a software GPU
	await wait(0.9)
	for n in names:
		spin = 0.0; if n.begins_with("word") or n.begins_with("wide"): await _word(n)
		else: await _find("s_" + n)
		if n.begins_with("f") and n != "face" and n != "fightmenu" or n == "inkcost": continue
		_cap(false); await frames(3); await snap(n); _cap(true)
	get_tree().quit()
## Lens cap on: only the frames we keep are worth drawing on a software GPU.
func _cap(on: bool) -> void:
	get_viewport().disable_3d = on or G.split.on
	for v: Viewport in G.split.ports:
		(v as SubViewport).render_target_update_mode = SubViewport.UPDATE_DISABLED if on or not G.split.on else SubViewport.UPDATE_ALWAYS
		for a in args: if a.begins_with("--msaa="): v.msaa_3d = int(a.substr(7)) as Viewport.MSAA
func _word(n: String) -> void: # word3: the page as you see it. wide3: only the picture, half without, half with
	play(); G.main.pause(); await frames(2); G.ui.show_words(G.ui.show_pause, int(n.substr(4))); G.words._t = 2.0; G.ui.menu.visible = n.begins_with("word"); G.words.held = 0.5 if n.begins_with("wide") else -1.0
	await wait(0.7)
func s_ice() -> void: play(); at(-30.0, 4.0, 0.6, -0.85); G.ui.hud.visible = false; G.main.photo = true; await wait(1.0)
func s_open() -> void: play(); at(-7.0, 37.0, 0.6, -0.25); G.world.set_time(0.30); G.main.photo = true; await wait(1.0)
func s_skate() -> void: # Wren and you on the ice, from low down
	play(); at(-31.0, 2.0, 1.2, -0.05); G.main.photo = true; var w: Npc = G.main.npcs[2]; await wait(0.8); w.position = Vector3(-34.5, World.ICE_Y, 0.6); w.mode = "x"; G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), Vector3(-29.0, 0.55, 5.0)).looking_at(Vector3(-33.5, 0.0, 0.6)); G.cam.fov = 45.0; await wait(0.3)
func s_title() -> void: await wait(2.5)
func s_wardrobe() -> void: G.ui.show_wardrobe(); await wait(2.5)
func play() -> void: G.fight.leave(); G.main.photo = false; G.main._guide = 0; G.main.start_play(); G.main._guide = 0
## A brand-new game, whatever the test before this one left behind.
func fresh() -> void:
	Engine.time_scale = 1.0
	var d := G.days; d.restore({"n": 1, "sow": 7, "today": [], "got": {}, "good": false, "log": {}, "book": [], "left": {}, "gifts": [], "gift": "", "gift_at": Vector2.INF, "found": false, "finds": [], "told": false, "tod": Days.MORNING, "hurry": -1.0})
	G.cat.restore({}); G.cat.met = true; G.friends.reset(); for x: Npc in G.main.npcs: x.rascal = 0.0; x._hailed = false; x.stun = 0.0; x.plop = 0.0; x.get_up()
	d.place(true); G.world.air = d.sky(); G.main.done = {}; G.main.bot = true; G.main.drive = false; G.cfg.time = 0
	for q: Builds.Pile in G.builds.piles.duplicate(): G.world.dyn.erase(q.col); G.builds.piles.erase(q); q.queue_free()
	play(); G.ui.refresh_list()
## The cat, from close by: the camera at `off` from it, in its own directions.
func _cat_cam(off: Vector3, up := 0.25) -> void: var c := G.cat; c.set_process(false); G.main.state = "x"; G.cam.fov = 45.0; G.cam.global_transform = Transform3D(Basis(), c.position + Basis(Vector3.UP, c.yaw) * off).looking_at(c.position + Vector3.UP * up); await frames(2)
func _cat_spot(n: String, how: String) -> void:
	fresh(); var c := G.cat; c.met = true; c.spot = c.spots.filter(func(s: Dictionary) -> bool: return s.name == n)[0]; c.leap = {}; c.act = "rest"; c._perch(); c.how = how; c.t = 99.0
func s_kwalk() -> void: fresh(); G.cat.met = true; at(12, 46, 0); _cat_at(8, 40); var c := G.cat; c.spot = c.spots[4]; c.act = "go"; c.t = 60.0; await wait(2.2); await _cat_cam(Vector3(-1.5, 0.55, -1.1))
func s_ksit() -> void: fresh(); _cat_at(8, 34); at(8, 38.5, 0); G.cat.yaw = PI; await wait(1.2); await _cat_cam(Vector3(0.5, 0.5, -1.5))
func s_kblink() -> void: fresh(); G.cat.met = true; _cat_at(8, 35.5); at(8.6, 39, 0.1, -0.3); G.cat.yaw = PI; await wait(3.1)
func s_khut() -> void: await _cat_spot("hut", "loaf"); at(G.cat.spot.foot.x + 1.2, G.cat.spot.foot.z + 3.0, 0.3); await wait(1.0); await _cat_cam(Vector3(1.2, 0.5, -2.6))
func s_kporch() -> void: await _cat_spot("porch", "groom"); at(G.cat.spot.foot.x + 5.0, G.cat.spot.foot.z - 5.0, 0.3); await wait(1.3); await _cat_cam(Vector3(0.9, 0.5, -1.9))
func s_klog() -> void: await _cat_spot("log", "nap"); G.world.set_time(0.64); G.cfg.time = 3; at(8, 8, 0.6); await wait(1.3); await _cat_cam(Vector3(1.3, 0.9, 1.2))
func s_kask() -> void: fresh(); G.dog.position = G.world.at(2, 44); _cat_at(8, 37.9); at(8, 39.2, 0.0, -0.3); G.player.idle = 9.0; G.cat.act = "visit"; G.cat.t = 20.0; await wait(3.6)
func s_kpet() -> void: await s_kask(); G.cat.do_pet(); await wait(1.5)
func _on_lap(named := "") -> void: fresh(); var c := G.cat; c.trust = 1; c.title = named; G.world.set_time(0.64); G.cfg.time = 3; var s := G.world.seats[7]; at(s.x * 1.2, s.z * 1.2, 0); G.player.sit_at(s, -s); G.player.cam_yaw = G.yaw_of(-s) + 2.4; G.player.cam_pitch = -0.25; await wait(0.3); c.perched = false; c._onto(G.player)
func s_klap() -> void: await _on_lap(); await wait(6.5)
func s_klap2() -> void: await _on_lap("Soup"); await wait(6.5); var p := G.player; G.main.state = "x"; G.cam.fov = 40.0; G.cam.global_transform = Transform3D(Basis(), p.position + Basis(Vector3.UP, p.yaw) * Vector3(-1.1, 1.0, -1.5)).looking_at(p.position + Vector3.UP * 0.5); await frames(2)
func s_knames() -> void: await _on_lap(); await wait(5.0); G.main.using_pad = true; G.main._name_cat(); await wait(0.6)
func s_kfriends() -> void: await s_pfriends(); G.cat.met = true; G.cat.trust = 2; G.cat.title = ""; G.ui.show_friends(G.ui.show_pause); await wait(0.6)
func s_kdog() -> void: fresh(); G.cat.met = true; at(12, 46, 0); _cat_at(8.6, 38); G.dog.mode = "x"; G.dog.position = G.world.at(8, 38); G.cat.act = "buddy"; G.cat.how = "sit"; G.cat.t = 40.0; await wait(3.0); await _cat_cam(Vector3(-0.2, 0.6, -2.0))
func s_kpounce() -> void: fresh(); G.cat.met = true; at(12, 46, 0); _cat_at(8, 38); G.cat.act = "hunt"; G.cat.goal = G.world.at(8, 36.9); G.cat.t = 9.0; await wait(0.5); await _cat_cam(Vector3(-1.6, 0.5, -0.8))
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
func s_costword2() -> void: await s_costword([5, 6, 7, 8, 9, 10])
func s_costword(which := [-1, 0, 1, 2, 3, 4]) -> void: # every word on and off in turn, same view; how much longer does a frame take here (no graphics card)?
	await s_skate(); get_viewport().disable_3d = false; get_tree().paused = true; var o := []
	for k: int in which:
		var sum := [0.0, 0.0]
		for r in 2: for on in 2:
			G.cfg.words = Words.ALL if on else (0 if k < 0 else Words.ALL & ~(1 << k)); G.words.apply(); await frames(1); var t0 := Time.get_ticks_usec(); await frames(2); RenderingServer.force_sync(); sum[on] += (Time.get_ticks_usec() - t0) / 4000.0
		o.append("%s %.0f>%.0f" % ["all twelve" if k < 0 else Words.LIST[k][0], sum[0], sum[1]])
	print("    shot costword ms: ", ", ".join(o)); G.cfg.words = Words.ALL; get_tree().paused = false
func s_fcost() -> void: # how long a whole frame takes here, at three places (to compare two versions of the game)
	var o := []
	for q: Array in [["pond", -30.0, 4.0, 0.6, -0.35], ["green", 3.0, 13.0, 0.2, -0.15], ["pines", 12.0, 30.0, 2.6, -0.1], ["lane", 21.5, 36.0, -PI / 2, -0.08]]:
		play(); at(q[1], q[2], q[3], q[4]); G.main.photo = true; await wait(0.6); get_viewport().disable_3d = false; get_tree().paused = true; await frames(3)
		var ms := []; for i in 10: var t0 := Time.get_ticks_usec(); await frames(1); RenderingServer.force_sync(); ms.append((Time.get_ticks_usec() - t0) / 1000.0)
		ms.sort(); o.append("%s %.0f" % [q[0], ms[4]]); print("    shot fcost ", o.back()); get_tree().paused = false
	print("    shot fcost ms a frame: ", ", ".join(o))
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
# ---- 3.3
func _meet(n: String, i: int, q := Vector2(3.0, 9.0), tod := 0.06) -> Npc: # one friend at a spot on the green, about to tell chapter i
	for k: Kid in G.ui.bubbles.keys(): G.ui.bubbles[k].t = 0.0
	G.friends.reset(); G.friends.recall = {}; await _day(6, "soft", tod); var x := G.friends.npc(n); G.friends.st[n] = {"i": i, "s": "open", "day": 4, "v": 47}
	x.act = "idle"; x.act_t = 99.0; x.mode = "free"; x.position = G.world.at(q.x, q.y); x.goal = x.position; at(q.x + 0.3, q.y + 1.9, 0.12, -0.10); G.dog.position = G.world.at(q.x + 2.0, q.y + 1.0); await wait(0.9); return x
func _go_on(x: Npc, k := 0) -> void: G.friends.talk(x); for i in k: G.friends.next()
func s_ptalk() -> void: var x := await _meet("Pip", 3); await _go_on(x, 2); await wait(0.7)
func s_pdots() -> void: var x := await _meet("Otis", 0, Vector2(-4, 8)); at(x.position.x - 1.0, x.position.z + 4.5, -0.2); G.friends.st.Bram.s = "open"; await wait(0.8)
func s_pchoice() -> void: G.friends.reset(); var x := await _meet("Juniper", 2); await _go_on(x); G.main.using_pad = false; await wait(0.8)
func s_pchoicep() -> void: G.friends.reset(); var x := await _meet("Juniper", 2); G.main.using_pad = true; await _go_on(x); await wait(0.8)
func s_pmem() -> void: var x := await _meet("Wren", 0); G.friends.st.Wren.s = "rest"; G.friends.remember({"by": {"Wren": 4.0}}); await wait(0.2); x.hello = 0.0; await wait(1.0)
func s_pride() -> void:
	G.friends.reset(); await _day(6, "clear", 0.06); G.friends.st.Pip = {"i": 4, "s": "want", "day": 5, "v": 0}; var x := G.friends.npc("Pip"); at(4.0, -52.0, PI); x.position = G.world.at(5.5, -53.0); await wait(0.4); G.main.sled.mount(G.player); await wait(3.0)
func s_pride2() -> void: await s_pride(); G.main.state = "x"; var q := G.main.sled.position; G.cam.global_transform = Transform3D(Basis(), q + Basis(Vector3.UP, G.main.sled.yaw) * Vector3(3.0, 1.5, -2.2)).looking_at(q + Vector3.UP * 0.7); await frames(2)
func s_psky() -> void:
	G.friends.reset(); await _day(6, "soft", 0.64); G.cfg.time = 3; G.friends.st.Otis = {"i": 2, "s": "want", "day": 5, "v": 0}; var x := G.friends.npc("Otis"); var q := Friends.SKY_SPOT; x.position = G.world.at(q.x, q.y); G.friends.plan(x); at(q.x + 1.7, q.y + 0.4, 0.2, -0.35); await wait(0.8); G.player.lie_down(); await wait(3.4)
func s_ppine() -> void:
	G.friends.reset(); await _day(6, "clear", 0.10); G.friends.st.Wren = {"i": 4, "s": "want", "day": 5, "v": 0}; var x := G.friends.npc("Wren"); var q := Friends.PINE_SPOT; x.position = G.world.at(q.x, q.y); G.friends.plan(x); at(q.x - 2.2, q.y - 1.6, -2.4, -0.10); await wait(3.2)
func s_pfire() -> void:
	G.friends.reset(); await _day(6, "thick", 0.30); G.friends.st.Bram = {"i": 2, "s": "want", "day": 5, "v": 0}; var x := G.friends.npc("Bram"); var s := G.world.seats; x.seat = 4; x.act = "fire"; x.goal = s[4]; x.act_t = 99.0; x.position = s[4] * 1.1; at(s[5].x, s[5].z, 0); await wait(1.0); G.player.sit_at(s[5], -s[5]); G.player.mug = 50.0; await wait(3.0)
func s_pfriends() -> void: await _day(6, "soft", 0.06); G.friends.st = {"Pip": {"i": 4, "s": "want", "day": 5, "v": 0}, "Bram": {"i": 4, "s": "end", "day": 5, "v": 0}, "Wren": {"i": 3, "s": "rest", "day": 5, "v": 0}, "Otis": {"i": 2, "s": "want", "day": 5, "v": 0}, "Juniper": {"i": 0, "s": "rest", "day": 0, "v": 0}}; G.ui.refresh_list(); G.main.pause(); G.ui.show_friends(G.ui.show_pause); await wait(0.6)
func s_plist() -> void: await s_pfriends(); G.main.resume(); G.main.state = "play"; at(5.5, 7.0, 0.65); await wait(0.8); print("list ", G.ui.list_p.size, G.ui.list_p.get_combined_minimum_size(), G.ui.list_box.size, G.ui.list_box.get_combined_minimum_size()); for c: Control in G.ui.list_box.get_children(): print("  ", c.position, c.size, c.get_combined_minimum_size())
func s_pdiary() -> void: await s_pfriends(); G.days.log.heard = ["Pip told me a secret. I'm not writing it down here.", "Had cocoa with Bram. It came out right, and nobody knows why."]; G.main.using_pad = true; G.ui.show_diary(G.ui.show_pause); await wait(0.6)
func s_psnowman() -> void: G.friends.reset(); await _day(6, "clear", 0.95); G.friends.choice = "told"; G.friends._gift_snowman(); var q: Builds.Pile = G.builds.piles[-1]; at(q.position.x, q.position.z + 9.0, 0); await wait(0.3); G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), q.position + G.fwd(q.rotation.y + 0.5) * 5.0 + Vector3.UP * 2.2).looking_at(q.position + Vector3.UP * 0.8); await frames(2)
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
	for n in names: print("[", n, "]"); await _find("t_" + n)
	# what was made and never put anywhere, nor thrown away: the engine falls over it when the game is closed (only a Godot with its tools can count them)
	for i in 20: if not MK._jobs.is_empty(): await frames(3)
	await frames(3); var lost := []; var casts: Array = []; for l: Array in G.builds._casts.values(): casts.append_array(l)      # the moulds for snowmen wait out of sight, and are thrown away at the end
	for id: int in Node.get_orphan_node_ids(): var n := instance_from_id(id) as Node; if n and n.get_parent() == null and not n.is_queued_for_deletion() and not n is Store and not n in casts: lost.append("%s %s, %d in it: %s" % [n, n.get_aabb().size if n is VisualInstance3D else "", n.get_child_count(true), n.find_children("*", "", true, false).slice(0, 3).map(func(q: Node) -> String: return "%s %s" % [q.get_class(), q.get_aabb().size if q is VisualInstance3D else ""])])
	if not lost.is_empty(): ok(false, "%d things were made and forgotten: %s" % [lost.size(), lost.slice(0, 6)])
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
	var s := G.world.seats[6]; for k in G.main.npcs: k.mode = "free"; k.act = "stroll"; k.act_t = 60; k.seat = -1; k.goal = Vector3(-14, 0, 16); k.position = G.world.at(-14, 16)      # out of earshot, or the key would be for whoever has news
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
	var n := G.main.npcs[3]; n.act = "idle"; n.act_t = 99; n.position = G.world.at(2.4, 12); at(2.4, 17, 0.0); p.ammo = 3; await sim(0.1); n.goal = n.position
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
	G.cfg.difficulty = lv; G.cfg.game = 0; play(); var r := await _match(); print("    level %d: rounds %s, bonks %s in %.0f s; you: %d landed of %d thrown; farthest drift %.1f m" % [lv, r.wins, r.sum, r.t, G.fight.mine, int(G.player.tally.get("thrown", 0)), r.far])
	ok(G.fight.state == "end", "a match reaches an ending"); ok(r.wins.max() == Fight.FIRST or G.fight.round_n == 3, "two rounds win it, or the third settles it %s" % [r.wins]); ok(r.sum[0] + r.sum[1] >= 8, "snow was thrown"); ok(r.far < 26.0, "nobody wanders off"); ok(G.main.is_done("fight"), "fight counts"); ok(r.t < 240.0, "and it is short enough to want another (%.0f s)" % r.t)
	ok(G.fight.prizes.size() == 3 and G.fight.prizes[0][0] == G.player, "three prizes, yours first: %s" % [G.fight.prizes.map(func(q: Array) -> String: return "%s, %s (%s)" % [q[0].kname, q[1], q[2]])])
	var old := G.fight.rounds; G.fight.again(); ok(G.fight.state == "count" and G.fight.rounds == old + 1 and G.fight.wins == [0, 0] and G.player.tally.is_empty(), "again! one call, and everything starts from nothing"); G.fight.leave(); await sim(0.3); ok(G.fight.state == "off" and not G.player.in_fight, "everyone goes back to playing")

## A whole match, with a so-so human at every controller: pops up, throws every couple of seconds, misses a bit, sometimes gets the golden
## moment, sometimes catches one, sometimes runs for what lands in the middle. Skill 0 to 1.
func _match(skill := 0.5, limit := 420.0) -> Dictionary:
	var f := G.fight; f.begin(); var t := 0.0; var far := 0.0; var cd := {}; var tried := {}; var lead := 0; var flips := 0; var margins: Array[int] = []; var was := "count"; var lens: Array[float] = []; var t0 := 0.0
	for p in G.players: cd[p] = randf()
	while f.state in ["count", "play", "rest"] and t < limit:
		await get_tree().physics_frame; t += 1 / 60.0
		if f.state != was:
			if was == "play" and f.kind != "waves": margins.append(absi(f.score[0] - f.score[1])); lens.append(t - t0)
			if f.state == "play": t0 = t; lead = 0
			was = f.state
		if f.waves and f.waves.n != lead: lead = f.waves.n; if args.has("--tell"): print("      %.0f s: wave %d, %d mugs, %s" % [t, f.waves.n, f.waves.mugs, G.players.map(func(q: Player) -> int: return q.bonks)])
		if f.state != "play":
			for p in G.players: p.wish = Vector3.ZERO
			continue
		var now := signi(f.score[0] - f.score[1]) if f.kind != "waves" else 0; if now != 0 and now != lead: flips += 1 if lead != 0 else 0; lead = now
		for n in G.main.npcs: if n.in_fight: far = maxf(far, Vector2(n.position.x - World.ARENA.x, n.position.z).length())
		for p in G.players: _human(p, cd, tried, skill)
	if f.kind != "waves" and was == "play": margins.append(absi(f.score[0] - f.score[1])); lens.append(t - t0)
	return {"wins": f.wins.duplicate(), "sum": f.sum.duplicate(), "t": t, "far": far, "flips": flips, "margins": margins, "lens": lens}
func _human(p: Player, cd: Dictionary, tried: Dictionary, skill: float) -> void:
	cd[p] -= 1 / 60.0; p.wish = Vector3.ZERO; p.run = false; p.face = NAN; var f := G.fight; var soon := G.balls.coming(p); if soon < 0.75 and not tried.has([p, "s"]): tried[[p, "s"]] = true; p.note("coming")
	if soon == INF: tried.erase([p, "s"])
	if not p.in_fight: return
	for b in G.balls.live:
		if b.team < 0 or b.team == p.team or tried.has(b) or b.who == p: continue
		if G.flat(p.position - b.p).length() < maxf(3.0, G.flat(b.v).length() * 0.24): tried[b] = true; if randf() < 0.10 + 0.35 * skill: p.cam_yaw = G.yaw_of(-b.v); p.yaw = p.cam_yaw; p.reach_out(Player.CATCH[G.cfg.difficulty])
	if not p.can_act(): return
	if not f.drop.is_empty() and f.drop.t > 1.2 and p.special == "" and G.flat(f.drop.p - p.position).length() < 13.0 and hash(f.drop.t0 if f.drop.has("t0") else f.drop.p) % 3 != 0: p.wish = G.flat(f.drop.p - p.position).normalized(); p.run = true; return
	var home := (f.waves.post(p.seat) if f.waves else G.world.at(World.ARENA.x + (11.6 if p.team else -11.6), World.ARENA.y - 1.8 + p.seat * 2.2)); if G.flat(home - p.position).length() > 1.4: p.wish = G.flat(home - p.position).normalized(); p.run = true
	if p.pack_t >= 0.0: return
	if p.ammo == 0: p.start_pack(); return
	if cd[p] > 0.0 or p._reach > 0.0: return
	var aim := Vector3.ZERO; var going := Vector3.ZERO
	if f.waves:
		var h := f.waves.nearest_to(p.position)
		if h == null or h.position.distance_to(p.position) > 17.0: return
		aim = h.middle(); going = h.going
	elif f.kind == "guard" and randf() < 0.55: aim = f.men[1 - p.team].position + Vector3.UP * 1.4 if f.men[1 - p.team] else Vector3.ZERO
	if aim == Vector3.ZERO:
		var o := f.pick_foe(p)
		if o == null: return
		aim = o.chest(); going = G.flat(o.vel)
	var wild := lerpf(0.75, 0.30, skill); var gold := randf() < 0.15 + 0.4 * skill; var sp := 22.0 if gold else 18.0; cd[p] = (0.42 if p.blizzard > 0.0 else randf_range(1.5, 2.7)); p.yaw = G.yaw_of(aim - p.position); p.cam_yaw = p.yaw; aim += going * (aim - p.position).length() / sp * 0.5
	var v := Balls.solve(p.hand(), aim + Vector3(randfn(0, wild), randfn(0, wild * 0.5), randfn(0, wild)), sp); if v != Vector3.ZERO: G.turn(p, func() -> void: p.throw_at(p._assist(v), gold); if gold: p.note("gold"))
## Not part of the suite: many matches in a row, to see how close they are. --n=20 --game=0 --lv=1 --crew=1 --skill=0.5 --loose --apart
func t_many() -> void:
	var o := {"n": 6, "game": 0, "lv": 1, "crew": 1, "skill": 0.5}; for a in args: for k: String in o: if a.begins_with("--%s=" % k): o[k] = float(a.get_slice("=", 1)) if k == "skill" else int(a.get_slice("=", 1))
	fresh(); G.cfg.close = not args.has("--loose"); G.cfg.rivals = args.has("--apart"); G.cfg.game = o.game; G.cfg.difficulty = o.lv; if o.crew > 1: await crew(o.crew)
	for i in o.n:
		var r := await _match(o.skill, 1500.0 if o.game != 2 else 900.0); var you := {}; for k: String in ["bonk", "gold", "catch", "blizzard", "find", "dodge", "ow", "thrown", "chip", "save", "coming"]: you[k] = int(G.player.tally.get(k, 0))
		print("MATCH %s" % JSON.stringify({"game": o.game, "lv": o.lv, "crew": o.crew, "skill": o.skill, "close": G.cfg.close, "wins": r.wins, "sum": r.sum, "t": snappedf(r.t, 0.1), "flips": r.flips, "margins": r.margins, "lens": r.lens.map(func(x: float) -> float: return snappedf(x, 0.1)), "you": you, "wave": G.fight.waves.n if G.fight.waves else 0, "npc": G.fight.warm_team.filter(func(k: Kid) -> bool: return k is Npc).map(func(k: Kid) -> int: return int(k.tally.get("bonk", 0)))})); G.fight.leave(); await sim(0.2)
	ok(true, "played")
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
const KID_CLIPS := "idle idle_cold idle_look idle_kick walk run sneak crouch skate push pack windup aim throw hit plop duck jump land sit sip hold sled sled_whee angel wave cheer point laugh reach reach_up lap lap_r"
const DOG_CLIPS := "idle trot gallop sit dig hop petted shake bark beg"
const CAT_CLIPS := "idle walk trot run sit loaf nap groom stretch rub petted knead stalk flick leap"
func t_moves() -> void: # the Blender data itself
	for q: Array in [["kid", Moves.kid, KID_CLIPS, Moves.KID], ["dog", Moves.dog, DOG_CLIPS, Moves.DOG], ["cat", Moves.cat, CAT_CLIPS, Moves.CAT]]:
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
		if G.world.on_pond(q.x, q.z) or not G.world.touch(q + Vector3.UP * 0.3, 0.4).is_empty(): continue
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
	var m := G.main; m.to_title(); await frames(3); m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; var p := G.player; G.cfg.met = true; await sim(0.3)
	# title, settings, wardrobe
	await press(JOY_BUTTON_DPAD_DOWN); ok(m.using_pad and _lit() == "Go outside", "the first press lights up a button (%s)" % _lit())
	for i in 4: await press(JOY_BUTTON_DPAD_DOWN)
	await press(JOY_BUTTON_A); ok(G.ui._menu_name == "settings" and _lit() == "slider", "A opens Settings"); var vol: float = G.cfg.music; await press(JOY_BUTTON_DPAD_LEFT); ok(G.cfg.music < vol, "left turns the music down"); await press(JOY_BUTTON_DPAD_RIGHT)
	await press(JOY_BUTTON_B); ok(G.ui._menu_name == "title", "B goes back")
	_ja(JOY_AXIS_LEFT_Y, 1.0); await frames(3); _ja(JOY_AXIS_LEFT_Y, 0.0); await frames(3); ok(_lit() == "Play together", "the stick moves through menus too (%s)" % _lit())
	G.ui.show_wardrobe(); await frames(4); for i in 4: await press(JOY_BUTTON_DPAD_UP)      # hair, skin, hat, scarf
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
	for q: Array in [["title", G.ui.show_title], ["pause", G.ui.show_pause], ["fight", G.ui.show_fight.bind(G.ui.show_title)], ["controls", G.ui.show_controls.bind(G.ui.show_title)], ["settings", G.ui.show_settings.bind(G.ui.show_title)], ["wardrobe", G.ui.show_wardrobe], ["bed", G.ui.show_bed.bind(G.ui.show_title)], ["diary", G.ui.show_diary.bind(G.ui.show_title)], ["friends", G.ui.show_friends.bind(G.ui.show_title)], ["names", G.ui.show_names.bind(G.ui.show_title)], ["words", G.ui.show_words.bind(G.ui.show_title)]]:
		G.cat.met = true; G.cat.trust = 2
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
	var c := d.door(); at(c.x, c.z, 0); await sim(0.3); var o := m.options(); ok(o.size() > 5 and o[1] == "Go inside" and o[4] == "Go to bed", "the door offers a bed"); o[5].call(); await frames(3); ok(G.ui._menu_name == "bed" and "Cocoa" not in _texts() and "Sip cocoa by the fire" in _texts(), "bedtime shows the day so far")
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
		var g := Vector3(d.gift_at.x, 0, d.gift_at.y); if d.gift_at == Vector2.INF or w.on_pond(g.x, g.z) or g.distance_to(Vector3(World.HOME.x, 0, World.HOME.y)) > 58.0 or g.length() < 5.0: bad.append([d.gift, d.gift_at])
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
	_cat_at(8, 40); at(8, 44, 0); await sim(9.0); G.cat.do_pet(); ok(d.done("cat"), "the cat comes to you (%s)" % G.cat.act); G.cat.restore({})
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
	ok(d.done("skate") and d.done("glide"), "a long, long skate"); var rest := d.today.filter(func(k: String) -> bool: return not d.done(k)); rest.sort(); ok(rest == ["angel", "catch", "cocoa", "cook", "dog", "down", "family", "fight", "fish", "flies", "fly", "lane", "leaves", "mugs", "nest", "paddle", "photo", "ride", "sled", "snowman", "supper", "uni"], "all but those with tests of their own %s" % [rest])
func t_dayspad() -> void: # to bed and through the diary with nothing but a controller
	fresh(); var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; m.using_pad = true; G.cfg.met = true; m.start_play(); var c := G.days.door(); at(c.x, c.z, 0); G.dog.position = G.world.at(0, 8); await sim(0.4)
	await press(JOY_BUTTON_Y); ok(G.ui._menu_name == "bed" and _lit() == "Sleep until morning", "Y at the door opens bedtime"); await press(JOY_BUTTON_B); ok(m.state == "play", "B: not yet"); await sim(0.3); await press(JOY_BUTTON_Y); await press(JOY_BUTTON_A); await press(JOY_BUTTON_A); await press(JOY_BUTTON_START); await sim(6.5); ok(m.state == "play" and G.days.n == 2, "A sleeps, once (day %d)" % G.days.n)
	await press(JOY_BUTTON_START); await press(JOY_BUTTON_DPAD_DOWN); await press(JOY_BUTTON_A); ok(G.ui._menu_name == "diary", "the diary opens from the pause menu (%s)" % _lit()); await press(JOY_BUTTON_DPAD_UP); ok(_lit() == "Friends", "up: Friends"); await press(JOY_BUTTON_DPAD_UP); await press(JOY_BUTTON_A); ok("Day 1" in _texts() and _lit() == "Later", "an earlier page (%s)" % _lit()); await press(JOY_BUTTON_A); ok("Day 2" in _texts(), "and back"); await press(JOY_BUTTON_B); ok(G.ui._menu_name == "pause", "B closes it"); await press(JOY_BUTTON_B)
	# the save knows what day it is
	var d := G.days; m.task("snowman"); var was := d.dump().duplicate(true); m.save_game(); m._load(); d.n = 9; d.today = []; d.book = []; d.got = {}; d.sow = 1; d.restore(m._saved_day); ok(d.n == 2 and d.today == was.today and d.book.size() == 1 and d.sow == was.sow and d.got == was.got and d.gift == was.gift and d.gift_at == was.gift_at and d.left == was.left, "the save remembers the day"); ok(absf(G.world.tod - was.tod) < 0.001, "and the hour")
	var f := FileAccess.open("user://probe_test.cfg", FileAccess.WRITE); f.store_string("[settings]\ncoat=1\ntime=3\n[day]\ndone={\"dog\": 1}\nfinale=true\n"); f.close(); d.n = 1; m._load(); d.gift_at = Vector2.INF; m.save_game(); d.gift_at = Vector2.ZERO; var o2 := ConfigFile.new(); o2.load(m.save_path); ok(o2.get_value("day", "days").gift_at == Vector2.INF, "even a surprise without a place"); f = FileAccess.open("user://probe_test.cfg", FileAccess.WRITE); f.store_string("[settings]\ntime=3\n[day]\nfinale=true\n"); f.close(); m._load()
	ok(G.cfg.time == 0 and m._saved_day.tod == 0.64, "a finished 3.1 game is freed from its endless night"); G.cfg.time = 0; m.bot = true; m.drive = false; DirAccess.remove_absolute("user://probe_test.cfg")
# ---- 3.3: friends
func _by(x: Npc, far := 1.3) -> void: # stand by somebody and look at them
	var out := G.flat(x.position).normalized() * far if x.mode == "sit" else Vector3(0, 0, far); var q := G.world.push_out(x.position + out, 0.3); at(q.x, q.z, G.yaw_of(x.position - q)); G.player.reset_physics_interpolation(); await sim(0.1); await frames(2)
## Talk to somebody the way a player does, through the prompt, and return every line they said.
func _hear(n: String, stand := true) -> Array:
	var x := G.friends.npc(n); var said := []; if stand: await _by(x)
	var o: Array = G.main.options(); if o.size() < 3 or o[1] != "Talk to " + n: return ["NO PROMPT: %s (%s, %s at %s, you at %s)" % [o.slice(1, 2), n, x.act, x.position, G.player.position]]
	o[2].call(); return await _listen()
func _listen() -> Array:
	var said := []; var f := G.friends
	for i in 12:
		if f.who == null: break
		said.append(f.lines[f.k]); if f.asking or not f.more(): break
		await sim(0.5); await frames(2); var o: Array = G.main.options(); if o.size() > 2 and o[1] == "Go on": o[2].call()
		else: said.append("STUCK at %s" % [o.slice(0, 2)]); break
	return said
func _said(a: Array, n: String, i: int, key := "say") -> bool: var w: Array = Friends.STORY[n][i][key]; return a == w
func _tomorrow() -> void: G.friends.stop(); G.days.turn(); G.main._morning(); await sim(0.2)
func _till(n: String, i: int) -> void: # days go by until this friend has chapter i to tell
	for d in 12:
		if G.friends.st[n].s == "open" and G.friends.heard(n) == i: return
		await _tomorrow()
func t_talk() -> void: # walk up, talk, walk off
	fresh(); var m := G.main; var f := G.friends; var p := G.player; ok(f.ready(f.npc("Pip")) and f.ready(f.npc("Bram")) and not f.ready(f.npc("Wren")), "on the first day two of them have something to tell"); await sim(0.4); await frames(3)
	ok(G.ui.signs.size() >= 2, "with three dots over their heads"); var pip := f.npc("Pip"); pip.act = "stroll"; pip.goal = Vector3(20, 0, 30); pip.act_t = 60.0; pip.position = G.world.at(5, 28); await _by(pip); var was := pip.position; await sim(1.0)
	ok(pip.position.distance_to(was) < 0.4, "Pip stops when you walk up (%.2f m)" % pip.position.distance_to(was)); ok(absf(wrapf(pip.yaw - G.yaw_of(p.position - pip.position), -PI, PI)) < 0.3, "and turns to you"); var o: Array = m.options(); ok(o[1] == "Talk to Pip", "the prompt says %s" % [o.slice(0, 2)])
	o[2].call(); ok(f.who == pip and G.ui.bubbles.has(pip), "Pip talks"); ok(f.st.Pip.i == 0, "one line in, nothing is settled"); at(5, 40, 0); await sim(0.3); await frames(3); ok(f.who == null and f.st.Pip.s == "open" and f.st.Pip.i == 0, "walk off, and the story waits")
	var a := await _hear("Pip"); ok(_said(a, "Pip", 0), "come back, and it is told from the start (%d lines)" % a.size()); ok(f.st.Pip.i == 1 and f.wants("Pip") == "sled" and "Sled down Big Hill, then tell Pip" in _list(), "the favour is on your list"); ok(G.days.log.get("heard", []).size() == 1 and "Pip asked" in G.days.story()[0], "and in the diary")
	await sim(8.0); await frames(3); ok(f.who == null, "the talk ends by itself"); a = await _hear("Pip"); ok(a.size() == 1 and "Big Hill" in a[0], "ask again: a reminder (%s)" % [a])
	var seen := {}; for i in 9: f.stop(); await sim(0.1); a = await _hear("Pip"); seen[a[0]] = 1
	ok(seen.size() == 9, "then small talk that does not repeat itself (%d of 9)" % seen.size()); f.stop()
	# whoever is throwing at you, or gets hit, is not in the mood
	await _hear("Bram"); f.npc("Bram").bonk(Vector3.FORWARD); await sim(0.1); await frames(2); ok(f.who == null and f.close_by() == null, "a snowball ends a talk"); f.npc("Bram").rascal = 0.0; await sim(1.0)
	await _hear("Bram"); G.fight.begin(); await sim(0.2); await frames(2); ok(f.who == null and G.ui.signs.values().all(func(c: Control) -> bool: return not c.visible), "and so does the bell; no dots in a fight"); G.fight.leave()
func t_stories() -> void: # all five, start to end, by doing what they ask for
	fresh(); var m := G.main; var f := G.friends; var p := G.player; var w := G.world; var d := G.days
	var a := await _hear("Pip"); ok(_said(a, "Pip", 0), "Pip 1"); p.position = w.at(4.0, -52.0); m.sled.mount(p); ok(m.sled.guest == null, "Pip does not get on yet"); await sim(9.0); if m.sled.rider: m.sled.dismount()
	ok(f.st.Pip.s == "open" and f.st.Pip.v > 20, "back from Big Hill (%d km/h)" % f.st.Pip.v); f.npc("Pip").position = w.at(5, 28); f.npc("Pip").act = "idle"; a = await _hear("Pip"); ok(_said(a, "Pip", 1) and G.ui.bubbles.size() > 0, "Pip 2: hears all about it"); ok(f.st.Pip.s == "rest", "the next bit is for another day")
	await _till("Pip", 2); a = await _hear("Pip"); ok(_said(a, "Pip", 2), "Pip 3, day %d" % d.n); await _till("Pip", 3); a = await _hear("Pip"); ok(_said(a, "Pip", 3) and f.wants("Pip") == "ride", "Pip 4, day %d" % d.n); f.stop()
	var pip := f.npc("Pip"); at(8, 42, 0); pip.position = w.at(-12, 5); await sim(6.0); at(4.0, -51.0, PI); await sim(12.0); ok(pip.position.distance_to(m.sled.position) < 4.5 and f.posted(pip), "Pip waits by the sled (%.1f m)" % pip.position.distance_to(m.sled.position))
	m.sled.mount(p); ok(m.sled.guest == pip, "Pip gets on"); var gap := [9.0, 0.0]; await sim(9.0, func() -> void: if m.sled.guest: var g := pip.position.distance_to(p.position); gap[0] = minf(gap[0], g); gap[1] = maxf(gap[1], g)); if m.sled.rider: m.sled.dismount()
	ok(gap[0] > 0.4 and gap[1] < 0.7, "and stays right behind you (%.2f to %.2f m)" % gap); ok(pip.mode == "free" and pip.position.y < 3.0 and f.who == pip, "down at the bottom, Pip is off and talking"); a = await _listen(); ok(_said(a, "Pip", 4) and f.finished("Pip"), "Pip 5: the end, day %d" % d.n)
	# Bram
	await _till("Bram", 0); a = await _hear("Bram"); ok(_said(a, "Bram", 0), "Bram 1, day %d" % d.n); await _till("Bram", 1); a = await _hear("Bram"); ok(_said(a, "Bram", 1) and f.wants("Bram") == "mug", "Bram 2, day %d" % d.n); f.stop(); var bram := f.npc("Bram"); at(0, 9, 0); await sim(14.0); ok(bram.mode == "sit" and f.posted(bram), "Bram keeps a log warm (%s, %s)" % [bram.act, bram.mode])
	var free := range(w.seats.size()).filter(func(i: int) -> bool: return not m.npcs.any(func(x: Npc) -> bool: return x.act in ["fire", "post"] and x.seat == i)); var s := w.seats[free[0]]; p.sit_at(s, -s); await sim(3.0); ok(f.st.Bram.i == 2, "no mug, no opinion"); p.mug = 60.0; await sim(1.0); await frames(2); ok(f.who == bram, "with a mug it comes by itself"); a = await _listen(); ok(_said(a, "Bram", 2), "Bram 3"); f.stop()
	await _till("Bram", 3); a = await _hear("Bram"); ok(_said(a, "Bram", 3) and f.finished("Bram"), "Bram 4: the end, day %d" % d.n); f.stop(); bram.act = "fire"; bram.seat = free[0]; bram.goal = s; bram.act_t = 60.0; at(0, 6, 0); await sim(9.0); s = w.seats[free[1]]; p.stand_up(); p.mug = 0.0; p.sit_at(s, -s); await sim(3.5); ok(p.mug > 60.0, "from now on Bram pours (%s)" % bram.mode); p.stand_up()
	# Wren
	await _till("Wren", 0); a = await _hear("Wren"); ok(_said(a, "Wren", 0), "Wren 1, day %d" % d.n); f.stop(); var b := w.bell.position; at(b.x - 5.0, b.z, 0); p.ammo = 3; await sim(0.2); p.throw_at(Balls.solve(p.hand(), b + Vector3.DOWN * 0.24, 15.0)); await sim(1.0); ok(f.st.Wren.s == "open", "the bell rings"); a = await _hear("Wren"); ok(_said(a, "Wren", 1), "Wren 2"); f.stop()
	await _till("Wren", 2); a = await _hear("Wren"); ok(_said(a, "Wren", 2), "Wren 3, day %d" % d.n); await _till("Wren", 3); a = await _hear("Wren"); ok(_said(a, "Wren", 3) and f.wants("Wren") == "watch", "Wren 4, day %d" % d.n); f.stop()
	var wren := f.npc("Wren"); at(-14, 24, 0); await sim(20.0); ok(f.posted(wren), "Wren waits by the big pine"); at(6.4, -5.0, G.yaw_of(b - w.at(6.4, -5.0))); var rung := [0, 0.0]
	for i in 900: await sim(1.0 / 60.0); rung[1] += 1.0 / 60.0; if f.who == wren: break
	ok(f.who == wren and w.bell_swing > 0.0, "and rings the bell, third time (%.1f s)" % rung[1]); a = await _listen(); ok(_said(a, "Wren", 4) and f.finished("Wren"), "Wren 5: the end, day %d" % d.n); f.stop()
	# Otis
	await _till("Otis", 0); a = await _hear("Otis"); ok(_said(a, "Otis", 0), "Otis 1, day %d" % d.n); await _till("Otis", 1); a = await _hear("Otis"); ok(_said(a, "Otis", 1) and f.wants("Otis") == "sky", "Otis 2, day %d" % d.n); f.stop(); var otis := f.npc("Otis"); w.set_time(0.2); await sim(3.0); ok(otis.act != "post" or otis.seat >= 0, "by day Otis has other plans")
	w.set_time(0.64); at(20, 5, 0); otis.act_t = 0.1; await sim(25.0); ok(otis.mode == "angel", "after dark Otis lies in the snow (%s %s)" % [otis.act, otis.position]); at(otis.position.x + 1.8, otis.position.z, 0); await sim(0.3); p.lie_down(); await sim(2.6); await frames(2); ok(f.who == otis, "lie down too, and Otis tells you"); a = await _listen(); ok(_said(a, "Otis", 2), "Otis 3"); f.stop(); p.get_up()
	await _till("Otis", 3); a = await _hear("Otis"); ok(_said(a, "Otis", 3) and f.finished("Otis"), "Otis 4: the end, day %d" % d.n)
	# Juniper, both ways
	var kept := f.dump().duplicate(true)
	for way: String in ["told", "kept"]:
		if way == "kept": f.restore(kept.duplicate(true)); f.st.Juniper = {"i": 0, "s": "rest", "day": 0, "v": 0}; f.choice = ""
		await _till("Juniper", 0); a = await _hear("Juniper"); ok(_said(a, "Juniper", 0), "Juniper 1, day %d" % d.n); await _till("Juniper", 1); a = await _hear("Juniper"); ok(_said(a, "Juniper", 1) and f.wants("Juniper") == "ask", "Juniper 2, day %d" % d.n); f.stop(); a = await _hear("Otis"); ok(a == Friends.ASKED, "Otis knows something"); f.stop()
		a = await _hear("Juniper"); ok(f.asking, "Juniper asks"); await sim(0.4); await frames(2); var o: Array = m.options(); ok(o.size() == 6 and o[1] == "\"It was Otis.\"" and o[4] == "\"I can't say.\"", "two answers"); await sim(12.0); await frames(2); ok(f.asking and G.ui.bubbles.has(f.who), "and all the time in the world"); o[2 if way == "told" else 5].call(); a = await _listen(); ok(_said(a, "Juniper", 2, way) and f.choice == way, "Juniper 3, %s" % way)
		var men := G.builds.piles.size(); await _tomorrow(); ok(G.builds.piles.size() >= mini(men + 1, 12) and f.st.Juniper.s == "open", "next morning there is a new snowman"); var q: Builds.Pile = G.builds.piles[-1] if d.gift != "snowman" else G.builds.piles[-2]; var near := G.flat(q.position - (Vector3(-16.5, 0, 9.5) if way == "told" else Vector3.ZERO)).length(); ok(near < 9.5, "%s (%.1f m)" % ["by Otis's door" if way == "told" else "by the fire", near]); a = await _hear("Juniper"); ok(_said(a, "Juniper", 3, way) and f.finished("Juniper"), "Juniper 4: the end, day %d" % d.n); f.stop()
func t_memory() -> void: # what they say about yesterday is what you did yesterday
	fresh(); var f := G.friends; var d := G.days
	var cases := {"me": {"by": {"Wren": 4.0}}, "me1": {"by": {"Wren": 1.0}}, "won": {"fight": [12, 7]}, "lost": {"fight": [3, 12]}, "sled": {"sled": 15.0}, "skate": {"skated": 420.0}, "snowman": {"snowmen": 1.0}, "trinket": {"trinket": "a blue glass marble"}, "with": {"near": {"Bram": 200.0, "Pip": 12.0}}, "gift:heap": {"gift": "heap"}, "gift:tracks": {"gift": "tracks"}, "pets": {"pets": 3.0}, "ding": {"did": {"ding": 1}}, "mittens": {"did": {"mittens": 1}}}
	for k: String in cases:
		f.last = {}; f.remember(cases[k]); var hit := f.recall.values().filter(func(s: String) -> bool: return Friends.MEM.values().any(func(m: Dictionary) -> bool: return m.has(k) and (m[k] as Array).any(func(l: String) -> bool: return s.to_lower().begins_with(l.split("{x}")[0].to_lower()) and l.split("{x}")[-1].to_lower() == s.substr(maxi(0, s.length() - l.split("{x}")[-1].length())).to_lower())))
		ok(hit.size() == f.recall.size() and hit.size() >= 1, "%s: %s" % [k, f.recall])
	f.remember({}); ok(f.recall.is_empty(), "a day without anything: nobody makes anything up"); f.remember({"near": {"Pip": 20.0}, "walked": 200.0, "sled": 3.0, "did": {"trees": 2}}); ok(f.recall.is_empty(), "nor out of next to nothing")
	# through a real day: bonk Wren three times, sleep, say hello
	fresh(); var wren := f.npc("Wren"); for i in 3: G.main.on_hit(G.player, wren)
	ok(int(d.log.by.Wren) == 3, "three bonks in the log"); await _tomorrow(); ok("three" in f.recall.get("Wren", "") or "3 times" in f.recall.get("Wren", ""), "Wren: %s" % f.recall.get("Wren")); f.st.Wren.s = "rest"; wren.hello = 0.0; wren.act = "idle"; wren.goal = wren.position; wren.act_t = 99.0; wren.position = G.world.at(6, 30); wren.goal = wren.position; for x: Npc in G.main.npcs: if x != wren: x.position = G.world.at(-14, 24); x.act = "idle"; x.goal = x.position; x.act_t = 99.0
	at(6, 32, 0); await sim(0.4); await frames(2); ok(f.aired.has("Wren") and G.ui.bubbles.has(wren), "and says so when you meet"); wren.hello = 0.0; await sim(0.3); ok(f.hello("Wren") == "", "once")
func t_seasons() -> void: # forty days of somebody who does this and that: stories go on, nothing repeats, nothing gets lost
	fresh(); var f := G.friends; var d := G.days; var r := RandomNumberGenerator.new(); r.seed = 3; var bad := []; var ends := {}; var most := 0; var told := {}; var again := 0; var subj := {}; var idle := 0; var fav := []
	for day in 40:
		var open := Friends.STORY.keys().filter(func(n: String) -> bool: return f.st[n].s == "open"); most = maxi(most, open.size()); if open.is_empty() and ends.size() < 5 and f.favours().is_empty(): idle += 1
		for n: String in open: # hears them all, and does the favours a day or so later
			var c: Dictionary = Friends.STORY[n][f.heard(n)]; f.who = f.npc(n); if c.has("choice"): f.choice = "kept"; f.due = true
			f._heard(n, c); f.stop(); told[n + str(f.heard(n))] = d.n
		for n: String in Friends.STORY: if f.wants(n) != "" and r.randf() < 0.6: f.st[n].s = "open"
		for n: String in Friends.STORY: if f.finished(n) and not ends.has(n): ends[n] = d.n
		d.log.merge({"near": {["Pip", "Wren", "Otis"][r.randi() % 3]: 300.0}, "by": {"Pip": float(r.randi() % 4), "Bram": float(r.randi() % 3)}, "sled": r.randf() * 16.0, "skated": r.randf() * 400.0, "pets": float(r.randi() % 4), "did": {"angel": r.randi() % 2, "ding": r.randi() % 2, "hiss": r.randi() % 2, "cocoa": 1, "fetch": r.randi() % 4}}, true)
		if r.randf() < 0.3: d.log.fight = [12, r.randi() % 12]
		var before := subj.duplicate(); d.turn(); await frames(1)
		for n: String in f.recall: if "{" in f.recall[n] or "null" in f.recall[n]: bad.append(f.recall[n])
		for n: String in Friends.STORY:
			subj[n] = f.last[n][0] if f.recall.has(n) else ""; if subj[n] != "" and subj[n] == before.get(n, ""): again += 1
		for x: Npc in G.main.npcs: var line := f.old(x.kname); if "{" in line or "null" in line: bad.append(line)
	ok(bad.is_empty(), "no half-filled lines %s" % [bad.slice(0, 3)]); ok(ends.size() == 5, "every story comes to its end: %s" % ends); ok(most <= 3, "never more than three at once (%d)" % most); ok(idle <= 6, "hardly a day without one before the last ends (%d)" % idle); ok(again == 0, "nobody brings up the same thing two days running (%d)" % again)
	for n: String in Friends.STORY: ok(f.note(n) != "" and not "{" in f.note(n), "%s: %s" % [n, f.note(n)])
	# and through the save
	var was := f.dump().duplicate(true); var c := ConfigFile.new(); c.set_value("a", "b", was); c.save("user://probe_test.cfg"); f.reset(); ok(f.heard("Pip") == 0, "forgotten"); var e := ConfigFile.new(); e.load("user://probe_test.cfg"); f.restore(e.get_value("a", "b")); ok(f.dump() == was, "and remembered from disk"); DirAccess.remove_absolute("user://probe_test.cfg")
	f.reset(); f.restore({}); ok(f.st.Pip.s == "open", "a 3.2 game starts the stories fresh"); f.restore({"st": {"Pip": {"i": 99, "s": "open"}, "Nobody": {"i": 2}, "Wren": {"i": 2, "s": "want"}}}); ok(f.finished("Pip") and f.wants("Wren") == "" and not f.st.has("Nobody"), "an odd save does no harm")
	for n: String in Friends.STORY: for q: Dictionary in Friends.STORY[n]: for key: String in ["say", "told", "kept"]: for l: String in q.get(key, []): if l.length() > 76: bad.append(l)
	ok(bad.is_empty(), "every line fits its bubble %s" % [bad])
func t_talkpad() -> void: # friends, with nothing but a controller
	fresh(); var m := G.main; var f := G.friends; var p := G.player; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; m.using_pad = true; G.cfg.met = true; m.start_play(); var pip := f.npc("Pip"); pip.position = G.world.at(5, 28); pip.act = "idle"; pip.goal = pip.position; pip.act_t = 90.0; G.dog.position = G.world.at(9, 28); await _by(pip); await sim(0.3); await frames(3)
	ok(G.ui.prompt.visible and G.ui.prompt_l.text == "Talk to Pip" and G.ui.prompt_k.text == m.key("interact"), "the prompt: %s %s" % [G.ui.prompt_k.text, G.ui.prompt_l.text]); await press(JOY_BUTTON_X); ok(f.who == pip and f.k == 0, "X talks"); await sim(0.6); ok(G.ui.prompt_l.text == "Go on", "then: %s" % G.ui.prompt_l.text); await press(JOY_BUTTON_X); await sim(0.6); await press(JOY_BUTTON_X); await sim(0.2); ok(f.wants("Pip") == "sled", "X goes on, to the end"); f.stop()
	# a talk swings the camera, unless you hold the stick
	await _by(pip); var y0 := p.cam_yaw; await sim(2.0); await frames(2); f.talk(pip); await sim(1.2); var turned := absf(wrapf(p.cam_yaw - y0, -PI, PI)); ok(turned > 0.4 and turned < 0.7, "the camera steps aside (%.2f)" % turned); f.stop(); await _by(pip); f.talk(pip); _ja(JOY_AXIS_RIGHT_X, 0.6); await sim(0.2); ok(p._swing <= 0.0, "but not against your thumb"); _ja(JOY_AXIS_RIGHT_X, 0.0); f.stop()
	# two answers, two buttons
	var ju := f.npc("Juniper"); pip.position = G.world.at(-14, 24); pip.goal = pip.position; ju.position = G.world.at(5, 28); ju.act = "idle"; ju.goal = ju.position; ju.act_t = 90.0; f.st.Juniper = {"i": 2, "s": "open", "day": 1, "v": 0}; await _by(ju); await sim(0.2); await frames(2); await press(JOY_BUTTON_X); await sim(0.3); await frames(2)
	ok(f.asking and G.ui.prompt_2.visible and G.ui.prompt_k2.text == m.key("roll"), "Juniper asks: %s %s, %s %s" % [G.ui.prompt_k.text, G.ui.prompt_l.text, G.ui.prompt_k2.text, G.ui.prompt_l2.text]); var piles := G.builds.piles.size(); await press(JOY_BUTTON_Y); await sim(0.2); ok(f.choice == "kept" and p.mode == "free" and G.builds.piles.size() == piles, "Y keeps the secret, and rolls no snowball"); f.stop(); await frames(3); ok(not G.ui.prompt_2.visible, "one answer again afterwards")
	# by the fire
	var br := f.npc("Bram"); var s := G.world.seats; ju.position = G.world.at(-14, 26); f.st.Juniper.s = "rest"; ju.act = "idle"; ju.goal = ju.position; ju.act_t = 90.0; br.act = "fire"; br.seat = 4; br.goal = s[4]; br.act_t = 90.0; br.position = s[4] * 1.15; await sim(2.0); f.st.Bram.s = "open"; p.sit_at(s[5], -s[5]); await sim(2.0); await frames(2); ok(br.mode == "sit" and G.ui.prompt_l.text == "Talk to Bram", "sitting next to Bram: %s" % G.ui.prompt_l.text); await press(JOY_BUTTON_X); ok(f.who == br and p.mode == "sit", "talk without getting up"); await sim(0.5); await press(JOY_BUTTON_A); ok(p.mode == "free", "A gets up, talk or no talk"); f.stop()
	# the Friends page
	await sim(0.2); await press(JOY_BUTTON_START); await press(JOY_BUTTON_DPAD_DOWN); await press(JOY_BUTTON_A); ok(G.ui._menu_name == "diary", "diary"); var hops := 0
	while _lit() != "Friends" and hops < 5: await press(JOY_BUTTON_DPAD_UP); hops += 1
	ok(_lit() == "Friends", "the d-pad reaches Friends"); await press(JOY_BUTTON_A); ok(G.ui._menu_name == "friends" and "Sled down Big Hill" in _texts() and "Bram" in _texts(), "their page"); await press(JOY_BUTTON_B); ok(G.ui._menu_name == "diary", "B: back to the diary (%s)" % _lit()); await press(JOY_BUTTON_B); ok(G.ui._menu_name == "pause", "and out"); await press(JOY_BUTTON_B); ok(m.state == "play", "and on")
	# the save remembers them; a save from 3.2 has no friends in it and no log in its pages
	var was := f.dump().duplicate(true); m.save_game(); f.reset(); m._load(); f.restore(m._saved_friends); ok(f.dump() == was, "the save remembers who told you what")
	var c := ConfigFile.new(); c.load(m.save_path); c.erase_section_key("day", "friends"); var dd: Dictionary = c.get_value("day", "days"); dd.n = 5; dd.book = [{"n": 4, "sky": "soft", "did": [], "story": ["x"]}]; c.set_value("day", "days", dd); c.save(m.save_path); f.reset(); m._load(); G.days.restore(m._saved_day); f.restore(m._saved_friends); ok(G.days.n == 5 and f.recall.is_empty() and f.st.Pip.s == "open" and f.st.Bram.s == "open", "a 3.2 save: day 5, two stories to hear, nothing made up"); for n: Npc in m.npcs: f.old(n.kname)
	await _tomorrow(); ok(G.days.n == 6, "and it sleeps on"); m.bot = true; m.drive = false; m.using_pad = false; DirAccess.remove_absolute("user://probe_test.cfg")
func t_sledview() -> void: # going down, Biscuit keeps out of the picture
	fresh(); var s := G.main.sled; var p := G.player; at(4.0, -51.0, PI); G.dog.position = G.world.at(4.0, -55.5); G.dog.mode = "follow"; await sim(0.3); s.mount(p); var hid := [0, 0]; var row := ""
	for i in 36:
		if s.rider == null: break
		await sim(0.25); await frames(1); var q := G.dog.position + Vector3.UP * 0.4; var c := G.cam.global_position; var to := p.position + Vector3.UP * 0.7; var near := Geometry3D.get_closest_point_to_segment(q, c, to); hid[1] += 1
		var blocks := near.distance_to(q) < 0.55 and near.distance_to(c) > 0.3 and near.distance_to(to) > 0.6; hid[0] += int(blocks); row += "#" if blocks else "."
	if s.rider: s.dismount()
	ok(hid[1] > 10 and hid[0] <= 2, "Biscuit is in the way in %d of %d looks  %s" % [hid[0], hid[1], row])
# ---- the cat
func _cat_at(x: float, z: float) -> void: var c := G.cat; c.act = "rest"; c.how = "sit"; c.leap = {}; c.perched = false; c.position = G.world.at(x, z); c.vel = Vector3.ZERO; c.t = 99.0; c.calm = 0.0; c.pet = 0.0; c._stuck = 0.0
func t_cat() -> void: # it does not come when called
	fresh(); var c := G.cat; var p := G.player; var m := G.main; var w := G.world; for x: Npc in m.npcs: x.act = "idle"; x.act_t = 999.0; x.position = w.at(-14 + m.npcs.find(x) * 2, 30); x.goal = x.position
	_cat_at(8, 34); at(8, 40, 0); await sim(0.2); p.vel = Vector3(0, 0, -5.6); var away := [0.0]; await sim(1.2, func() -> void: p.vel = Vector3(0, 0, -5.6); away[0] = maxf(away[0], G.flat(c.position - p.position).length())); ok(c.act == "go", "run at it, and it goes (%s)" % c.act); ok(c.trust == 0, "but nothing is ever lost by that")
	_cat_at(8, 34); at(8, 39.5, 0); await sim(1.0); ok(c.act == "rest" and not c.can_pet(), "stand still. It looks at you"); var shut := [1.0]; await sim(3.4, func() -> void: shut[0] = minf(shut[0], c.eyes.scale.y)); ok(c.blinked and shut[0] < 0.25, "and blinks, slowly (%.2f)" % shut[0])
	var t := 0.0; while t < 12.0 and c.act != "here": await sim(0.25); t += 0.25
	ok(c.act == "here" and c.position.distance_to(p.position) < 1.0, "then it comes over by itself (%.1f s, %.2f m)" % [t, c.position.distance_to(p.position)]); G.dog.position = w.at(20, 44); p.cam_yaw = c.yaw + PI; var o: Array = m.options(); ok(o.size() > 1 and o[1] == "Hold out a mitten", "the prompt: %s" % [o.slice(0, 2)])
	o[2].call(); await sim(1.2); ok(c.trust == 1 and c.purr > 0.5, "it lets you pet it, and purrs (%.2f)" % c.purr); ok("the cat let me pet it" in G.days.story()[0].to_lower(), "that goes in the diary: %s" % G.days.story()[0]); await sim(3.0)
	# sit by the fire
	var s := w.seats[1]; at(s.x * 1.2, s.z * 1.2, 0); _cat_at(s.x * 1.6, s.z * 1.6); p.sit_at(s, -s); t = 0.0; while t < 25.0 and c.act != "lap": await sim(0.25); t += 0.25
	ok(c.act == "lap", "sit, and it climbs onto your lap (%.1f s, %s)" % [t, c.act]); await sim(4.0); ok(c.trust == 2 and G.days.log.did.has("lap"), "that is a promotion"); o = m.options(); ok(o.size() == 6 and o[1] == "Give the cat a name" and o[4] == "Stand up", "time for a name: %s" % [o.slice(0, 2)]); await sim(3.0); await frames(2); ok(c.eyes.scale.y < 0.2, "fast asleep")
	var gone := [0]; await sim(40.0, func() -> void: gone[0] += int(c.act != "lap")); ok(gone[0] == 0, "it stays as long as you do"); var lap := c.position - p.position; ok(lap.length() < 0.6 and lap.y > 0.2, "on your lap, not in it %s" % lap)
	c.christen("Dusk"); ok(m.options()[1] == "Pet Dusk" and "Dusk" in G.friends.recall.Otis and "Named the cat Dusk." in G.days.story(), "Dusk. Otis is told first: %s" % G.friends.recall.Otis); p.stand_up(); await sim(1.5); ok(c.act == "here" and absf(c.position.y - w.ground(c.position.x, c.position.z)) < 0.05, "you get up, so it gets down (%s)" % c.act); await sim(2.0); await frames(2); ok(c.purr < 0.05, "and stops purring")
	# nobody ever hits the cat
	var hits := 0; var near := [9.0]; for i in 8:
		_cat_at(8, 34); c.yaw = i * 0.8; at(8, 39, 0); await sim(0.05); p.ammo = 3; near[0] = 9.0; p.throw_at(Balls.solve(p.hand(), c.position + Vector3.UP * 0.2, 14.0)); await sim(0.9, func() -> void: near[0] = G.balls.live.reduce(func(q: float, b: Balls.Ball) -> float: return minf(q, b.p.distance_to(c.position + Vector3.UP * 0.2)), near[0])); hits += int(near[0] < 0.22)
	ok(hits == 0, "eight snowballs, and none lands on it"); ok(c.trust == 2, "it holds no grudge")
	# and what it says to Biscuit
	_cat_at(8, 34); at(8, 44, 0); G.dog.mode = "follow"; G.dog.position = w.at(8, 41.5); G.dog.vel = Vector3.ZERO; _cat_at(8, 37); c.act = "buddy"; c.how = "sit"; c.t = 30.0; await sim(7.0, func() -> void: c.calm = 0.0); ok(c.act == "buddy" and c.how == "by" and c.position.distance_to(G.dog.position) < 0.8, "it sits down against Biscuit (%.2f m, %s)" % [c.position.distance_to(G.dog.position), c.act])
	var hunts := 0; for i in 12: _cat_at(8, 34); c.ball_landed(w.at(10.5, 32.5)); if c.act == "hunt": hunts += 1; await sim(4.0); ok(c.act == "here" and c.position.distance_to(w.at(10.5, 32.5)) < 0.8, "pounces on a snowball that fell (%s)" % c.act); break
	ok(hunts == 1, "it feels like hunting now and then"); G.fight.begin(); await sim(0.3); _cat_at(4, 8); c.t = 0.0; await sim(14.0); ok(c.spot.name == "hut", "fights are watched from the cocoa hut"); G.fight.leave()
func t_catways() -> void: # from every place to every other
	play(); var c := G.cat; at(0, 60, PI); for x: Npc in G.main.npcs: x.act = "idle"; x.act_t = 9999.0; x.position = G.world.at(-14 + G.main.npcs.find(x) * 2, 33); x.goal = x.position
	var late := []; var n := 0; var longest := 0.0; var jump := 0.0; seed(5)
	for a: Dictionary in c.spots: for b: Dictionary in c.spots:
		if a == b: continue
		n += 1; c.spot = a; c._perch(); c.spot = b; c._down("go"); c.t = 40.0; c._lost = 0.0; c._stuck = 0.0; var t := 0.0; var slipped := [false]; var was := [c.position]; var hop := [0.0]
		while t < 60.0 and not (c.act == "rest" and c.perched):
			await sim(0.25, func() -> void: slipped[0] = slipped[0] or was[0].distance_to(c.position) > 0.6; was[0] = c.position; hop[0] = maxf(hop[0], 0.0 if c.leap.is_empty() else G.flat(c.leap.to - c.leap.from).length())); t += 0.25
		jump = maxf(jump, hop[0])
		longest = maxf(longest, t); if t >= 60.0 or slipped[0] or c.spot != b: late.append([a.name, b.name, t, c.spot.name, c.position.snapped(Vector3.ONE * 0.1)])
	ok(n == 30 and late.is_empty(), "%d ways, all on its own feet (slowest %.0f s) %s" % [n, longest, late]); ok(jump < 1.6, "and no jump longer than a cat can jump (%.1f m)" % jump); for s: Dictionary in c.spots: ok(G.world.touch(G.world.at(s.foot.x, s.foot.z, 0.2), 0.16).is_empty(), "there is room below the %s" % s.name)
func t_catalone() -> void: # ten minutes of cat, by itself: long enough that chance alone can hardly keep it in one or two poses
	play(); var c := G.cat; at(0, 60, PI); var acts := {}; var hows := {}; var bad := [0]; c.morning(); await sim(600.0, func() -> void: acts[c.act] = 1; hows[c.how] = 1; bad[0] += int(not c.position.is_finite() or c.position.y < G.world.ground(c.position.x, c.position.z) - 0.1)); ok(bad[0] == 0 and hows.size() >= 3 and acts.has("go"), "ten minutes alone: %s %s" % [acts.keys(), hows.keys()])
## How much of the cat you can see: five points on it, and whoever sits or stands in between.
func _cat_seen(ignore_legs := false) -> int:
	var c := G.cat; var from := G.cam.global_position; var n := 0; var b := Basis(Vector3.UP, c.yaw); var low := 0.25 if ignore_legs else 0.0
	for q: Vector3 in [Vector3(0, 0.36, -0.22), Vector3(0, 0.27, 0), Vector3(0, 0.3, 0.16), Vector3(0.05, 0.42, -0.2), Vector3(-0.05, 0.42, -0.2)]:
		var at_ := c.position + b * (q - Vector3(0, 0.13 if c.act == "lap" else 0.0, 0)); if not G.cam.is_position_in_frustum(at_) or G.world.blocked(from, at_): continue
		var free := true
		for k: Kid in G.kids:
			var foot := k.position + Vector3.UP * (0.1 + low); var two := Geometry3D.get_closest_points_between_segments(from, at_, foot, k.position + Vector3.UP * (0.95 if k.mode == "sit" or k == G.player and c.pet > 0.0 else 1.1)); if two[0].distance_to(two[1]) < 0.17: free = false
		n += int(free)
	return n
func t_catview() -> void: # your own back is never in the way of the cat
	fresh(); var c := G.cat; var p := G.player; var w := G.world; for x: Npc in G.main.npcs: x.act = "idle"; x.act_t = 999.0; x.position = w.at(-14 + G.main.npcs.find(x) * 2, 33); x.goal = x.position
	G.dog.mode = "x"; G.dog.position = w.at(-10, 44); var poor := []; var before := 0
	for i in 8:
		_cat_at(8 + sin(i * PI / 4) * 1.6, 38 + cos(i * PI / 4) * 1.6); at(8, 38, 0.0, -0.3); p.idle = 9.0; await sim(0.05); c.act = "visit"; c.t = 20.0; await sim(3.4); await frames(1); if _cat_seen() < 3: before += 1
		c.do_pet(); await sim(1.6); await frames(1); if _cat_seen() < 4: poor.append([i, _cat_seen(), snappedf(p.cam_yaw, 0.1), c.act])
	ok(before == 0, "it comes to your feet from eight sides, and you can see it each time (%d hidden)" % before); ok(poor.is_empty(), "and while you pet it %s" % [poor]); poor = []
	for i in 8: # every seat by the fire, a friend next to you each time
		var s := w.seats[i]; var o := -1; var near := 9.0; for j in 8: if j != i and w.seats[j].distance_to(s) < near: near = w.seats[j].distance_to(s); o = j
		var x: Npc = G.main.npcs[0]; x.mode = "sit"; x.position = w.seats[o]; x.yaw = G.yaw_of(-x.position); x.act = "fire"; x.act_t = 999.0; x.goal = x.position; x.seat = o
		c.trust = 2; at(s.x * 1.2, s.z * 1.2, 0); p.sit_at(s, -s); c.leap = {}; c.perched = false; c.pet = 0.0; c.position = w.at(s.x * 1.4, s.z * 1.4); c._onto(p); await sim(5.5); await frames(1)
		if _cat_seen(true) < 4 or p.lap == 0: poor.append([i, _cat_seen(true), p.lap, c.lap_side])
		p.stand_up(); await sim(0.6)
	ok(poor.is_empty(), "and on your lap, on all eight seats, with a friend beside you %s" % [poor]); ok(p.lap == 0, "up again, and the lap is gone")
	p.sit_at(w.seats[1], -w.seats[1]); c._onto(p); await sim(0.3); ok(p._swing > 0.0, "the camera comes round by itself"); p.look_input(Vector2(3.0, 0)); ok(p._swing == 0.0, "until you touch it"); p.stand_up(); await sim(0.5); G.dog.mode = "follow"; c.restore({})
func t_catnames() -> void: # one cat, eight names, five opinions
	fresh(); var c := G.cat; var f := G.friends; var bad := []; var all: Array = Cat.CALLS.values() + Cat.OWN
	for n: String in Cat.CALLS: if not f.about_cat(n).any(func(l: String) -> bool: return Cat.CALLS[n] in l or n == "Pip" and "TIGER" in l): bad.append(n)
	ok(bad.is_empty(), "before it has a name, each of them uses their own %s" % [bad]); f.remember({"did": {"cat": 1, "lap": 1}}); var said: Array = f.recall.values(); ok(said.size() >= 2 and not str(said).contains("{"), "and remembers with it: %s" % [said])
	for name: String in all:
		c.restore({"trust": 2, "met": true}); f.reset(); f.remember({"did": {"cat": 1, "lap": 1}}); c.christen(name); var lines: Array = f.recall.values(); for n: String in Cat.CALLS: lines.append_array(f.about_cat(n))
		for l: String in lines:
			if l.contains("{"): bad.append(l)
			for other: String in all: if other != name and l.contains(other) and not (other == "Soup" and l.contains("I still say Soup")): bad.append([name, l])
		if Cat.CALLS.values().has(name) and not name.to_lower() in f.recall[Cat.CALLS.find_key(name)].to_lower(): bad.append([name, "its author is silent"])
	ok(bad.is_empty(), "once it is named, all of them use that name %s" % [bad.slice(0, 3)])
	var bag := {}; c.restore({"trust": 2, "title": "Dusk", "met": true}); for x: Npc in G.main.npcs: for i in 60: bag[f._chat(x)] = 1
	var cats := bag.keys().filter(func(l: Variant) -> bool: return "Dusk" in str(l)); ok(cats.size() >= 4 and not str(bag.keys()).contains("{"), "it comes up in conversation (%d lines)" % cats.size())
	# a page with everything on it still fits the screen
	c.title = ""; c.trust = 2
	for n: String in f.STORY: # everybody with the longest thing they ever ask of you
		var most := -1; var pick := {"i": 1, "s": "rest", "day": 1, "v": 0}
		for i in (f.STORY[n] as Array).size():
			if not f.STORY[n][i].has("want"): continue
			f.st[n] = {"i": i + 1, "s": "want", "day": 1, "v": 0}; var l: int = f.note(n).length() + str(f.STORY[n][i].get("ask", "")).length()
			if l > most: most = l; pick = f.st[n].duplicate()
		f.st[n] = pick
	G.ui.show_friends(G.ui.show_title); await frames(4); var panel: Control = G.ui.menu.get_child(0); var tall := 0.0; for q: Control in G.ui.menu.find_children("*", "PanelContainer", true, false): tall = maxf(tall, q.size.y); ok(tall > 200.0 and tall <= 700.0, "the Friends page is %.0f of 720 high at its fullest" % tall)
	# a save from before there was a cat
	var m := G.main; m.save_path = "user://probe_test.cfg"; var file := FileAccess.open(m.save_path, FileAccess.WRITE); file.store_string("[day]\ndone={\"dog\": 1}\ndays={\"n\": 4, \"sow\": 7}\n"); file.close(); c.restore({"trust": 2, "title": "Dusk"}); m.bot = false; m._load(); m.bot = true; c.restore(m._saved_cat); ok(c.trust == 0 and c.title == "" and m.done.get("dog") == 1, "a save from before the cat opens, and the cat is a stranger"); DirAccess.remove_absolute(m.save_path); m.resume(); fresh()
func t_catpad() -> void: # the same with nothing but a controller, and through the save
	fresh(); var m := G.main; var c := G.cat; var p := G.player; var w := G.world; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; m.using_pad = true; G.cfg.met = true; m.start_play(); for x: Npc in m.npcs: x.act = "idle"; x.act_t = 999.0; x.position = w.at(-14 + m.npcs.find(x) * 2, 33); x.goal = x.position; x.hello = 99.0
	G.dog.position = w.at(-10, 40); _cat_at(8, 34); at(8, 38, 0); await sim(10.0); await frames(2); ok(G.ui.prompt_l.text == "Hold out a mitten", "a prompt on the pad: %s %s" % [G.ui.prompt_k.text, G.ui.prompt_l.text]); await press(JOY_BUTTON_X); ok(c.trust == 1, "X holds out a mitten"); await sim(3.5)
	var s := w.seats[1]; _cat_at(s.x * 1.7, s.z * 1.7); p.sit_at(s, -s); await sim(20.0); await frames(2); ok(c.act == "lap" and G.ui.prompt_l.text == "Give the cat a name" and G.ui.prompt_l2.text == "Stand up" and G.ui.prompt_k2.text == "A", "on your lap: %s, %s %s" % [G.ui.prompt_l.text, G.ui.prompt_k2.text, G.ui.prompt_l2.text]); await press(JOY_BUTTON_X); ok(G.ui._menu_name == "names" and _lit() == "Clover", "the names (%s)" % _lit())
	var seen := [_lit()]; for b: int in [JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_DOWN]: await press(b); seen.append(_lit())
	ok(Cat.CALLS.values().all(func(n: String) -> bool: return n in seen) and "Kitty" in seen or "Mitten" in seen, "all within reach %s" % [seen]); while _lit() != "Soup": await press(JOY_BUTTON_DPAD_UP); if _lit() == "Clover": await press(JOY_BUTTON_DPAD_RIGHT)
	await press(JOY_BUTTON_A); ok(c.title == "Soup" and m.state == "play" and p.mode == "sit" and c.act == "lap", "A: Soup. Still asleep"); await sim(0.4); await frames(2); ok(G.ui.prompt_l.text == "Pet Soup", "and now: %s" % G.ui.prompt_l.text); await press(JOY_BUTTON_A); await sim(1.5); ok(p.mode == "free" and c.act != "lap", "A gets up")
	await press(JOY_BUTTON_START); G.ui.show_friends(G.ui.show_pause); await frames(2); ok("Soup" in _texts() and "Has slept on my lap." in _texts(), "it has a place on the Friends page"); await press(JOY_BUTTON_B); await press(JOY_BUTTON_B)
	var was := c.dump(); m.save_game(); c.restore({}); ok(c.trust == 0 and c.title == "", "forgotten"); m._load(); c.restore(m._saved_cat); ok(c.dump() == was, "and remembered from disk"); c.restore({"trust": 77, "title": "x".repeat(400)}); ok(c.trust == 2 and c.title.length() <= 14, "an odd save does no harm")
	c.restore({}); m.bot = true; m.drive = false; m.using_pad = false; DirAccess.remove_absolute("user://probe_test.cfg")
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
	for m: Callable in [G.ui.show_title, G.ui.show_wardrobe, func() -> void: G.ui.show_settings(G.ui.show_title), func() -> void: G.ui.show_controls(G.ui.show_title), func() -> void: G.ui.show_fight(G.ui.show_title), func() -> void: G.ui.show_words(G.ui.show_title)]: m.call(); await frames(3)
	for h in G.HATS.size(): G.cfg.hat = h; G.main.dress_player(); await frames(2)
	play(); await frames(3); G.main.pause(); ok(get_tree().paused, "pause stops the world"); G.main.resume(); ok(not get_tree().paused and G.main.state == "play", "resume restarts it"); G.main.to_title(); ok(G.main.state == "title", "back to title"); G.cfg.hat = 0

# ---------------------------------------------------------------- baking (tools/bake.sh)
func t_heights() -> void: FileAccess.open(out.path_join("hollow.f32"), FileAccess.WRITE).store_buffer(G.world.H.to_byte_array()); ok(Peak.nx == 0, "the hollow without its mountain")      # for tools/peak.py
func t_bake() -> void:
	var w := G.world; var o := {}; var t0 := Time.get_ticks_msec(); var tris := {}
	var gr := []; gr.resize(121)
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(i: int) -> void: gr[i] = w.ground_arrays(i % 11, i / 11), 121))
	for i in 121: o["ground_%d_%d" % [i % 11, i / 11]] = gr[i]; tris["ground"] = int(tris.get("ground", 0)) + gr[i][Mesh.ARRAY_INDEX].size() / 3
	var pk := Peak.chunks(); var pr := []; pr.resize(pk.size())
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(i: int) -> void: pr[i] = w.ground_arrays(pk[i][1], pk[i][2], pk[i][3], 0.9), pk.size()))
	for i in pk.size(): o[pk[i][0]] = pr[i]; var kind: String = (pk[i][0] as String).get_slice("_", 0); tris[kind] = int(tris.get(kind, 0)) + pr[i][Mesh.ARRAY_INDEX].size() / 3
	o["peakland"] = Peak.land_arrays(w.peak.far); tris["peakland"] = o.peakland[Mesh.ARRAY_INDEX].size() / 3
	var cells := {}; var todo := []
	for p: Dictionary in w.parts: if not cells.has(p.key): cells[p.key] = Vox.new(); o[p.key] = []; todo.append(p)
	var res := []; res.resize(todo.size())
	var g := WorkerThreadPool.add_group_task(func(i: int) -> void: cells[todo[i].key].sample(todo[i].mk, todo[i].s); var a: Array = cells[todo[i].key].arrays(todo[i].s); res[i] = a if (todo[i].mk as MK).u.count(Vector2.ZERO) == (todo[i].mk as MK).u.size() else Vox.outward(a, false), todo.size())
	WorkerThreadPool.wait_for_group_task_completion(g)
	for i in todo.size(): o[todo[i].key] = res[i]; tris[todo[i].key] = res[i][Mesh.ARRAY_INDEX].size() / 3
	var n := 0
	for p: Dictionary in w.parts: if p.rt: _cells(n, cells[p.key], p.s, p.xf, false); n += 1
	for t: Dictionary in w.trees: _cells(n, cells["pine%d_0" % t.k], 0.125, t.xf, true); n += 1
	var tops := PackedInt32Array(); var ice := PackedByteArray()
	for j in 512: for i in 512: var x := -64.0 + (i + 0.5) * 0.25; var z := -70.0 + (j + 0.5) * 0.25; tops.append(roundi(w.top(x, z) * 1000.0)); ice.append(int(w.on_pond(x, z)))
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
func t_words() -> void: # the page with the twelve words, used the way a player would
	play(); at(4.0, 12.0, 1.0); G.world.set_time(0.41); await frames(4); G.main.pause(); await frames(2); var was := G.world.tod
	G.ui.show_words(G.ui.show_pause); await frames(3); var rows: Array = G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == "On")
	ok(Words.LIST.size() == 12 and rows.size() == 12 and G.words.showing == 0, "twelve words, twelve buttons, and the first is on show")
	var seen := []; var stuck := []
	for i in 12:
		rows[i].grab_focus(); await frames(2); var from := G.cam.global_position; var q: Array = Words.LIST[i]; var aim: Vector3 = q[3]; aim.y += G.world.ground(aim.x, aim.z)
		if G.words.showing == i and is_equal_approx(G.world.tod, q[4]) and from.distance_to(G.words.view().origin) < 0.01: seen.append(i)
		if from.y < G.world.ground(from.x, from.z) + 0.4 or not G.world.touch(from, 0.25).is_empty() or G.world.blocked(from, from.lerp(aim, 0.5)): stuck.append(q[0])
	ok(seen.size() == 12 and get_tree().paused, "each has its own place and hour, while the game waits %s" % [seen]); ok(stuck.is_empty(), "and nothing stands in front of the eye %s" % [stuck])
	rows[10].grab_focus(); await frames(2); var glow := []; for i in 220: await frames(1); glow.append(G.words.beat)
	ok(glow.has(true) and glow.has(false), "bloom comes and goes, because it belongs to the whole picture"); rows[11].pressed.emit(); await frames(2)
	ok(not Words.on(Words.ACES) and rows[11].text == "Off" and int(G.cfg.words) == Words.ALL - (1 << Words.ACES), "one press takes a word back")
	G.ui.back(); await frames(2); ok(G.ui._menu_name == "pause" and G.words.showing == -1 and is_equal_approx(G.world.tod, was), "Back: the page closes and it is as late as it was")
	ok(G.world.env.tonemap_mode == Environment.TONE_MAPPER_LINEAR, "the word stays off in the game"); G.cfg.words = Words.ALL; G.words.apply(); ok(G.world.env.tonemap_mode == (Environment.TONE_MAPPER_FILMIC if RenderingServer.get_rendering_device() == null else Environment.TONE_MAPPER_ACES), "and comes back"); G.main.resume(); await frames(3)
	ok(G.main.state == "play" and G.cam.global_position.distance_to(G.player.position) < 9.0, "and the camera is behind you again")
	G.ui.show_words(G.ui.show_title); await frames(2); G.ui.close(); ok(G.words.showing == -1, "however the page goes away, it lets go of the camera")
	# and the same from the sofa
	var m := G.main; m.to_title(); await frames(3); m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; await press(JOY_BUTTON_DPAD_DOWN); G.ui.show_settings(G.ui.show_title); await frames(3)
	for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.text == "Twelve words" and not b.is_queued_for_deletion(): b.grab_focus()
	await press(JOY_BUTTON_A); var in_ := G.ui._menu_name == "words" and G.words.showing == 0; for i in 2: await press(JOY_BUTTON_DPAD_DOWN)
	ok(in_ and G.words.showing == 2, "a controller opens the page and walks down the list (word %d)" % (G.words.showing + 1)); await press(JOY_BUTTON_A); ok(int(G.cfg.words) == Words.ALL - 4, "A takes a word back"); G.cfg.words = 0; m._load(); ok(int(G.cfg.words) == Words.ALL - 4, "and it is saved at once")
	await press(JOY_BUTTON_A); await press(JOY_BUTTON_B); ok(G.ui._menu_name == "settings" and G.words.showing == -1 and int(G.cfg.words) == Words.ALL, "B leads back to Settings"); await press(JOY_BUTTON_B); ok(G.ui._menu_name == "title", "and on to the title")
	m.bot = true; m.drive = false; m.using_pad = false; DirAccess.remove_absolute("user://probe_test.cfg")
	# the mirror: a point on the ice must be in the same place in both pictures, left and right changed over
	var worst := 0.0; seed(3)
	for i in 200:
		var t := Transform3D(Basis.from_euler(Vector3(randf_range(-1.2, 0.3), randf_range(-PI, PI), 0.0)), Vector3(randf_range(-48, -24), randf_range(0.0, 6.0), randf_range(-8, 12))); var p := Vector3(randf_range(-48, -24), World.ICE_Y, randf_range(-6, 10))
		var a := t.affine_inverse() * p; var b := Mirror.under(t).affine_inverse() * p; worst = maxf(worst, b.distance_to(Vector3(-a.x, a.y, a.z)))
	ok(worst < 0.001, "the mirror picture fits the ice exactly (%.5f m)" % worst)
	var rf := G.rays.fancy; var rr := G.rays.ready_ok; var ps := G.pace.shown; G.rays.fancy = true; G.rays.ready_ok = true; G.pace.shown = 2; var ask := func(from: Vector3, to: Vector3) -> bool: G.cam.look_at_from_position(from, to); return G.mirror.wanted()
	G.main.state = "x"; ok(ask.call(Vector3(-25, 1.4, 2), Vector3(-36, 0, 2)), "it draws when you look over the pond"); ok(not ask.call(Vector3(-21, 1.4, 2), Vector3(0, 1.4, 2)), "not when you look away"); ok(not ask.call(Vector3(30, 1.4, 0), Vector3(-36, 0, 2)), "not from the far side of the village")
	G.pace.shown = 1; ok(not ask.call(Vector3(-25, 1.4, 2), Vector3(-36, 0, 2)), "and not on the lower settings"); G.rays.fancy = rf; G.rays.ready_ok = rr; G.pace.shown = ps; play()
	# what everything is made of travels inside the models
	var odd := 0; var kinds := {}
	for mi: MeshInstance3D in G.main.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh is ArrayMesh and mi.material_override == null: for s in mi.mesh.get_surface_count():
			var uv = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_TEX_UV]; if uv == null: continue
			for u: Vector2 in uv: var k := (int(u.y) & 1048575) >> 15; kinds[k] = 1; odd += int(k > 16 or u.y < 0.0)
	ok(odd == 0 and kinds.size() >= 8, "%d different materials in the village, none unknown" % kinds.size())
func t_save() -> void: # write a day to disk, forget everything, read it back
	play(); var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false
	G.builds.restore([[10.0, 34.0, 0.4, 0.5, 0.4, 0.3]]); m.done = {"cocoa": 1, "trees": 3, "mitt_mask": 5, "mittens": 2}; m.stats = {"fights": 4, "wins": 3, "hits": 41}
	G.cfg.merge({"coat": 3, "hat": 2, "quality": 3, "blur": 2, "lens": false, "music": 0.25, "tuned": Vector2(0.7, 1)}, true); m.save_game()
	m.done = {}; m.stats = {}; m._saved_men = []; G.cfg.merge({"coat": 0, "hat": 0, "quality": 0, "blur": 0, "lens": true, "music": 1.0}, true); G.cfg.erase("tuned"); m._load(); m.bot = true
	ok(m.done.get("trees") == 3 and m.done.get("mitt_mask") == 5, "the list is remembered"); ok(m.stats.get("wins") == 3, "so are the wins"); var there := G.builds.dump(); var same := there.size() >= 1 and m._saved_men.size() == there.size()
	if same: for i in there.size(): for j in 6: same = same and absf(m._saved_men[i][j] - there[i][j]) < 0.001
	ok(same, "and every snowman stands where you left it (%d)" % there.size())
	ok(G.cfg.coat == 3 and G.cfg.hat == 2 and G.cfg.quality == 3 and G.cfg.blur == 2 and G.cfg.lens == false and is_equal_approx(G.cfg.music, 0.25) and G.cfg.tuned == Vector2(0.7, 1), "clothes and settings come back"); DirAccess.remove_absolute("user://probe_test.cfg")
	var f := FileAccess.open("user://probe_test.cfg", FileAccess.WRITE); f.store_string("[settings]\ncoat=1\nquality=1\n[day]\ndone={\"dog\": 1}\n"); f.close(); m.bot = false; m._load(); m.bot = true; ok(m.done.get("dog") == 1 and G.cfg.coat == 1, "an older save still opens"); ok(int(G.cfg.words) == Words.ALL, "with all twelve words spoken"); DirAccess.remove_absolute("user://probe_test.cfg")
func t_plants() -> void:
	var n := 0; var bad := []; var by := {}
	for q: Array in G.world.plants:
		n += 1; by[q[0]] = int(by.get(q[0], 0)) + 1; var p: Vector3 = q[1]
		if Vector2(p.x, p.z).length() < 7.4 or G.world.on_pond(p.x, p.z) or absf(p.y - G.world.top(p.x, p.z)) > 0.1 or Vector2(p.x - 4.1, p.z - 8.5).length() < 2.5: bad.append(q)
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
	play(); var o := {"unit": "metres, Godot axes: +Y up, -Z forward, +X the character's right", "kids": [], "dog": [], "cat": [], "uni": [], "sled": []}
	for k in G.kids: o.kids.append({"name": k.kname, "size": k.size, "nodes": _dump(k.body, k)})
	G.cat.set_process(false); G.cat.eyes.scale = Vector3.ONE; o.dog = _dump(G.dog.body, G.dog); o.cat = _dump(G.cat.body, G.cat); o.uni = _dump(G.uni.body, G.uni); o.sled = _dump(G.main.sled, null)
	var f := FileAccess.open(out.path_join("rig.json"), FileAccess.WRITE); f.store_string(JSON.stringify(o)); f.close(); ok(o.kids.size() == G.kids.size(), "rig written: %d kids" % o.kids.size())
func _dump(n: Node3D, owner_: Node, path := "", at_ := []) -> Array:
	var names := {}; if owner_: for q in ["body", "head", "arm_l", "arm_r", "leg_l", "leg_r", "eyes", "cap", "ball_mi", "mug_mi", "tail1", "tail2", "tail", "tongue", "neck"]: if q in owner_ and owner_.get(q) is Node: names[owner_.get(q)] = q
	if owner_ is Cat: for i in 5: names[owner_.tail[i]] = "tail%d" % i
	if owner_ is Dog or owner_ is Cat or owner_ is Unicorn: for i in 4: names[owner_.legs[i]] = ["leg_fl", "leg_fr", "leg_bl", "leg_br"][i]
	if owner_ is Dog or owner_ is Cat or owner_ is Unicorn: for i in 2: names[owner_.ears[i]] = ["ear_l", "ear_r"][i]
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
	var f := FileAccess.open_compressed("res://baked/grid.dat", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); f.store_buffer(FileAccess.get_file_as_bytes(out.path_join("grid.raw"))); f.close()
	f = FileAccess.open_compressed("res://baked/grid2.dat", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); f.store_buffer(FileAccess.get_file_as_bytes(out.path_join("grid2.raw"))); f.close(); ok(true, "ray grids stored")

func t_options() -> void: # every button in Settings and the wardrobe that steps through choices: it changes, says so, takes effect and is saved
	var m := G.main; fresh(); m.save_path = "user://probe_test.cfg"; m.bot = false; var applied := [0]; var n := 0
	for page: Callable in [G.ui.show_settings.bind(G.ui.show_title), G.ui.show_wardrobe]:
		page.call(); await sim(0.1)
		for b: Button in G.ui.menu.find_children("*", "Button", true, false):
			if not b.has_meta("key"): continue
			var key: String = b.get_meta("key"); if key == "fullscreen": continue
			var was: Variant = G.cfg[key]; var said := b.text; b.pressed.emit(); await frames(2); n += 1
			var f := ConfigFile.new(); f.load(m.save_path); var kept: Variant = null
			for sec in f.get_sections(): if f.has_section_key(sec, key): kept = f.get_value(sec, key)
			ok(G.cfg[key] != was and is_instance_valid(b) and b.text != said and kept == G.cfg[key], "%s: %s -> %s, saved as %s" % [key, said, b.text, kept])
			if key in ["hat", "face"]: ok(G.players[0].outfit[2 if key == "hat" else 3] == G.cfg[key] , "and worn")
	ok(n >= 12, "%d buttons tried" % n); m.bot = true; DirAccess.remove_absolute(ProjectSettings.globalize_path(m.save_path))

func t_rehop() -> void: # hopping again at any moment after landing never snaps the pose
	play(); var p := G.player; G.dog.position = G.world.at(20, 20); var worst := [0.0, 0]; var was: Array[Vector3] = []
	for gap in 9:
		at(0, 30, 0); await sim(0.6); p.hop(); await sim(0.1)
		while not p.grounded: await sim(1.0 / 60.0)
		for k in gap: await sim(1.0 / 60.0)
		was.assign(_limbs(p)); p.hop()
		for k in 12:
			await sim(1.0 / 60.0); var l: Array[Vector3] = []
			l.assign(_limbs(p))
			for i in was.size(): if (l[i] - was[i]).length() > worst[0]: worst[0] = (l[i] - was[i]).length(); worst[1] = gap
			was = l
	ok(worst[0] < 1.0, "hopping again right after landing does not snap (%.2f rad, %d steps after)" % worst)

# ---------------------------------------------------------------- several of you
func key(code: int, down: bool) -> void: var e := InputEventKey.new(); e.physical_keycode = code as Key; e.keycode = code as Key; e.pressed = down; Input.parse_input_event(e)
func by(d: int, b: int) -> void: dev = d; await press(b)
## What somebody is reading: a page of their own, or the one for everybody. And the button they are on.
func page(p: Player) -> String: var d := Desk.of(p); return d.page if d else G.ui._menu_name
func on(p: Player) -> String: var d := Desk.of(p); var c: Control = d.mine if d else get_viewport().gui_get_focus_owner(); return str(c.get_meta("item", (c as Button).text if c is Button else "?")) if c else "?"
## Real buttons from here on, and a save file that is thrown away afterwards.
func _hands() -> void: var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true
func _hands_off() -> void: var m := G.main; m.bot = true; m.drive = false; dev = 0; DirAccess.remove_absolute(ProjectSettings.globalize_path(m.save_path))
## n players in the snow, the first with keyboard and mouse, controllers 3, 5 and 7 for the rest.
func crew(n: int) -> void:
	while G.party.together(): G.party.leave(G.players[-1])
	G.main.using_pad = false
	for i in n - 1: G.party.join([3, 5, 7][i])
	play(); await frames(1); if Array(args).any(func(a: String) -> bool: return a.begins_with("--shot")): _cap(true)
	await frames(2)
func spread(x: float, z: float) -> void: for i in G.players.size(): var p := G.players[i]; p.mode = "free"; p.position = G.world.at(x + i * 3.0, z); p.yaw = 0.0; p.cam_yaw = 0.0; p.vel = Vector3.ZERO; p.charge = -1.0; p.reset_physics_interpolation()
func tidy() -> void: G.main.to_title(); while G.party.together(): G.party.leave(G.players[-1])

func t_join() -> void: # sitting down together, with nothing but the controllers in your hands
	fresh(); _hands(); var m := G.main; var g := G.party; m.using_pad = false; m.to_title(); await frames(3)
	G.ui.show_together(G.ui.show_title); await frames(3); ok(G.ui._menu_name == "together" and G.players.size() == 1 and G.players[0].dev == Player.KEYS, "the page opens, and whoever is at the keyboard has a place")
	await by(3, JOY_BUTTON_A); ok(G.players.size() == 2 and G.players[1].dev == 3, "A on a controller sits down"); await by(3, JOY_BUTTON_A); ok(G.players.size() == 2, "pressing A again does not sit down twice")
	await by(5, JOY_BUTTON_A); await by(7, JOY_BUTTON_A); ok(G.players.size() == 4 and G.players.map(func(p: Player) -> int: return p.dev) == [Player.KEYS, 3, 5, 7], "four of you"); await by(9, JOY_BUTTON_A); ok(G.players.size() == 4, "a fifth has to wait")
	var coats := func() -> Array: return G.players.map(func(p: Player) -> int: return p.outfit[0])
	var c: Array = coats.call(); var once := {}; for x: int in c: once[x] = true
	ok(once.size() == 4, "four different coats %s" % [c]); ok("Room for one more" not in _texts(), "all four cards taken")
	var clash := false
	for k in 9: await by(5, JOY_BUTTON_DPAD_RIGHT); var now: Array = coats.call(); clash = clash or range(4).any(func(i: int) -> bool: return now.count(now[i]) > 1 or i != 2 and now[i] != c[i])
	ok(not clash, "all the way round the coats: never two the same, and nobody else's changes"); var o: Array = G.players[2].outfit.duplicate(); await by(5, JOY_BUTTON_DPAD_DOWN); await by(5, JOY_BUTTON_X); await by(5, JOY_BUTTON_Y); var q: Array = G.players[2].outfit; ok(q[1] != o[1] and q[2] != o[2] and q[3] != o[3], "hat, scarf and hair too")
	dev = 7; var was: int = G.players[3].outfit[0]; _ja(JOY_AXIS_LEFT_X, 0.9); await frames(12); _ja(JOY_AXIS_LEFT_X, 0.0); await frames(3); ok(G.players[3].outfit[0] != was, "the stick chooses as well, one coat for one push")
	ok(G.players.all(func(p: Player) -> bool: return p.kname == G.NAMES[p.outfit[0]]), "everyone is called after their coat (%s)" % g.names()); ok(G.cfg.guests[1] == q, "and the clothes are kept for next time")
	await by(5, JOY_BUTTON_B); ok(G.players.size() == 3 and G.players[2].dev == 7 and G.players[2].seat == 2, "B leaves, and the rest move up"); await by(5, JOY_BUTTON_A); ok(G.players.size() == 4 and G.players[3].dev == 5, "and may come back")
	await by(7, JOY_BUTTON_START); await sim(0.3); ok(m.state == "play" and G.split.on, "Menu goes outside, on a split screen"); m.pause(); G.ui.show_together(G.ui.show_pause); await frames(3)
	for d in [3, 5, 7]: await by(d, JOY_BUTTON_B)
	ok(G.players.size() == 1, "everybody has gone in"); dev = 3; await by(3, JOY_BUTTON_B); ok(G.ui._menu_name == "pause" and G.players[0].dev == Player.ANY and not G.split.on, "alone again: any controller is yours, one picture (%s)" % G.ui._menu_name); m.resume(); await frames(3)
	ok(m.state == "play" and not get_tree().root.disable_3d and G.players[0].kname == "You", "and the game goes on"); m.to_title(); _hands_off()

func t_owned() -> void: # every controller moves its own child and nobody else
	fresh(); _hands(); await crew(4); var P := G.players; var from := func() -> Array: return P.map(func(p: Player) -> Vector3: return p.position)
	for i in 4:
		spread(0, 30); await sim(0.3); var a: Array = from.call()
		if i == 0: key(KEY_W, true); await sim(0.8); key(KEY_W, false); await sim(0.05)
		else: dev = P[i].dev; await push(JOY_AXIS_LEFT_Y, -1.0, 0.8)
		var gone := P.map(func(p: Player) -> float: return G.flat(p.position - a[p.seat]).length()); ok(gone[i] > 1.2 and range(4).all(func(k: int) -> bool: return k == i or gone[k] < 0.05), "%s walks, the others stand (%s)" % [P[i].title if i == 0 else "controller %d" % P[i].dev, " ".join(gone.map(func(x: float) -> String: return "%.1f" % x))])
	spread(0, 30); var yaw := P.map(func(p: Player) -> float: return p.cam_yaw); dev = 5; await push(JOY_AXIS_RIGHT_X, 1.0, 0.4); ok(absf(P[2].cam_yaw - yaw[2]) > 0.3 and P[1].cam_yaw == yaw[1] and P[3].cam_yaw == yaw[3] and P[0].cam_yaw == yaw[0], "the right stick turns only its own view")
	ok(G.party.mouse() == P[0], "the mouse belongs to whoever has the keyboard")
	for p in P: p.ammo = 3
	var got := P.map(func(p: Player) -> int: return p.ammo); dev = 3; _ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await sim(0.5); ok(P[1].charge > 0.4 and P[0].charge < 0.0 and P[2].charge < 0.0, "one winds up"); dev = 7; _ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await sim(0.3); ok(P[3].charge > 0.2 and P[1].charge > 0.6, "another at the same time")
	dev = 3; _ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await sim(0.15); ok(P[1].ammo == got[1] - 1 and P[3].charge > 0.2 and P[0].ammo == got[0] and P[3].ammo == got[3], "letting go throws one snowball, and only that one"); dev = 7; _ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await sim(0.2); ok(P[3].ammo == got[3] - 1, "then the other")
	dev = 5; await by(5, JOY_BUTTON_A); ok(not P[2].grounded and P[0].grounded and P[1].grounded and P[3].grounded, "only one hops")
	# prompts and messages go to the right corner
	spread(0, 30); var s := G.world.seats[6]; for k in G.main.npcs: k.mode = "free"; k.act = "stroll"; k.act_t = 60; k.seat = -1; k.goal = Vector3(-14, 0, 16); k.position = G.world.at(-14, 16)
	G.dog.position = G.world.at(20, 20); P[2].position = G.world.at(s.x * 1.12, s.z * 1.12); P[2].yaw = G.yaw_of(-s); await sim(0.2); var N := G.split.panes; ok(N[2].ask[0].visible and N[2].ask[2].text == "Sit by the fire" and not N[0].ask[0].visible and not N[1].ask[0].visible and not G.ui.prompt.visible, "the prompt shows on the right view only (%s, %s)" % [N[2].ask[1].text, N[2].ask[2].text])
	await by(3, JOY_BUTTON_X); ok(P[2].mode == "free", "somebody else's X does nothing for you"); await by(5, JOY_BUTTON_X); ok(P[2].mode == "sit", "yours sits you down")
	P[1].position = P[2].position + Vector3(0.3, 0, 0.3); await sim(0.2); await by(3, JOY_BUTTON_X); await sim(0.3); var gap := P[1].position.distance_to(P[2].position); ok(P[1].mode == "sit" and gap > 0.7 and gap < 1.2, "the next one gets the place beside you (%.2f m)" % gap)
	P[3].position = P[2].position + Vector3(0.1, 0, 0.1); await sim(0.2); ok(N[3].ask[2].text != "Sit by the fire" or not N[3].ask[0].visible, "a full log is full"); await by(3, JOY_BUTTON_START); ok(page(P[1]) == "pause" and page(P[0]) == "", "anyone may pause, for themselves"); Desk.clear(); tidy(); _hands_off()

func t_views() -> void: # where the views go, and that there are only as many as you need
	for size: Vector2i in [Vector2i(1920, 1080), Vector2i(1365, 767), Vector2i(3440, 1440)]:
		for n in [2, 3, 4]: for up: bool in [false, true]:
			var r := Split.tiles(n, up, size); var fine: bool = r.size() == n
			for i in n: fine = fine and Rect2i(Vector2i.ZERO, size).encloses(r[i]) and r[i].size == r[0].size; fine = fine and range(i).all(func(j: int) -> bool: return not r[i].intersects(r[j]))
			if n == 4: fine = fine and r[3].end == size
			ok(fine, "%d views on %s%s" % [n, size, " stacked" if up and n == 2 else ""])
	fresh(); await sim(0.1); ok(not G.split.on and G.split.ports.is_empty() and not get_tree().root.disable_3d and G.split.visible == false, "alone there is no second view at all")
	for n in [2, 3, 4]:
		await crew(n); await sim(0.1); var sp := G.split; ok(sp.on and sp.ports.size() == n and sp.eyes.size() == n and sp.panes.size() == n and get_tree().root.disable_3d, "%d players, %d views" % [n, n]); ok(sp.spare.visible == (n == 3) and G.ui.list_p.visible == (n == 3), "the empty quarter shows the list only when there is one")
		var own := true; for i in n: for j in n: own = own and sp.eyes[i].get_cull_mask_value(11 + j) == (i == j); own = own and sp.eyes[i].global_position.distance_to(G.players[i].cam.global_position) < 0.01 and sp.ports[i].world_3d == get_viewport().world_3d
		ok(own, "each sees through their own eyes, and only their own aim")
	G.be(G.players[2]); G.ui.toast("only for you"); G.home(); G.ui.toast("for everyone"); ok(G.split.panes[2].toast_l.text == "only for you" and G.split.panes[1].toast_l.text != "only for you" and G.ui.toast_l.text == "for everyone", "messages find their reader")
	G.ui.say(G.main.npcs[0], "Hello you two!", 4.0); G.main.npcs[0].position = G.world.at(1, 27); spread(0, 30); await sim(0.6); ok(G.split.panes.all(func(q: Pane) -> bool: return q.talk.has(G.main.npcs[0])) and not G.ui.bubbles[G.main.npcs[0]].p.visible, "what somebody says can be read in every view")
	G.main.pause(); await frames(3); ok(G.split.on, "the pause menu lies over the views"); G.main.resume(); G.main.photo = true; await frames(3); G.main.photo = false; G.cfg.stacked = true; await crew(2); await sim(0.1); ok(G.split.panes[1].position.y > 100.0 and G.split.panes[1].position.x < 1.0, "or one above the other"); G.cfg.stacked = false
	G.main.to_title(); await frames(3); ok(not G.split.on and not get_tree().root.disable_3d and G.players.size() == 2, "the title is one picture again, and nobody is sent home"); tidy()

func t_couch() -> void: # anybody on the sofa: press a button and play, switch it off and you are gone
	fresh(); _hands(); while G.party.together(): G.party.leave(G.players[-1])
	var m := G.main; var g := G.party; m.using_pad = false; G.cfg.coat = 0; m.dress_player(false); play(); await sim(3.0); var P := func() -> Array: return G.players.map(func(p: Player) -> int: return p.dev)
	await by(3, JOY_BUTTON_Y); await sim(0.4); ok(G.players.size() == 1 and m.using_pad and G.pad.id == 3 and not G.split.on, "alone, the first controller you pick up is simply yours"); G.builds.set_down(G.player) if G.player.mode == "roll" else null; await sim(0.5)
	await by(5, JOY_BUTTON_A); await sim(0.4); ok(P.call() == [3, 5] and G.split.on and G.split.ports.size() == 2 and m.state == "play", "a button on a second one: logged in, two views, nobody had to stop %s" % [P.call()])
	await by(7, JOY_BUTTON_X); await sim(0.3); ok(P.call() == [3, 5, 7] and G.split.ports.size() == 3, "a third"); await by(9, JOY_BUTTON_START); await sim(0.3); ok(P.call() == [3, 5, 7, 9] and G.split.ports.size() == 4 and m.state == "play", "a fourth, with whatever button")
	await by(11, JOY_BUTTON_A); await sim(0.3); ok(G.players.size() == 4 and "full sofa" in G.ui.toast_l.text, "a fifth hears why not"); var coats := G.players.map(func(p: Player) -> int: return p.outfit[0]); var kept: Array = G.players[2].outfit.duplicate()
	spread(0, 30); await sim(0.1); var z := G.players[1].position; dev = 5; await push(JOY_AXIS_LEFT_Y, -1.0, 0.6); ok(G.flat(G.players[1].position - z).length() > 0.8, "and each moves its own child")
	Input.joy_connection_changed.emit(7, false); await sim(1.0); ok(m.state == "play" and not get_tree().paused and G.players.size() == 4 and "controller is off" in G.split.panes[2].toast_l.text, "one is switched off: the others play on, and that view says what is going on")
	await sim(3.4); ok(P.call() == [3, 5, 9] and G.split.ports.size() == 3 and G.split.panes.size() == 3 and G.main.sleds.size() == 3, "a moment later it is logged off, and the screen is shared by three %s" % [P.call()])
	Input.joy_connection_changed.emit(3, false); await sim(4.4); ok(P.call() == [5, 9] and G.split.ports.size() == 2 and G.players[0].outfit[0] == coats[1] and G.players[1].outfit[0] == coats[3], "even the first of you can go: the other two keep their clothes and their views"); ok(G.cfg.coat == 0, "and yours stays on its peg"); ok(G.player == G.players[0] and G.kids.has(G.players[0]) and G.kids.size() == 7, "nobody is left behind in the snow")
	z = G.players[0].position; dev = 5; await push(JOY_AXIS_LEFT_Y, -1.0, 0.6); ok(G.flat(G.players[0].position - z).length() > 0.8, "and they still have the right controllers in their hands")
	var same := G.players[1]; Input.joy_connection_changed.emit(9, false); await sim(1.5); await by(9, JOY_BUTTON_A); await sim(4.0); ok(G.players.size() == 2 and G.players[1] == same and same.dev == 9, "a hiccup is not goodbye")
	await by(3, JOY_BUTTON_A); await sim(0.3); ok(P.call() == [5, 9, 3] and G.players[2].peg in [0, 2], "come back whenever you like"); var other := G.players[2]; Input.joy_connection_changed.emit(3, false); await sim(4.4); ok(not is_instance_valid(other), "and go again")
	m.pause(); await frames(3); Input.joy_connection_changed.emit(9, false); await wait(4.6); ok(G.players.size() == 1 and G.players[0].dev == Player.ANY and G.pad.id == 5 and not G.split.on and not get_tree().root.disable_3d and m.using_pad, "one left, also from the pause menu: one big picture, and any controller is yours"); m.resume(); await sim(0.2)
	z = G.player.position; dev = 5; await push(JOY_AXIS_LEFT_Y, -1.0, 0.6); ok(G.flat(G.player.position - z).length() > 0.8 and G.player.kname == "You", "and the day goes on")
	var here: int = G.player.outfit[0]; await by(3, JOY_BUTTON_A); await sim(0.3); ok(G.players.size() == 2, "two again (%d, %d)" % [here, G.players[1].outfit[0]]); m.pause(); g.by = 3; G.ui.show_pause(); await frames(2); var out := G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text.begins_with("Log off")); ok(out.size() == 1 and G.players[1].kname in out[0].text, "with a cable you log off in the pause menu (%s)" % out[0].text); out[0].pressed.emit(); await sim(0.2); ok(G.players.size() == 1 and m.state == "play", "which does")
	m.to_title(); await frames(3); ok(G.players[0].peg == 0 and G.players[0].outfit[0] == 0, "on the title it is you again, in your own coat"); play(); await sim(0.2)
	# one controller that Windows sees twice
	m.using_pad = false; g._keys = -9.0; g._off = {}; await by(3, JOY_BUTTON_A); await sim(1.0); for q in 3: dev = 4; _jb(JOY_BUTTON_A, true); dev = 3; _jb(JOY_BUTTON_A, true); await frames(3); dev = 4; _jb(JOY_BUTTON_A, false); dev = 3; _jb(JOY_BUTTON_A, false); await sim(0.5)
	ok(G.players.size() == 1, "one controller that shows up twice stays one person")
	# keyboard and controller at the same time
	m.using_pad = false; await sim(2.0); key(KEY_W, true); await sim(0.2); await by(6, JOY_BUTTON_A); key(KEY_W, false); await sim(0.3); ok(P.call() == [Player.KEYS, 6], "a button while somebody else walks with the keys makes two of you %s" % [P.call()])
	Input.joy_connection_changed.emit(6, false); await sim(4.4); ok(G.players.size() == 1 and not m.using_pad, "back to the keyboard")
	# all at once
	m.using_pad = false; await sim(2.0); g._typed = -99.0; await by(3, JOY_BUTTON_A); await sim(0.3); await by(5, JOY_BUTTON_A); await sim(0.3); ok(G.players.size() == 2, "two"); for d in [3, 5]: Input.joy_connection_changed.emit(d, false)
	await sim(4.4); await frames(4); ok(G.players.size() == 1 and m.state == "pause" and "controllers are off" in _texts(), "everybody switches off: the game waits"); m.resume(); tidy(); _hands_off()

func t_asleep() -> void: # leaving in the middle of something
	fresh(); _hands(); await crew(3); var g := G.party; var P := G.players; spread(0, 30); await sim(0.2); await by(9, JOY_BUTTON_A); await sim(0.3); ok(P.size() == 4 and P[3].dev == 9 and P[3].position.distance_to(P[0].position) < 4.0, "in the middle of the day, next to the first of you")
	P[3].position = G.world.at(0, 30); G.turn(P[3], func() -> void: G.builds.start_roll(P[3])); dev = 9; await push(JOY_AXIS_LEFT_Y, -1.0, 3.0); ok(P[3].mode == "roll", "rolling a snowball"); var n := _balls_down(); Input.joy_connection_changed.emit(9, false); await sim(4.4); ok(P.size() == 3 and _balls_down() == n + 1, "whoever leaves puts it down for the others")
	var sl := G.main.sleds[1] as Sled; sl.mount(P[1]); await sim(0.2); ok(P[1].mode == "sled", "on a sled"); Input.joy_connection_changed.emit(3, false); await sim(4.4); ok(P.size() == 2 and G.main.sleds.all(func(q: Sled) -> bool: return q.rider == null), "and leaves the sled behind")
	G.main.start_fight(); await sim(5.0); ok(G.fight.state == "play" and P.all(func(p: Player) -> bool: return p.in_fight), "in a snowball fight"); Input.joy_connection_changed.emit(5, false); await sim(4.6); ok(P.size() == 1 and G.fight.state == "play" and P[0].in_fight, "the fight goes on without them"); G.fight.leave(); tidy(); _hands_off()

# ---------------------------------------------------------------- Lantern Lane
## Walks p to a point like somebody who looks where they are going. True when they got there.
func walk(p: Player, to: Vector3, secs := 14.0, near := 0.45) -> bool:
	var t := 0.0
	while G.flat(to - p.position).length() > near and t < secs: p.wish = G.flat(to - p.position).normalized(); p.run = true; await get_tree().physics_frame; t += 1.0 / 60.0
	p.wish = Vector3.ZERO; p.run = false; return t < secs
func t_lane() -> void: # follow the lamps, and stand in front of every shop
	fresh(); var p := G.player; at(0, 5, PI); await sim(0.3); var ok_ := true
	for q: Vector2 in Lane.WAY: ok_ = ok_ and await walk(p, G.world.at(q.x, q.y))
	ok(ok_ and Lane.inside(p.position), "along the path to the gate"); ok(G.goods.been, "and the lane says hello"); ok(G.world.lamps.size() <= 128, "%d lamps, 128 at most (rays.gd)" % G.world.lamps.size())
	for s: Array in Lane.SHOPS:
		var f := Lane.front(s); var there := true; var tent := absf(f.x - Lane.STABLE.x) < 2.6      # the stable stands in the middle of the street there: round it, along the fronts
		for q: Vector3 in [Vector3(Lane.STABLE.x - 3.8, 0, 34.4), Vector3(Lane.STABLE.x - 2.2, 0, f.z)] if tent else [Vector3(f.x, 0, 34.4 if f.z < 36.0 else 37.6)]: there = there and await walk(p, q)
		there = there and await walk(p, f, 6.0, 0.6); await sim(0.1); var o := G.main.options(); ok(there and o.size() > 1 and Goods.SHOP[s[0]][0] in o[1], "%s: %s" % [s[0], o[1] if o.size() > 1 else "nothing (%.1f, %.1f)" % [p.position.x, p.position.z]])
		var k: Keeper = G.main.keepers[s[0]]; ok(k.global_position.distance_to(p.position) < 3.0 and k.kname == Goods.SHOP[s[0]][1], "%s is behind the counter (%.1f m)" % [k.kname, k.global_position.distance_to(p.position)])
	ok(await walk(p, G.world.at(47.0, 36.0)), "to the far end"); for q: Vector2 in [Vector2(60, 36), Vector2(36, 60), Vector2(36, 20)]: await walk(p, G.world.at(q.x, q.y), 4.0); ok(Lane.off(p.position.x, p.position.z) < 0.1 or p.position.distance_to(Vector3(World.HOME.x, p.position.y, World.HOME.y)) <= World.REACH + 0.1, "nobody falls off the edge (%.1f, %.1f)" % [p.position.x, p.position.z])
	p.position = G.world.at(20, 36); ok_ = true; for i in range(Lane.WAY.size() - 1, -1, -1): ok_ = ok_ and await walk(p, G.world.at(Lane.WAY[i].x, Lane.WAY[i].y))
	ok(ok_, "and home again"); ok(G.goods.wild.size() >= 8 and G.goods.wild.all(func(q: Dictionary) -> bool: return World.within(q.p.x, q.p.z) == Vector2(q.p.x, q.p.z)), "%d pine cones lie about this morning" % G.goods.wild.size())
	var c: Dictionary = G.goods.wild[0]; var had := G.goods.cones; p.position = G.world.at(c.p.x + 1.4, c.p.z); await walk(p, c.p, 4.0, 0.3); await sim(0.1); ok(G.goods.cones == had + 1 and c not in G.goods.wild, "one of them is in your pocket now")

func t_goods() -> void: # every single thing in every shop: buy it, use it, put it away
	fresh(); var g := G.goods; var p := G.player; g.own = {}; g.use = {}; g.cones = 0; g.furnish(); var ids := {}; for q: Array in Goods.LIST: ids[q[0]] = 1
	ok(ids.size() == Goods.LIST.size() and Goods.LIST.size() >= 55, "%d different things" % ids.size()); ok(Goods.LIST.all(func(q: Array) -> bool: return Goods.SHOP.has(q[1]) and q[3] > 0) and Goods.SHOP.keys().all(func(s: String) -> bool: return (Grocer.goods(s).size() >= 30 if Grocer.has(s) else Goods.of(s).size() >= 3) and not Lane.shop(s).is_empty()), "on %d shelves, none of them bare" % Goods.SHOP.size())
	ok(Goods.LIST.all(func(q: Array) -> bool: return Shelf.PIX.has(q[0]) or Shelf.PIX.has(q[4]) or q[4] in ["hat", "coat", "scarf"]), "each with a picture"); ok(Shelf.PIX.values().all(func(a: Array) -> bool: return a.all(func(r: String) -> bool: return r.length() == (a[0] as String).length())), "and no picture has a dent")
	var said := g.take("train"); ok(g.cones == 0 and not g.has("train") and "45 more" in said, "too dear for now: %s" % said)
	for q: Array in Goods.LIST:
		g.cones = 100; g.take(q[0]); await frames(1); var fine: bool = g.cones == 100 - int(q[3]) and g.has(q[0]) == Goods.keeps(q)
		if Goods.keeps(q) and q[4] != "book": fine = fine and g.on(q, p); g.take(q[0]); fine = fine and not g.on(q, p) and g.cones == 100 - int(q[3]); g.take(q[0]); fine = fine and g.on(q, p)
		if q[4] in ["hat", "coat", "scarf"]: fine = fine and p.outfit[{"coat": 0, "scarf": 1, "hat": 2}[q[4]]] == q[5]
		ok(fine, "%s (%d)" % [q[2], q[3]])
	await sim(0.5); ok(p.zest > 0.0 and p.spring > 0.0 and p.petals > 0.0 and p.steam > 0.0 and p.warm > 0.0, "a stomach full of everything"); ok(g.posies == 1 and g.salted, "a flower in hand, green fire")
	at(0, 30, 0.0); p.vel = Vector3.ZERO; await sim(0.2); p.hop(); var top := 0.0; for i in 70: await get_tree().physics_frame; top = maxf(top, p.position.y - G.world.ground(p.position.x, p.position.z))
	ok(top > 1.3, "cloud cake: %.2f m high" % top); p.spring = 0.0; p.zest = 0.0; await sim(0.3); p.hop(); var low := 0.0; for i in 70: await get_tree().physics_frame; low = maxf(low, p.position.y - G.world.ground(p.position.x, p.position.z))
	ok(low < 1.0, "without it %.2f m" % low); p.yaw = 0.0; p.ammo = 3; p.throw_at(Vector3(0, 6, -9)); ok(G.balls.live.back().tint != Color.WHITE and G.balls.live.back().node.material_override != null, "a coloured snowball"); await sim(2.0)
	var pip: Npc = G.main.npcs.filter(func(n: Npc) -> bool: return n.kname == "Pip")[0]; G.friends.near.clear(); var o: Array = G.main._talk(pip); ok("flower" in o[1], o[1]); o[2].call(); ok(g.posies == 0 and "flower" not in G.main._talk(pip)[1], "Pip has it now, and wants to talk")
	# the purse
	fresh(); g.paid = {}; g.cones = 0; for i in 40: G.main.task("trees"); G.main.task("snowman"); G.main.task("mittens")
	ok(g.cones == 12 + 9 + 48 + int(g.paid.get("line", 0)) * 3, "forty times the same thing: %d cones, and that is enough for one day" % g.cones); var was := g.cones; G.main.task("trees"); ok(g.cones == was, "no more today"); g.morning(); G.main.task("trees"); ok(g.cones == was + 1, "but tomorrow again")
	# write it down, forget it, read it back
	var d := g.dump().duplicate(true); g.own = {}; g.use = {}; g.cones = 3; for k: Dictionary in g.kits: k.ball = ""
	g.restore(d); ok(g.cones == d.cones and g.own.size() == d.own.size() and g.use == d.use and G.players[0].kit.ball == d.kits[0].ball and d.kits[0].ball != "", "everything is remembered (%d things)" % g.own.size()); g.restore({"cones": 5, "own": {"nonsense": true, "bun": true}, "use": {"tune": "t_lane"}}); ok(not g.has("nonsense") and g.use.tune == "", "a strange save does no harm")
	# clothes you do not have cannot be put on by accident
	g.own = {}; var got := {}; for i in 30: got[g.next("hat", i % 5, 1)] = 1
	ok(got.keys().max() <= 4, "the shops' hats stay in the shops"); G.cfg.hat = 4; G.ui.show_wardrobe(); await frames(2); for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.has_meta("key") and b.get_meta("key") == "hat": b.pressed.emit()
	ok(G.cfg.hat == 0, "also in the wardrobe"); await crew(4); for i in 14: for q in G.players: G.party.change(q, 0, 1); G.party.change(q, 1, 1); G.party.change(q, 2, 1); ok(q.outfit[0] < 8 and q.outfit[1] < 8 and q.outfit[2] < 5, "") if q.outfit[0] > 7 else null
	ok(G.players.all(func(q: Player) -> bool: return q.outfit[0] < 8 and q.outfit[2] < 5), "and on the Play together page"); tidy(); g.use = {}; g.furnish(); G.cfg.hat = 0

func t_shoppad() -> void: # shopping with nothing but a controller, two of you
	fresh(); _hands(); G.main.using_pad = true; var g := G.goods; g.own = {}; g.use = {}; g.cones = 30; await crew(2); spread(0, 30); var p := G.players[1]; var f := Lane.front(Lane.shop("hats")); p.position = G.world.at(f.x, f.z); await sim(0.4)
	await by(3, JOY_BUTTON_X); await frames(4); ok(G.main.state == "play" and page(p) == "shop" and page(G.players[0]) == "", "X opens the shop for whoever stands there, and for nobody else"); G.main.using_pad = true; await frames(2)
	var owner_ := func() -> String: return on(p)
	ok(owner_.call() == "antlers", "the first thing on the shelf (%s)" % owner_.call()); await by(3, JOY_BUTTON_DPAD_RIGHT); await by(3, JOY_BUTTON_A); await frames(3); ok(g.has("bunny") and p.outfit[2] == 6 and G.players[0].outfit[2] != 6 and g.cones == 12, "bought and worn, by the one who bought it"); ok(owner_.call() == "bunny", "and the choice stays where it was")
	await by(3, JOY_BUTTON_DPAD_DOWN); await by(3, JOY_BUTTON_A); await frames(3); ok(g.cones == 12 and Desk.of(p).menu.find_children("*", "Label", true, false).any(func(l: Label) -> bool: return "more pine cones" in l.text), "not enough for that one yet"); await by(3, JOY_BUTTON_B); await sim(0.2); ok(G.main.state == "play" and Desk.of(p) == null, "B goes back to the street"); ok(p.outfit[2] == 6, "with the ears on")
	for q: Array in Lane.SHOPS: # and nothing on any shelf is out of reach
		Shelf.who = p; Shelf.open(q[0]); await frames(4); var all: Array[Control] = []
		for c: Control in G.ui.menu.find_children("*", "Control", true, false): if c.focus_mode == Control.FOCUS_ALL and c.is_visible_in_tree() and not c.is_queued_for_deletion(): all.append(c)
		var first := all[0]; var seen := {first: 1}; var todo := [first]
		while not todo.is_empty(): var c: Control = todo.pop_back(); for s: Side in [SIDE_TOP, SIDE_BOTTOM, SIDE_LEFT, SIDE_RIGHT]: var n := c.find_valid_focus_neighbor(s); if n and not seen.has(n): seen[n] = 1; todo.append(n)
		var size := (G.ui.menu.get_child(-1) as Control).size; ok(seen.size() == all.size() and size.y <= 720.0 and size.x <= 1280.0, "%s: %d buttons within reach, page %d x %d" % [q[0], all.size(), size.x, size.y])
	G.main.resume(); for q: Array in Goods.LIST: if Goods.keeps(q): g.own[q[0]] = true
	Shelf.things(G.ui.show_pause); await frames(4); var big := (G.ui.menu.get_child(-1) as Control).size; ok(big.y <= 720.0 and big.x <= 1280.0, "everything there is fits on one page (%d x %d)" % [big.x, big.y]); g.own = {}; g.use = {}; g.furnish(); tidy(); _hands_off()

func t_sides() -> void: # who throws at whom
	for n in range(1, 5):
		for rivals: bool in [false, true]:
			for r in 6:
				var s := Fight.sides(n, rivals, r); var all: Array = s[0] + s[1]; all.sort(); pass
				if all != range(n) or rivals and n > 1 and (s[0].is_empty() or s[1].is_empty()) or not rivals and not s[1].is_empty(): ok(false, "sides for %d, round %d: %s" % [n, r, s])
	var with := {}; for r in 3: with[Fight.sides(4, true, r)[0][1]] = true
	ok(with.size() == 3, "four against each other: everybody gets to team up with everybody"); with = {}; for r in 3: with[Fight.sides(3, true, r)[0][0]] = true
	ok(with.size() == 3, "three: everybody is on the small side once (a friend helps out)")
	fresh(); ok(G.fight.who_plays() == "You, Juniper and Bram against Wren, Otis and Pip.", "alone, as always (%s)" % G.fight.who_plays())
	for n in [2, 3, 4]:
		for rivals: bool in [false, true]:
			G.cfg.rivals = rivals; await crew(n); G.fight.begin(); await sim(0.2); var f := G.fight; var a := f.warm_team.size(); var both := f.warm_team + f.cool_team
			ok(a == f.cool_team.size() and a == Fight.strong(n) and G.players.all(func(p: Player) -> bool: return p in both and p.in_fight), "%d players %s: %d a side, all of you in" % [n, "against each other" if rivals else "together", a]); ok((G.players.any(func(p: Player) -> bool: return p in f.cool_team)) == rivals, "on the right sides"); ok((f.fan != null) == (both.size() < n + 5) and both.size() + (1 if f.fan else 0) == n + 5, "and whoever is left over watches")
			f.leave()
	G.cfg.rivals = false; tidy()
func _brawl(n: int, rivals: bool) -> void: # a whole match, everybody throwing
	fresh(); G.cfg.rivals = rivals; G.cfg.difficulty = 1; G.cfg.game = 0; await crew(n); var f := G.fight; var r := await _match()
	var sum := 0; for p in G.players: sum += p.bonks
	print("    %d players %s: rounds %s, bonks %s in %.0f s, %s" % [n, "against each other" if rivals else "together", r.wins, r.sum, r.t, f.landed()])
	ok(f.state == "end", "a match that ends"); ok(sum >= 3 and sum <= r.sum[0] + r.sum[1], "bonks counted for each of you (%d)" % sum); ok(f.prizes.size() == maxi(3, n) and range(n).all(func(i: int) -> bool: return f.prizes[i][0] in G.players), "a prize for every one of you"); f.leave(); await sim(0.3); ok(f.state == "off" and G.players.all(func(p: Player) -> bool: return not p.in_fight), "and everyone is friends again"); G.cfg.rivals = false; tidy()
func t_brawl2() -> void: await _brawl(2, true)
func t_brawl3() -> void: await _brawl(3, true)
func t_brawl4() -> void: await _brawl(4, true)
func t_brawl4b() -> void: await _brawl(4, false)
func t_brawl2b() -> void: await _brawl(2, false)
func t_brawl3b() -> void: await _brawl(3, false)

func t_shared() -> void: # one village, one day, one cat
	fresh(); _hands(); await crew(3); var P := G.players; var m := G.main; var f := G.friends; var c := G.cat
	# two friends, two of you
	for k in m.npcs: k.mode = "free"; k.act = "idle"; k.act_t = 999.0; k.position = G.world.at(-20 + m.npcs.find(k) * 3, 36); k.goal = k.position
	spread(-10, 26); var j: Npc = m.npcs[0]; var b: Npc = m.npcs[1]; j.position = G.world.at(-10, 24.6); b.position = G.world.at(-7, 24.6); G.dog.position = G.world.at(20, 0); _cat_at(20, 20); await sim(0.3)
	await by(3, JOY_BUTTON_X); ok(f.who == b and f.talker == P[1], "the second of you talks to Bram"); G.be(P[0]); ok(not f.can_talk(j), "one story at a time: the first waits, or listens"); G.home(); await sim(0.3); ok(G.split.panes[0].talk.has(b) and G.split.panes[1].talk.has(b), "and can read along"); var g2 := 0
	while f.who and g2 < 12: await by(3, JOY_BUTTON_X); await sim(1.4); g2 += 1
	f.stop(); G.be(P[0]); ok(f.can_talk(j), "then it is the other's turn"); G.home()
	# the cat picks one of you
	spread(0, 30); _cat_at(6.5, 31); await sim(0.5); ok(c.pal == P[2], "the cat minds whoever is nearest (%s)" % c.pal.kname); c.trust = 2; var s := G.world.seats[1]; _cat_at(s.x * 1.7, s.z * 1.7); G.turn(P[2], func() -> void: P[2].sit_at(s, -s)); await sim(22.0); ok(c.act == "lap" and c.pal == P[2] and P[2].lap != 0 and P[0].lap == 0, "and sleeps on that lap (%s)" % c.act)
	P[1].position = P[2].position + Vector3(0.6, 0, 0.3); await sim(1.0); ok(c.act == "lap" and c.pal == P[2], "somebody walks up: it stays"); G.party.leave(P[2]); await sim(0.4); ok(c.act != "lap" and c.position.y < G.world.ground(c.position.x, c.position.z) + 0.3 and c.pal in P, "its lap goes home: it jumps down"); await sim(1.0)
	# the dog goes with whoever threw last
	G.party.join(5); spread(0, 30); P[2].position = G.world.at(22, 30); G.dog.position = G.world.at(1, 31); G.dog.pal = P[0]; await sim(0.5); G.turn(P[1], func() -> void: G.dog.ball_landed(G.world.at(5, 24))); ok(G.dog.pal == P[1] and G.dog.mode == "chase", "Biscuit fetches for the one who threw")
	# snowballs between you, and a list you finish together
	spread(0, 30); await sim(0.2); P[0].ammo = 3; P[1].position = G.world.at(0, 25); P[1].safe = 0.0; var hit := P[0].bonks; G.turn(P[0], func() -> void: P[0].throw_at(Vector3(0, 2.2, -13))); await sim(1.0); ok(P[1].stun > 0.0 or G.split.panes[1]._frost > 0.0, "a snowball between friends lands, frost on that view only"); ok(G.split.panes[2]._frost <= 0.0, "not on the third")
	# to bed together
	var n := G.days.n; m.sleep(); await sim(7.0); ok(G.days.n == n + 1 and m.state == "play", "one bedtime for everyone"); ok(P.size() == 3 and P[1].position.distance_to(P[0].position) < 6.0 and P[2].position.distance_to(P[0].position) < 6.0 and P[1].position.distance_to(P[2].position) > 0.5, "and you all come out of the same door"); ok(G.days.book.size() > 0, "one diary"); tidy(); _hands_off()

# ---- pictures of several players
func _look(p: Player, x: float, z: float, yaw: float, pitch := -0.16) -> void: p.position = G.world.at(x, z); p.yaw = yaw; p.cam_yaw = yaw; p.cam_pitch = pitch; p.vel = Vector3.ZERO; p.reset_physics_interpolation()
func s_page() -> void:
	G.main.using_pad = false; G.ui.show_together(G.ui.show_title); for d in [3, 5]: G.party.join(d)
	G.ui.show_together(G.ui.show_title); await wait(1.2)
func s_page4() -> void:
	G.main.using_pad = false; G.ui.show_together(G.ui.show_title); for d in [3, 5, 7]: G.party.join(d)
	G.party.changed(5, false); G.ui.show_together(G.ui.show_title); await wait(1.2)
func s_two() -> void:
	await crew(2); _cap(true); G.world.set_time(0.12); var P := G.players; _look(P[0], 1.5, 11.0, 0.35); _look(P[1], -1.4, 9.0, -0.7); G.dog.position = G.world.at(0.2, 8.6); await wait(1.2); P[1].wave = 2.0; await wait(0.3)
func s_stacked() -> void: G.cfg.stacked = true; await s_two(); G.cfg.stacked = false
func s_three() -> void:
	await crew(3); _cap(true); G.world.set_time(0.64); var P := G.players; var s := G.world.seats[6]; _look(P[1], 3, 5, 0); G.turn(P[1], func() -> void: P[1].sit_at(s, -s)); _look(P[2], 2.6, 14.0, 0.3); _look(P[0], -4.0, 10.0, -0.6); G.ui.say(G.main.npcs[0], "Is that all three of you? Budge up!", 9.0); await wait(1.6)
func s_quad() -> void:
	await crew(4); _cap(true); G.world.set_time(0.20); var P := G.players; _look(P[0], 2.0, 12.0, 0.25); _look(P[2], -28.5, 5.5, 0.8); _look(P[3], 7.0, 33.0, 0.5); G.turn(P[3], func() -> void: G.builds.start_roll(P[3])); P[3].roll.r = 0.62
	var sl: Sled = G.main.sleds[1]; P[1].position = sl.position; sl.mount(P[1]); await wait(2.6)
func s_shopping() -> void: # four of you on Lantern Lane, one of them in the saddle
	await crew(4); _cap(true); G.cfg.time = 3; G.world.set_time(0.64); var P := G.players; var u := G.uni; u.restore({"met": true, "title": "Comet", "offered": true}); u.position = G.world.at(24.0, 35.6); u.yaw = -PI / 2; _look(P[1], 24.0, 35.6, -PI / 2 + 0.25, -0.1); G.turn(P[1], u.mount.bind(P[1])); _look(P[0], 27.0, 37.6, -PI / 2 - 0.1, -0.05); _look(P[2], 39.8, 38.4, PI, -0.05); _look(P[3], 34.0, 33.6, 0.35, -0.05); G.dog.position = G.world.at(30, 37); await wait(1.4)
func s_vs() -> void: # everybody against everybody
	G.cfg.rivals = true; await crew(4); _cap(true); G.world.set_time(0.16); G.fight.begin(); G.fight.state = "play"; G.ui.big(""); await wait(1.4)
	for p in G.players: var o := G.fight.pick_foe(p); if o: p.cam_yaw = G.yaw_of(o.position - p.position); p.yaw = p.cam_yaw; p.charge = 0.7
	await wait(0.35); G.cfg.rivals = false
func s_vsmenu() -> void: await crew(4); G.cfg.rivals = true; G.main.pause(); G.ui.show_fight(G.ui.show_pause); await wait(0.6); _cap(true); G.cfg.rivals = false
func s_views() -> void: # what one to four views cost on whatever draws this: --n=2, --cheap for simpler shadows
	var n := 1; for a in args: if a.begins_with("--n="): n = int(a.substr(4))
	G.cfg.smooth = false; await crew(n); spread(-3.0, 9.0); await frames(20)
	if args.has("--cheap"): G.world.sun.directional_shadow_max_distance = 34.0
	if args.has("--noshadow"): G.world.sun.shadow_enabled = false
	_cap(false); await frames(2); var t := Time.get_ticks_usec(); await frames(3); print("    %d views %s: %.0f ms a frame, %d triangles, %d draws" % [n, "cheap" if args.has("--cheap") else ("noshadow" if args.has("--noshadow") else ""), (Time.get_ticks_usec() - t) / 3000.0, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)]); _cap(true); get_tree().quit()
# ---- 3.5
func s_lane() -> void: play(); G.world.set_time(0.10); at(21.5, 37.2, -PI / 2, 0.02); G.dog.position = G.world.at(22, 34); await wait(0.8)
func s_lane2() -> void: play(); G.cfg.time = 3; G.world.set_time(0.64); at(21.5, 35.0, -PI / 2 - 0.05, 0.04); G.dog.position = G.world.at(20, 34); await wait(0.8)
func s_lane3() -> void: play(); G.world.set_time(0.30); G.main.photo = true; G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), Vector3(16, 15, 52)).looking_at(Vector3(36, 1.0, 36)); G.cam.fov = 56; await frames(4)
func s_laneshop() -> void: play(); G.world.set_time(0.16); at(25.3, 34.2, 0.35, -0.04); G.dog.position = G.world.at(40, 34); await wait(0.8)
func _rich() -> void: var g := G.goods; g.cones = 64; for q: Array in Goods.LIST: if Goods.keeps(q): g.own[q[0]] = true
func s_shopcoats() -> void: play(); at(35.0, 33.0, 0.0); G.goods.cones = 26; G.goods.own = {"mint": true, "coral": true}; G.player.outfit[1] = 10; G.main.dress(G.player, false); Shelf.who = G.player; G.main.state = "pause"; Shelf.open("coats", "lilac"); await wait(0.6)
func s_shoptoys() -> void: play(); at(39.0, 38.8, PI); G.goods.cones = 26; Shelf.who = G.player; G.main.state = "pause"; Shelf.open("toys", "", "That's yours now."); await wait(0.6)
func s_things() -> void: play(); at(35.0, 33.0, 0.0); _rich(); Shelf.who = G.player; G.main.state = "pause"; Shelf.things(G.ui.show_pause); await wait(0.6)
func s_hats() -> void:
	play(); G.world.set_time(0.12); G.main.photo = true; var a: Array[Kid] = [G.player]; for n in G.main.npcs: a.append(n)
	for i in 6: var k := a[i]; var d := k.look.duplicate(); d.hat = [5, 6, 7, 8, 9, 10][i]; k.dress(d)
	G.main.state = "x"; for i in 6: a[i].mode = "free"; a[i].position = G.world.at(-7.0 + i * 0.85, 31.0); a[i].yaw = PI; a[i].wish = Vector3.ZERO; a[i].vel = Vector3.ZERO; a[i].set_physics_process(false)
	for n in G.main.npcs: n.act = "post"; n.goal = n.position; n.act_t = 99.0
	G.dog.position = G.world.at(-9, 40); await wait(0.5); for i in 6: a[i].position = G.world.at(-7.0 + i * 0.85, 31.0); a[i].yaw = PI
	G.cam.global_transform = Transform3D(Basis(), G.world.at(-4.9, 34.6, 1.35)).looking_at(G.world.at(-4.9, 31.0, 1.0)); G.cam.fov = 48.0; await frames(3)
func _counter(id: String) -> void:
	play(); G.world.set_time(0.12); var f := Lane.front(Lane.shop(id)); at(f.x, f.z, 0.0); G.dog.position = G.world.at(50, 41); await wait(1.0); G.main.photo = true; G.player.visible = false; G.main.state = "x"; var s := Lane.shop(id); var b := Lane.behind(s); var o := (f - b).normalized()
	G.cam.global_transform = Transform3D(Basis(), b + G.flat(f - b) * 1.05 + Vector3.UP * 1.25).looking_at(b + Vector3.UP * 0.85); G.cam.fov = 50.0; await frames(3)
func s_k1() -> void: await _counter("bakery")
func s_k2() -> void: await _counter("hats")
func s_k3() -> void: await _counter("coats")
func s_k4() -> void: await _counter("sweets")
func s_k5() -> void: await _counter("balls")
func s_k6() -> void: await _counter("pets")
func s_k7() -> void: await _counter("sleds")
func s_k8() -> void: await _counter("music")
func s_k9() -> void: await _counter("toys")
func s_k10() -> void: await _counter("home")
func s_k11() -> void: await _counter("flowers")
func s_k12() -> void: await _counter("books")
func s_door() -> void:
	play(); _rich(); for k: String in ["wheels", "roses", "birds", "stars", "icelamps", "swan", "train", "d_hat", "c_bell"]: G.goods.use[k] = true
	G.goods.use.dog = "d_blue"; G.goods.furnish(); G.world.set_time(0.12); var q := G.days.home * Vector3(0.4, 0, 9.5); at(q.x, q.z, G.days.home.basis.get_euler().y, -0.06); G.dog.position = G.days.home * Vector3(-1.2, 0, 6.5); await wait(0.8)
## The unicorn, up close and from the side. `v` metres a second along +x, seen from the south.
func _pony(x_: float, z: float, v: float, side := 3.1, up := 0.9, ride := false, tod := 0.12) -> void:
	var x := x_; if G.uni.rider: G.uni.dismount()
	play(); G.world.set_time(tod); G.uni.met = true; G.uni.title = "Moonbeam"; G.goods.own["u_ribbon"] = true; G.goods.use["u_ribbon"] = true; G.goods.furnish(); G.uni._rug.visible = true; at(x - 3.0, z + 6.0, 0.0); G.dog.position = G.world.at(x - 9, z + 9); G.uni.position = G.world.at(x - v * 1.2, z); G.uni.yaw = -PI / 2; G.uni.act = "stay"; G.uni.t = 99.0; G.uni.reset_physics_interpolation()
	if ride: G.uni.mount(G.player); G.player.wish = Vector3(1, 0, 0); G.player.run = v > 6.0; G.uni.sp = v
	await wait(1.2); G.main.photo = true; G.main.state = "x"; var p := G.uni.position; G.cam.global_transform = Transform3D(Basis(), p + Vector3(0.9, up, side)).looking_at(p + Vector3(0.05, 0.72 if not ride else 0.95, 0)); G.cam.fov = 44.0; await frames(3)
func s_u1() -> void: await _pony(-3, 5.5, 0.0)
func s_u2() -> void: await _pony(-3, 5.5, 4.4, 3.4, 1.0, true)
func s_u3() -> void: await _pony(-3, 5.5, 9.0, 3.8, 1.0, true)
func s_u4() -> void: await _pony(-3, 5.5, 0.0, 1.9, 1.1, false, 0.62)
func s_urear() -> void: play(); at(47.2, 36.0, -PI / 2, -0.05); G.world.set_time(0.12); G.uni.yaw = PI / 2; await wait(0.4); G.uni.befriend(); await wait(0.95)
func s_uride() -> void: play(); G.uni.met = true; G.uni._rug.visible = true; at(24, 36, -PI / 2, -0.12); G.world.set_time(0.12); G.uni.position = G.player.position; G.uni.yaw = -PI / 2; G.uni.mount(G.player); G.player.wish = Vector3(1, 0, 0); await wait(1.4)
func s_upet() -> void: play(); G.uni.met = true; G.uni._rug.visible = true; at(-6, 9, 0.6, -0.1); G.world.set_time(0.12); var f := G.player.position + Vector3(-0.8, 0, -0.95); G.uni.position = G.world.at(f.x, f.z); G.uni.yaw = G.yaw_of(G.player.position - G.uni.position); G.uni.do_pet(); await wait(1.3)
func _him(q: Array, from: Vector3, look := 1.0) -> void:
	play(); G.world.set_time(0.12); var p := G.player; at(from.x, from.z, G.yaw_of(q[1] - from), -0.05); await wait(0.3); G.santa.hide_at(q, p); G.santa._eyes = -99.0; await wait(1.0); G.main.photo = true; G.player.visible = false; G.main.state = "x"; var a := G.santa.position; G.cam.global_transform = Transform3D(Basis(), G.world.at(from.x, from.z, 1.2)).looking_at(a + Vector3.UP * look); G.cam.fov = 34.0; await frames(3)
func s_h1() -> void: var s := Lane.shop("bakery"); var q: Array = G.santa.places(G.player)[0]; await _him(q, Vector3(20.5, 0, 36.5))
func s_h2() -> void: play(); at(30, 34.5, 0.0); var q: Array = G.santa.places(G.player).filter(func(o: Array) -> bool: return "fountain" in o[0])[0]; await _him(q, Vector3(30, 0, 34.5), 0.8)
func s_h3() -> void: play(); at(38, 36.5, 0.0); var q: Array = G.santa.places(G.player).filter(func(o: Array) -> bool: return "lamp" in o[0])[1]; await _him(q, Vector3(38, 0, 36.5))
func s_h4() -> void: play(); G.world.set_time(0.12); at(-5, 9, 0.0, -0.05); G.santa.hide_at(["behind you", Vector3(-5, 0, 6.6), PI, Vector3(-4, 0, 6.6), false], G.player); G.santa.peeking = false; G.santa._noticed(); await wait(1.0); G.main.photo = true; G.player.visible = false; G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), G.world.at(-5.0, 9.6, 1.2)).looking_at(G.santa.position + Vector3.UP * 0.9); G.cam.fov = 40.0; await frames(3)
func s_h5() -> void: play(); G.world.set_time(0.12); at(-5, 9, 0.0, -0.2); var m := G.santa._gift(); G.main.add_child(m); m.position = G.world.at(-5.6, 7.4); G.santa.parcels.append(m.position); G.santa._boxes.append(m); await wait(0.6)

# ---------------------------------------------------------------- the unicorn
func t_uni() -> void: # a stranger with an apple, a name, a pat, a ride
	fresh(); var u := G.uni; var p := G.player; u.restore({}); u.t = 99.0; ok(not u.met and u.position.distance_to(Unicorn.home()) < 0.1, "it lives in the round stable"); G.goods.paid = {}
	G.days.today = ["uni", "ride", "lane"]; at(44, 36, -PI / 2); await sim(0.3); ok(G.days.done("lane"), "the idea: look at the lane"); ok(u.offer(p).is_empty(), "from the street you can only look"); ok(await walk(p, G.world.at(Lane.STABLE.x - 1.05, 36.0), 8.0, 0.3), "you can walk right in"); await sim(0.2); var o := G.main.options(); ok(o.size() > 1 and "apple" in o[1], "and hold out an apple"); o[2].call(); await sim(0.3)
	ok(u.met and u._shot != null and u._shot.name == "rear", "up it goes"); ok(G.days.story().any(func(q: String) -> bool: return "unicorn" in q), "that is worth a line in the diary"); await sim(2.4); ok(u._shot == null or u._shot.name != "rear", "and down again")
	o = G.main.options(); ok("name" in o[1], "who are you? (%s)" % o[1]); G.main._name_uni(); await frames(2); ok(G.main.state == "pause" and "unicorn called" in _texts() and G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text in ["Marzipan", "Sir Sparkle", "Clementine"]).size() == 3, "eight ideas"); G.uni.christen("Comet"); G.main.resume(); await sim(0.2); ok(u.title == "Comet", "Comet it is")
	p.position = u.position + G.fwd(u.yaw) * 1.05; await sim(0.05); o = G.main.options(); ok("Pet Comet" in o[1], "at its nose: %s" % o[1]); var had := G.goods.cones; o[2].call(); await sim(1.0); ok(u.pet > 0.0 and G.goods.cones == had + 1 and u._pose.v[Moves.NB] > 0.9, "it shuts its eyes"); await sim(2.4)
	u.t = 99.0; u.act = "stay"; p.position = u.position + Basis(Vector3.UP, u.yaw) * Vector3(0.85, 0, 0.2); await sim(0.05); o = G.main.options(); ok("Climb on Comet" in o[1], "at its side: %s" % o[1]); o[2].call(); await sim(0.4); ok(p.mode == "ride" and u.rider == p and p.position.y > u.position.y + 0.4, "up you get")
	ok(G.days.done("uni"), "the idea: pet it")
	# out of the stable, down the lane and home, at a gallop
	var way := [Vector2(44, 36), Vector2(38.5, 36.0), Vector2(33.0, 36.0), Vector2(20, 36), Vector2(13.0, 30.5), Vector2(7.4, 22.5), Vector2(7.0, 15.5), Vector2(4.2, 8.0)]; p.run = true; var top := 0.0; var t := 0.0; var good := true; way[1] = Vector2(38.0, 34.0); way[2] = Vector2(33.5, 34.0)
	for q: Vector2 in way:
		var to := G.world.at(q.x, q.y); var t0 := t
		while G.flat(to - u.position).length() > 0.9 and t - t0 < 12.0: p.wish = G.flat(to - u.position).normalized(); p.run = true; await get_tree().physics_frame; t += 1.0 / 60.0; top = maxf(top, u.vel.length()); good = good and p.position.distance_to(u.position) < 1.0
		good = good and t - t0 < 12.0
	ok(good, "all the way home on its back in %.1f s" % t); ok(top > 8.5 and top < 11.0, "%.1f m a second at best" % top); ok(G.days.log.get("rode", 0.0) > 45.0, "%d m, says the diary" % G.days.log.get("rode", 0.0)); ok(G.days.done("ride"), "the idea: a ride"); ok(G.days.story().any(func(q: String) -> bool: return "Comet carried me" in q), "with its name"); p.wish = Vector3.ZERO; p.run = false; await sim(1.4); ok(u.sp < 0.2, "it stops when you do"); ok("Hop off" in G.main.options()[1], "hop off")
	u.leap(); var high := 0.0; for i in 90: await get_tree().physics_frame; high = maxf(high, u.position.y - G.world.ground(u.position.x, u.position.z))
	ok(high > 1.2 and not u.air, "over anything: %.2f m" % high)
	# snowballs from the saddle
	p.ammo = 0; p.start_pack(); await sim(0.7); ok(p.ammo == 1, "you can pack snow up there"); var b := G.balls.live.size(); p.throw_at(G.fwd(p.yaw) * 12.0 + Vector3.UP * 3.0); await sim(0.1); ok(G.balls.live.size() == b + 1, "and throw it"); await sim(1.5); ok(p.mode == "ride", "without falling off"); p.bonk(Vector3(1, 0, 0), true); await sim(0.4); ok(p.mode == "ride", "even a snowball does not throw you")
	u.dismount(); await sim(0.3); ok(p.mode == "free" and u.rider == null and p.position.distance_to(u.position) < 1.6 and absf(p.position.y - G.world.ground(p.position.x, p.position.z)) < 0.1, "both feet on the snow"); ok(not G.uni.offer(p).is_empty(), "and it is still there")

func t_unifriend() -> void: # it comes along, and never gets in the way
	fresh(); var u := G.uni; var p := G.player; u.restore({"met": true, "title": "Comet", "offered": true, "rides": 5}); ok(u.position.distance_to(G.days.home.origin) < 11.0, "in the morning it waits outside your door"); ok(G.flat(G.world.push_out(u.position, 0.36) - u.position).length() < 0.05, "with room to stand"); var door := G.days.step_out(); ok(G.flat(u.position - door).length() > 1.6, "but not in the doorway (%.1f m)" % G.flat(u.position - door).length())
	at(0, 30, 0.0); u.position = G.world.at(0, 26); u.act = "stay"; u.t = 99.0; for to: Vector2 in [Vector2(-14, 24), Vector2(-24, 6), Vector2(-8, 12), Vector2(8, 18)]: await walk(p, G.world.at(to.x, to.y), 12.0)
	await sim(5.0); ok(G.flat(u.position - p.position).length() < 9.6, "follows you over the green (%.1f m behind)" % G.flat(u.position - p.position).length())
	p.position = G.world.at(4, -50); p.cam_yaw = 0.0; await sim(13.0); ok(G.flat(u.position - p.position).length() < 13.0, "even up Big Hill (%.1f m)" % G.flat(u.position - p.position).length()); p.position = G.world.at(30, 36); await sim(18.0); ok(G.flat(u.position - p.position).length() < 13.0, "and to the shops (%.1f m)" % G.flat(u.position - p.position).length())
	u.position = p.position + Vector3(0, 0, -1.2); u.act = "stay"; u.t = 99.0; var z := p.position.z; p.wish = Vector3(0, 0, -1); await sim(1.5); p.wish = Vector3.ZERO; ok(z - p.position.z > 2.8, "steps aside when you want to get past (%.1f m in 1.5 s)" % (z - p.position.z))
	# in the middle of a ride: a fight, bedtime, going home
	u.position = p.position + Vector3(1, 0, 0); u.mount(p); await sim(0.2); G.main.start_fight(); await sim(0.3); ok(p.mode != "ride" and u.rider == null and p.in_fight, "it does not go to snowball fights"); await sim(4.0); G.balls.spawn(p, u.position + Vector3(1.2, 0.8, 0), Vector3(-9, 0.5, 0)); await sim(0.4); ok(u._shot != null or u.happy > 0.0, "a snowball only makes it toss its mane"); G.fight.leave(); await sim(0.3)
	u.mount(p); await sim(0.2); G.main._morning(); await sim(0.2); ok(p.mode == "free" and u.rider == null, "nobody sleeps in the saddle"); u.mount(p); G.main.to_title(); await frames(3); ok(p.mode == "free" and u.rider == null, "nor on the title"); play(); await sim(0.1)
	await crew(3); spread(0, 30); u.position = G.world.at(3, 30); var q := G.players[1]; G.turn(q, u.mount.bind(q)); await sim(0.2); ok(u.rider == q and u.offer(G.players[0]).is_empty(), "one of you at a time"); G.party.leave(q); await sim(0.3); ok(u.rider == null and G.players.size() == 2 and u.pal in G.players, "whoever leaves gets off first"); tidy()
	var d := u.dump(); u.restore({}); ok(not u.met, ""); u.restore(d); ok(u.met and u.title == "Comet" and u.rides >= 5, "and tomorrow it still knows you"); u.restore({})

func t_unipad() -> void: # with nothing but a controller
	fresh(); _hands(); G.main.using_pad = true; var u := G.uni; var p := G.player; u.restore({"met": true, "title": "Comet", "offered": true}); at(-18, 28, 0.0); u.position = G.world.at(-18.9, 27.8); u.yaw = 0.0; u.act = "stay"; u.t = 99.0; await sim(0.3); dev = 3; await by(3, JOY_BUTTON_X); await sim(0.6); ok(p.mode == "ride", "X: up"); var z := u.position; await push(JOY_AXIS_LEFT_Y, -1.0, 1.0); ok(G.flat(u.position - z).length() > 1.8 and u.position.z < z.z, "the stick steers it (%.1f m)" % G.flat(u.position - z).length())
	_jb(JOY_BUTTON_LEFT_SHOULDER, true); await push(JOY_AXIS_LEFT_Y, -1.0, 1.4); _jb(JOY_BUTTON_LEFT_SHOULDER, false); ok(u.sp > 5.5, "L1: gallop (%.1f m/s at %.0f, %.0f)" % [u.sp, u.position.x, u.position.z]); await by(3, JOY_BUTTON_A); await sim(0.15); ok(u.air, "A: leap"); await sim(2.4); ok(not u.air and u.sp < 0.3, "and stand"); await by(3, JOY_BUTTON_X); await sim(0.4); ok(p.mode == "free", "X: down"); u.restore({}); tidy(); _hands_off()

# ---------------------------------------------------------------- and somebody else
func t_santa() -> void: # you did not see anybody
	fresh(); var s := G.santa; var p := G.player; s.restore({}); s.morning(); G.goods.own.erase("redhat"); G.goods.paid = {}; ok(not s.visible and s.act == "away", "nobody there")
	var fits := 0; var kinds := {}
	for w: Vector2 in [Vector2(30, 36), Vector2(24, 34), Vector2(44, 37), Vector2(2, 6), Vector2(-14, 8), Vector2(6, 20)]: # wherever you are, there is somewhere to hide
		at(w.x, w.y, 0.3); p.cam.global_transform = Transform3D(Basis(Vector3.UP, 0.3), p.position + Vector3.UP * 1.6); var o := s.places(p).filter(func(q: Array) -> bool: var d := G.flat(q[1] - p.position).length(); return d > 8.0 and d < 27.0 and s._fits(q)); fits += int(o.size() >= 3); for q: Array in o: kinds[q[0]] = 1
	ok(fits == 6, "three hiding places or more from anywhere (%d of 6)" % fits); ok(kinds.size() >= 10, "%d kinds of them" % kinds.size())
	at(30, 36, 0.0); await sim(0.8); s.t = 0.0; var came := false; for i in 600: await get_tree().physics_frame; if s.act == "hide": came = true; break
	ok(came and s.visible, "somebody is there: %s" % s.where); ok(not G.seen(s.position + Vector3.UP * 0.8, 55.0), "and you did not see him arrive"); ok(G.flat(s.position - p.position).length() > 6.0, "well away from you")
	s.t = -1.0; await sim(0.2); ok(s.act == "away" and s.parcels.is_empty(), "if nobody looks, he was never there")
	# look at him
	at(-5, 12, 0.0, -0.02); await sim(1.0); s.hide_at(["behind nothing at all", Vector3(-5, 0, 3.5), PI, Vector3(-3.6, 0, 3.5), false], p); await sim(0.4); ok(s.act == "hide" and s.peeking, "he peeks"); await sim(1.4); ok(s.act == "shh" and s.sights == 1 and G.ui.bubbles.has(s), "look straight at him: shh"); await sim(2.6); ok(s.act == "away" and not s.visible and s.parcels.size() == 1, "and there is only a parcel"); ok(G.days.story().any(func(q: String) -> bool: return "red hat behind nothing at all" in q), "the diary noticed")
	var had := G.goods.cones; p.position = s.parcels[0]; await sim(0.1); ok(s.parcels.is_empty() and G.goods.cones == had + 12 and s.finds == 1, "twelve pine cones")
	# somebody throws first and thinks later
	at(-5, 12, 0.0); s.hide_at(["behind a pine", Vector3(-5, 0, 3.5), PI, Vector3(-3.6, 0, 3.5), false], p); G.balls.spawn(p, Vector3(-5, s.position.y + 1.0, 7.0), Vector3(0, 0.6, -14.0)); await sim(0.5); ok(s.act == "laugh" and s.stun <= 0.0, "a snowball never finds him"); await sim(1.2); ok(s.parcels.size() == 1, "and he leaves something all the same"); p.position = s.parcels[0]; await sim(0.1); ok(not G.goods.own.has("redhat"), "two parcels")
	at(-5, 12, 0.0); s.hide_at(["behind a pine", Vector3(-5, 0, 7.8), PI, Vector3(-3.6, 0, 7.8), true], p); await sim(3.0); ok(s.act == "away" and s.parcels.size() == 1, "too close: gone"); p.position = s.parcels[0]; await sim(0.1); ok(G.goods.own.has("redhat") and p.outfit[2] == Kid.SANTA_HAT, "the third has a red felt hat in it"); ok(G.goods.wearable("hat", Kid.SANTA_HAT), "for good")
	var l := {"santa": "behind the bakery. Twice", "rode": 240.0, "bought": "Star crown", "wish": true, "posy": "Wren", "did": {"uni": 1}}; var seen := {}; for n: String in Friends.MEM: seen.merge(Friends.facts(l, n))
	ok(seen.get("santa") == "behind the bakery" and seen.get("rode") == 240 and seen.get("bought") == "the star crown" and seen.get("posy") == 1 and seen.has("uni") and seen.has("wish"), "and tomorrow they all want to know (%s)" % str(seen)); G.friends.last = {}; G.friends.remember(l); ok(G.friends.recall.values().all(func(q: String) -> bool: return "{" not in q), str(G.friends.recall.values()))
	s.t = 0.0; G.main.start_fight(); await sim(5.0); ok(s.act == "away", "he does not come to snowball fights"); G.fight.leave(); s.hide_at(["behind a pine", Vector3(-5, 0, 3.5), PI, Vector3(-3.6, 0, 3.5), false], p); G.main._morning(); ok(not s.visible and s.parcels.is_empty(), "a new day: gone"); ok(s.dump() == {"finds": 3, "sights": 3}, "%s" % s.dump()); G.goods.own.erase("redhat"); p.outfit[2] = 0; s.restore({})
func t_keep() -> void: # a real file: shops, unicorn and that other person; and one from 3.4, which has heard of none of them
	fresh(); var m := G.main; m.save_path = "user://probe_test.cfg"; m.bot = false; m.drive = true; G.goods.restore({}); G.goods.cones = 77; G.goods.own["balloon"] = 1; G.goods.own["train"] = 1; G.uni.restore({"met": true, "title": "Moonbeam", "offered": true, "rides": 4}); G.santa.restore({"finds": 2, "sights": 5}); m.save_game()
	G.goods.own = {}; G.goods.cones = 0; G.uni.restore({}); G.santa.restore({}); ok(not G.uni.met and not G.goods.own.has("train"), "a fresh start"); m._load(); G.goods.restore(m._saved_goods); G.uni.restore(m._saved_uni); G.santa.restore(m._saved_santa)
	ok(G.goods.cones == 77 and G.goods.own.has("balloon") and G.goods.own.has("train"), "the purse and what you bought"); ok(G.uni.met and G.uni.title == "Moonbeam" and G.uni.rides == 4, "the unicorn and its name"); ok(G.santa.finds == 2 and G.santa.sights == 5, "two parcels")
	var c := ConfigFile.new(); c.load(m.save_path); for k in ["goods", "uni", "santa"]: ok(c.has_section_key("day", k), "%s is in the file" % k); c.erase_section_key("day", k)
	c.save(m.save_path); G.goods.own = {}; m._load(); G.goods.restore(m._saved_goods); G.uni.restore(m._saved_uni); G.santa.restore(m._saved_santa); ok(G.goods.cones == Goods.START and G.goods.own.is_empty() and not G.uni.met and G.santa.finds == 0, "a 3.4 save opens: %d cones, and everything still to find" % G.goods.cones); G.goods.furnish(); await sim(0.5); ok(G.uni.position.distance_to(Unicorn.home()) < 2.0, "somebody waits in the stable"); m.bot = true; m.drive = false
	DirAccess.remove_absolute("user://probe_test.cfg")
func t_corners() -> void: # nothing covers anybody's name, however many of you there are
	for n in [2, 3, 4]:
		fresh(); await crew(n); var P := G.players; for i in n: P[i].position = G.world.at(24.0 + i * 2.4, 35.0 + i); P[i].cam_yaw = -PI / 2 + i * 0.7
		await sim(1.2); G.ui.say(G.main.keepers.values()[0], "Good morning! Mind the step, mind the ice, mind the hedgehog.", 6.0); await sim(0.6); await frames(3); var bad := []; var purse := G.ui.cone_p.get_global_rect(); var names := 0; var said := 0
		for q: Pane in G.split.panes:
			if not q.is_visible_in_tree(): continue
			names += 1; var t := q.tag.get_global_rect(); if t.intersects(purse): bad.append("purse over %s" % q.tag_l.text)
			for k: Node3D in q.talk: var b: Control = q.talk[k].p; if b.visible: said += 1; if b.get_global_rect().intersects(t): bad.append("a bubble over %s" % q.tag_l.text)
			for k: Node3D in q.talk: var b: Control = q.talk[k].p; if b.visible and b.get_global_rect().intersects(purse): bad.append("a bubble under the purse")
		ok(G.ui.cone_p.visible and names == n and bad.is_empty(), "%d of you: every name can be read (%d bubbles) %s" % [n, said, bad]); tidy()
func t_load() -> void: # shopkeepers rest while nobody is near, and are awake again before you can see it
	play(); at(-20, 20, PI); await sim(2.0); var all: Array = G.main.keepers.values(); ok(all.all(func(k: Keeper) -> bool: return k._rest > 0.0), "far away: all %d at rest" % all.size()); at(35, 36, 0.0); await sim(1.0); ok(all.all(func(k: Keeper) -> bool: return k._rest <= 0.0), "on the lane: all awake")
	at(-20, 20, PI); await sim(1.0); var t0 := Time.get_ticks_usec(); await sim(10.0); var ms := (Time.get_ticks_usec() - t0) / 600000.0; print("    %.2f ms of work a step" % ms); ok(ms < 8.0, "well inside a sixtieth of a second")

# ---------------------------------------------------------------- 3.6: again!
func _bout(kind := 0, lv := 1) -> void: # a match that has just started, with everybody else rooted to the spot
	fresh(); G.cfg.game = kind; G.cfg.difficulty = lv; G.fight.begin(); await sim(3.9); G.fight._drop = 999.0
	for n in G.main.npcs: n.act = "still"; n.position = G.world.at(World.ARENA.x + 8.0, World.ARENA.y - 9.0 + n.get_index() % 5); n.cover = {}
func _hud() -> String:
	var o := ""
	for l in G.ui.root.find_children("*", "Label", true, false): if not l.is_queued_for_deletion() and (l as Label).is_visible_in_tree(): o += (l as Label).text + " "
	return o
func _stand(n: Npc, x: float, z: float) -> void: n.position = G.world.at(World.ARENA.x + x, World.ARENA.y + z); n.vel = Vector3.ZERO; n.safe = 0.0; n.plop = 0.0; n.act = "still"; n.stun = 99.0; n.reset_physics_interpolation()      # stunned: no ducking, no catching
func _foe(i := 0) -> Npc: return G.fight.cool_team[i] as Npc
func _toss(from: Kid, to: Kid, sp := 15.0) -> Balls.Ball: from.ammo = 3; from.throw_at(Balls.solve(from.hand(), to.chest(), sp)); return G.balls.live.back()

func t_skills() -> void:
	await _bout(); var p := G.player; var f := G.fight; _hands(); at(World.ARENA.x - 4.0, World.ARENA.y + 9.0, -PI / 2, -0.05); await sim(0.2)
	# the golden moment
	p.ammo = 6; Input.action_press("throw"); await sim(0.62); ok(not p.golden() and p.charge > 0.5, "winding up is not golden yet"); await sim(0.18); ok(p.golden(), "arm all the way back: gold"); Input.action_release("throw"); await sim(0.05); var b: Balls.Ball = G.balls.live.back(); ok(b.perfect and b.gold, "let go then and it is a perfect throw"); var fast := b.v.length()
	await sim(0.8); Input.action_press("throw"); await sim(1.6); ok(p.charge >= 1.0 and not p.golden(), "hold on too long and the moment has passed"); Input.action_release("throw"); await sim(0.05); b = G.balls.live.back(); ok(not b.perfect and fast > b.v.length() * 1.15, "an ordinary throw is slower (%.1f against %.1f m/s)" % [b.v.length(), fast]); ok(int(p.tally.gold) == 1, "one golden throw counted")
	# catching
	G.balls.clear(); var n := _foe(); _stand(n, 5.0, 9.0); p.safe = 0.0; p.ammo = 2; var s0: int = f.score[1]; var c := _toss(n, p); var t := 0.0; while p.soon > 0.24 and t < 2.0: await get_tree().physics_frame; t += 1 / 60.0
	ok(t < 2.0, "you are told a snowball is on its way"); Input.action_press("pack"); await sim(0.05); Input.action_release("pack"); await sim(0.5); ok(not c in G.balls.live and p.back and p.ammo == 3 and f.score[1] == s0, "mittens out just before it lands: caught, and nobody scores"); ok(int(p.tally.catch) == 1, "and it is remembered"); ok(G.days.log.get("did", {}).has("catch"), "also for the day's list")
	var s1: int = f.score[0]; _stand(n, 0.0, 9.0); c = _toss(p, n, 18.0); ok(c.back and not p.back, "it goes back where it came from"); await sim(0.6); ok(f.score[0] == s1 + 2, "and counts double (%d to %d)" % [s1, f.score[0]])
	_stand(n, 5.0, 9.0); p.safe = 0.0; p.stun = 0.0; p.ammo = 2; s0 = f.score[1]; c = _toss(n, p); t = 0.0; while p.soon > 0.70 and t < 2.0: await get_tree().physics_frame; t += 1 / 60.0
	Input.action_press("pack"); await sim(0.05); Input.action_release("pack"); await sim(0.9); ok(f.score[1] == s0 + 1 and not p.back, "too early, and it lands on you after all"); _stand(n, 5.0, 9.0); await sim(1.7); p.cam_yaw = PI / 2; s0 = f.score[1]; c = _toss(n, p); await sim(0.25); p.reach_out(0.6); await sim(0.5); ok(f.score[1] == s0 + 1, "nobody catches with their back"); p.cam_yaw = -PI / 2
	await sim(1.7); G.balls.clear(); p.ammo = 2; Input.action_press("pack"); await sim(0.7); Input.action_release("pack"); ok(p.ammo >= 3, "with nothing in the air the same button packs a snowball, as it always did")
	# three in a row
	f.score = [0, 0]; p.streak = 0; p.chain = 0.0; for i in 3: _stand(n, 0.0, 9.0); _toss(p, n, 18.0); await sim(0.5)
	ok(p.blizzard > 3.0, "three in a row and it snows"); await sim(0.1); ok(p.ammo == p.max_ammo(), "with snowballs without end"); p.ammo = 0; await sim(0.05); ok(p.ammo == p.max_ammo(), "really without end"); await sim(5.0); ok(p.blizzard <= 0.0 and p.streak == 0, "for five seconds"); _hands_off(); f.leave(); ok(p.blizzard == 0.0 and not p.back, "and nothing is left of it afterwards")
	# playing about in the village: no catching, no gold ring for the others
	await sim(0.3); ok(p.soon == INF or not p.in_fight, "outside a match nothing of this gets in the way")

func t_drops() -> void:
	await _bout(); var p := G.player; var f := G.fight; at(World.ARENA.x - 4.0, World.ARENA.y + 9.0, -PI / 2, -0.05); var here := G.world.at(World.ARENA.x - 4.0, World.ARENA.y + 9.0)
	f.launch("cocoa", here); await sim(1.0); ok(not f.drop.is_empty() and f.drop.node.position.y > 3.0, "it comes down slowly"); await sim(2.2); ok(f.drop.is_empty() and p.warm > 10.0 and p.zest > 5.0 and int(p.tally.find) == 1, "cocoa: warm hands, quick feet")
	f.launch("triple", here); await sim(3.4); ok(p.special == "triple" and p.loads == 4, "three at once, four times"); for i in 4: G.balls.clear(); p.ammo = 3; p.throw_at(Vector3(18, 3, 0)); ok(G.balls.live.size() == 3, "three in the air (%d)" % (i + 1))
	ok(p.special == "", "then it is an ordinary mitten again"); G.balls.clear()
	f.launch("giant", here); await sim(3.4); ok(p.special == "giant", "a giant one"); f.score = [0, 0]; for i in 3: _stand(_foe(i), 3.0 + 0.3 * i, 8.0 + i); 
	var w: Builds.Wall = null; for x in G.builds.walls: if x.fort and x.alive and (w == null or x.position.distance_to(here + Vector3(7, 0, 0)) < w.position.distance_to(here + Vector3(7, 0, 0))): w = x
	p.ammo = 2; p.throw_at(Balls.solve(p.hand(), _foe(1).chest(), 15.0)); ok(G.balls.live.back().big, "it is really big"); await sim(1.2); ok(f.score[0] == 3, "and nobody nearby stays dry (%d)" % f.score[0]); ok(p.special == "", "only one of those")
	p.special = "giant"; p.ammo = 2; at(w.position.x - 5.0, w.position.z, -PI / 2, 0.0); for i in 3: _stand(_foe(i), 12.0, -9.0 + i)
	await sim(0.1); p.throw_at(Balls.solve(p.hand(), w.position + Vector3.UP * 0.4, 15.0)); await sim(1.2); ok(not w.alive, "a wall is no use against it"); f.leave(); await sim(0.1); ok(f.drop.is_empty(), "the snow is tidy again"); pass
	# everybody may run for it
	fresh(); G.cfg.game = 0; f.begin(); await sim(5.0); var got := false; for i in 6: f._clear_drop(); f.launch("cocoa", G.world.at(World.ARENA.x + 1.5, World.ARENA.y - 5.0)); await sim(12.0); got = got or G.main.npcs.any(func(n: Npc) -> bool: return n.tally.has("find")); if got or f.state != "play": break
	ok(got, "friends go and get it too"); f.leave()

func t_guard() -> void:
	await _bout(1); var p := G.player; var f := G.fight; at(World.ARENA.x, World.ARENA.y + 9.0, -PI / 2, 0.0); var them: Builds.Pile = f.men[1]; var ours: Builds.Pile = f.men[0]; ok(them != null and ours != null and f.score == [Fight.SNOW, Fight.SNOW], "a snowman each"); ok(G.builds.dump().is_empty() or not G.builds.piles.has(them), "they belong to the game, not to you"); ok("Mittens" in _hud(), "with the score above")
	var hit := func(gold := false, back := false) -> void: at(World.ARENA.x + 5.0, World.ARENA.y + 5.0, -PI / 2, 0.0); p.ammo = 3; p.back = back; p.throw_at(Balls.solve(p.hand(), them.position + Vector3.UP * 1.45, 17.0), gold)
	hit.call(); await sim(1.0); ok(f.score == [Fight.SNOW, Fight.SNOW - 1], "a snowball knocks some snow off %s" % [f.score]); hit.call(true); await sim(1.0); ok(f.score[1] == Fight.SNOW - 3, "a golden one two"); hit.call(true, true); await sim(1.0); ok(f.score[1] == Fight.SNOW - 7, "a golden one you caught first, four"); ok(them.scale.x < 0.95, "you can see it")
	at(World.ARENA.x - 6.0, World.ARENA.y + 1.0, PI / 2, 0.0); p.ammo = 3; p.throw_at(Balls.solve(p.hand(), ours.position + Vector3.UP * 1.45, 15.0)); await sim(1.0); ok(f.score[0] == Fight.SNOW, "your own snowman does not mind you"); var n := _foe(); _stand(n, -6.0, 5.0); n.ammo = 3; n.throw_at(Balls.solve(n.hand(), ours.position + Vector3.UP * 1.45, 15.0)); await sim(1.0); ok(f.score[0] == Fight.SNOW - 1, "but the others do it harm")
	_stand(n, 2.0, 9.0); at(World.ARENA.x - 3.0, World.ARENA.y + 9.0, -PI / 2, 0.0); var s := f.score.duplicate(); _toss(p, n, 17.0); await sim(0.6); ok(f.score == s and n.plop > 0.0, "a bonk only makes room"); f.score[1] = 1; hit.call(); await sim(1.0); ok(f.men[1] == null and f.state == "rest" and f.wins == [1, 0], "down it comes, and the round is yours"); await sim(5.0); ok(f.state == "count" and f.men[1] != null and f.score == [Fight.SNOW, Fight.SNOW] and f.round_n == 2, "a new round, a new snowman"); var d := G.world.dyn.size(); f.leave(); ok(G.world.dyn.size() == d - 2 and f.men == [null, null], "and nothing is left standing in the way")
	# a real one, start to end
	fresh(); G.cfg.game = 1; G.cfg.difficulty = 1; var r := await _match(); print("    guard: rounds %s in %.0f s, chips %d" % [r.wins, r.t, int(p.tally.get("chip", 0))]); ok(f.state == "end" and r.t < 260.0, "a whole match of it ends (%.0f s)" % r.t); f.leave(); G.cfg.game = 0

func t_waves() -> void:
	var last := 0; var bad := 0; for k in range(1, 15): var n := Waves.plan(k, 1, 1).size(); bad += int(n < last); last = n
	ok(bad == 0 and last > 12, "every wave has at least as many as the one before (%d in the fourteenth)" % last)
	ok(Waves.plan(4, 4, 1).size() > Waves.plan(4, 1, 1).size() * 1.5 and Waves.plan(4, 1, 0).size() < Waves.plan(4, 1, 2).size(), "more of you, more of them; gentle is gentler"); ok("king" in Waves.plan(5, 1, 1) and not "king" in Waves.plan(4, 1, 1) and not "grump" in Waves.plan(2, 1, 1), "something new now and then")
	fresh(); G.cfg.game = 2; G.cfg.difficulty = 1; G.main.stats.erase("wave"); var p := G.player; var f := G.fight; ok(f.who_plays() == "You, Juniper and Bram guard the kettle.", f.who_plays()); f.begin(); await sim(6.2); var w := f.waves; f._drop = 999.0; ok(f.state == "play" and w.n == 1 and w.mugs == 5, "the first wave"); ok(G.main.npcs.slice(2).all(func(n: Npc) -> bool: return not n.in_fight), "the others go on with their afternoon")
	for n in G.main.npcs: n.act_t = 9999.0; n.ammo = 0; n.pack_t = -1.0; n.stun = 9999.0
	var t := 0.0; while w.all.is_empty() and t < 5.0: await sim(0.1); t += 0.1
	var h: Waves.Hopper = w.all[0]; var pot := w.pot(); h.position = pot + Vector3(2.4, 0, 0); at(pot.x - 5.0, pot.z + 5.0, 0.0); await sim(3.2); ok(w.mugs == 4 and h.mug != null and h.act == "flee", "let one through and it takes a mug"); ok(f.state == "play", "and runs for it")
	p.ammo = 3; h.speed = 0.0; h.position = pot + Vector3(5.5, 0, 1); at(h.position.x, h.position.z + 4.0, 0.0); await sim(0.05); p.throw_at(Balls.solve(p.hand(), h.soon(), 16.0)); await sim(0.7); ok(w.mugs == 5 and not h in w.all and int(p.tally.get("save", 0)) == 1, "bonk it and the mug is yours again"); ok(p.bonks == 1, "it counts")
	# the same gentle help with aiming that you get with people. Nobody else about: it would rather have whoever is closer to the line
	w._queue.clear(); for x in w.all.duplicate(): w._drop(x)
	w._rest = 99.0; w._come("plain"); h = w.all.back(); h.position = pot + Vector3(8, 0, 5); h.speed = 0.0; h.cool = 99.0; h.hp = 9; at(h.position.x - 9.0, h.position.z, -PI / 2 + 0.05); await sim(0.05); var near := [INF, INF]
	for i in 3: var n := G.main.npcs[2 + i]; n.team = 1; n.vel = Vector3.ZERO; n.position = h.position + Vector3(1.5 + i * 1.5, 0, -1.0 - i)      # some who only watch, played against you before, and are closer to the line
	for i in 2: # once without, once with
		G.balls.clear(); var v := Balls.solve(p.hand(), h.middle(), 17.0).rotated(Vector3.UP, 0.10); if i == 1: v = p._assist(v)
		p.ammo = 3; p.throw_at(v); var b: Balls.Ball = G.balls.live.back(); for j in 60: await get_tree().physics_frame; near[i] = minf(near[i], b.p.distance_to(h.middle()))
	ok(h.hp == 8 and near[0] > 0.6, "a throw that is a little off still finds a snowman, not somebody who is only watching (missed by %.1f m without help, %d hit)" % [near[0], 9 - h.hp]); w._drop(h)
	# one that is just coming down from a wall: the help aims at where it will be, not over its head
	var worst := 0.0; var naive := INF; for i in 6:
		w._come("small"); h = w.all.back(); h.position = pot + Vector3(5.5, 0, 1); h.speed = 0.0; h.cool = 99.0; h.over = 0.95; h.beat = i / 6.0; await sim(0.02)
		var aim: Vector3 = f.marks(p)[0][0]; var was := h.middle(); await sim(0.35); worst = maxf(worst, absf(aim.y - h.middle().y)); naive = minf(naive, was.y - h.middle().y); w._drop(h)
	ok(worst < 0.3 and naive > 0.4, "it aims at where one hopping off a wall is going to be (%.2f m off at most; without looking ahead at least %.2f)" % [worst, naive])
	# a grumpy one: see it, catch it
	w._come("grump"); h = w.all.back(); h.position = pot + Vector3(8, 0, 0); h.cool = 0.0; h.hp = 1; h.speed = 0.0; at(pot.x + 1.0, pot.z, -PI / 2); p.safe = 0.0; p.ammo = 2; t = 0.0; while p.catch_t <= 0.0 and t < 6.0: await get_tree().physics_frame; t += 1 / 60.0; if G.balls.coming(p) < 0.25: p.reach_out(0.35)
	await sim(0.5); ok(p.back or p.stun > 0.0 or t < 6.0, "grumpy ones throw back, and you see it coming (%.1f s)" % t); w._come("king"); h = w.all.back(); ok(h.hp == 7 and h.q.top() > 2.5, "and the king is a big fellow (%.1f m)" % h.q.top())
	w.n = 3; w._rest = 1.0; w._queue.clear(); w.mugs = 3; for x in w.all.duplicate(): w._drop(x)
	var did := func() -> bool: return G.days.log.get("did", {}).has("mugs")
	ok(not did.call(), "in the middle of the third wave"); await sim(3.6); ok(w.n == 4 and did.call(), "three waves kept: that counts for the list")
	w._queue.clear()
	w.mugs = 0; w._shelf(); for x in w.all.duplicate(): w._drop(x)
	w.n = 4; await sim(0.2); ok(f.state == "end" and int(G.main.stats.get("wave", 0)) == 4 and "Wave 4" in _hud(), "no mugs left: the evening is over, wave 4 is written down"); ok(int(G.days.log.waves) == 4 and "from the snowmen for 4 waves" in " ".join(G.days.story()), "in the diary too"); f.leave(); ok(f.waves == null and G.main.npcs.all(func(n: Npc) -> bool: return not n.in_fight), "and everybody goes home warm"); for n in G.main.npcs: n.stun = 0.0
	G.cfg.game = 0
func t_wavesrun() -> void: # a real game of it, for as long as three minutes
	fresh(); G.cfg.game = 2; G.cfg.difficulty = 0; var r := await _match(0.5, 180.0); print("    reached wave %d in %.0f s with %d mugs left" % [G.fight.waves.n, r.t, G.fight.waves.mugs]); ok(G.fight.waves.n >= 4, "a so-so player gets somewhere"); ok(G.balls.live.size() < 40 and G.fight.waves.all.size() < 12, "it does not pile up"); G.fight.leave(); G.cfg.game = 0

func t_again() -> void: # the loop itself, with a controller, and somebody joining between matches
	fresh(); _hands(); var f := G.fight; G.cfg.game = 0; f.begin(); await sim(4.0); f.score = [7, 7]; f.time = 0.05; await sim(0.3); ok(f.last and f.state == "play", "level when the time is up: the next bonk decides"); f.on_hit(G.player, _foe()); ok(f.state == "rest" and f.wins == [1, 0], "and so it does"); ok("This round goes to the Mittens" in _hud(), "everybody hears it"); await sim(8.0); ok(f.state == "play" and f.round_n == 2 and f.score == [0, 0] and f.wins == [1, 0], "round two starts by itself")
	f.score = [7, 0]; f.on_hit(G.player, _foe()); ok(f.state == "end" and f.wins == [2, 0], "two rounds win it"); await frames(3); ok("The Mittens win!" in _hud() and f.prizes.size() == 3, "with a prize for you and two more"); await by(0, JOY_BUTTON_X); ok(f.state == "end", "a button still pressed from the last throw does nothing yet"); await sim(1.4); await frames(3); ok("Again!" in _hud() and "Something else" in _hud(), "then: again, or something else"); var n0 := f.rounds; await by(0, JOY_BUTTON_X); await sim(0.1); ok(f.state == "count" and f.rounds == n0 + 1 and not "The Mittens win!" in _hud(), "one button, and it starts all over")
	await sim(4.0); f.wins = [1, 0]; f.score = [7, 0]; f.on_hit(G.player, _foe()); await sim(1.4); await by(0, JOY_BUTTON_Y); await frames(3); ok(f.state == "off" and G.ui._menu_name == "fight" and G.main.state == "pause", "the other button asks what you would like to play"); G.main.resume(); await sim(0.2)
	f.begin(); await sim(4.0); f.wins = [0, 1]; f.score = [0, 7]; f.on_hit(_foe(), G.player); ok(f.state == "end", "losing is an ending too"); await sim(41.0); ok(f.state == "off" and not G.player.in_fight, "and if nobody presses anything, it is over by itself"); f.begin(); await sim(4.0); f.wins = [1, 0]; f.score = [7, 0]; f.on_hit(G.player, _foe()); await sim(1.5); ok(f.state == "end", "prizes"); at(World.ARENA.x - 19.0, World.ARENA.y + 3.0, 0.0); await sim(0.2); ok(f.state == "off" and G.ui.prize_p == null, "or you just wander off"); _hands_off()
	# only the side that is behind tries harder, and only if you want that
	f.begin(); f.state = "play"; f.score = [1, 4]; ok(f.behind() == 0, "three behind: our friends try harder"); f.score = [4, 3]; ok(f.behind() == -1, "one ahead: nobody does"); G.cfg.close = false; f.score = [0, 7]; ok(f.behind() == -1, "switched off, it is off"); G.cfg.close = true; f.leave()
	# somebody joins in the middle: they are in the next match
	await crew(2); f.begin(); await sim(4.0); G.party.join(5); await sim(0.3); ok(f.state == "play" and not G.players[2].in_fight, "somebody logs in, and the match goes on"); f.wins = [1, 0]; f.score = [7, 0]; f.on_hit(G.players[0], f.cool_team[0]); await sim(1.4); f.again(); await sim(0.1); ok(G.players.all(func(p: Player) -> bool: return p.in_fight), "whoever logged in meanwhile is in the next one"); f.leave(); tidy()

func s_again() -> void: # the prizes, friends cheering behind them
	fresh(); G.cfg.game = 0; G.world.set_time(0.19); _cap(true); G.fight.begin(); await sim(4.0); G.fight.wins = [1, 1]; G.fight.score = [7, 6]; G.player.tally = {"catch": 3, "bonk": 9, "gold": 4, "thrown": 31}; G.fight.warm_team[1].tally = {"bonk": 5, "find": 2}; G.fight.cool_team[1].tally = {"bonk": 7, "dodge": 4}; at(World.ARENA.x - 9.0, World.ARENA.y + 1.0, -PI / 2, -0.10); for i in 5: G.main.npcs[i].position = G.world.at(World.ARENA.x - 4.5 + i % 2, World.ARENA.y - 2.6 + i * 1.4)
	G.fight.on_hit(G.player, G.fight.cool_team[0]); await sim(1.5); await wait(0.6)
func s_golden() -> void: # the ring is gold, and a snowball is on its way
	fresh(); G.cfg.game = 0; G.world.set_time(0.19); G.fight.begin(); await sim(4.0); G.fight._drop = 999.0; at(World.ARENA.x - 6.0, World.ARENA.y + 9.0, -PI / 2 - 0.14, -0.10); var n := _foe(); _stand(n, 2.0, 9.0); for i in 2: _stand(_foe(i + 1), 6.0 + i, 6.4 + i * 4.6); var p := G.player; p.ammo = 4; p.charge = 1.0; p.face = p.cam_yaw; await sim(0.4); n.ammo = 2; p.charge = 1.0; n.throw_at(Balls.solve(n.hand(), p.chest(), 12.0)); await sim(0.30); Engine.time_scale = 0.0001; p.charge = 1.0; p.full = 0.05; p.soon = 0.27; p.face = p.cam_yaw; _cap(true)
func s_guard() -> void:
	fresh(); G.cfg.game = 1; G.world.set_time(0.19); G.fight.begin(); await sim(4.0); at(World.ARENA.x + 4.6, World.ARENA.y + 3.6, -PI / 2 + 0.62, -0.08); _stand(_foe(0), 11.6, 2.6); _stand(_foe(1), 10.4, -2.2); _stand(_foe(2), 12.0, -5.0); G.fight.score = [13, 10]; G.fight.men[1].scale = Vector3.ONE * 0.88; G.ui.pop_score(0); G.ui.pop_score(1); G.fight.launch("giant", G.world.at(World.ARENA.x + 8.6, World.ARENA.y - 3.4)); await sim(1.75); var p := G.player; p.ammo = 3; p.throw_at(Balls.solve(p.hand(), G.fight.men[1].position + Vector3.UP * 1.5, 14.0)); await sim(0.42); Engine.time_scale = 0.001; G.ui._toast = -1.0; G.ui.toast_p.visible = false; _cap(true)
func s_cocoa() -> void:
	fresh(); G.cfg.game = 2; G.world.set_time(0.55); G.cfg.time = 3; G.fight.begin(); await sim(5.4); var w := G.fight.waves; w._queue.clear(); for x in w.all.duplicate(): w._drop(x)
	for n in G.main.npcs: n.act_t = 9.0
	w.n = 5; var pot := w.pot(); at(pot.x - 2.9, pot.z + 1.5, -PI / 2 + 0.10, -0.17); for x in G.builds.walls: if x.position.distance_to(pot + Vector3(3, 0, 0)) < 5.0: x.visible = false
	for n in [G.main.npcs[0], G.main.npcs[1]]: n.position = pot + Vector3(-0.6, 0, -2.6 if n == G.main.npcs[0] else 3.6)
	for q: Array in [["king", 7.4, -2.4], ["small", 3.0, 1.9], ["plain", 4.4, -1.3], ["grump", 5.6, 3.0], ["small", 5.4, 0.9], ["small", 1.9, 0.2]]: w._come(q[0]); var h: Waves.Hopper = w.all.back(); h.position = pot + Vector3(q[1], 0, q[2]); h.cool = 9.0; h.beat = randf()
	w.mugs = 4; w._shelf(); w.left = 9; w._queue = ["small", "small", "small", "plain"] as Array[String]; w._next = 9.0; w._steal(w.all.back()); G.ui.fight_hud(true); G.fx.visible = false; await sim(0.3); G.fx.visible = true; Engine.time_scale = 0.001; _cap(true)
func s_again4() -> void:
	fresh(); G.cfg.rivals = true; await crew(4); G.cfg.game = 0; G.world.set_time(0.19); G.fight.begin(); await sim(4.0); G.fight.wins = [1, 1]; for i in 4: G.players[i].tally = [{"catch": 3, "bonk": 4}, {"bonk": 9, "gold": 1}, {"gold": 5, "bonk": 3}, {"dodge": 9, "bonk": 2}][i]
	G.fight.score = [7, 6]; G.fight.on_hit(G.fight.warm_team[0], G.fight.cool_team[0]); await sim(1.5); _cap(true); await wait(0.4); G.cfg.rivals = false
func s_choose2() -> void: await crew(3); G.cfg.game = 1; G.main.pause(); G.ui.show_fight(G.ui.show_pause); await wait(0.6); _cap(true); G.cfg.game = 0
func s_choose() -> void: fresh(); G.main.pause(); G.ui.show_fight(G.ui.show_pause); await wait(0.6); _cap(true)
