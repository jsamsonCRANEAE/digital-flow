extends RefCounted
## The Full Basket from the inside: grocery.gd, grocery_build.gd, stock.gd, basket.gd, hotcorner.gd, shopper.gd
## groups: sp_hill
var T: Node

func t_sp_hill() -> void:
	T.fresh(); var w := G.world
	for q: Array in [[-62.0, -46.0, -69.5, -57.0], [-30.0, -14.0, -69.5, -57.0], [-46.0, -30.0, 44.0, 57.5]]:
		var lo := 99.0; var hi := -99.0; var x: float = q[0]
		while x <= q[1]:
			var z: float = q[2]; while z <= q[3]: var h := w.height(x, z); lo = minf(lo, h); hi = maxf(hi, h); z += 0.5
			x += 0.5
		print("    hill ", q, " from ", lo, " to ", hi)
	var z := -69.0; while z <= -57.0: print("    ", z, " ", range(-62, -44, 2).map(func(x: int) -> float: return snappedf(w.height(x, z), 0.1))); z += 2.0
	print("    lamps ", w.lamps.size(), " own ", G.rays._own); print("    trees there ", w.trees.filter(func(t: Dictionary) -> bool: var p: Vector3 = t.pos; return p.x < -46.0 and p.z < -57.0).size())
	var s := Lane.shop("grocer"); print("    front ", Lane.front(s), " behind ", Lane.behind(s)); T.ok(true, "looked")
