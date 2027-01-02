extends RefCounted
## The sums behind a fight, without any picture: tackle.gd, line_sim.gd
## groups: line_sums line_duels line_cast line_shore
var T: Node
const DT := 1.0 / 60.0

func near(a: float, b: float, by: float) -> bool: return absf(a - b) <= by
static func way(pitch: float, yaw := 0.0) -> Vector3: return Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
func rig(id: String) -> LineSim: var q: Dictionary = Tackle.SETS[id]; var s := LineSim.new().rig(q.rod, q.line, q.bait); s.ice = 0.30; s.hole = 0.12; s.deep = 4.0; s.point = way(0.1); s.reset(); return s
## One fight from the strike to the hole. how: "right" keeps the rod bent, lets it run, pumps and winds. "haul" locks the drag and winds. Returns [how it ended, seconds, hardest pull, how the hook sat]
func duel(id: String, kind: String, cm: float, how: String, seed_: int, say := false) -> Array:
	var s := rig(id); s.out = s.hanging(-3.0); for i in 120: s.step(DT)
	var f := LineSim.Fighter.new(kind, cm, seed_, s.bait.hook); s.at = Vector3(0, -3.0, 0); s.who = f; if how == "haul": s.drag = 9999.0
	var pitch := 0.1; var t := 0.0; var up := true; var top := 0.0; var on := false; var log_ := ""; var edge := 0.0
	while t < 900.0:
		t += DT; var was := f.act
		if t < 0.25: pitch += DT * 4.0
		elif how == "haul": pitch = 1.0; s.crank = 1.0
		else:
			if not on and t > 1.0: return ["missed", t, top, f.hold]
			var load_ := s.pull / s.most_pull()      # small ones are simply wound in. With the others: let it run, lift, and wind while the rod goes down
			if s.rub > 0.0: edge = 1.2
			edge -= DT; var lo := -1.28 if edge > 0.0 else 0.30; var hi := -0.95 if edge > 0.0 else 1.1      # the line touches the ice: tip into the water, and work from there
			if s.run > 0.02 or f.act == "run" and load_ > 0.8: s.crank = 0.0; pitch = move_toward(pitch, lo, DT * 2.5 * clampf(load_ * 2.0, 0.0, 1.0)); up = true
			elif load_ < 0.15: s.crank = 1.0; pitch = move_toward(pitch, hi, DT * 2.5)
			elif pitch > hi: s.crank = 1.0; pitch = move_toward(pitch, lo, DT * 1.6 * clampf(load_ * 2.0, 0.0, 1.0))
			elif up: s.crank = 0.3; pitch += DT * 0.7; if pitch > hi: up = false
			else: s.crank = 1.0; pitch -= DT * 0.5 * clampf(load_ * 3.0, 0.0, 1.0); if pitch < lo + 0.02: up = true
		s.hold_it(clampf(pitch, -1.3, 1.25), 0.0); s.step(DT); top = maxf(top, s.pull); f.think(s, DT); var e := f.hooked(s, DT); if e == "hooked": on = true
		if say and f.act != was: log_ += " %s@%.0f(%.1fm %.1fN w%.2f)" % [f.act, t, -s.at.y, s.pull, f.will]
		if s.broke: return ["broke", t, top, f.hold, log_ + " strong %.0f of %.0f, %.1f m out" % [s.strong, s.new_, s.out]]
		if e == "off": return ["off", t, top, f.hold, log_]
		if s.at.y > -0.10 and f.tame(): return ["landed", t, top, f.hold, log_]
	return ["never", t, top, f.hold, log_]

func t_line_sums() -> void:
	for r: String in Tackle.RODS: var q: Dictionary = Tackle.RODS[r]; if not near(LineSim.bent(q.third, q.third), 1.0 / 3.0, 0.0001) or not near(LineSim.load_of(LineSim.bent(5.0, q.third), q.third), 5.0, 0.001): T.ok(false, "%s does not bend as the table says" % r)
	T.ok(LineSim.bent(1000.0, 2.0) < 0.80, "a third of its length at the load in the table, and never more than four fifths (%.2f)" % LineSim.bent(1000.0, 2.0))
	T.ok(near(Tackle.holds("n20"), 31.8, 0.2), "nylon 0.20 holds %.0f N at the knot" % Tackle.holds("n20")); T.ok(near(Tackle.force("perch", 0.2) / Tackle.PULL, 3.7, 0.5) and near(Tackle.force("pike", 3.5) / 1.1 / Tackle.PULL, 24.0, 1.0), "a perch of 200 g pulls %.1f N, a pike of 3.5 kg %.0f N: the curve from the cod, times %.1f" % [Tackle.force("perch", 0.2), Tackle.force("pike", 3.5), Tackle.PULL])
	T.ok(near(Tackle.speed("pike", 35.0), 4.0, 0.3) and near(Tackle.speed("mackerel", 30.0), 5.4, 0.1), "pike of 35 cm %.1f m/s, mackerel of 30 cm %.1f m/s" % [Tackle.speed("pike", 35.0), Tackle.speed("mackerel", 30.0)])
	for q: Array in [["perch", 30.0], ["roach", 30.0], ["pike", 70.0], ["carp", 60.0], ["trout", 50.0], ["cod", 60.0], ["herring", 25.0]]: print("    %s of %.0f cm: %s, pulls %.1f N, %.1f m/s" % [q[0], q[1], Tackle.gram(Tackle.weight(q[0], q[1])), Tackle.force(q[0], Tackle.weight(q[0], q[1])), Tackle.speed(q[0], q[1])])
	# the friction of the rings
	var s := rig("all"); s._angle = 0.0; T.ok(near(s.most_pull(), s.drag, 0.001), "the rod pointed at the fish: the drag alone"); s._angle = deg_to_rad(60.0); T.ok(s.most_pull() / s.drag > 1.3 and s.most_pull() / s.drag < 1.6, "the rod at 60 degrees: %.2f times the drag" % (s.most_pull() / s.drag))
	# sinking, the bottom, and hanging
	s = rig("all"); s.open = true; var t := 0.0; while not s.ground and t < 60.0: s.step(DT); t += DT
	T.ok(near(t, 4.0 / Tackle.sink(4.0), 1.2), "4 g are on the bottom, four metres down, after %.1f s" % t); s.open = false; s.step(DT); T.ok(s.pull < 0.002, "and the line is slack there"); s.crank = 1.0; for i in 30: s.step(DT)
	s.crank = 0.0; for i in 30: s.step(DT)
	T.ok(s.at.y > -3.9 and s.at.y < -3.2 and near(s.pull, 0.0353, 0.002), "half a second of winding lifts it to %.2f m, and it hangs by %.3f N" % [s.at.y, s.pull])
	# somebody far too strong: what gives first
	for how: String in ["drag", "locked"]:
		s = rig("all"); var f := LineSim.Fighter.new("pike", 90.0, 3); f.kg = 12.0; f.force = 300.0; f.slick = 20.0; f.act = "run"; f.work = 1.0; f.head = Vector3(0.9, -0.3, 0.2).normalized(); s.room = 500.0; s.out = s.hanging(-3.0); s.at = Vector3(0, -3.0, 0); s.who = f; if how == "locked": s.drag = 9999.0
		var most := 0.0; var bound := 0.0; var gone := s.out; for i in 60: s.step(DT); most = maxf(most, s.pull); bound = maxf(bound, s.drag * Tackle.STICKY * exp(Tackle.RUB * s._angle)); if s.broke: break
		if how == "drag": T.ok(not s.broke and s.out > gone + 0.5 and most < s.strong, "a pull of 300 N: the drag gives %.1f m of line in a second, and the line feels %.0f N at most (drag and rings alone %.0f, the rest is the jerk before the spool turns)" % [s.out - gone, most, bound])
		else: T.ok(s.broke and most > s.strong * 0.99, "with the drag closed the line breaks where it should, at %.0f N" % s.strong)

func t_line_duels() -> void:
	var said := OS.get_environment("SAY") != ""
	for q: Array in [["fine", "roach", 24.0, 8, 0], ["all", "perch", 36.0, 8, 0], ["all", "trout", 46.0, 7, 0], ["big", "pike", 76.0, 7, 8]]: # [set, who, how long, how many of eight somebody lands who does it right, how many are lost by hauling]
		var won := 0; var lost := 0; var secs := []
		for i in 8:
			var r := duel(q[0], q[1], q[2], "right", i * 7 + 3, said); won += int(r[0] == "landed"); secs.append(r[1]); if said: print("       ", r)
			lost += int(duel(q[0], q[1], q[2], "haul", i * 7 + 3)[0] != "landed") if q[4] > 0 else 0
		secs.sort(); T.ok(won >= q[3] - 1 and lost >= q[4], "%s of %.0f cm, %s: %d of 8 landed, in %.0f s or so%s" % [q[1], q[2], Tackle.gram(Tackle.weight(q[1], q[2])), won, secs[4], ". Drag closed and hauled: %d of 8 lost" % lost if q[4] > 0 else ""]); T.ok(absf(float(secs[4]) - Tackle.fight(Tackle.weight(q[1], q[2])) * float(Tackle.FISH[q[1]].get("lasts", 1.0))) < 14.0 + float(secs[4]) * 0.5, "about as long as the table says (%.0f s)" % (Tackle.fight(Tackle.weight(q[1], q[2])) * float(Tackle.FISH[q[1]].get("lasts", 1.0))))

# ---------------------------------------------------------------- open water
func shore(id: String, high := 1.0) -> LineSim: var q: Dictionary = Tackle.SETS[id]; var s := LineSim.new(); s.deep = 4.0; s.high = high; s.wide = 500.0; s.hold_it(0.3, 0.0); s.rig(q.rod, q.line, q.bait); s.drag *= float(q.get("drag", 1.0)); return s
## How far it flies when somebody lets go at u.
func flung(s: LineSim, u: float, wind := Vector3.ZERO) -> float:
	s.wind = wind; s.hold_it(1.2, 0.0); s.reset(); s.throw(Tackle.leaves(s.rod, s.bait.g) * Tackle.swung(u), Tackle.lets_go(u), 0.0); var t := 0.0; while s.flying and t < 20.0: s.step(DT); t += DT
	return s.at.z
func best(s: LineSim, wind := Vector3.ZERO) -> Array:
	var o := [0.0, 0.0]; for i in 21: var d := flung(s, i / 20.0, wind); if d > o[0]: o = [d, i / 20.0]
	return o
func t_line_cast() -> void:
	var s := shore("spoon"); s.bait = s.bait.duplicate(); s.bait.g = 14.0; var m: float = best(s)[0]; var mid := best(s)[1] as float; s.rod = Tackle.RODS.spin_s; s.bait.g = 5.0; var few: float = best(s)[0]; s.bait.g = 14.0; m = best(s)[0]
	T.ok(few > 30.0 and few < 40.0 and m > 52.0 and m < 65.0, "5 g fly %.0f m and 14 g %.0f m, as people measure" % [few, m])
	s = shore("spoon"); var l := [flung(s, 0.05), flung(s, mid), flung(s, 1.0)]; T.ok(l[1] > l[0] * 1.4 and l[1] > l[2] * 1.6, "let go at the right moment %.0f m, much too early %.0f, much too late %.0f" % [l[1], l[0], l[2]])
	var to := best(s, Vector3(0, 0, -6)); var with := best(s, Vector3(0, 0, 6)); T.ok(to[0] < l[1] and with[0] > l[1] and to[1] >= with[1], "a fresh wind in your face: %.0f m, in your back: %.0f m; and into the wind you let go later (%.2f against %.2f)" % [to[0], with[0], to[1], with[1]])
	# sink, and come back
	s = shore("spoon"); flung(s, mid); var t := 0.0; while not s.ground and t < 30.0: s.step(DT); t += DT
	T.ok(s.ground and t > 3.0 and t < 12.0, "a spoon is on the bottom, four metres down, after %.1f s" % t); s.open = false; s.crank = 0.6; var fast := 0.0; var high_ := -9.0; var n := 0; while s.tip.distance_to(s.at) > 4.0 and n < 6000: s.step(DT); n += 1; fast = maxf(fast, s.speed) if s.at.z > 12.0 else fast; high_ = maxf(high_, s.at.y) if s.at.z > 12.0 else high_
	T.ok(n < 6000 and fast > 0.8 and fast < 1.8 and high_ > -3.5, "and wound in it swims at up to %.1f m/s, comes up to %.1f m, and is back after %.0f s" % [fast, -high_, n * DT])
	s = shore("float"); flung(s, mid); s.open = false; s.out += 0.6; for i in 600: s.step(DT)
	T.ok(absf(s.flt.y) < 0.01 and near(s.at.y, -1.3, 0.05) and s.pull < 0.1, "the float stays on top and the worm hangs %.1f m below it" % -s.at.y)
## From the quay: rod up, side pressure, let it run, pump and wind; rod down when it jumps.
func shore_duel(id: String, kind: String, cm: float, how: String, seed_: int, say := false) -> Array:
	var s := shore(id, 1.3); s.wide = 30.0; var f := LineSim.Fighter.new(kind, cm, seed_, s.bait.hook); s.hold_it(0.3, 0.0); s.place(); s.was_tip = s.tip; s.at = Vector3(1.0, -1.5, 20.0); s.out = s.tip.distance_to(s.at); s.who = f; if how == "haul": s.drag = 9999.0
	var pitch := 0.3; var t := 0.0; var up := true; var on := false; var air := 0; var log_ := ""
	while t < 900.0:
		t += DT; var was := f.act
		if t < 0.25: pitch += DT * 5.0
		elif how == "haul": pitch = 1.0; s.crank = 1.0
		else:
			if not on and t > 1.0: return ["missed", t, air, log_]
			var load_ := s.pull / s.most_pull()
			if f.air: s.crank = 0.0; pitch = move_toward(pitch, 0.1, DT * 7.0); up = true
			elif s.run > 0.02 or f.act == "run" and load_ > 0.8: s.crank = 0.0; pitch = move_toward(pitch, 0.5, DT * 2.0); up = true
			elif s.out < 4.2 and load_ > 0.15 and not f.tame(true): s.crank = 0.0; pitch = move_toward(pitch, 0.7, DT * 1.5)      # not under the tip yet: it still has too much in it
			elif load_ < 0.15: s.crank = 1.0; pitch = move_toward(pitch, 1.1, DT * 2.5)
			elif pitch > 1.1: s.crank = 1.0; pitch -= DT * 1.6
			elif up: s.crank = 0.3; pitch += DT * 0.7; if pitch > 1.1: up = false
			else: s.crank = 1.0; pitch -= DT * 0.5 * clampf(load_ * 3.0, 0.0, 1.0); if pitch < 0.45: up = true
		var flew := f.air; s.hold_it(clampf(pitch, 0.0, 1.25), 0.0); s.step(DT); f.think(s, DT); air += int(f.air and not flew); var e := f.hooked(s, DT); if e == "hooked": on = true
		if say and f.act != was: log_ += " %s@%.0f(%.0fm %.1fN w%.2f)" % [f.act, t, s.at.z, s.pull, f.will]
		if s.broke: return ["broke", t, air, log_]
		if e == "off": return ["off", t, air, log_]
		if f.tame(true) and Vector2(s.at.x, s.at.z).length() < 2.8 and s.at.y > -0.7: return ["landed", t, air, log_]
	return ["never", t, air, log_]
func t_line_shore() -> void:
	var said := OS.get_environment("SAY") != ""; var flew := 0
	for q: Array in [["spoon", "mackerel", 32.0, 7, 0], ["spoon", "garfish", 60.0, 5, 0], ["spoon", "bass", 50.0, 7, 0], ["bread", "mullet", 42.0, 6, 0], ["lead", "flounder", 32.0, 7, 0], ["spoon", "pollack", 66.0, 5, 6]]:
		var won := 0; var lost := 0; var secs := []; var ends := {}
		for i in 8:
			var r := shore_duel(q[0], q[1], q[2], "right", i * 7 + 3, said); won += int(r[0] == "landed"); secs.append(r[1]); flew += r[2]; ends[r[0]] = int(ends.get(r[0], 0)) + 1; if said: print("       ", r)
			lost += int(shore_duel(q[0], q[1], q[2], "haul", i * 7 + 3)[0] != "landed") if q[4] > 0 else 0
		secs.sort(); T.ok(won >= q[3] and lost >= q[4], "%s of %.0f cm, %s: %d of 8 landed, in %.0f s or so %s%s" % [q[1], q[2], Tackle.gram(Tackle.weight(q[1], q[2])), won, secs[4], ends if won < 8 else "", ". Drag closed and hauled: %d of 8 lost" % lost if q[4] > 0 else ""])
	T.ok(flew > 3, "somebody jumped %d times" % flew)
