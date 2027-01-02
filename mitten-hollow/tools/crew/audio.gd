extends RefCounted
## Sound, measured. The mixer of the engine must never be asked to swap the notes of a playing sound (see scripts/sfx.gd), and everybody hears what is near them.
## Not in the suite: audio_noise (under a debugger, see tools/crew/audio_freeze.sh) and audio_place, audio_ears, audio_scene (real time, they write what the mixer plays to --out).
## groups: audio_rules,audio_busy audio_drone,audio_front,audio_sliders,audio_crowd,audio_cues,audio_hush audio_named
var T: Node

func _arg(k: String, d: String) -> String:
	for a: String in T.args: if a.begins_with("--%s=" % k): return a.get_slice("=", 1)
	return d
func _secs(s: float) -> void: await T.get_tree().create_timer(s).timeout
func _flat() -> Array: return G.sfx.find_children("*", "AudioStreamPlayer", true, false)
func _deep() -> Array: return G.main.find_children("*", "AudioStreamPlayer3D", true, false)
## Sound on, also in a test. Everything that runs all the time starts.
func _on() -> void:
	G.sfx.quiet = false; for p: AudioStreamPlayer in G.sfx.music.values() + G.sfx.loops.values(): if not p.playing: p.play()
	if not G.sfx.fire.playing: G.sfx.fire.play()
func _off() -> void: G.sfx.quiet = true; for p: Node in _flat() + _deep(): p.stop()

## The two rules, read in the code and seen on the running game.
func t_audio_rules() -> void:
	var bad: Array[String] = []; var loud: Array[String] = []
	for f in ResourceLoader.list_directory("res://scripts"):
		if not f.ends_with(".gd"): continue
		var n := 0; for l: String in (load("res://scripts/" + f) as GDScript).source_code.split("\n"):
			n += 1; l = l.get_slice("#", 0); if "AudioStreamPlayer3D" in l or "AudioStreamPlayer2D" in l: bad.append("%s:%d" % [f, n])
			if (".volume_db =" in l or ".volume_linear =" in l) and not "p.stop(); " in l: loud.append("%s:%d" % [f, n])
	T.ok(bad.is_empty(), "no player that the engine places by itself %s" % ", ".join(bad)); T.ok(loud.is_empty(), "the volume of a player is only set right after it was stopped %s" % ", ".join(loud))
	T.ok(_deep().is_empty(), "and there is none in the running game (%d)" % _deep().size())

## A fight, a purr and every loop with the sound on: no player that plays ever changes its own volume or bus.
func t_audio_busy() -> void:
	T.fresh(); _on(); var was := {}; var bad := {}; var heard := {}; G.cfg.difficulty = 2; G.fight.begin(); await T.sim(4.0); G.cat._purr_now(30.0)
	for i in 600:
		await T.get_tree().process_frame; if i % 7 == 0: G.sfx.play(["bell", "snowfall_tree", "crumble", "win"][i % 4], G.player.position + Vector3(sin(i * 0.4) * 12.0, 1, cos(i * 0.4) * 12.0), -6.0)
		if i % 50 == 0: G.sfx.ui("done", -6.0 - i % 3)
		G.player.cam_yaw += 0.05; for p: Node in _flat() + _deep():
			if not p.playing: was.erase(p); continue
			var now := [p.volume_db, p.bus, p.stream.get_instance_id(), p.get_playback_position()]; heard[p.stream.resource_path.get_file()] = true
			if was.has(p) and was[p][2] == now[2] and now[3] > was[p][3] and (was[p][0] != now[0] or was[p][1] != now[1]): bad[p.stream.resource_path.get_file()] = true
			was[p] = now
	G.fight.leave(); _off(); G.cfg.difficulty = 1; T.ok(heard.size() > 12, "%d different sounds were heard" % heard.size()); T.ok(bad.is_empty() and _deep().is_empty(), "none of them changed its own volume while it played %s" % ", ".join(bad.keys())); await T.sim(0.1)

## Everything that could upset the mixer, for --sec seconds of real time. --how=near | far | tele | end | flat | music | fight | lane | fire
func t_audio_noise() -> void:
	T.fresh(); _on(); var s := G.sfx; var how := _arg("how", "near"); var sec := float(_arg("sec", "60")); var t0 := Time.get_ticks_msec(); var n := 0; var fr := 0; var p := G.player; var held := 0; var stuck := 0; var walked := 0.0; var last := p.position
	var names: Array = s.bank.keys().filter(func(q: String) -> bool: return not q.begins_with("music") and not q.begins_with("tune") and s.bank[q].get_length() < 3.0); var play := s.play
	if how == "fight": G.cfg.game = 2; G.cfg.difficulty = 2; T._match(0.6, 600.0)
	if how == "lane": T.at(24.0, 36.0, -PI / 2)
	while Time.get_ticks_msec() - t0 < sec * 1000.0:
		await T.get_tree().process_frame; fr += 1
		match how:
			"near": play.call(names.pick_random(), p.position + Vector3(randf_range(-9, 9), 1, randf_range(-9, 9)), -6.0, randf_range(0.8, 1.2)); n += 1
			"far": play.call(names.pick_random(), p.position + Vector3(randf_range(-90, 90), 1, randf_range(-90, 90)), -6.0, randf_range(0.8, 1.2)); n += 1
			"tele": if fr % 6 == 0: p.position = G.world.at(0.0, 5.0) if fr % 12 == 0 else G.world.at(-20.0, 30.0); p.cam.global_position = p.position + Vector3(0, 2, 3); n += 1
			"end": # every voice plays a short sound to its own end, then the next one
				var free := 0; for q: Node in (_deep() if not _deep().is_empty() else _flat()): free += int(not q.playing)
				for i in mini(free, 20): play.call(["click", "hover", "step0", "step1", "say1"].pick_random(), p.position + Vector3(randf_range(-9, 9), 1, randf_range(-9, 9)), -8.0, 1.0); n += 1
			"flat": if fr % 3 == 0: s.ui(names.pick_random() if fr % 2 else "click", randf_range(-20, 0), randf_range(0.8, 1.2)); n += 1
			"music": if fr % 40 == 0: G.world.set_time([0.1, 0.64][n % 2]); T.at(24.0 if n % 3 == 0 else 0.0, 36.0, 0.0); n += 1
			"fire": if fr % 30 == 0: G.world.set_time(0.64); T.at(randf_range(-4, 4), randf_range(4, 7), randf() * TAU); G.cat._purr_now(0.4 if n % 2 else 2.0); G.cat.position = p.position + Vector3(1, 0, 0); n += 1
			"lane": # from shop window to shop window; whoever gets stuck on a barrel for two seconds starts from the next window
				var to := G.flat(Lane.front(Lane.SHOPS[n % Lane.SHOPS.size()]) - p.position); p.wish = to.normalized(); p.cam_yaw = G.yaw_of(to); held += 1; walked += p.position.distance_to(last); last = p.position
				if to.length() < 1.0 or held > 120: stuck += int(held > 120); if held > 120: T.at(p.position.x + to.x, p.position.z + to.z, 0.0); last = p.position
				if to.length() < 1.0 or held > 120: n += 1; held = 0
			"fight": if G.fight.state == "off": T._match(0.6, 600.0)
	print("NOISE %s: %d events, %d frames, survived %.0f s%s" % [how, n, fr, sec, ", %.0f m on foot, stuck %d times" % [walked, stuck] if how == "lane" else ""]); T.ok(true, "done")

# ---------------------------------------------------------------- listening in (real time: no --fixed-fps)
class Tap: # everything that passes one point of the mixer
	var e := AudioEffectCapture.new(); var keep := PackedVector2Array(); var hold := false; var f: FileAccess
	func _init(bus: String, at := -1, path := "") -> void:
		e.buffer_length = 4.0; AudioServer.add_bus_effect(AudioServer.get_bus_index(bus), e, at); if path != "": f = FileAccess.open(path, FileAccess.WRITE)
	func pull() -> void:
		var n := e.get_frames_available(); if n <= 0: return
		var b := e.get_buffer(n); if hold: keep.append_array(b)
		if f: f.store_buffer(b.to_byte_array())
	func start() -> void: e.clear_buffer(); keep.clear(); hold = true
	func db() -> Vector2: # root mean square, left and right
		var s := Vector2.ZERO; for v in keep: s += v * v
		s /= maxf(1.0, keep.size()); return Vector2(10.0 * log(maxf(s.x, 1e-12)) / log(10.0), 10.0 * log(maxf(s.y, 1e-12)) / log(10.0))

## One steady sound at many places around a camera that stands still: how loud is it, and on which side?
func t_audio_place() -> void:
	T.fresh(); T.at(0, 30, 0); G.main.state = "x"; await _secs(0.5); _off(); G.sfx.set_process(false); G.sfx.quiet = false; var tap := Tap.new("Sound"); var out := []; var c: Camera3D = G.cam; c.global_transform = Transform3D(Basis(), G.player.position + Vector3(0, 2, 3)); await _secs(0.3)
	for db: float in [-14.0, -5.0, 2.0]: for d: float in [1.5, 4.0, 8.0, 16.0, 30.0, 44.0]: for a: float in [0.0, 60.0, -90.0]:
		var at := c.global_position + Vector3(sin(deg_to_rad(a)), 0, -cos(deg_to_rad(a))) * d; G.sfx.play("slide", at, db); await _secs(0.12); tap.start(); await _secs(0.35); tap.pull(); var v := tap.db(); for p: Node in _flat() + _deep(): p.stop()
		await _secs(0.06); out.append([db, d, a, snappedf(v.x, 0.01), snappedf(v.y, 0.01), tap.keep.size(), snappedf(G.eye_far(at), 0.01)])
	var f := FileAccess.open(_arg("out", "user://") + "/place.json", FileAccess.WRITE); f.store_string(JSON.stringify(out)); f.close(); T.ok(true, "%d places" % out.size())

func _walk(sec: float) -> void: # round and round the village, as a person strolls
	var p := G.player; T.at(0, 24, 0); var a := 0.0
	for i in int(sec * 60): await T.get_tree().physics_frame; a += 1.0 / 60.0; p.wish = Vector3(cos(a * 0.21), 0, sin(a * 0.21))
	p.wish = Vector3.ZERO
## What the mixer really plays, before and after the limiter. --scene=stand | walk | fire | bonks | guard | waves, --n=players, --sec, --skip=seconds into a match
func t_audio_scene() -> void:
	var what := _arg("scene", "walk"); var n := int(_arg("n", "1")); var sec := float(_arg("sec", "30")); var dir := _arg("out", "user://") + "/%s_%d_" % [what, n]; T.fresh(); if n > 1: await T.crew(n)
	seed(5); _on(); var fight := ["bonks", "guard", "waves"].find(what); T.at(-14, 34, 0)
	if what == "fire": G.world.set_time(0.64); G.cfg.time = 3; var s := G.world.seats[7]; T.at(s.x * 1.2, s.z * 1.2, 0); G.player.sit_at(s, -s)
	if what == "walk": _walk(sec + 6.0)
	if fight >= 0: G.cfg.game = fight; T._match(0.7, sec + 6.0 + float(_arg("skip", "0")))
	if _arg("wave", "") != "": G.fight.waves.n = int(_arg("wave", "9")) - 1      # start late in the evening
	await _secs(4.0 + float(_arg("skip", "0"))); var taps := [Tap.new("Music", -1, dir + "music.f32"), Tap.new("Sound", -1, dir + "sound.f32"), Tap.new("Master", 0, dir + "sum.f32"), Tap.new("Master", -1, dir + "out.f32")]
	var t0 := Time.get_ticks_msec(); for t: Tap in taps: t.e.clear_buffer()
	while Time.get_ticks_msec() - t0 < sec * 1000.0:
		await T.get_tree().process_frame; for t: Tap in taps: t.pull()
		if G.fight.waves: G.fight.waves.mugs = maxi(G.fight.waves.mugs, 2)      # and it does not end before we have heard enough
	T.ok(true, "%s with %d: %.0f s recorded, %d frames lost%s" % [what, n, sec, taps[3].e.get_discarded_frames(), ", wave %d" % G.fight.waves.n if G.fight.waves else ""])

## REAL TIME. Everybody in a split screen hears what is 4 m in front of them as loud as somebody who plays alone, and as loud as worked out on paper.
func t_audio_ears() -> void:
	T.fresh(); _off(); G.sfx.set_process(false); var tap := Tap.new("Sound"); var worst := {}; var far := [Vector3(0, 0, 30), Vector3(-34, 0, 30), Vector3(0, 0, 70), Vector3(40, 0, -10)]
	for n: int in [1, 2, 3, 4]:
		G.sfx.quiet = true; await T.crew(n); for i in n: var p := G.players[i]; p.mode = "free"; p.position = G.world.at(far[i].x, far[i].z); p.cam_yaw = 0.0; p.yaw = 0.0; p._focus = Vector3.ZERO; p.vel = Vector3.ZERO
		await _secs(1.5); _off(); G.sfx.quiet = false; worst[n] = [0.0, []]
		for i in n:
			var e: Camera3D = G.eyes()[i]; G.sfx.play("slide", e.global_position - e.global_basis.z * 4.0, -6.0); await _secs(0.3); tap.start(); await _secs(0.8); tap.pull(); var v := tap.db(); for p: Node in _flat() + _deep(): p.stop()
			await _secs(0.15); var off := maxf(v.x, v.y) + 27.5; worst[n][1].append(snappedf(off, 0.1)); if absf(off) > absf(worst[n][0]): worst[n][0] = off
	T.tidy(); G.sfx.set_process(true); G.sfx.quiet = true; for n: int in worst: T.ok(absf(worst[n][0]) < 3.0, "with %d playing, each hears it as loud as worked out: off by %s dB" % [n, worst[n][1]])

func _bus(b: String) -> float: return AudioServer.get_bus_volume_db(AudioServer.get_bus_index(b))
## A sled that stands still because the game waits is not heard rushing.
func t_audio_drone() -> void:
	T.fresh(); _on(); var s := G.sfx; G.main.sled.mount(G.player); G.main.sled.vel = 14.0; await T.frames(40); var go: float = s.level.slide; var tune0: float = s.level.music_day + s.level.music_night
	G.main.sled.vel = 14.0; G.main.pause(); await T.frames(90); var held: float = s.level.slide; var tune: float = s.level.music_day + s.level.music_night; _off(); G.main.resume(); G.main.sled.vel = 0.0; G.main.sled.dismount(); await T.sim(0.1)
	T.ok(go > 0.3 and held < 0.01, "a fast sled is heard (%.2f), in the pause menu it is silent (%.3f)" % [go, held]); T.ok(tune > minf(0.9, tune0 + 0.1), "the music plays on in the menu")
## Another window in front: silence. But not when a friend with a controller plays on.
func t_audio_front() -> void:
	T.fresh(); _on(); await T.frames(5); var a := _bus("Master"); G.main._focused = false; await T.frames(60); var b := _bus("Master"); G.main._focused = true; await T.frames(60); var c := _bus("Master")
	T.ok(a > -0.1 and b < -70.0 and c > -0.1, "silent behind another window, and back again (%.0f, %.0f, %.0f dB)" % [a, b, c]); await T.crew(2); G.main._focused = false; await T.frames(60); b = _bus("Master"); G.main._focused = true; _off(); T.tidy()
	T.ok(b > -0.1, "a pop-up does not silence friends who play on (%.0f dB)" % b)
## Five sliders: off is off, half sounds half as loud, and an old choice stays as loud as it was.
func t_audio_sliders() -> void:
	var keep := {}; for k in ["music", "sound", "voices", "around", "menu", "even"]: keep[k] = G.cfg[k]
	for q: Array in [["Music", "music", -2.5], ["Sound", "sound", 0.0], ["Voices", "voices", 0.0], ["Around", "around", 0.0], ["Menu", "menu", 0.0]]:
		var i := AudioServer.get_bus_index(q[0]); G.cfg[q[1]] = 0.0; G.sfx.apply(); var off := AudioServer.is_bus_mute(i); G.cfg[q[1]] = 0.5; G.sfx.apply(); var half := _bus(q[0]); G.cfg[q[1]] = 1.0; G.sfx.apply()
		T.ok(off and absf(_bus(q[0]) - q[2]) < 0.1 and absf(half - q[2] + 12.0) < 0.2 and not AudioServer.is_bus_mute(i), "%s: silent at 0, %.1f dB half way, %.1f dB at the end" % [q[0], half, _bus(q[0])])
	var worst := 0.0
	for x: float in [0.0, 0.05, 0.3, 0.7, 0.9, 1.0]:
		G.cfg.merge({"music": x, "sound": x, "even": false}, true); G.sfx.apply(); var was := linear_to_db(maxf(x * 0.75, 0.0001)); worst = maxf(worst, absf(_bus("Music") - was)); for b in ["Sound", "Voices", "Around", "Menu"]: worst = maxf(worst, absf(_bus(b) - linear_to_db(maxf(x, 0.0001))))
		G.sfx.apply()
	T.ok(worst < 0.1, "what somebody chose in 3.x is as loud as it was, everywhere, also after a second start (%.2f dB off)" % worst); G.cfg.merge(keep, true); G.sfx.apply()
## Two hundred footsteps and forty hits a second, and in between somebody says something and a chime rings: those are heard to the end.
func t_audio_crowd() -> void:
	T.fresh(); _on(); var s := G.sfx; var at := G.cam.global_position; var was := {}; var cut := []; var rung := {}; var most := 0; var t0 := Time.get_ticks_msec(); var i := -1; var next := 0      # by the clock on the wall: the mixer does not run faster, however fast the game does
	while Time.get_ticks_msec() - t0 < 9000:
		await T.get_tree().process_frame; if Time.get_ticks_msec() < next: continue
		next = Time.get_ticks_msec() + 15; i += 1
		for k in 4: s.play("step%d" % (i % 5), at + Vector3(randf_range(-20, 20), 0, randf_range(-20, 20)), -7.0, 1.0)
		if i % 2 == 0: s.play("hit%d" % (i % 3), at + Vector3(randf_range(-9, 9), 0, randf_range(-9, 9)), 2.0, 1.0)
		if i % 40 == 0: s.play(["bell", "pickup", "shimmer", "caught"][i / 40 % 4], at + Vector3(6, 0, 0), 0.0, 1.0)
		if i % 25 == 0: s.play("oof0", at + Vector3(0, 0, 8), 0.0, 1.0); s.ui(["point", "ouch", "go", "wave", "thief"][i / 25 % 5])
		var on := 0; for l: Sfx.Track in s.pool: if l.p.playing and l.what in ["step", "hit"]: on += 1
		most = maxi(most, on)
		for p: AudioStreamPlayer in s.tells.map(func(l: Sfx.Track) -> Node: return l.p) + s.says.map(func(l: Sfx.Track) -> Node: return l.p) + s.flatp:
			var now := [p.stream.get_instance_id(), p.get_playback_position(), p.stream.get_length(), p.stream.resource_path.get_file()] if p.playing else []; if not now.is_empty(): rung[p.stream.resource_path.get_file()] = true
			if was.has(p) and not was[p].is_empty() and (now.is_empty() or now[1] < was[p][1] - 0.02) and was[p][1] < was[p][2] - 0.12: cut.append("%s at %.2f of %.2f" % [was[p][3], was[p][1], was[p][2]])
			was[p] = now
	_off(); T.ok(rung.size() >= 8 and cut.is_empty(), "%d kinds of chimes and voices, every one heard to its end %s" % [rung.size(), cut.slice(0, 4)]); T.ok(most > 5 and most <= 9, "at most %d steps and hits at once, of %d started" % [most, i * 9 / 2])
## The music steps back while the friends tell their story by the fire, and stops fighting when the snowmen come back to say please.
func t_audio_hush() -> void:
	T.fresh(); _on(); var s := G.sfx; await T.sim(5.0); var all := func() -> float: return s.level.music_day + s.level.music_night
	var a: float = all.call(); var f := G.friends; f.kind = "evening"; f.who = f.npc("Juniper"); f.set_process(false); await T.sim(4.0); var b: float = all.call()
	f.kind = ""; f.who = null; f.set_process(true); G.cfg.game = 2; G.fight.begin(); await T.sim(6.0); var c: float = s.level.music_fight; G.fight.waves.set_process(false); var w := G.fight.waves; var g: Array = []
	for i in 240: w.show = 0.5; await T.get_tree().physics_frame
	g = [s.level.music_fight, all.call()]; w.show = -1.0; G.fight.leave(); G.cfg.game = 0; _off(); await T.sim(0.1)
	T.ok(a > 0.9 and b < 0.35, "quieter while the friends talk by the fire (%.2f, then %.2f)" % [a, b]); T.ok(c > 0.9 and g[0] < 0.1 and g[1] > 0.6, "the fight music ends with the last wave (%.2f, then %.2f and %.2f)" % [c, g[0], g[1]])
## A snowball on its way is heard once, before it lands, from its own side. A catch, a thief, a wave and the golden moment have a sound of their own.
func t_audio_cues() -> void:
	T.fresh(); var s := G.sfx; _on(); var heard := {}; var p := G.player; G.cfg.difficulty = 0; G.fight.begin(); await T.sim(4.2); G.balls.clear()
	for k in G.kids: if k is Npc: k.position = G.world.at(-60.0, 60.0 + G.kids.find(k)); k.stun = 99.0
	var see := func() -> void: for l: Sfx.Track in s.tells: if l.p.playing: heard[l.what] = signf(l.side.pan) if absf(l.side.pan) > 0.1 else 0.0
	p.position = G.world.at(World.ARENA.x - 8.0, World.ARENA.y); p.cam_yaw = 0.0; await T.sim(0.3); var foe: Kid = G.fight.cool_team[0]; var n0 := 0; var before := false; var b := G.balls.spawn(foe, p.chest() + Vector3(12, 0.4, 0), Vector3.ZERO); b.team = 1; b.v = Balls.solve(b.p, p.chest(), 14.0)
	for i in 90:
		p.soon = G.balls.coming(p); await T.get_tree().physics_frame; await T.get_tree().process_frame; see.call(); if heard.has("coming") and G.balls.live.has(b): before = true
	T.ok(before and heard.get("coming", 0.0) > 0.0, "a snowball from the right is heard from the right before it lands (%s)" % heard); G.fight.leave(); p.soon = INF; await T.sim(0.1)
	for n in ["coming", "caught", "thief", "clink", "wave", "gold"]: T.ok(s.bank.has(n), "there is a sound for %s" % n)
	var all := ""; for f in ["player", "kid", "waves"]: all += (load("res://scripts/%s.gd" % f) as GDScript).source_code
	if all != "": T.ok(["gold", "caught", "thief", "clink", "wave"].all(func(n: String) -> bool: return "\"%s\"" % n in all), "and each is played where it happens")      # an exe has no source to read
	_off(); G.cfg.difficulty = 1
func t_audio_named() -> void: # every sound somebody asks for by name has been made
	var miss := []; var n := 0; var re := RegEx.create_from_string("sfx\\.(?:play|ui)\\(\"([a-z_0-9%]+)\"(?!\\s*\\+)"); var d := DirAccess.open("res://scripts")
	for f: String in d.get_files():
		if f.get_extension() not in ["gd", "gdc"]: continue
		var src := FileAccess.get_file_as_string("res://scripts/" + f); if src == "": continue
		for m: RegExMatch in re.search_all(src): n += 1; var s := m.get_string(1).replace("%d", "0"); if not G.sfx.bank.has(s) and not (f + " " + s) in miss: miss.append(f + " " + s)
	T.ok(miss.is_empty(), "%d places ask for a sound, and every one of them exists %s" % [n, miss])
