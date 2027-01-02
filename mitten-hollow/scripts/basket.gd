class_name Basket
extends Craft
## What you carry through The Full Basket: a basket, a trolley, or just your arms, and the bag you go home with. Look at something and it is named; take it,
## put it back, weigh it, pay for it. What you have paid for lies on your shelf at home that very moment, so nothing that happens on the way can lose it.

const RACK := Vector3(-0.85, 0, 4.10); const PARK := {"trolley": Vector3(-0.20, 0, 3.98), "small": Vector3(0.38, 0, 4.06)}      # by the door: the baskets, one inside the other, and the two trolleys
const DESK := Vector3(-2.15, 0, -2.05); const DIAL := Vector3(3.95, 0, 1.62); const ROOM := {"arms": 3, "basket": 14, "trolley": 24, "small": 14}
class Cart:
	var p: Player; var kind := ""; var node: MeshInstance3D; var items: Array = []; var flag: MeshInstance3D; var eye: Stock.Spot; var hot := ""; var show := 0.0; var note := ""; var note_t := 0.0; var act := ""; var t := 0.0; var k := 0; var sum := 0; var reach := Vector3.INF; var reach_t := 0.0; var bag: MeshInstance3D; var bag_t := 0.0; var weigh := {}; var card: PanelContainer; var yaw := 0.0; var said := {}; var fare := []; var key := ""; var how := {}; var rung := false
	func size() -> int: return items.size()
var shop: Grocery; var of := {}; var drawer: MeshInstance3D; var needle: Array[MeshInstance3D] = []; var pan: MeshInstance3D; var ladder: MeshInstance3D; var _drawer := 0.0; var _needle := 0.0; var _needle_v := 0.0; var _stack: Array[MeshInstance3D] = []; var _parked := {}; var lend := 0.0; var lend_t := 0.0; var marks: Array[MeshInstance3D] = []; var lists := {}; var _look := 0.0; var knife := {}; var _had: Array = []

func _init(s: Grocery) -> void: shop = s
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
func begin() -> void: # what stands about for everybody
	for i in 4: var b := _stands("w_basket"); _stack.append(b); b.global_transform = Transform3D(Basis(Vector3.UP, 0.1 * (i % 2)), Grocery.O + RACK + Vector3(0, 0.055 * i, 0))
	for k: String in PARK: var b := _stands("w_" + k); _parked[k] = b; b.global_transform = Transform3D(Basis(Vector3.UP, PI + 0.06), Grocery.O + PARK[k])
	var at := Grocery.O + GroceryBuild.DRAWER; var c := _stands("w_till"); c.global_transform = Transform3D(Basis(Vector3.UP, PI), at - Vector3(0, 0.02, 0)); drawer = _stands("w_drawer"); drawer.global_transform = Transform3D(Basis(Vector3.UP, PI), at - Vector3(0, 0.015, 0.14)); pan = _stands("w_pan"); pan.global_transform = Transform3D(Basis(), Grocery.O + GroceryBuild.SCALE)
	ladder = _stands("w_ladder"); ladder.global_transform = Transform3D(Basis(Vector3.RIGHT, 0.20), Grocery.O + Vector3(2.9, 0.0, -3.60))
	for s: float in [0.078, -0.078]: var n := _stands("w_needle"); n.set_meta("z", s); needle.append(n)
func _thing(id: String) -> MeshInstance3D: var n := shop.thing(id); add_child(n); return n
func _stands(id: String) -> MeshInstance3D: var n := shop.thing(id); shop.still.add_child(n); return n
func cart(p: Player) -> Cart:
	if not of.has(p): var c := Cart.new(); c.p = p; of[p] = c
	return of[p]
func _tray(p: Player) -> Tray: return G.split.panes[p.seat].tray if G.split.on and p.seat < G.split.panes.size() else G.ui.tray
func _hud(p: Player) -> Control: return G.split.panes[p.seat] if G.split.on and p.seat < G.split.panes.size() else G.ui.hud
static func worth(c: Cart) -> int: return c.items.reduce(func(n: int, q: Dictionary) -> int: return n + Stock.cost(q.id), 0)
## What is still missing for the dish you have planned, and lies in nobody's basket yet.
func list() -> Array: var l := Grocer.list(); return l.filter(func(id: String) -> bool: return not of.values().any(func(c: Cart) -> bool: return c.items.any(func(q: Dictionary) -> bool: return Stock.home(q.id) == id)))

# ---------------------------------------------------------------- looking, taking, putting back
## What you look at: in front of you, within reach, nearest to the middle of your view.
func seen(p: Player) -> Stock.Spot:
	var best: Stock.Spot = null; var far := 1.0; var at := p.position - Grocery.O; var ahead := (G.fwd(p.cam_yaw) * 0.55 + G.fwd(p.yaw) * 0.45).normalized(); var level := 0.95 + sin(clampf(p.cam_pitch + 0.20, -0.6, 0.6)) * 1.9
	for s in shop.spots:
		var d := G.flat(s.eye - at); var l := d.length(); if l > 1.45 or l < 0.05 or d.dot(-s.out) / l < 0.30: continue
		var side := maxf(0.0, absf(Vector3(-s.out.z, 0, s.out.x).dot(d)) - s.size.x * 0.25); var q := (1.0 - ahead.dot(d / l)) * 0.9 + side * 0.6 + absf(s.eye.y - level) * 0.55 + l * 0.15
		if q < far: far = q; best = s
	return best
func take(p: Player, s: Stock.Spot) -> void:
	var c := cart(p); if c.act != "": return
	if s.id == "fish" and G.larder.room() <= of.values().reduce(func(n: int, o: Cart) -> int: return n + o.items.filter(func(q: Dictionary) -> bool: return q.id == "fish").size(), 0): _note(c, "Your ice box is full. Cook one first, and come back for this one."); G.sfx.ui("click", -6.0, 0.7); return
	if c.kind == "": c.kind = "arms"
	if c.size() >= ROOM[c.kind]:
		if c.kind == "arms": basket(p, "basket"); _say_once(c, "arms", "barley", "Here, have a basket. You've run out of arms.")
		else: _note(c, "It's full up to the handle."); return
	if s.id == "cheese": _cheese(p, s); return
	_drop_in(c, s, shop.take(s)); hear("pinch" if Stock.loose(s.id) else "plate", Grocery.O + s.eye, -6.0, randf_range(0.95, 1.1)); c.reach = Grocery.O + s.eye; c.reach_t = 0.45; G.pad.buzz(0.12, 0.0, 0.05)
func _drop_in(c: Cart, s: Stock.Spot, from: Transform3D) -> void:
	var bin := s.how == "bin"; var n := _thing("w_parcel" if s.id == "cheese" else ("w_pinch" if bin else s.id)); n.global_transform = from; n.reset_physics_interpolation()
	var more: Array = []; if s.how in ["pile", "rows"] and s.id != "radish": for i in (2 if s.how == "rows" or s.id not in ["garlic", "plum", "mushroom", "chanterelle", "newpotato"] else 4): var m := _thing(s.id); m.global_transform = from.translated(Vector3(0.05 * (i + 1), 0.02, 0)); m.reset_physics_interpolation(); more.append(m)
	c.items.append({"id": s.id, "n": n, "more": more, "spot": s, "u": 0.0, "from": from, "g": roundi(float(Stock.GRAMS.get(s.id, 0)) * randf_range(0.93, 1.08) / 5.0) * 5}); c.eye = s
## The last one of that kind goes back to where it came from.
func back(p: Player, id: String) -> void:
	var c := cart(p); var i := c.items.rfind_custom(func(q: Dictionary) -> bool: return q.id == id); if i < 0 or c.act != "": return
	var q: Dictionary = c.items[i]; c.items.remove_at(i); _home(q); hear("drop_in", Grocery.O + (q.spot as Stock.Spot).eye, -8.0, 0.9); if c.items.is_empty() and c.kind == "arms": c.kind = ""
func _home(q: Dictionary) -> void:
	var s: Stock.Spot = q.spot; var to := Transform3D(Basis(), Grocery.O) * s.t if s.how in ["bin", "one"] or not s in shop.spots else shop.give_back(s)
	for n: MeshInstance3D in [q.n] + q.more: send(n, to, 0.35, 0.18, 0.0, n.queue_free)
func put_all_back(c: Cart) -> void: for q: Dictionary in c.items: _home(q)
func _empty(c: Cart) -> void: for q: Dictionary in c.items: for n: Variant in [q.n] + q.more: if is_instance_valid(n): (n as Node).queue_free()
## Somebody takes a basket or a trolley, or puts it where it was.
func basket(p: Player, kind: String) -> void:
	var c := cart(p); if c.node: c.node.queue_free(); c.node = null
	if _parked.has(c.kind): _parked[c.kind].visible = true
	c.kind = kind; if kind in ["", "arms"]: return
	if _parked.has(kind): _parked[kind].visible = false
	c.node = _thing("w_" + kind); c.yaw = p.yaw; _carry(c, 1.0); c.node.reset_physics_interpolation(); hear("plate", p.position, -12.0, 0.6); _drop_bag(c)
func free_(kind: String) -> bool: return not of.values().any(func(c: Cart) -> bool: return c.kind == kind) and not shop.folk.who.any(func(s: Shoppers.Shopper) -> bool: return s.kind == kind)
func _cheese(p: Player, s: Stock.Spot) -> void: # Barley comes and cuts it
	var c := cart(p); if knife.has("p"): _note(c, "One after the other. Barley has only the one wire."); return
	knife = {"p": p, "s": s, "t": 0.0, "n": null}; shop.barley.go(Grocery.O + Vector3(-0.95, 0, -3.62), Grocery.O + s.eye); _say_once(c, "cheese", "barley", "A piece of this one? With a wire, it doesn't crumble.")
func _cutting(dt: float) -> void:
	if not knife.has("p"): return
	var p: Variant = knife.p; var b := shop.barley; var at := Grocery.O + GroceryBuild.CHEESE; if not is_instance_valid(p) or not p in G.players or not Grocery.here(p): knife = {}; shop.cover.position = GroceryBuild.CHEESE + Vector3(0, 0.02, 0); b.hands = [Vector3.INF, Vector3.INF]; b.home(); return
	if b.there() or knife.t > 0.0 or knife.get("w", 0.0) > 4.0: knife.t += dt
	knife.w = knife.get("w", 0.0) + dt; var t: float = knife.t; var up := smoothstep(0.1, 0.6, t) * smoothstep(3.1, 2.6, t); shop.cover.position = GroceryBuild.CHEESE + Vector3(0.0, 0.02 + 0.34 * up, -0.05 * up); b.busy = 0.5; b.eyes_on = at; b.hands[0] = shop.cover.global_position + Vector3(0, 0.2, 0) if up > 0.05 else Vector3.INF; b.hands[1] = at + Vector3(0.05, 0.16 - 0.10 * smoothstep(0.9, 1.9, t), 0) if t > 0.7 and t < 2.4 else Vector3.INF
	if t > 1.1 and not knife.has("cut"): knife.cut = true; hear("slice", at, -2.0, 0.8)
	if t > 2.0 and not knife.has("wrap"): knife.wrap = true; hear("wrap", at, -2.0, 1.2)
	if t > 2.7 and not knife.has("done"): knife.done = true; _drop_in(cart(p), knife.s, Transform3D(Basis(), at + Vector3(0.1, 0.05, 0.1))); hear("taste", at, -14.0)
	if t > 3.2: knife = {}; b.hands = [Vector3.INF, Vector3.INF]; b.eyes_on = Vector3.INF; b.home()

# ---------------------------------------------------------------- weighing
func weigh(p: Player) -> void:
	var c := cart(p); var l := c.items.filter(func(q: Dictionary) -> bool: return Stock.loose(q.id)); if l.is_empty() or _on_scale(): return
	var q: Dictionary = l[-1]; c.weigh = {"q": q, "t": 0.0}; q["away"] = true; var at := Grocery.O + GroceryBuild.SCALE + Vector3(0, -0.28, 0); var all: Array = [q.n] + q.more; for i in all.size(): send(all[i], Transform3D(Basis(Vector3.UP, i * 1.3), at + Vector3(0.04 * (i % 2), 0.02 + 0.03 * (i / 2), 0.04 * ((i + 1) % 2) - 0.02)), 0.4, 0.15, 0.05 * i)
func _on_scale() -> bool: return of.values().any(func(c: Cart) -> bool: return not c.weigh.is_empty())
func _scale(dt: float) -> void:
	lend_t -= dt; var want := TAU * lend if lend_t > 0.0 else 0.0      # (somebody else is weighing theirs)
	for c: Cart in of.values():
		if c.weigh.is_empty(): continue
		var q: Dictionary = c.weigh.q; c.weigh.t += dt; var t: float = c.weigh.t; if not q in c.items: c.weigh = {}; continue
		if t > 0.4: want = TAU * clampf(q.g / 1500.0, 0.0, 0.95); if not c.weigh.has("in"): c.weigh["in"] = true; hear("plate", Grocery.O + GroceryBuild.SCALE, -8.0, 0.8); _needle_v += 2.0
		if t > 0.9 and not c.weigh.has("said"): c.weigh.said = true; _note(c, "%s: %d grams. The bag still costs %s." % [Stock.named(q.id), q.g, cones(Stock.cost(q.id))], 4.5); G.sfx.ui("point", -12.0, 1.3)
		if t > 3.4: q.erase("away"); q.u = 0.0; q.from = (q.n as Node3D).global_transform; c.weigh = {}
	_needle_v += ((want - _needle) * 60.0 - _needle_v * 5.0) * dt; _needle += _needle_v * dt; var at := Grocery.O + GroceryBuild.SCALE; var low := 0.012 * clampf(_needle, 0.0, 6.0); if pan: pan.global_transform = Transform3D(Basis(Vector3.RIGHT, 0.02 * sin(_t * 3.0) * clampf(absf(_needle_v), 0.0, 2.0)), at - Vector3(0, low, 0))
	for n in needle: var s: float = n.get_meta("z"); n.global_transform = Transform3D(Basis(Vector3.BACK, -_needle if s > 0.0 else _needle), at + Vector3(0, 0.10, s))
static func cones(n: int) -> String: return "one cone" if n == 1 else "%s cones" % Friends._count(n)

# ---------------------------------------------------------------- the till
## The money changes hands, and everything lies on your shelf at home, before the first carrot is over the counter: whatever happens now, it is yours.
func _settle(c: Cart) -> Dictionary:
	var sum := 0; var free := false; var fish := false; c.fare = []
	for q: Dictionary in c.items:
		var n := Stock.cost(q.id); var h := Stock.home(q.id)
		if q.id == "fish": if not G.larder.pack(Grocer.today(Grocery.SHOP), 420.0, 34.0, "", "the harbour"): fish = true; continue
		if h == "": shop.warm.pocket(c.p, q.id)
		elif q.id != "fish": G.larder.put(h, Stock.packs(q.id))
		if G.goods.cones < n: free = true
		else: G.goods.cones -= n; sum += n
		c.fare.append(q.id)
	if sum > 0: G.turn(c.p, func() -> void: G.days.tally("spent", sum)); G.goods.earn(0)
	shop.bought(c.p, c.fare); G.main.save_game(); return {"sum": sum, "free": free, "fish": fish}
func pay(p: Player) -> void:
	var c := cart(p); if c.items.is_empty() or c.act != "": return
	var r := _settle(c); c.sum = r.sum; c.act = "pay"; c.t = 0.0; c.k = 0; c.how = r; c.rung = false; p.mode = "till"; p.vel = Vector3.ZERO; p.charge = -1.0; p.pack_t = -1.0; p.look_in(0.35, -0.22, 0.8, 4.0)
	shop.barley.home(Grocery.O + DESK); shop.barley.eyes_on = Grocery.O + GroceryBuild.PACK; p.yaw = 0.0
func _paying(c: Cart, dt: float) -> void:
	c.t += dt * (2.5 if c.p.on("interact") and c.t > 0.5 else 1.0); var at := Grocery.O + GroceryBuild.PACK; var b := shop.barley; var n := c.items.size(); var each := clampf(3.2 / maxf(n, 1.0), 0.22, 0.55)
	while c.k < n and c.t > 0.45 + each * c.k: # one after the other, over the counter and into the bag
		var q: Dictionary = c.items[c.k]; q["away"] = true; var mid := Transform3D(Basis(), at + Vector3(0.55, 0.06, 0.08)); var into := Transform3D(Basis().scaled(Vector3.ONE * 0.7), at + Vector3(0, 0.12, 0))
		for m: MeshInstance3D in [q.n] + q.more: send(m, mid, 0.26, 0.20, 0.0, _into.bind(m, into))
		c.k += 1; hear("plate", at, -10.0, 1.1 + 0.03 * c.k); _note(c, "%s.  %d of %d." % [Stock.named(q.id), c.k, n], 1.2); b.hands[1] = at + Vector3(0.4, 0.15, 0.1)
	var done := 0.45 + each * n + 0.5
	if c.t > done and not c.rung:
		c.rung = true; _drawer = 1.0; G.sfx.play("bell", Grocery.O + GroceryBuild.DRAWER, -14.0, 2.6); hear("oven", Grocery.O + GroceryBuild.DRAWER, -10.0, 1.6); b.hands = [Vector3.INF, Vector3.INF]; var r := c.how
		if r.sum > 0: for i in mini(r.sum, 8): var k := _thing("w_coin"); k.global_transform = Transform3D(Basis(), c.p.hand()); send(k, Transform3D(Basis(), Grocery.O + GroceryBuild.DRAWER + Vector3(-0.1 + 0.05 * (i % 5), 0.03, 0.22)), 0.45, 0.25, 0.06 * i, k.queue_free, 6.0)
		_note(c, ("That's %s." % cones(r.sum) if r.sum > 0 else "Nothing to pay.") + (" The rest is for a plate of whatever it turns into." if r.free else "") + (" The fish stays here: your ice box is full." if r.fish else ""), 5.0); G.goods.earn(0); G.ui.purse()
	if c.t > done + 1.0: _done(c)
func _into(m: MeshInstance3D, to: Transform3D) -> void: send(m, to, 0.22, 0.16, 0.0, func() -> void: m.visible = false; hear("wrap", to.origin, -16.0, randf_range(1.1, 1.4)))
func _done(c: Cart) -> void:
	var p := c.p; _empty(c); c.items.clear(); c.act = ""; c.weigh = {}; c.rung = false; basket(p, ""); if p.mode == "till": p.mode = "free"
	c.bag = _thing("w_bag"); c.bag_t = 240.0; _hold_bag(c); c.bag.reset_physics_interpolation(); shop.barley.eyes_on = Vector3.INF; shop.barley.hands = [Vector3.INF, Vector3.INF]; G.turn(p, func() -> void: shop.thanks(p, c.fare)); G.pad.buzz(0.25, 0.1, 0.1)
## On the way out with something in the basket. Nobody minds: it is written down, or it goes back.
func leaving(p: Player) -> void:
	var c := cart(p); c.act = "ask"; c.t = 0.0; var b := shop.barley; b.go(Grocery.O + Vector3(GroceryBuild.DOOR - 0.1, 0, 2.75), p.position, 4.2); b.say(["Wait, wait! You've still got the %s in there." % Stock.said(c.items[-1].id), "Hold on! Shall I write that down for you?"][G.days.n % 2], p); b.wave = 1.5; b.busy = 6.0
func write_down(p: Player) -> void:
	var c := cart(p); var r := _settle(c); var b := shop.barley; b.hands[1] = Vector3.INF; b.say("Written down. That's %s.%s" % [cones(r.sum), " The rest is a present." if r.free else ""] if r.sum > 0 else "Written down. Bring me a plate of it some time.", p); hear("wrap", p.position, -10.0, 1.3); _done(c); b.home(); shop.go(p, false)
func leave_it(p: Player) -> void: var c := cart(p); put_all_back(c); c.items.clear(); c.act = ""; basket(p, ""); shop.barley.say("I'll put it back. It knows the way.", p); shop.barley.home(); shop.go(p, false)

# ---------------------------------------------------------------- every step
func step(dt: float) -> void:
	_t += dt; _step_fly(dt); _cutting(dt); _scale(dt); _drawer = move_toward(_drawer, 0.0, dt * 0.45); if drawer: drawer.global_position = Grocery.O + GroceryBuild.DRAWER - Vector3(0, 0.015, 0.14 - 0.20 * smoothstep(0.0, 0.5, _drawer))
	for p: Variant in of.keys():
		var c: Cart = of[p]; if not is_instance_valid(p) or not p in G.players: _gone(c); of.erase(p); continue
		if c.act == "pay" and (p as Player).mode != "till": c.t = 99.0; _done(c)      # somebody called you away: it was paid for already
		if not Grocery.here(p) and (c.kind != "" or not c.items.is_empty()): _gone(c)      # you are somewhere else. What was in the basket lies where it was
		if c.act == "pay": _paying(c, dt)
		if c.act == "ask": c.t += dt; if c.t > 12.0 or c.items.is_empty() or G.flat((p as Player).position - Grocery.O - Vector3(GroceryBuild.DOOR, 0, 4.1)).length() > 2.2: c.act = ""; shop.barley.home()
		c.note_t = maxf(0.0, c.note_t - dt); c.reach_t = maxf(0.0, c.reach_t - dt); c.bag_t -= dt; _carry(c, dt); _hold_bag(c)
func _gone(c: Cart) -> void:
	_empty(c); c.items.clear(); c.act = ""; c.weigh = {}; if is_instance_valid(c.p) and c.p.mode == "till": c.p.mode = "free"
	if is_instance_valid(c.node): c.node.queue_free()
	if _parked.has(c.kind): _parked[c.kind].visible = true
	_tear(c); c.node = null; c.kind = ""; c.eye = null; c.note_t = 0.0
	if not is_instance_valid(c.p): if is_instance_valid(c.bag): c.bag.queue_free()
	if is_instance_valid(c.p) and c.bag == null and not G.cook.up(c.p): c.p.grips = {}
## Where the basket hangs, or the trolley rolls, and where your mittens are.
func _carry(c: Cart, dt: float) -> void:
	var p := c.p; if c.kind == "" or not Grocery.here(p): return
	var s := p.size; var b := Basis(Vector3.UP, p.yaw); var grip := {"k": 1.0}; var base := Transform3D()
	match c.kind:
		"basket": base = Transform3D(b * Basis(Vector3.UP, PI / 2), p.position + b * Vector3(-0.34, 0.235, -0.10) * s); grip.l = base.origin + Vector3(0, 0.315, 0)
		"trolley", "small": # it swings round behind what you want, like a real one
			var k := 1.0 if c.kind == "trolley" else 0.68; c.yaw = G.damp_ang(c.yaw, p.yaw, 9.0, dt); var far := 0.66 if k == 1.0 else 0.50; var at := p.position + G.fwd(c.yaw) * far; var ok := Grocery.push_out(at, 0.24 * k + 0.02); var off := G.flat(ok - at); if off.length() > 0.002 and p.mode == "free": p.position = Grocery.push_out(p.position + off * 0.8, 0.27 * s)
			base = Transform3D(Basis(Vector3.UP, c.yaw), p.position + G.fwd(c.yaw) * far); var bar := base * Vector3(0, 0.76 * k, 0.39 * k); var x := base.basis.x * 0.15 * k; grip.l = bar - x; grip.r = bar + x
		"arms": base = Transform3D(b, p.position + b * Vector3(0, 0.46, -0.29) * s); if c.size() > 0: grip.l = base.origin - b.x * 0.10; grip.r = base.origin + b.x * 0.10
	if c.node: c.node.global_transform = base
	if c.reach_t > 0.0 and c.kind != "arms": grip.r = c.reach
	if c.act == "pay" and c.kind == "basket": base.origin = Grocery.O + GroceryBuild.PACK + Vector3(0.72, -0.02, 0.10); base.basis = Basis(); if c.node: c.node.global_transform = base
	if c.act == "pay": grip = {}
	if not G.cook.up(p): p.grips = grip if grip.size() > 1 else {}
	for i in c.items.size():
		var q: Dictionary = c.items[i]; if q.has("away"): continue
		q.u = minf(1.0, q.u + dt / 0.42); var l := _slot(c.kind, i); var all: Array = [q.n] + q.more
		for j in all.size():
			var to := base * l * Transform3D(Basis(Vector3.UP, 1.1 * j), Vector3(0.022 * (j % 3) - 0.02, 0.020 * j, 0.030 * ((j + 1) % 2) - 0.015) if j > 0 else Vector3.ZERO); var u: float = smoothstep(0.0, 1.0, q.u); if q.u < 1.0: var f: Transform3D = q.from; to = Transform3D(Basis(f.basis.get_rotation_quaternion().slerp(to.basis.get_rotation_quaternion(), u)).scaled(f.basis.get_scale().lerp(to.basis.get_scale(), u)), f.origin.lerp(to.origin, u) + Vector3.UP * 0.26 * 4.0 * u * (1.0 - u))
			(all[j] as Node3D).global_transform = to
static func _slot(kind: String, i: int) -> Transform3D:
	var r := Basis(Vector3.UP, _rnd(i) * 6.0)
	match kind:
		"arms": return Transform3D(r.scaled(Vector3.ONE * 0.85), Vector3([-0.07, 0.07, 0.0][i % 3], 0.02 + 0.07 * (i / 2), 0.0))
		"trolley": return Transform3D(r.scaled(Vector3.ONE * 0.9), Vector3((i % 3 - 1) * 0.11, 0.42 + 0.075 * (i / 9), (i / 3 % 3 - 1) * 0.15))
		"small": return Transform3D(r.scaled(Vector3.ONE * 0.75), Vector3((i % 2 - 0.5) * 0.11, 0.29 + 0.06 * (i / 6), (i / 2 % 3 - 1) * 0.10))
	return Transform3D(r.scaled(Vector3.ONE * 0.78), Vector3((i % 3 - 1) * 0.10, 0.03 + 0.05 * (i / 6), (i / 3 % 2 - 0.5) * 0.11))
## The bag in front of your coat. At home it is unpacked, and if you need your hands for something else it goes home without you.
func _hold_bag(c: Cart) -> void:
	if c.bag == null: return
	var p := c.p; var b := Basis(Vector3.UP, p.yaw); c.bag.global_transform = Transform3D(b.scaled(Vector3.ONE * p.size), p.position + b * Vector3(0.0, 0.40, -0.33) * p.size); var quiet: bool = p.mode in ["free"] and p.charge < 0.0 and p.pack_t < 0.0 and not p.in_fight and p.mug <= 0.0 and not G.snap.up(p)
	if not quiet or c.bag_t < 0.0 or House.room(p) == 1: _drop_bag(c); return
	if not G.cook.up(p): p.grips = {"l": c.bag.global_transform * Vector3(-0.10, 0.06, -0.03), "r": c.bag.global_transform * Vector3(0.10, 0.06, -0.03), "k": 1.0}
func _drop_bag(c: Cart) -> void:
	if c.bag == null: return
	c.bag.queue_free(); c.bag = null; c.p.grips = {}; if House.room(c.p) == 1: G.turn(c.p, func() -> void: G.ui.toast("Unpacked. Everything is on the shelf.", 2.6)); hear("drop_in", c.p.position, -6.0)
func clear() -> void: # good night, or back to the title
	for c: Cart in of.values(): _gone(c); _drop_bag(c)
	knife = {}

# ---------------------------------------------------------------- what the buttons say
func offer(p: Player) -> Array:
	var c := cart(p); var at := p.position - Grocery.O; c.eye = null; if c.act == "pay": return []
	if c.act == "ask": return ["interact", "Write it down, please", write_down.bind(p), "roll", "Put it back", leave_it.bind(p)]
	var o := []; var rack := G.flat(at - RACK).length()
	if G.flat(at - DESK).length() < 0.95 and at.z > -2.4 and not shop.queue_waits(p):
		if not c.items.is_empty(): return ["interact", "Pay: %s" % cones(worth(c)) if worth(c) > 0 else "Pay", pay.bind(p)]
		var l := Grocer.list(); var page := ["Ask Barley", G.main._shop.bind(Grocery.SHOP)]; if l.is_empty(): return ["interact"] + page
		return ["interact", "Everything for %s: %s" % [Recipes.said(G.cook.plan), cones(Grocer.cost(l))], all_for.bind(p), "roll"] + page
	c.eye = seen(p) if c.act == "" else null
	if c.eye and _nearer(p, c.eye):
		o = ["interact", _verb(c.eye), take.bind(p, c.eye)]
		if c.items.any(func(q: Dictionary) -> bool: return q.id == c.eye.id): return o + ["roll", "Put one back", back.bind(p, c.eye.id)]
		if G.flat(at - DIAL).length() < 1.25 and _can_weigh(c): return o + ["roll", _weigh_it(c), weigh.bind(p)]
		return o
	if G.flat(at - DIAL).length() < 1.25 and _can_weigh(c): return ["interact", _weigh_it(c), weigh.bind(p)]
	if rack < 0.95 and c.kind in ["", "arms"]: return ["interact", "Take a basket", basket.bind(p, "basket")]
	if rack < 0.95 and c.kind == "basket" and c.items.is_empty(): return ["interact", "Put the basket back", basket.bind(p, "")]
	for k: String in PARK:
		if G.flat(at - PARK[k]).length() > 0.95: continue
		if c.kind == k and c.items.is_empty(): return ["interact", "Put the trolley back", basket.bind(p, "")]
		if c.kind in ["", "arms", "basket"] and free_(k): return ["interact", "Take the %strolley" % ("small " if k == "small" else ""), basket.bind(p, k)]
	return o
func _nearer(p: Player, s: Stock.Spot) -> bool: var at := p.position - Grocery.O; return G.flat(at - RACK).length() > 0.75 and not PARK.values().any(func(v: Vector3) -> bool: return G.flat(at - v).length() < 0.7) or G.flat(s.eye - at).length() < 0.9
func _can_weigh(c: Cart) -> bool: return not _on_scale() and c.items.any(func(q: Dictionary) -> bool: return Stock.loose(q.id))
func _weigh_it(c: Cart) -> String: return "Weigh the %s" % Stock.said(c.items.filter(func(q: Dictionary) -> bool: return Stock.loose(q.id))[-1].id).trim_prefix("a ")
static func _verb(s: Stock.Spot) -> String:
	var n := Stock.said(s.id); match s.how:
		"bin": return "Take a scoop of %s" % n
		"one": return "Have a piece cut"
		"fish": return "Take a %s" % n
		"glass": return "Take a bunch of %s" % n
	return "Take some %s" % n if s.how in ["pile", "rows", "punnet"] else "Take %s" % (n if n.begins_with("a ") else n)
## "Barley, everything for the soup." For those who would rather not walk.
func all_for(p: Player) -> void:
	var l := Grocer.list(); var s := Grocer.buy_all(Grocery.SHOP); if s == "": return
	shop.bought(p, l); shop.barley.say(s, p); var c := cart(p); hear("wrap", p.position, -6.0); if c.bag == null and c.kind == "": c.bag = _thing("w_bag"); _hold_bag(c)
	if c.bag: c.bag_t = 240.0; c.bag.reset_physics_interpolation()
	G.ui.purse(); G.main.save_game()
func _note(c: Cart, s: String, secs := 3.5) -> void: c.note = s; c.note_t = secs
func _say_once(c: Cart, key: String, _who: String, s: String) -> void: if not c.said.has(key): c.said[key] = true; shop.barley.say(s, c.p)

# ---------------------------------------------------------------- the card with the price, the list, and the little arrows over what is on it
func draw(dt: float) -> void:
	_look -= dt; var l := list()
	for p: Variant in of.keys():
		if not is_instance_valid(p): continue
		var c: Cart = of[p]; var on: bool = Grocery.here(p) and G.main.state == "play" and not G.main.photo and not G.snap.up(p) and Desk.of(p) == null and (c.note_t > 0.0 or (c.eye != null or c.hot != "") and (p as Player).mode == "free"); _card(c, on)
	if _look < 0.0: _look = 0.25; _marks(l); _lists()
	for i in marks.size(): if marks[i].visible: var at: Vector3 = marks[i].get_meta("at"); marks[i].global_transform = Transform3D(Basis(Vector3.UP, _t * 1.6), at + Vector3(0, 0.05 * absf(sin(_t * 2.6 + i)), 0))
func _card(c: Cart, on: bool) -> void:
	var tray := _tray(c.p)
	if not is_instance_valid(c.card) or c.card.get_parent() != tray: _tear(c)      # the views were dealt out anew
	if not on:
		if c.card: c.card.visible = false
		if c.card and tray.card == c.card: tray.card = null
		return
	var key := c.note if c.note_t > 0.0 else "hot " + c.hot if c.hot != "" else "%s %d %s" % [c.eye.id, c.items.size(), c.kind]
	if c.card == null or c.key != key:
		_tear(c); c.key = key; c.card = _write_card(c, tray.size.x < 760.0); tray.put(c.card); tray.card = c.card; tray.lay()
	tray.card = c.card; c.card.visible = true
func _tear(c: Cart) -> void:
	for t: Tray in [G.ui.tray] + G.split.panes.map(func(n: Pane) -> Tray: return n.tray): if t.card == null or not is_instance_valid(t.card) or t.card == c.card: t.card = null
	if is_instance_valid(c.card): c.card.queue_free()
	c.card = null; c.key = ""
func _write_card(c: Cart, tight: bool) -> PanelContainer:
	var ui := G.ui; var o := ui.panel(Color(UI.PAPER, 0.96), 14, 8); o.mouse_filter = Control.MOUSE_FILTER_IGNORE; var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 0); o.add_child(v); var wide := 46 if tight else 62
	if c.note_t > 0.0: v.add_child(ui.label(UI.fold(c.note, wide), 17, UI.INK, 500)); return o
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 6); v.add_child(h); var warm := c.hot != ""; var id := c.hot if warm else c.eye.id; h.add_child(ui.label(HotCorner.named(id) if warm else Stock.named(id), 21, UI.ROSE, 700))
	for i in (HotCorner.cost(id) if warm else Stock.cost(id)): var k := Control.new(); k.custom_minimum_size = Vector2(18, 18); k.size_flags_vertical = Control.SIZE_SHRINK_CENTER; k.mouse_filter = Control.MOUSE_FILTER_IGNORE; k.draw.connect(func() -> void: Shelf.pix(k, "cone", Vector2.ZERO, 2.0)); h.add_child(k)
	if warm:
		var l := HotCorner.in_it(id); v.add_child(ui.label(UI.fold(HotCorner.DISH[id][4], wide), 16, UI.INK, 500)); if not l.is_empty(): v.add_child(ui.label("In it: %s." % ", ".join(l), 15, UI.MUTE.darkened(0.2), 600))
		return o
	var mine := c.items.filter(func(q: Dictionary) -> bool: return q.id == id).size(); var tell := "for %s" % Recipes.said(G.cook.plan) if Stock.home(id) in Grocer.list() else ""
	if mine > 0: tell = "%s in your %s" % [Friends._count(mine), {"arms": "arms", "basket": "basket"}.get(c.kind, "trolley")]
	if tell != "": h.add_child(ui.label(tell, 15, UI.PINE, 700))
	v.add_child(ui.label(UI.fold(Stock.SAYS.get(id, ""), wide), 16, UI.INK, 500)); return o
func _marks(l: Array) -> void:
	var at: Array[Vector3] = []
	if not shop.inside().is_empty():
		for id: String in l: var s := spot_of(id); if s: at.append(Grocery.O + s.eye + Vector3(0, 0.36 if s.dept in ["window", "rack", "table"] else 0.27, 0) + s.out * 0.10)
	while marks.size() < at.size(): marks.append(_stands("w_arrow"))
	for i in marks.size():
		marks[i].visible = i < at.size(); if i < at.size(): marks[i].set_meta("at", at[i])
func spot_of(id: String) -> Stock.Spot:
	for s in shop.spots: if s.id == id: return s
	return null
## What is on your list, and where it stands. In the corner of your own view, as long as you are in here.
func _lists() -> void:
	var l := Grocer.list(); var left := list(); var key := "%s %s %s" % [G.cook.plan, l, left]
	for p: Variant in lists.keys():
		var n: Variant = lists[p][0]; if is_instance_valid(n) and is_instance_valid(p) and p in G.players and Grocery.here(p) and not l.is_empty() and lists[p][1] == key and (n as Node).get_parent() == _hud(p): continue
		if is_instance_valid(n): (n as Node).queue_free()
		lists.erase(p)
	if l.is_empty(): return
	for p in shop.inside():
		if not lists.has(p): lists[p] = [_paper(p, l, left), key]
		(lists[p][0] as Control).visible = not (G.main.photo or G.main.state != "play" or Desk.of(p) != null or G.snap.up(p))
func _paper(p: Player, l: Array, left: Array) -> Control:
	var small := G.split.on; var q := G.ui.panel(Color(UI.PAPER, 0.92), 12, 8); q.mouse_filter = Control.MOUSE_FILTER_IGNORE; var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 0); q.add_child(v); v.add_child(G.ui.label("For %s" % Recipes.said(G.cook.plan), 15 if small else 17, UI.ROSE, 700))
	for id: String in l.slice(0, 6 if small else 12):
		var s := spot_of(id); var t := "%s: %s" % [Stock.named(id), "in the basket" if not id in left else (Stock.WHERE[s.dept] if s else "")]; v.add_child(G.ui.label(t, 13 if small else 15, UI.PINE if not id in left else UI.INK, 500))
	_hud(p).add_child(q); q.position = Vector2(14, 48 if small else 18); return q
