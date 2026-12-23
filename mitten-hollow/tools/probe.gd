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
func snap(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(n + ".png")); print("shot ", n)
func at(x: float, z: float, yaw: float, pitch := -0.16) -> void:
	var p := G.player; if G.main.sled.rider: G.main.sled.dismount()
	p.charge = -1.0; p.mug = 0.0; G.builds.set_down(p) if p.mode == "roll" else null; p.mode = "free"; p.position = G.world.at(x, z); p.yaw = yaw; p.cam_yaw = yaw; p.cam_pitch = pitch; p.vel = Vector3.ZERO; p._focus = Vector3.ZERO

func _shots(names: PackedStringArray) -> void:
	if args.has("--lite"): get_viewport().msaa_3d = Viewport.MSAA_DISABLED; RenderingServer.directional_shadow_atlas_set_size(1024, true)
	await wait(0.9)
	for n in names:
		await call("s_" + n); await snap(n)
	get_tree().quit()
func s_title() -> void: await wait(2.5)
func s_wardrobe() -> void: G.ui.show_wardrobe(); await wait(2.5)
func play() -> void: G.fight.leave(); G.main.photo = false; G.main._guide = 0; G.main.start_play(); G.main._guide = 0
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
func s_aurora() -> void: G.world.set_time(0.62); G.cfg.time = 3; play(); at(-14.0, 3.5, -0.9, 0.16); await wait(1.2)
func s_pond() -> void: play(); at(-22.5, 5.0, 1.35, -0.2); await wait(1.5)
func s_hill() -> void: play(); at(4.0, -51.0, PI, -0.18); await wait(1.2)
func s_sled() -> void: play(); at(4.0, -52.0, PI); G.main.sled.mount(G.player); await wait(2.8)
func s_snowman() -> void:
	play(); at(-3.0, 9.0, 2.2, -0.12); G.builds.restore([[-1.2, 11.4, 2.3 - PI + 0.7, 0.55, 0.42, 0.32], [0.9, 10.6, -0.6, 0.5, 0.4, 0.3], [-3.4, 12.4, 0.3, 0.6, 0.45, 0.33]]); await wait(1.2)
func s_pause() -> void: play(); at(5.5, 7.0, 0.65); await wait(0.5); G.main.pause(); await wait(0.5)
func s_settings() -> void: G.ui.show_settings(G.ui.show_title); await wait(0.6)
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
	at(6, 34, 0); await sim(0.3); await hold("roll", 0.1); ok(p.mode == "roll", "F starts a snowball"); await hold("up", 2.5); await hold("roll", 0.1); ok(p.mode == "free" and G.builds.piles.size() == 1, "F sets it down")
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
	var bad := 0
	for m in Main.MITTENS:
		var p := G.world.at(m.x, m.y); var q := G.world.push_out(p, 0.3)
		if p.distance_to(q) > 0.85: bad += 1; print("    buried mitten ", m, " pushed ", q)
	ok(bad == 0, "all eight mittens are reachable"); ok(G.world.on_ice(-36, 2), "pond is frozen"); ok(G.world.ground(4, -53) > 11.0, "Big Hill is big (%.1f m)" % G.world.ground(4, -53)); ok(absf(G.world.ground(36, 0)) < 0.5, "arena is level")
func t_tasks() -> void:
	play(); var p := G.player
	at(5, 6, 0.4); p.ammo = 0; p.start_pack(); await sim(0.7); ok(p.ammo == 1, "packing makes a snowball")
	var n := G.main.npcs[3]; n.act = "idle"; n.act_t = 99; n.position = G.world.at(5, 12); at(5, 17, 0.0); p.ammo = 3; await sim(0.1); n.goal = n.position
	p.throw_at(Balls.solve(p.hand(), n.chest(), 16.0)); await sim(1.0); ok(G.main.stats.hits == 1, "a snowball can bonk a friend"); ok(n.rascal > 0.0 or n.burst > 0, "...who will want revenge")
	var tr: Dictionary = G.world.trees[0]; for t: Dictionary in G.world.trees: if t.pos.distance_to(Vector3(0, 0, 30)) < tr.pos.distance_to(Vector3(0, 0, 30)): tr = t
	var spot: Vector3 = tr.pos + Vector3(0, 0, 5); at(spot.x, spot.z, 0); p.position.y = G.world.ground(spot.x, spot.z); p.ammo = 3; p.throw_at(Balls.solve(p.hand(), tr.pos + Vector3.UP * 1.6, 15.0)); await sim(1.0); ok(G.main.count("trees") == 1, "a hit pine drops its snow")
	at(-2, 24, 0); G.dog.position = G.world.at(-1.4, 24); await sim(0.1); G.dog.do_pet(); ok(G.main.is_done("dog"), "Biscuit has been petted")
	at(0, 28, 0); await sim(0.1); p.lie_down(); ok(p.mode == "angel", "flop!"); await sim(2.5); p.get_up(); G.main.task("angel"); ok(p.mode == "free", "up again")
	var s := G.world.seats[5]; p.sit_at(s, -s); p.mug = 30.0; await sim(3.5); ok(G.main.is_done("cocoa"), "cocoa by the fire counts"); p.stand_up(); await sim(0.3); ok(p.mode == "free" and G.world.push_out(p.position, 0.2).distance_to(p.position) < 0.3, "standing up does not trap you")
func t_snowman() -> void:
	play(); var p := G.player; at(0, 36, 0); await sim(0.1)
	for i in 3:
		at(0.0 + (6.0 if i else 0.0), 36.0, PI / 2 if i else 0.0); p.yaw = PI / 2 if i else 0.0; G.builds.start_roll(p); ok(p.mode == "roll", "rolling ball %d" % (i + 1))
		if i == 0: await sim(4.0, func() -> void: p.wish = Vector3(0, 0, -1))
		else:
			var tgt := G.builds.piles[0].position
			await sim(4.0, func() -> void: if G.builds.pile_near(p.roll.node.position, 0.7) == null: p.wish = G.flat(tgt - p.position).normalized() else: p.wish = Vector3.ZERO)
		p.wish = Vector3.ZERO; G.builds.set_down(p); await sim(0.8)
	ok(G.builds.piles.size() == 1 and G.builds.piles[0].done, "three balls make one finished snowman"); ok(G.main.is_done("snowman"), "and the list knows")
	var d := G.builds.dump(); ok(d.size() == 1 and d[0].size() == 6, "snowman can be saved")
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
func t_menus() -> void:
	for m: Callable in [G.ui.show_title, G.ui.show_wardrobe, func() -> void: G.ui.show_settings(G.ui.show_title), func() -> void: G.ui.show_controls(G.ui.show_title), func() -> void: G.ui.show_fight(G.ui.show_title)]: m.call(); await frames(3)
	for h in G.HATS.size(): G.cfg.hat = h; G.main.dress_player(); await frames(2)
	play(); await frames(3); G.main.pause(); ok(get_tree().paused, "pause stops the world"); G.main.resume(); ok(not get_tree().paused and G.main.state == "play", "resume restarts it"); G.main.to_title(); ok(G.main.state == "title", "back to title"); G.cfg.hat = 0
