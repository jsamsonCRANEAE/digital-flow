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
	var wide := 0.406; var what := ""; var rank := 0.0; var loud := 0.0; var hush := 1.0      # how far to a side it may go; what plays, how much it matters, how loud it arrives, and how much quieter in a crowd

## Three pools, so that footsteps can never take the voice of a chime. What is told and what is said is always heard to its end.
const TELL := ["bell", "pickup", "shimmer", "jingle", "coming", "caught", "clink", "whump", "nibble", "dragtick", "snap"]
const SAY := ["hehe", "oof", "yay", "hum", "say", "hoho", "shh", "bark", "pant", "meow", "mrrp", "nicker", "whinny", "snort", "chirr"]
const MANY := {"step": 5, "hit": 4, "throw": 4, "say": 4, "hehe": 2, "oof": 3, "clink": 2, "coming": 4}      # how many of a kind at once; of all others three
const PARTS := {"Music": ["music", 0.75], "Sound": ["sound", 1.0], "Voices": ["voices", 1.0], "Around": ["around", 1.0], "Menu": ["menu", 1.0]}      # the sliders
const BIG := ["thief", "wave", "win", "caught"]      # the music makes a little room for these

var bank := {}; var pool: Array[Track] = []; var tells: Array[Track] = []; var says: Array[Track] = []; var flatp: Array[AudioStreamPlayer] = []; var menup: Array[AudioStreamPlayer] = []
var music := {}; var level := {}; var loops := {}; var fire: AudioStreamPlayer; var want := {}; var quiet := false   # accelerated tests run thousands of frames a second
var _lanes := {}; var _purr := 0.0; var _dip := 0.0; var _dip_t := 0.0; var _front := 1.0; var _soon := {}; var _last := {}; var _had := {}; var _heads := 1

func setup() -> void:
	quiet = G.main.headless and G.main.bot
	for n: String in PARTS: _bus(n, "Master")
	var lim := AudioEffectHardLimiter.new(); lim.ceiling_db = -0.8; AudioServer.add_bus_effect(0, lim)
	for f in ResourceLoader.list_directory("res://audio"):
		if f.ends_with(".ogg"): bank[f.get_basename()] = load("res://audio/" + f)
	for i in 18: pool.append(_lane("Act%d" % i, "Sound", true))
	for i in 10: tells.append(_lane("Tell%d" % i, "Sound", true))
	for i in 8: says.append(_lane("Say%d" % i, "Voices", true))
	for i in 14: var p := AudioStreamPlayer.new(); p.bus = "Sound" if i < 11 else "Menu"; add_child(p); (flatp if i < 11 else menup).append(p)
	for m in ["music_day", "music_night", "music_fight", "tune_lane", "tune_waltz", "tune_lullaby", "tune_sleigh"]: music[m] = _loop(m, "Music").p
	for l in ["wind", "waves", "rigging", "crickets", "murmur", "trolley", "slide", "roll", "skate"]: loops[l] = _loop(l, "Around" if l in ["wind", "waves", "rigging", "crickets", "murmur"] else "Sound").p; want[l] = 0.0
	var f := _loop("fire", "Around", true); f.at = Vector3(0, 0.6, 0); f.db = 3.0; f.unit = 4.0; f.reach = 24.0; fire = f.p
	var c := _loop("purr", "Voices", true, false); c.unit = 2.2; c.reach = 12.0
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

## The sliders. Half way sounds half as loud (up to 3.7 the upper half did next to nothing); what somebody had chosen before stays exactly as loud.
func apply() -> void:
	if not G.cfg.even:
		G.cfg.even = true; G.cfg.music = sqrt(clampf(G.cfg.music, 0.0, 1.0)); G.cfg.sound = sqrt(clampf(G.cfg.sound, 0.0, 1.0)); for k in ["voices", "around", "menu"]: G.cfg[k] = G.cfg.sound
	for b: String in PARTS:
		var k: String = PARTS[b][0]; var x := clampf(G.cfg[k], 0.0, 1.0); AudioServer.set_bus_mute(AudioServer.get_bus_index(b), x < 0.01); _part(b)
		if _had.has(k) and _had[k] != x and k != "music": _try(k)
		_had[k] = x
func _part(b: String) -> void: var x := clampf(G.cfg[PARTS[b][0]], 0.0, 1.0); AudioServer.set_bus_volume_db(AudioServer.get_bus_index(b), linear_to_db(maxf(x * x * PARTS[b][1], 0.0001)) - (5.0 * _dip if b == "Music" else (0.7 * (G.players.size() - 1) if b == "Sound" else 0.0)))
func _try(k: String) -> void: # let them hear what they are moving
	if _again("try", 180): return
	match k:
		"voices": if G.cam and G.cam.is_inside_tree(): play("hehe2", G.cam.global_position - G.cam.global_basis.z * 4.0, -3.0)
		"sound": ui("point", -4.0)
		"menu": ui("click")
func _again(n: String, ms: int) -> bool: var now := Time.get_ticks_msec(); var yes: bool = now - int(_last.get(n, -9999)) < ms; _last[n] = _last[n] if yes else now; return yes

## How a sound reaches the nearest pair of ears: loudness with distance, side, and the dullness of snow in between.
func _place(l: Track) -> void:
	var ear: Camera3D = null; var d := INF
	for c in G.eyes(): if c.is_inside_tree(): var q := c.global_position.distance_to(l.at); if q < d: d = q; ear = c
	if ear == null or d >= l.reach: l.loud = 0.0; AudioServer.set_bus_volume_db(l.bus, -80.0); return
	var loud := db_to_linear(minf(l.db - linear_to_db(d / l.unit + 0.00001), 3.0)) * (1.0 - d / l.reach); l.loud = loud * l.hush
	var v := ear.global_basis.orthonormalized().inverse() * (l.at - ear.global_position); var flat := Vector2(v.x, v.z).length(); var x := l.wide * v.x / flat if flat > 0.001 else 0.0      # 0.406: right beside you, the other ear still hears two thirds of it
	var left := sqrt((1.0 - x) / 2.0); var right := sqrt((1.0 + x) / 2.0)
	l.side.pan = (right - left) / (right + left); l.dull.gain = db_to_linear(-24.0 * (1.0 - minf(1.0, loud)))
	AudioServer.set_bus_volume_db(l.bus, linear_to_db(maxf(l.loud * (left + right) / 2.0, 0.0001)))

## Something that happens somewhere. The nearest ones win when there are too many; what nobody can hear is not played.
func play(n: String, at: Vector3, db := 0.0, pitch := 1.0, wide := 0.406) -> void:
	var far := G.eye_far(at); if quiet or far >= 48.0: return
	if n.begins_with("step") and not G.season.snow(at.x, at.z): var q := G.season.tread(n, at); n = q[0]; db += q[1]; pitch *= q[2]
	elif n.begins_with("hit") and at.z < Places.FAR and Stuff.at(at) != Stuff.SNOW and not G.world.on_water(at.x, at.z): n = "rustle%d" % (randi() % 3)      # a ball of hay, or of leaves
	var f := n.rstrip("0123456789"); var told := f in TELL or f in SAY; var lanes := says if f in SAY else (tells if told else pool)
	var rank := db - linear_to_db(maxf(far, 1.0)); var many := 0; var free: Track = null; var same: Track = null; var least: Track = null
	for l in lanes:
		if not l.p.playing: free = l; continue
		if l.what == f:
			many += 1; if same == null or l.rank < same.rank: same = l
		if least == null or l.rank < least.rank: least = l
	var l := free
	if many >= int(MANY.get(f, 3)): l = same if not told and rank > same.rank else null
	elif free == null: l = least if not told and rank > least.rank else null
	if l == null: return
	l.p.stop(); l.at = at; l.db = db + 2.0; l.wide = wide; l.what = f; l.rank = rank; l.hush = 1.0; _place(l)
	if not told: l.hush = _crowd(l.loud); _place(l)
	l.p.stream = bank[n]; l.p.pitch_scale = pitch; l.p.play()
## In a crowd each one is a little quieter, so that together they fit. Whoever sounds alone is as loud as ever.
const CROWD := 0.5
func _crowd(loud: float) -> float:
	var own := loud * loud; var power := own
	for l: Track in pool + tells + says: if l.p.playing: power += pow(l.loud * maxf(0.0, 1.0 - l.p.get_playback_position() / l.p.stream.get_length()), 2.0)
	return minf(1.0, sqrt(maxf(CROWD, own) / maxf(power, 0.0001)))
## Something told to whoever sits here, from no place in particular.
func ui(n: String, db := 0.0, pitch := 1.0) -> void:
	if quiet or _again(n, 45): return      # three at the same moment are one
	var from := menup if n in ["click", "hover"] else flatp; var p := from[0]; var left := INF
	for q in from: var rest := q.stream.get_length() / q.pitch_scale - q.get_playback_position() if q.playing else -1.0; if rest < left: left = rest; p = q      # a free one, or the one that is nearly over
	p.stop(); p.stream = bank[n]; p.volume_db = db - 3.0 + (linear_to_db(_crowd(db_to_linear(db - 3.0))) * 0.5 if from == flatp else 0.0); p.pitch_scale = pitch; p.play(); if n in BIG: _dip_t = 0.7      # stopped first: see the rules at the top
## The cat, for as long as it purrs.
func purr(at: Vector3, strength: float) -> void: _purr = strength; (_lanes.purr as Track).at = at

func _vol(n: String, linear: float) -> void: AudioServer.set_bus_volume_db((_lanes[n] as Track).bus, linear_to_db(maxf(linear, 0.001)))

func _process(dt: float) -> void:
	var pl := G.player; var front := move_toward(_front, 1.0 if G.main.front() or Awake.goes_on() else 0.0, dt * 3.0)
	if front != _front: _front = front; AudioServer.set_bus_volume_db(0, linear_to_db(maxf(front * front, 0.0001)))      # another window is in front, and nobody plays on
	if pl == null or G.world == null or quiet: return
	if G.players.size() != _heads: _heads = G.players.size(); _part("Sound")      # more of you, more to hear: all of it a touch quieter
	_dip_t -= dt; var dip := move_toward(_dip, 1.0 if _dip_t > 0.0 else 0.0, dt * (12.0 if _dip_t > 0.0 else 1.2)); if dip != _dip: _dip = dip; _part("Music")
	for p in G.players: # a snowball is on its way to you, and from where
		var near := p.soon < 0.75 and G.fight.state == "play"; if near and not _soon.get(p.seat, false): _coming(p)
		_soon[p.seat] = near
	var fighting: bool = G.fight.state in ["count", "play"] and not (G.fight.waves and G.fight.waves.show >= 0.0)      # when they come back to say please, nobody is fighting
	var night := smoothstep(0.35, 0.7, G.world.night)
	var goal := {"music_fight": 1.0 if fighting else 0.0, "music_day": 0.0 if fighting else 1.0 - night, "music_night": 0.0 if fighting else night}
	goal.merge({"tune_lane": 0.0, "tune_waltz": 0.0, "tune_lullaby": 0.0}); var own: String = Goods.item(G.goods.use.tune)[5] if G.goods.use.get("tune", "") != "" else ""
	if not fighting: # the lane has a tune of its own; from a music box you can take one home
		if own != "": goal[own] = 1.0; goal.music_day = 0.0; goal.music_night = 0.0
		if G.players.any(func(q: Player) -> bool: return Lane.inside(q.position, 1.0)): for k: String in goal: goal[k] = 1.0 if k == "tune_lane" else 0.0
	goal.tune_sleigh = 0.0; if not fighting and G.visit and G.visit.act in ["in", "here", "up", "bye"]: for k: String in goal: goal[k] = 1.0 if k == "tune_sleigh" else 0.0
	if G.house and G.house.tv.web() and (G.players.any(func(p: Player) -> bool: return House.room(p) == 1) or G.house.tv.tube.music() and G.house.tv.tube.playing()): for k: String in goal: goal[k] = 0.0      # the television has the floor
	if G.friends.kind == "evening" and G.friends.who != null: for k: String in goal: goal[k] *= 0.3      # one fire, one story: the music steps back
	for k: String in music: level[k] = move_toward(level.get(k, 0.0), goal[k], dt * (0.9 if fighting else 0.28)); _vol(k, level[k])
	want.wind = 0.0; want.waves = 0.0; want.rigging = 0.0; want.crickets = 0.0; want.murmur = 0.0; want.trolley = 0.0; want.slide = 0.0; want.roll = 0.0; want.skate = 0.0; var quick := 0.0
	var still := get_tree().paused
	for q in G.players: # one room, one pair of speakers: the loudest of you is what you hear
		if G.grocery and Grocery.here(q): # as many voices as there are people, and wheels if you push some
			want.murmur = maxf(want.murmur, clampf(G.grocery.folk.people.size() * 0.13, 0.0, 0.7)); var c: Variant = G.grocery.carry.of.get(q)
			if c != null and c.kind in ["trolley", "small"] and not get_tree().paused: want.trolley = maxf(want.trolley, clampf(q.vel.length() / 2.4, 0.0, 1.0) * 0.6)
		if House.here(q): want.wind = maxf(want.wind, 0.05 + 0.03 * G.world.air.wind); continue      # the storm stays outside
		if not Places.there(q) and G.season.at(q.position.x, q.position.z) == Season.SUMMER: want.crickets = maxf(want.crickets, 0.8 * smoothstep(0.3, 0.8, G.world.night))
		if Places.there(q) and G.places.away and G.places.away.id == "harbour": want.rigging = maxf(want.rigging, lerpf(0.55, 0.0, smoothstep(10.0, 46.0, Vector2(q.position.x - 15.0, q.position.z - 2048.0 + 14.0).length())))      # ropes against the masts
		if Sea.me and Places.there(q): want.waves = maxf(want.waves, lerpf(0.85, 0.16, smoothstep(0.0, 42.0, -Sea.land_at(q.position))))      # you hear the sea everywhere in the town, and best of all from the sand
		want.wind = maxf(want.wind, 0.22 + 0.12 * G.world.air.wind + clampf((q.position.y - 3.0) * 0.045, 0.0, 0.34))
		if still: continue      # nothing glides while the game waits
		if q.mode == "sled" and q.sled: want.slide = maxf(want.slide, clampf(absf(q.sled.vel) / 15.0, 0.0, 1.0) * (0.15 if q.sled.air else 0.9)); quick = maxf(quick, q.vel.length())
		if q.mode == "glide" and q.ride: want.slide = maxf(want.slide, clampf(q.ride.speed() / 17.0, 0.0, 1.0) * (0.12 if q.ride.air else 0.9)); quick = maxf(quick, q.ride.speed()); want.wind = maxf(want.wind, 0.2 + q.ride.speed() * 0.035)
		if q.mode == "roll": want.roll = maxf(want.roll, clampf(q.vel.length() / 3.0, 0, 1) * 0.6)
		if q.skating: want.skate = maxf(want.skate, clampf((q.vel.length() - 0.5) / 5.0, 0, 1) * 0.8)
	for k: String in loops: level[k] = lerpf(level.get(k, 0.0), want[k], 1.0 - exp(-7.0 * dt)); _vol(k, level[k])
	if level.slide > 0.01: loops.slide.pitch_scale = 0.8 + clampf(quick / 24.0, 0, 0.8)
	_place(_lanes.fire); var c: Track = _lanes.purr; var on := _purr > 0.01 and not get_tree().paused; if on != c.p.playing: c.p.playing = on
	if on: c.db = linear_to_db(maxf(_purr * 0.8, 0.001)); _place(c)
	for l: Track in pool + tells + says: if l.p.playing: _place(l)      # you may turn your head while it sounds
func _coming(p: Player) -> void:
	var best := INF; var from := Vector3.INF; for b in G.balls.live: if b.team >= 0 and b.team != p.team and not b.big and G.flat(p.position - b.p).dot(b.v) > 0.0 and b.p.distance_to(p.position) < best: best = b.p.distance_to(p.position); from = b.p
	if from != Vector3.INF and p.cam.is_inside_tree(): play("coming", p.cam.global_position + (from - p.cam.global_position).normalized() * 3.0, -1.0, randf_range(0.97, 1.04), 0.85)
