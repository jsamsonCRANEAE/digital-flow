extends RefCounted
## The sums behind a fight, without any picture: tackle.gd, line_sim.gd
## groups: line_sums line_duels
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
		if OS.get_environment("TR") != "" and seed_ == int(OS.get_environment("TR")) and t > float(OS.get_environment("T0")) and int(t * 10.0) != int((t - DT) * 10.0): print("  %.1f %s w%.2f f%.2f pitch %.2f pull %.1f of %.1f ang %.2f out %.2f at (%.1f %.1f %.1f) v%.1f slack %.2f hold %.2f run %.1f rub %.2f strong %.0f crank %.0f tip %.2f" % [t, f.act, f.will, f.fuel, pitch, s.pull, s.most_pull(), s._angle, s.out, s.at.x, s.at.y, s.at.z, s.vel.length(), s.slack, f.hold, s.run, s.rub, s.strong, s.crank, s.tip.y])
		if s.broke: if how == "right" and OS.get_environment("TR") != "": print("       broke: seed %d at %.1f s, strong %.0f, tip %.2f, out %.2f, at %s, pitch %.2f, slip %.1f" % [seed_, t, s.strong, s.tip.y, s.out, s.at, pitch, s.run])
		if s.broke: return ["broke", t, top, f.hold, log_ + " strong %.0f of %.0f, %.1f m out" % [s.strong, s.new_, s.out]]
		if e == "off": return ["off", t, top, f.hold, log_]
		if s.at.y > -0.10 and f.tame(): return ["landed", t, top, f.hold, log_]
	return ["never", t, top, f.hold, log_]

func t_line_sums() -> void:
	for r: String in Tackle.RODS: var q: Dictionary = Tackle.RODS[r]; if not near(LineSim.bent(q.third, q.third), 1.0 / 3.0, 0.0001) or not near(LineSim.load_of(LineSim.bent(5.0, q.third), q.third), 5.0, 0.001): T.ok(false, "%s does not bend as the table says" % r)
	T.ok(LineSim.bent(1000.0, 2.0) < 0.80, "a third of its length at the load in the table, and never more than four fifths (%.2f)" % LineSim.bent(1000.0, 2.0))
	T.ok(near(Tackle.holds("n20"), 31.8, 0.2), "nylon 0.20 holds %.0f N at the knot" % Tackle.holds("n20")); T.ok(near(Tackle.force("perch", 0.2), 3.7, 0.5) and near(Tackle.force("pike", 3.5) / 1.1, 24.0, 1.0), "a perch of 200 g pulls %.1f N, a pike of 3.5 kg %.0f N" % [Tackle.force("perch", 0.2), Tackle.force("pike", 3.5)])
	T.ok(near(Tackle.speed("pike", 35.0), 4.0, 0.3) and near(Tackle.speed("mackerel", 30.0), 5.4, 0.1), "pike of 35 cm %.1f m/s, mackerel of 30 cm %.1f m/s" % [Tackle.speed("pike", 35.0), Tackle.speed("mackerel", 30.0)])
	for q: Array in [["perch", 30.0], ["roach", 30.0], ["pike", 70.0], ["carp", 60.0], ["trout", 50.0], ["cod", 60.0], ["herring", 25.0]]: print("    %s of %.0f cm: %s, pulls %.1f N, %.1f m/s" % [q[0], q[1], Tackle.gram(Tackle.weight(q[0], q[1])), Tackle.force(q[0], Tackle.weight(q[0], q[1])), Tackle.speed(q[0], q[1])])
	# the friction of the rings
	var s := rig("all"); s._angle = 0.0; T.ok(near(s.most_pull(), s.drag, 0.001), "the rod pointed at the fish: the drag alone"); s._angle = deg_to_rad(60.0); T.ok(s.most_pull() / s.drag > 1.3 and s.most_pull() / s.drag < 1.6, "the rod at 60 degrees: %.2f times the drag" % (s.most_pull() / s.drag))
	# sinking, the bottom, and hanging
	s = rig("all"); s.open = true; var t := 0.0; while not s.ground and t < 60.0: s.step(DT); t += DT
	T.ok(near(t, 4.0 / Tackle.sink(4.0), 1.2), "4 g are on the bottom, four metres down, after %.1f s" % t); s.open = false; s.step(DT); T.ok(s.pull < 0.002, "and the line is slack there"); s.crank = 1.0; for i in 30: s.step(DT)
	s.crank = 0.0; for i in 30: s.step(DT)
	T.ok(s.at.y > -3.9 and s.at.y < -3.2 and near(s.pull, 0.0353, 0.002), "half a second of winding lifts it to %.2f m, and it hangs by %.3f N" % [s.at.y, s.pull])
	# a wall: what gives first
	for how: String in ["drag", "locked"]:
		s = rig("all"); var f := LineSim.Fighter.new("pike", 60.0, 3); f.kg = 2000.0; f.act = "x"; f.force = 0.0; s.out = s.hanging(-3.0); s.at = Vector3(0, -3.0, 0); s.who = f; if how == "locked": s.drag = 9999.0
		var most := 0.0; var bound := 0.0
		for i in 400: s.point = way(0.1 + minf(1.1, i * 0.004)); s.crank = 1.0 if how == "locked" else 0.0; s.step(DT); if not s.broke: most = maxf(most, s.pull); bound = maxf(bound, s.drag * Tackle.STICKY * exp(Tackle.RUB * s._angle))
		if how == "drag": T.ok(not s.broke and most <= bound + 0.01, "hauling at something that does not move: %.1f N, the drag and the rings let no more through (%.1f)" % [most, bound])
		else: T.ok(s.broke == (s.rod.winch > s.strong) or most < s.strong, "with the drag locked the reel winds until it can't: %.1f N" % most)

func t_line_duels() -> void:
	for q: Array in [["fine", "stickle", 6.0], ["fine", "roach", 22.0], ["all", "perch", 22.0], ["all", "perch", 38.0], ["all", "char", 42.0], ["all", "burbot", 50.0], ["all", "trout", 45.0], ["fine", "white", 36.0], ["all", "carp", 60.0], ["big", "pike", 78.0], ["big", "pike", 60.0], ["big", "pike", 95.0], ["fine", "pike", 70.0]] if OS.get_environment("ONE") == "" else [["big", "pike", 60.0], ["big", "pike", 78.0]]:
		for how: String in ["right", "haul"]:
			var ends := {}; var secs := []; var pulls := []; var n := 10
			for i in n: var r := duel(q[0], q[1], q[2], how, i * 7 + 3, i == 0); ends[r[0]] = int(ends.get(r[0], 0)) + 1; secs.append(r[1]); pulls.append(r[2]); if i == 0 and how == "right" and OS.get_environment("SAY") != "": print("       ", r[-1])
			secs.sort(); pulls.sort(); print("    %-5s %-8s %3.0f cm %7s  %-5s %s  %.0f s (%.0f to %.0f), %.1f N" % [q[0], q[1], q[2], Tackle.gram(Tackle.weight(q[1], q[2])), how, ends, secs[n / 2], secs[0], secs[-1], pulls[n / 2]])
	T.ok(true, "done")
