class_name Sfx
extends Node3D
## All sound. Voices are pooled and placed by ear; music tracks cross-fade with the mood.
## Two rules, or the whole game can vanish in the middle of a throw: no AudioStreamPlayer3D, and never touch the volume of a player that is playing.
## Either makes the engine (4.6) throw away notes its sound thread may still be reading. So every voice and every loop has a bus of its own,
## and only the bus gets louder, duller, or moves to a side: those are plain numbers. tools/crew/audio.gd listens for both.

## A player on a bus of its own.
class Track:
	var p: AudioStreamPlayer; var bus := 0; var side: AudioEffectPanner; var dull: AudioEffectHighShelfFilter
	var at := Vector3.ZERO; var db := 0.0; var unit := 5.0; var reach := 48.0      # where it is, how loud, up to where it is at its loudest, and from where on nobody hears it

var bank := {}; var pool: Array[Track] = []; var flatp: Array[AudioStreamPlayer] = []; var _i := 0; var _j := 0
var music := {}; var level := {}; var loops := {}; var fire: AudioStreamPlayer; var want := {}; var quiet := false   # accelerated tests run thousands of frames a second
var _lanes := {}; var _purr := 0.0

func setup() -> void:
	quiet = G.main.headless and G.main.bot
	for n in ["Music", "Sound"]: _bus(n, "Master")
	var lim := AudioEffectHardLimiter.new(); lim.ceiling_db = -0.8; AudioServer.add_bus_effect(0, lim)
	for f in ResourceLoader.list_directory("res://audio"):
		if f.ends_with(".ogg"): bank[f.get_basename()] = load("res://audio/" + f)
	for i in 22: pool.append(_lane("Voice%d" % i, "Sound", true))
	for i in 6: var p := AudioStreamPlayer.new(); p.bus = "Sound"; add_child(p); flatp.append(p)
	for m in ["music_day", "music_night", "music_fight", "tune_lane", "tune_waltz", "tune_lullaby"]: music[m] = _loop(m, "Music").p
	for l in ["wind", "slide", "roll", "skate"]: loops[l] = _loop(l, "Sound").p; want[l] = 0.0
	var f := _loop("fire", "Sound", true); f.at = Vector3(0, 0.6, 0); f.db = 3.0; f.unit = 4.0; f.reach = 24.0; fire = f.p
	var c := _loop("purr", "Sound", true, false); c.unit = 2.2; c.reach = 12.0
	apply()

func _bus(n: String, to: String) -> int:
	AudioServer.add_bus(); var i := AudioServer.bus_count - 1; AudioServer.set_bus_name(i, n); AudioServer.set_bus_send(i, to); return i
func _lane(n: String, to: String, placed: bool) -> Track:
	var l := Track.new(); l.bus = _bus(n, to); AudioServer.set_bus_volume_db(l.bus, -80.0); l.p = AudioStreamPlayer.new(); l.p.bus = n; add_child(l.p)
	if placed:
		l.dull = AudioEffectHighShelfFilter.new(); l.dull.cutoff_hz = 5000.0; l.dull.resonance = 1.0; AudioServer.add_bus_effect(l.bus, l.dull)
		l.side = AudioEffectPanner.new(); AudioServer.add_bus_effect(l.bus, l.side)
	return l
func _looped(n: String) -> AudioStream:
	var s: AudioStreamOggVorbis = bank[n]; s.loop = true; return s
func _loop(n: String, bus: String, placed := false, now := true) -> Track:
	var l := _lane(n, bus, placed); l.p.stream = _looped(n); _lanes[n] = l
	if now and not quiet: l.p.play()
	return l

func apply() -> void:
	for p: Array in [["Music", G.cfg.music * 0.75], ["Sound", G.cfg.sound]]:
		var i := AudioServer.get_bus_index(p[0]); AudioServer.set_bus_volume_db(i, linear_to_db(maxf(p[1], 0.0001))); AudioServer.set_bus_mute(i, p[1] < 0.01)

## How a sound reaches the nearest pair of ears: loudness with distance, side, and the dullness of snow in between.
func _place(l: Track) -> void:
	var ear: Camera3D = null; var d := INF
	for c in G.eyes(): if c.is_inside_tree(): var q := c.global_position.distance_to(l.at); if q < d: d = q; ear = c
	if ear == null or d >= l.reach: AudioServer.set_bus_volume_db(l.bus, -80.0); return
	var loud := db_to_linear(minf(l.db - linear_to_db(d / l.unit + 0.00001), 3.0)) * (1.0 - d / l.reach)
	var v := ear.global_basis.orthonormalized().inverse() * (l.at - ear.global_position); var flat := Vector2(v.x, v.z).length(); var x := 0.406 * v.x / flat if flat > 0.001 else 0.0      # 0.406: right beside you, the other ear still hears two thirds of it
	var left := sqrt((1.0 - x) / 2.0); var right := sqrt((1.0 + x) / 2.0)
	l.side.pan = (right - left) / (right + left); l.dull.gain = db_to_linear(-24.0 * (1.0 - minf(1.0, loud)))
	AudioServer.set_bus_volume_db(l.bus, linear_to_db(maxf(loud * (left + right) / 2.0, 0.0001)))

func play(n: String, at: Vector3, db := 0.0, pitch := 1.0) -> void:
	if quiet or G.eye_far(at) >= 48.0: return
	var l := pool[_i]
	for k in pool.size(): if not pool[(_i + k) % pool.size()].p.playing: _i = (_i + k) % pool.size(); l = pool[_i]; break      # a free one, or the one after the last
	_i = (_i + 1) % pool.size(); l.p.stop(); l.at = at; l.db = db + 2.0; _place(l)
	l.p.stream = bank[n]; l.p.pitch_scale = pitch; l.p.play()
func ui(n: String, db := 0.0, pitch := 1.0) -> void:
	if quiet: return
	var p := flatp[_j]; _j = (_j + 1) % flatp.size()
	p.stop(); p.stream = bank[n]; p.volume_db = db - 3.0; p.pitch_scale = pitch; p.play()      # stopped first: see the rules at the top
## The cat, for as long as it purrs.
func purr(at: Vector3, strength: float) -> void: _purr = strength; (_lanes.purr as Track).at = at

func _vol(n: String, linear: float) -> void: AudioServer.set_bus_volume_db((_lanes[n] as Track).bus, linear_to_db(maxf(linear, 0.001)))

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
	for k: String in music: level[k] = move_toward(level.get(k, 0.0), goal[k], dt * (0.9 if fighting else 0.28)); _vol(k, level[k])
	want.wind = 0.0; want.slide = 0.0; want.roll = 0.0; want.skate = 0.0; var quick := 0.0
	for q in G.players: # one room, one pair of speakers: the loudest of you is what you hear
		want.wind = maxf(want.wind, 0.22 + 0.12 * G.world.air.wind + clampf((q.position.y - 3.0) * 0.045, 0.0, 0.5))
		if q.mode == "sled" and q.sled: want.slide = maxf(want.slide, clampf(absf(q.sled.vel) / 15.0, 0.0, 1.0) * (0.15 if q.sled.air else 0.9)); quick = maxf(quick, q.vel.length())
		if q.mode == "roll": want.roll = maxf(want.roll, clampf(q.vel.length() / 3.0, 0, 1) * 0.6)
		if q.skating: want.skate = maxf(want.skate, clampf((q.vel.length() - 0.5) / 5.0, 0, 1) * 0.8)
	for k: String in loops: level[k] = lerpf(level.get(k, 0.0), want[k], 1.0 - exp(-7.0 * dt)); _vol(k, level[k])
	if level.slide > 0.01: loops.slide.pitch_scale = 0.8 + clampf(quick / 24.0, 0, 0.8)
	_place(_lanes.fire); var c: Track = _lanes.purr; var on := _purr > 0.01 and not get_tree().paused; if on != c.p.playing: c.p.playing = on
	if on: c.db = linear_to_db(maxf(_purr * 0.8, 0.001)); _place(c)
	for l in pool: if l.p.playing: _place(l)      # you may turn your head while it sounds
