extends RefCounted
## The line to the sea: station.gd, train.gd, carriage.gd, line.gd
## groups: train_lay
var T: Node

func t_train_lay() -> void:
	T.fresh(); var w := G.world
	var s := "x      "
	for x in range(-44, 45, 4): s += "%5d" % x
	print(s)
	for z in range(44, 59):
		s = "z %d  " % z
		for x in range(-44, 45, 4): s += "%5.1f" % w.height(x, z)
		print(s)
	s = "trees "
	for t: Dictionary in w.trees:
		if t.pos.z > 42.0 and absf(t.pos.x) < 46.0: s += " (%.1f %.1f s%.1f)" % [t.pos.x, t.pos.z, t.s]
	print(s)
	for o: Dictionary in w.circles:
		if o.z > 42.0 and absf(o.x) < 46.0 and o.kind != "tree": print("  circle %s %.1f %.1f r%.2f" % [o.kind, o.x, o.z, o.r])
	for o: Dictionary in w.boxes:
		if o.z > 38.0 and absf(o.x) < 46.0: print("  box %s %.1f %.1f" % [o.kind, o.x, o.z])
	s = "plants "
	for q: Array in w.plants:
		if q[1].z > 42.0 and absf(q[1].x) < 30: s += " %s(%.1f %.1f)" % [q[0], q[1].x, q[1].z]
	print(s)
	print("home door ", G.days.door(), " step ", G.days.step_out())
	for x in range(44, 66, 2):
		s = "x %d  " % x
		for z in range(44, 62, 2): s += "%5.1f" % w.height(x, z)
		print(s)
	T.ok(true, "looked")
