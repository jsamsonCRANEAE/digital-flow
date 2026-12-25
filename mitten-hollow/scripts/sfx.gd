class_name Sfx
extends Node3D
## All sound. Positional voices are pooled; music tracks cross-fade with the mood.

var bank := {}; var pool: Array[AudioStreamPlayer3D] = []; var flatp: Array[AudioStreamPlayer] = []; var _i := 0; var _j := 0
var music := {}; var level := {}; var loops := {}; var fire: AudioStreamPlayer3D; var want := {}; var quiet := false   # accelerated tests run thousands of frames a second, which Godot's mixer cannot keep up with safely

## Only touch a player's volume when the change is audible; every write makes the mixer allocate.
static func _vol(p: AudioStreamPlayer, linear: float) -> void:
	var db := linear_to_db(maxf(linear, 0.001))
	if absf(db - p.volume_db) > 0.15: p.volume_db = db

func setup() -> void:
	quiet = G.main.headless and G.main.bot
	for n in ["Music", "Sound"]:
		AudioServer.add_bus(); AudioServer.set_bus_name(AudioServer.bus_count - 1, n); AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	var lim := AudioEffectHardLimiter.new(); lim.ceiling_db = -0.8; AudioServer.add_bus_effect(0, lim)
	for f in ResourceLoader.list_directory("res://audio"):
		if f.ends_with(".ogg"): bank[f.get_basename()] = load("res://audio/" + f)
	for i in 22:
		var p := AudioStreamPlayer3D.new(); p.bus = "Sound"; p.unit_size = 5.0; p.max_distance = 48.0; p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; p.panning_strength = 0.7; add_child(p); pool.append(p)
	for i in 6: var p := AudioStreamPlayer.new(); p.bus = "Sound"; add_child(p); flatp.append(p)
	for m in ["music_day", "music_night", "music_fight", "tune_lane", "tune_waltz", "tune_lullaby"]: music[m] = _loop(m, "Music")
	for l in ["wind", "slide", "roll", "skate"]: loops[l] = _loop(l, "Sound"); want[l] = 0.0
	fire = AudioStreamPlayer3D.new(); fire.stream = _looped("fire"); fire.bus = "Sound"; fire.unit_size = 4.0; fire.max_distance = 24.0; fire.position = Vector3(0, 0.6, 0); fire.volume_db = 3.0; add_child(fire)
	if not quiet: fire.play()
	apply()

func _looped(n: String) -> AudioStream:
	var s: AudioStreamOggVorbis = bank[n]; s.loop = true; return s
func _loop(n: String, bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new(); p.stream = _looped(n); p.bus = bus; p.volume_db = -60.0; add_child(p)
	if not quiet: p.play()
	return p

func apply() -> void:
	for p: Array in [["Music", G.cfg.music * 0.75], ["Sound", G.cfg.sound]]:
		var i := AudioServer.get_bus_index(p[0]); AudioServer.set_bus_volume_db(i, linear_to_db(maxf(p[1], 0.0001))); AudioServer.set_bus_mute(i, p[1] < 0.01)

func play(n: String, at: Vector3, db := 0.0, pitch := 1.0) -> void:
	if quiet: return
	var p := pool[_i]; _i = (_i + 1) % pool.size()
	p.stream = bank[n]; p.position = at; p.volume_db = db + 2.0; p.pitch_scale = pitch; p.play()
func ui(n: String, db := 0.0, pitch := 1.0) -> void:
	if quiet: return
	var p := flatp[_j]; _j = (_j + 1) % flatp.size()
	p.stream = bank[n]; p.volume_db = db - 3.0; p.pitch_scale = pitch; p.play()

func _process(dt: float) -> void:
	var pl := G.player
	if pl == null or G.world == null or quiet: return
	var fighting := G.fight.state in ["count", "play"]
	var night := smoothstep(0.35, 0.7, G.world.night)
	var goal := {"music_fight": 1.0 if fighting else 0.0, "music_day": 0.0 if fighting else 1.0 - night, "music_night": 0.0 if fighting else night}
	goal.merge({"tune_lane": 0.0, "tune_waltz": 0.0, "tune_lullaby": 0.0}); var own: String = Goods.item(G.goods.use.tune)[5] if G.goods.use.get("tune", "") != "" else ""
	if not fighting: # the lane has a tune of its own; from a music box you can take one home
		if own != "": goal[own] = 1.0; goal.music_day = 0.0; goal.music_night = 0.0
		if G.players.any(func(q: Player) -> bool: return Lane.inside(q.position, 1.0)): for k: String in goal: goal[k] = 1.0 if k == "tune_lane" else 0.0
	for k: String in music:
		var p: AudioStreamPlayer = music[k]; level[k] = move_toward(level.get(k, 0.0), goal[k], dt * (0.9 if fighting else 0.28)); _vol(p, level[k])
	want.wind = 0.0; want.slide = 0.0; want.roll = 0.0; want.skate = 0.0; var quick := 0.0
	for q in G.players: # one room, one pair of speakers: the loudest of you is what you hear
		want.wind = maxf(want.wind, 0.22 + 0.12 * G.world.air.wind + clampf((q.position.y - 3.0) * 0.045, 0.0, 0.5))
		if q.mode == "sled" and q.sled: want.slide = maxf(want.slide, clampf(absf(q.sled.vel) / 15.0, 0.0, 1.0) * (0.15 if q.sled.air else 0.9)); quick = maxf(quick, q.vel.length())
		if q.mode == "roll": want.roll = maxf(want.roll, clampf(q.vel.length() / 3.0, 0, 1) * 0.6)
		if q.skating: want.skate = maxf(want.skate, clampf((q.vel.length() - 0.5) / 5.0, 0, 1) * 0.8)
	for k: String in loops:
		var p: AudioStreamPlayer = loops[k]; level[k] = lerpf(level.get(k, 0.0), want[k], 1.0 - exp(-7.0 * dt)); _vol(p, level[k])
	if level.slide > 0.01: loops.slide.pitch_scale = 0.8 + clampf(quick / 24.0, 0, 0.8)
