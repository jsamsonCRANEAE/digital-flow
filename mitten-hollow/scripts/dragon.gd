class_name Dragon
extends Node3D
## A red one. It comes out of an egg on top of Big Hill, sneezes sparks, grows up in about three seconds, and has room for two.
## House rules: it never drops anybody, never burns anything, and lands softly wherever you ask it to. Its fire is for warm mittens.

const RED := Color("c93a30"); const DARK := Color("98292a"); const BELLY := Color("f5d59a"); const HORN := Color("fff0d2"); const SKIN := Color("ee8a45"); const GOLD := Color("ffc766")
const NAMES := [["Cinder", "says Otis"], ["Paprika", "says Bram. Of course"], ["Rocket", "says Wren"], ["Rowan", "says Juniper"], ["SIR ROAR", "says Pip. He will not discuss it"], ["Ember", "says nobody yet"], ["Marmalade", "says nobody yet"], ["Scarlet", "says nobody yet"]]
const SQUAT := 0.175            # it is built for longer legs than it got
const BACK := 0.88; const SEAT := [Vector3(0, 0, -0.10), Vector3(0, 0.05, 0.42)]      # where boots would be, and who sits where
const WALK := 2.7; const RUN := 5.4; const CRUISE := 9.5; const FAST := 15.0; const TOP := 46.0
const NEST := Vector2(4.0, -61.0)

var rider: Player; var second: Player; var pal: Player
var stays := false; var met := false; var title := ""; var offered := false; var rides := 0; var grow := 1.0      # 0.3 just hatched, 1 grown up
var act := "stay"; var t := 4.0; var vel := Vector3.ZERO; var sp := 0.0; var yaw := 0.0; var vy := 0.0; var air := false; var pet := 0.0; var goal := Vector3.ZERO; var _down := false
var body := Node3D.new(); var neck := Node3D.new(); var head := Node3D.new(); var jaw := Node3D.new(); var eyes := Node3D.new(); var tail: Array[Node3D] = []; var legs: Array[Node3D] = []; var wings: Array[Node3D] = []; var tips: Array[Node3D] = []
var _t := 0.0; var _ph := 0.0; var _flap := 0.0; var _bank := 0.0; var _pitch := 0.0; var _was_yaw := 0.0; var _was := Vector3.ZERO; var _look := Vector2.ZERO; var _wink := 3.0; var _open := 0.0; var _fire := 0.0; var _cool := 0.0; var _spread := 0.0; var _off := 0.0; var _ring := false; var _said := 0.0; var _air_t := 0.0
var _egg: Node3D; var _nest: Node3D; var _hatch := -1.0; var _smoke := 0.0; var _hint := 70.0; var _col := {}; var _beat := [true, true, true, true]

func _ready() -> void:
	var m := G.lined(1.0); var v := 0.036; add_child(body)
	var b := MK.new().of(MK.LEATHER).ball(Vector3(0, 0.78, 0.04), Vector3(0.37, 0.34, 0.56), RED, 22).ball(Vector3(0, 0.80, -0.34), Vector3(0.32, 0.33, 0.28), RED, 18).ball(Vector3(0, 0.74, 0.44), Vector3(0.34, 0.31, 0.30), RED, 18)
	for i in 9: b.ball(Vector3(0, 0.535 + 0.014 * absf(i - 4.0), -0.44 + i * 0.115), Vector3(0.25 - 0.010 * absf(i - 4.0), 0.090, 0.070), BELLY if i % 2 == 0 else BELLY.darkened(0.08), 10)      # a striped tummy
	b.of(MK.PLAIN); for i in 5: var z := -0.50 + i * 0.13 if i < 2 else 0.42 + (i - 2) * 0.13; var h := [0.10, 0.12, 0.12, 0.10, 0.08][i] as float; b.cyl(Vector3(0, 1.02 if i < 2 else 0.98 - (i - 2) * 0.05, z), Vector3(0, 1.10 + h - (0.0 if i < 2 else (i - 2) * 0.05), z + 0.05), 0.050, 0.010, GOLD, 7)      # and a gap between the spikes, for two
	b.of(MK.KNIT).box(Transform3D(Basis(), Vector3(0, 1.055, 0.16)), Vector3(0.23, 0.035, 0.30), 0.03, Color("3f7f6b")).torus(Vector3(0, 0.80, 0.16), 0.305, 0.022, GOLD.darkened(0.1), 26, 5, 0, 0, Vector3(PI / 2, 0, 0)); body.add_child(b.cubes(v, m, true, true))
	neck.position = Vector3(0, 0.93, -0.46); body.add_child(neck)
	var n := MK.new().of(MK.LEATHER).tube([Vector3(0, -0.10, 0.06), Vector3(0, 0.14, -0.08), Vector3(0, 0.42, -0.15), Vector3(0, 0.60, -0.13)], 0.185, RED, 15, 0, 0, 0.130)
	for i in 6: var k := i / 5.0; n.ball(Vector3(0, lerpf(-0.10, 0.50, k), lerpf(-0.10, -0.245, minf(1.0, k * 1.5)) + 0.02 * k), Vector3(0.115 - 0.02 * k, 0.060, 0.050), BELLY if i % 2 else BELLY.darkened(0.08), 9)
	n.of(MK.PLAIN); for i in 4: var k := i / 3.0; n.cyl(Vector3(0, lerpf(0.10, 0.62, k), lerpf(0.10, 0.02, k)), Vector3(0, lerpf(0.20, 0.72, k), lerpf(0.21, 0.13, k)), 0.042, 0.008, GOLD, 7)
	neck.add_child(n.cubes(v, m, true, true)); head.position = Vector3(0, 0.66, -0.15); neck.add_child(head)
	var h := MK.new().of(MK.LEATHER).ball(Vector3(0, 0.06, -0.02), Vector3(0.190, 0.170, 0.190), RED, 18).ball(Vector3(0, 0.005, -0.22), Vector3(0.140, 0.088, 0.155), RED, 15).ball(Vector3(0, 0.050, -0.330), Vector3(0.085, 0.040, 0.040), RED.lightened(0.08), 10)
	h.of(MK.PLAIN); for s: float in [-1.0, 1.0]:
		h.ball(Vector3(s * 0.045, 0.072, -0.352), Vector3(0.018, 0.014, 0.014), DARK.darkened(0.3), 6).tube([Vector3(s * 0.10, 0.17, 0.06), Vector3(s * 0.155, 0.29, 0.15), Vector3(s * 0.150, 0.40, 0.27)], 0.038, HORN, 8, 0, 0, 0.012)
		h.ball(Vector3(s * 0.195, 0.045, 0.085), Vector3(0.030, 0.075, 0.10), SKIN, 9, 0, 0, Vector3(0, s * 0.5, 0)).ball(Vector3(s * 0.085, -0.060, -0.300), Vector3(0.014, 0.026, 0.014), Color.WHITE, 6).ball(Vector3(s * 0.12, 0.015, -0.17), Vector3(0.030, 0.022, 0.030), RED.lerp(Color("ff7a5c"), 0.5), 7)
	head.add_child(h.cubes(0.026, m, true, true)); head.scale = Vector3.ONE * 1.18; jaw.position = Vector3(0, -0.045, -0.06); head.add_child(jaw); jaw.add_child(MK.new().of(MK.LEATHER).ball(Vector3(0, -0.030, -0.15), Vector3(0.115, 0.042, 0.140), BELLY, 13).ball(Vector3(0, 0.006, -0.13), Vector3(0.070, 0.016, 0.095), Color("d8606a"), 9).cubes(0.026, m, true, true))
	eyes.position = Vector3(0, 0.095, -0.120); head.add_child(eyes); var e := MK.new(); for s: float in [-1.0, 1.0]: e.of(MK.PLAIN).ball(Vector3(s * 0.150, 0, 0), Vector3(0.030, 0.056, 0.044), Color("fff3cf"), 11).ball(Vector3(s * 0.168, -0.004, -0.010), Vector3(0.018, 0.042, 0.026), Color("2a1a20"), 9).ball(Vector3(s * 0.184, 0.018, -0.018), Vector3(0.007, 0.013, 0.011), Color.WHITE, 6, 0.8)
	eyes.add_child(e.cubes(0.014, m, false))
	var up: Node3D = body; for i in 5: # a tail in five pieces, each a little late
		var q := Node3D.new(); q.position = Vector3(0, 0.76, 0.62) if i == 0 else Vector3(0, 0, 0.27); up.add_child(q); tail.append(q); up = q; var r := [0.165, 0.130, 0.098, 0.070, 0.046][i] as float; var c := MK.new().of(MK.LEATHER).cyl(Vector3(0, 0, -0.05), Vector3(0, 0, 0.30), r, r * 0.76, RED, 13).ball(Vector3(0, -r * 0.45, 0.12), Vector3(r * 0.62, r * 0.62, 0.15), BELLY, 9)
		if i < 4: c.of(MK.PLAIN).cyl(Vector3(0, r * 0.8, 0.10), Vector3(0, r + 0.075, 0.17), 0.034, 0.008, GOLD, 6)
		else: c.of(MK.PLAIN); for s: float in [-1.0, 1.0]: c.ball(Vector3(s * 0.055, 0.0, 0.33), Vector3(0.085, 0.028, 0.075), SKIN, 9, 0, 0, Vector3(0, s * 0.7, 0)); c.cyl(Vector3(0, 0, 0.34), Vector3(0, 0, 0.50), 0.070, 0.010, SKIN, 8)
		q.add_child(c.cubes(v if i < 2 else 0.030, m, true, true))
	for p: Vector3 in [Vector3(-0.27, 0.62, -0.33), Vector3(0.27, 0.62, -0.33), Vector3(-0.29, 0.62, 0.42), Vector3(0.29, 0.62, 0.42)]:
		var q := Node3D.new(); q.position = p; body.add_child(q); legs.append(q); var l := MK.new().of(MK.LEATHER).ball(Vector3(0, -0.05, 0.02 if p.z < 0.0 else 0.05), Vector3(0.155, 0.21, 0.185 if p.z < 0.0 else 0.225), RED, 14).cyl(Vector3(0, -0.16, 0.02), Vector3(0, -0.36, 0.0), 0.120, 0.100, RED.darkened(0.05), 12).ball(Vector3(0, -0.375, -0.055), Vector3(0.135, 0.070, 0.165), RED.darkened(0.05), 12)
		l.of(MK.PLAIN); for x: float in [-0.078, 0.0, 0.078]: l.ball(Vector3(x, -0.402, -0.205), Vector3(0.028, 0.030, 0.042), HORN, 6)
		q.add_child(l.cubes(0.030, m, true, true))
	for s: float in [-1.0, 1.0]: # wings in two halves; the skin is a row of narrow strips
		var w := Node3D.new(); w.position = Vector3(s * 0.20, 1.00, -0.22); body.add_child(w); wings.append(w); var a := MK.new().of(MK.LEATHER).cyl(Vector3.ZERO, Vector3(s * 0.86, 0.02, -0.10), 0.058, 0.044, RED, 9)
		a.of(MK.CLOTH); for i in 15: var x := (i + 0.5) / 15.0 * 0.86; var z := lerpf(0.62, 0.86, i / 14.0) - 0.07 * absf(sin(i * PI / 7.0)); a.box(Transform3D(Basis(), Vector3(s * x, 0.005, -0.10 * x / 0.86 + z / 2)), Vector3(0.031, 0.014, z / 2), 0.004, SKIN if i % 7 != 0 else SKIN.darkened(0.16))
		w.add_child(a.cubes(0.032, m, true, true)); var o := Node3D.new(); o.position = Vector3(s * 0.86, 0.02, -0.10); w.add_child(o); tips.append(o); var f := MK.new().of(MK.LEATHER).cyl(Vector3.ZERO, Vector3(s * 1.05, 0.02, 0.26), 0.044, 0.016, RED, 8)
		f.of(MK.PLAIN).cyl(Vector3(0, 0.02, -0.02), Vector3(s * 0.03, 0.10, -0.12), 0.026, 0.008, HORN, 6).of(MK.CLOTH); for i in 18: var x := (i + 0.5) / 18.0 * 1.05; var z := lerpf(0.86, 0.06, pow(i / 17.0, 1.25)) - 0.06 * absf(sin(i * PI / 6.0)); if z > 0.03: f.box(Transform3D(Basis(), Vector3(s * x, 0.008, 0.26 * x / 1.05 + z / 2)), Vector3(0.031, 0.012, z / 2), 0.004, SKIN if i % 6 != 0 else SKIN.darkened(0.16))
		o.add_child(f.cubes(0.032, m, true, true))
	morning()

# ---------------------------------------------------------------- an egg on a hill
func spot() -> Vector3: return G.world.at(NEST.x, NEST.y)
func _lay() -> void:
	if _nest: return
	_nest = Node3D.new(); add_child(_nest); _nest.top_level = true; var m := MK.new().of(MK.STONE)
	for i in 11: var a := i * TAU / 11.0; m.ball(Vector3(cos(a) * 0.62, 0.06, sin(a) * 0.62), Vector3(0.17, 0.12, 0.15), Color("6b5a58").lightened(0.06 * (i % 3)), 8)
	m.of(MK.WOOD); for i in 16: var a := i * 2.4; m.cyl(Vector3(cos(a) * 0.50, 0.05 + 0.02 * (i % 3), sin(a) * 0.50), Vector3(cos(a + 1.1) * 0.36, 0.10, sin(a + 1.1) * 0.36), 0.024, 0.016, World.DARK.lightened(0.1 * (i % 2)), 5)
	_nest.add_child(m.cubes(0.04, G.soft_mat)); _egg = Node3D.new(); _egg.position = Vector3(0, 0.08, 0); _nest.add_child(_egg)
	var g := MK.new().of(MK.GLAZE).ball(Vector3(0, 0.36, 0), Vector3(0.27, 0.36, 0.27), RED, 20, 0.16); for i in 14: var a := i * 2.4; var y := -0.75 + i * 0.115; var k := sqrt(maxf(0.0, 1.0 - y * y)); g.ball(Vector3(cos(a) * 0.268 * k, 0.36 + y * 0.355, sin(a) * 0.268 * k), Vector3(0.050, 0.045, 0.050), GOLD, 7, 0.35)
	_egg.add_child(g.cubes(0.03, G.lined(1.0), true, true)); _nest.position = spot(); _nest.reset_physics_interpolation(); _col = G.world.dyn_circle(NEST.x, NEST.y, 0.62, 0.9, "nest", null)
func _nestless() -> void:
	if _nest: _nest.queue_free(); _nest = null; _egg = null; G.world.dyn.erase(_col); _col = {}
## Smoke where there is no chimney.
func _brood(dt: float) -> void:
	_lay(); body.visible = _hatch >= 0.0 and _hatch > 1.7; _smoke -= dt; var p := _nest.position; if _smoke < 0.0 and _hatch < 0.0: _smoke = 0.42; G.fx.emit(Fx.SMOKE, p + Vector3(0, 0.9, 0), Vector3(0.18, 1.5, 0.05), 6.5, 0.45, -0.03, 0.10, 2.4, Color(1.0, 0.80, 0.72, 0.50))
	if randf() < dt * 1.5 and G.far(p) < 30.0: G.fx.emit(Fx.SPARK, p + Vector3(0, 0.6, 0) + Fx.rnd(0.35), Vector3(0, 0.7, 0), 1.2, 0.09, 0.0, 0.5, 0.0, Color("ffb35c"))
	if _hatch < 0.0:
		_egg.rotation.z = sin(_t * 13.0) * 0.07 * smoothstep(0.94, 1.0, sin(_t * 0.9)) * (2.5 if G.far(p) < 5.0 else 1.0)
		if G.main._guide != 1 and (G.days.n > 1 or G.visit.open_to()) and G.fight.state == "off" and G.visit.act == "" and G.ui.quiet(): _hint -= dt; if _hint < 0.0: _hint = 600.0; G.ui.toast("Is that smoke on top of Big Hill? There's no chimney up there.", 6.0)
		return
	var was := _hatch; _hatch += dt; _egg.rotation.z = sin(_hatch * 30.0) * 0.16 * smoothstep(0.0, 1.4, _hatch)
	for k: float in [0.5, 1.0, 1.4]: if was < k and _hatch >= k: G.sfx.play("clink", p, -4.0, 1.4 - k * 0.3); G.fx.sparkle(p + Vector3.UP * 0.5, 6, GOLD)
	if was < 1.7 and _hatch >= 1.7: _egg.visible = false; G.fx.burst(p + Vector3.UP * 0.5, Vector3.UP, 1.6); G.fx.sparkle(p + Vector3.UP * 0.6, 40, Color("ffb35c")); G.sfx.play("shimmer", p, -2.0); G.sfx.play("chirr", p, 0.0, 1.5); position = p + Vector3.UP * 0.2; yaw = G.yaw_of(G.flat(pal.position - p)); grow = 0.3; reset_physics_interpolation()
	if _hatch > 1.7: position.y = G.damp(position.y, G.world.ground(position.x, position.z), 5.0, dt); grow = lerpf(0.3, 1.0, smoothstep(3.0, 5.4, _hatch)); _open = maxf(_open, 1.0 if _hatch > 2.5 and _hatch < 2.8 else 0.0)
	if was < 2.5 and _hatch >= 2.5: _breathe(0.4); G.sfx.play("chirr", position, 1.0, 1.25)
	if was < 3.2 and _hatch >= 3.2: G.sfx.play("shimmer", position, 0.0, 0.8); G.fx.sparkle(position + Vector3.UP, 30, GOLD)
	if _hatch > 5.6: _hatch = -1.0; met = true; grow = 1.0; act = "stay"; t = 6.0; _nestless(); G.sfx.play("chirr", position, 2.0, 0.8); for k: Kid in G.kids: if k.position.distance_to(position) < 16.0: k.cheer = 1.6
	if was < 5.6 and _hatch < 0.0: G.turn(pal if is_instance_valid(pal) else G.players[0], func() -> void: G.ui.banner("A dragon", "It was a small one, for about three seconds.", 5.5)); G.days.note("There was an egg on top of Big Hill. Now there is a dragon in the hollow, and it is very pleased with everything."); G.main.save_game()
func warm() -> void: pal = G.player; _hatch = 0.0; G.player.pack_t = -1.0; G.sfx.play("pack", spot(), -6.0, 1.3); G.fx.hearts(spot() + Vector3.UP * 0.9, 4)

# ---------------------------------------------------------------- you and the dragon
func shown() -> Vector3: return get_global_transform_interpolated().origin if is_inside_tree() else position
func called() -> String: return title if title != "" else "the dragon"
func morning() -> void:
	for q: Player in [second, rider]: if q: off(q)
	_ring = false; _hatch = -1.0; _hint = 70.0; act = "stay"; t = randf_range(4, 9); vel = Vector3.ZERO; sp = 0.0; vy = 0.0; air = false; pet = 0.0; pal = null; grow = 1.0; _down = false; _bank = 0.0; _pitch = 0.0
	if met and G.days: _nestless(); var q := G.days.home * Vector3(-4.6, 0, 8.4); position = G.world.at(q.x, q.z); yaw = G.yaw_of(G.days.home.basis * Vector3(1.0, 0, 0.7))
	else: position = spot()
	body.visible = met; _was = position; reset_physics_interpolation()
func side(p: Player) -> float: # how far from its back
	var l := Basis(Vector3.UP, -yaw) * G.flat(p.position - position); return Vector2(maxf(absf(l.x) - 0.2, 0.0), maxf(absf(l.z) - 0.5, 0.0)).length()
func offer(p: Player) -> Array:
	if p.in_fight or absf(p.position.y - position.y) > 1.4: return []
	if not met: return ["interact", "Warm the egg with your mittens", warm] if _hatch < 0.0 and G.flat(p.position - spot()).length() < 1.7 else []
	if air or pet > 0.0: return []
	if rider: return ["interact", "Climb up behind %s" % rider.kname, mount.bind(p)] if second == null and side(p) < 1.1 else []
	var l := Basis(Vector3.UP, -yaw) * G.flat(p.position - position); if Vector2(l.x, l.z + 1.15).length() < 1.0: return ["interact", "Give the dragon a name", _names] if title == "" and not offered else ["interact", "Pet %s" % called(), do_pet] + G.pets.other(self, p)
	return ["interact", "Climb on %s" % called(), mount.bind(p)] if side(p) < 1.1 else []
func ride_offer(p: Player) -> Array:
	if p == second: return ["interact", "Hop off", Callable()] if not air else []
	return ["interact", "Hop off", Callable(), "jump", "Fly!", Callable()] if not air else (["interact", "Come down here", Callable()] if not _down else [])
func _names() -> void: offered = true; G.main.hold(G.player, name_page.bind(G.main.resume))
func name_page(back: Callable) -> void:
	var ui := G.ui; var v := ui._open("names", Control.PRESET_CENTER, Vector2.ZERO, 460); v.add_child(ui.label("What is the dragon called?", 30, UI.ROSE, 700)); var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 12); g.add_theme_constant_override("v_separation", 6); v.add_child(g); var first: Button
	for n: Array in NAMES: var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 0); c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_child(c); var b := ui.button(n[0], func() -> void: christen(n[0]); back.call()); c.add_child(b); c.add_child(ui.label(n[1], 15, UI.MUTE.darkened(0.1), 500)); first = b if first == null else first
	v.add_child(ui.button("Let me think about it", back, true)); ui._back = back; ui._focus(first)
func christen(n: String) -> void: offered = true; title = n; _breathe(0.7); G.sfx.play("chirr", position, 0.0); G.sfx.ui("done", -5.0); G.ui.toast("%s sneezes. A few sparks. That must be a yes." % n, 4.0); G.days.note("The dragon is called %s now." % n); G.main.save_game()
func do_pet() -> void: pal = G.player; pet = 3.0; act = "stay"; t = 5.0; vel = Vector3.ZERO; sp = 0.0; G.player.pack_t = -1.0; G.fx.hearts(position + Vector3.UP * 1.9, 7); G.sfx.play("chirr", position, -3.0, 1.1); G.player.warm = maxf(G.player.warm, 45.0)

func mount(p: Player) -> void:
	if rider and second: return
	G.friends.stop(); p.mode = "ride" if rider == null else "pillion"; p.mount = self; p.charge = -1.0; p.pack_t = -1.0; p.crouch = false; p.grounded = true; p.vy = 0.0; p.mug = 0.0; pet = 0.0; pal = p; G.sfx.play("scoop", position, -8.0); G.sfx.play("chirr", position, -4.0, 1.1); _off = 0.35
	if rider == null: rider = p; act = "ride"; rides += 1
	else: second = p; G.ui.toast("Hold on tight!", 2.5)
	if rides <= 2 and p == rider: G.ui.toast("Hold %s to fly up, %s to come down. %s goes fast." % [Keys.mid("jump", p), Keys.mid("crouch", p), Keys.mid("run", p)], 6.0)
	_seat()
## Down with both feet on the snow, from wherever that is.
func off(p: Player) -> void:
	if p != rider and p != second: return
	var was := rider == p; if was: rider = null
	else: second = null
	p.mode = "free"; p.tip = 0.0; p.charge = -1.0; p.vy = 0.0; p.grounded = true; var q := G.world.push_out(Vector3(position.x, 0, position.z) + Basis(Vector3.UP, yaw) * Vector3(-1.0 if was else 1.0, 0, 0.1), 0.3); p.position = G.world.at(q.x, q.z); p.vel = Vector3.ZERO; p.reset_physics_interpolation()
	if was and second: var s := second; second = null; rider = s; s.mode = "ride"      # whoever sat behind has the reins now
	if rider == null: act = "stay"; t = 6.0; _down = false; G.sfx.play("step%d" % (randi() % 5), p.position, -8.0)
func lose(p: Player) -> void:
	off(p); if pal == p: pal = null

# ---------------------------------------------------------------- simulation
func step(dt: float) -> void:
	_t += dt; t -= dt; pet = maxf(0.0, pet - dt); _off = maxf(0.0, _off - dt); _cool = maxf(0.0, _cool - dt); _said = maxf(0.0, _said - dt)
	if not met:
		_brood(dt); if not body.visible: return
	elif rider: G.be(rider); _ride(dt)
	else:
		if pal == null or not is_instance_valid(pal): pal = G.nearest(position)
		G.be(pal); _live(dt)
	_animate(dt); if rider: _seat()
	G.home(); if _was.distance_squared_to(position) > 9.0: reset_physics_interpolation()
	_was = position
func _seat() -> void:
	for i in 2:
		var p := rider if i == 0 else second; if p == null: continue
		var b := body.basis.orthonormalized(); p.position = position + body.position + b * (Vector3(0, BACK, 0) + SEAT[i]) - Vector3(0, 0, 0); p.yaw = yaw; p.vel = vel; p.tip = -_bank * 0.7; p.grounded = not air

func _height() -> float: return position.y - G.world.ground(position.x, position.z)
func _ride(dt: float) -> void:
	var r := rider; var w := r.wish; var k := minf(1.0, w.length()); if r.pack_t >= 0.0 and air: r.pack_t = -1.0
	if not air:
		var top := RUN if r.run else WALK
		if r.charge >= 0.0: yaw = G.damp_ang(yaw, r.cam_yaw, 5.0, dt); k = 0.0
		if k > 0.12: var to := G.yaw_of(w); yaw = G.damp_ang(yaw, to, 3.6, dt); sp = G.damp(sp, top * k * clampf(1.3 - absf(wrapf(to - yaw, -PI, PI)) * 0.6, 0.15, 1.0), 3.0, dt)
		else: sp = G.damp(sp, 0.0, 4.0, dt)
		_tread(dt); if r.hit("jump") and r.cool <= 0.0: _take_off()
		elif _off <= 0.0 and r.tap("interact"): off(r); return
	else:
		_air_t += dt; var high := _height(); var fast := r.run; var up := (5.5 if r.on("jump") else 0.0) - (6.5 if r.on("crouch") else 0.0)
		if up != 0.0 and up > 0.0: _down = false
		if r.tap("interact") and _off <= 0.0: _down = true
		if _down: up = -5.5 if high > 4.0 else -2.6
		if r.charge >= 0.0: k = 0.4; w = G.fwd(r.cam_yaw) * 0.4
		if k > 0.12: var to := G.yaw_of(w); yaw += clampf(wrapf(to - yaw, -PI, PI) * 2.6, -1.9, 1.9) * dt
		sp = G.damp(sp, (FAST if fast else CRUISE) * k if k > 0.12 else 0.8, 1.3 if k > 0.12 else 1.0, dt); if _down and high < 5.0: sp = G.damp(sp, minf(sp, 2.5), 2.4, dt)
		if _air_t < 0.7: up = maxf(up, 5.0)
		vy = G.damp(vy, up * smoothstep(TOP, TOP - 6.0, high) if up > 0.0 else up, 2.8, dt); _soar(dt, up < 0.0)
		if r.hit("pack"): _breathe()
		G.days.tally("flown", vel.length() * dt, r); G.days.peak("height", high, r); if second: G.days.tally("flown", vel.length() * dt, second); G.days.peak("height", high, second)
	if second and not air and not G.snap.up(second) and second.tap("interact"): off(second)
func _take_off() -> void: air = true; _air_t = 0.0; vy = 4.2; sp = maxf(sp, 2.0); _flap = 0.0; _down = false; G.fx.burst(position + Vector3.UP * 0.2, Vector3.UP, 2.4); G.sfx.play("flap", position, 2.0, 0.85); G.main.task("fly")
## On four feet.
func _tread(dt: float) -> void:
	var want := position + G.fwd(yaw) * sp * dt; var q := G.world.push_out(want, 0.55); if G.flat(q - want).length() > 0.01: sp *= 0.7
	var side := G.flat(q - want).limit_length(0.20); q = Vector3(want.x + side.x, q.y, want.z + side.z)      # pushed, never thrown
	vel = G.flat(q - position) / maxf(dt, 0.001); var g := G.world.ground(q.x, q.z); q.y = maxf(G.damp(position.y, g, 20.0, dt), g - 0.03) if absf(position.y - g) < 1.0 else (g if g > position.y else move_toward(position.y, g, 9.0 * dt)); position = q; vy = 0.0
## Through the air: round the pines, over the roofs, and never lower than it should be.
func _soar(dt: float, landing: bool) -> void:
	var q := position + G.fwd(yaw) * sp * dt + Vector3.UP * vy * dt; var w := G.world; var i := World.within(q.x, q.z); if i != Vector2(q.x, q.z): var away := Vector2(i.x - q.x, i.y - q.z); q.x = i.x; q.z = i.y; if G.fwd(yaw).dot(Vector3(away.x, 0, away.y)) < 0.0: yaw += dt * 1.6 * signf(G.fwd(yaw).cross(Vector3(away.x, 0, away.y)).y); sp *= 1.0 - dt
	var want := Vector2(q.x, q.z); var by := []
	for cx: int in [-1, 0, 1]: for cz: int in [-1, 0, 1]:
		for o: Dictionary in w._grid.get(w._cell(want.x + cx * 3.0, want.y + cz * 3.0), []):
			if q.y - 0.2 > o.h or o in by: continue
			by.append(o)
			var wide: float = maxf(o.r, o.ref.wide * clampf((o.h - q.y) / 5.0, 0.0, 1.0)) if o.kind == "tree" else o.r; var rr := wide + 0.85; var d := Vector2(q.x - o.x, q.z - o.z); var l := d.length(); if l >= rr or l < 0.001: continue
			if o.kind == "tree" and l < rr - 0.5: G.turn(rider if rider else G.players[0], func() -> void: w.shake_tree(o.ref) if w.has_method("shake_tree") else null)
			d = d / l * rr; q.x = o.x + d.x; q.z = o.z + d.y
	# between pines that touch there is no room on any side: then the way out is up. And nobody is ever thrown, only pushed
	if by.any(func(o: Dictionary) -> bool: return Vector2(q.x - o.x, q.z - o.z).length() < (maxf(o.r, o.ref.wide * clampf((o.h - q.y) / 5.0, 0.0, 1.0)) if o.kind == "tree" else o.r) + 0.55): q.y = position.y + 4.5 * dt; vy = maxf(vy, 0.0); landing = false
	var shove := (Vector2(q.x, q.z) - want).limit_length(0.22); q.x = want.x + shove.x; q.z = want.y + shove.y
	i = World.within(q.x, q.z); q.x = i.x; q.z = i.y      # a pine at the very edge must not push anybody out
	var floor_ := w.ground(q.x, q.z); for b: Dictionary in w.boxes + w.roofs:
		if b.h < floor_ + 1.5 or absf(q.x - b.x) > b.hx + b.hz + 1.4 or absf(q.z - b.z) > b.hx + b.hz + 1.4: continue
		var l := World._box_local(b, q.x, q.z); if absf(l.x) < b.hx + 1.0 and absf(l.y) < b.hz + 1.0: floor_ = maxf(floor_, b.h + 0.6 + (1.6 if b.hx > 1.5 else 0.3))      # over the roof
	var free := floor_ <= w.ground(q.x, q.z) + 0.01; var low := floor_ + (0.0 if landing and free else 0.9)
	if q.y < low: q.y = G.damp(q.y, low, 9.0, dt) if q.y < low - 0.05 else low; vy = maxf(vy, 0.0)
	q.y = maxf(q.y, w.ground(q.x, q.z)); vel = (q - position) / maxf(dt, 0.001); position = q
	if landing and free and q.y <= floor_ + 0.12 and _air_t > 0.8: # soft as a cat
		var p := w.push_out(Vector3(position.x, floor_, position.z), 0.55); var side := G.flat(p - position)
		if side.length() > 0.3: position += side.limit_length(3.0 * dt); position.y = maxf(position.y, w.ground(position.x, position.z) + 0.1); return      # no room for four feet: a little to the side first
		air = false; _down = false; position = Vector3(p.x, w.ground(p.x, p.z), p.z); vy = 0.0; sp = minf(sp, 3.0); G.fx.burst(position + Vector3.UP * 0.1, Vector3.UP, 2.0); G.sfx.play("hit1", position, -3.0, 0.6); if rider: rider._sqv -= 3.0; G.pad.buzz(0.3, 0.5, 0.15, rider); G.main.save_game()

## Sparks, a warm cloud, and mittens that stay warm for a minute.
func _breathe(size := 1.0) -> void:
	if _cool > 0.0: return
	_cool = 0.9; _fire = 0.55 * size; G.sfx.play("whoof", head.global_position if head.is_inside_tree() else position, 0.0, randf_range(0.9, 1.1) / sqrt(size)); if rider: G.pad.buzz(0.4, 0.2, 0.25, rider)
	var at := position + G.fwd(yaw) * 2.6; for k: Kid in G.kids: if k != rider and k != second and k.position.distance_to(at) < 3.4 and not k.in_fight: k.warm = maxf(k.warm, 60.0); k.giggle = 1.2; G.fx.hearts(k.position + Vector3.UP * 1.5, 2)
	if G.flat(at).length() < 3.0: G.world.flicker = 2.5; for i in 24: G.fx.emit(Fx.SPARK, Vector3(0, 0.8, 0) + Fx.rnd(0.4), Vector3(randf_range(-1, 1), randf_range(2, 5), randf_range(-1, 1)), 1.6, 0.12, 0.5, 0.4, 0.0, GOLD)
func _puff(dt: float) -> void:
	if _fire <= 0.0: return
	_fire -= dt; _open = 1.0; var h := head.global_transform; var m := h * Vector3(0, -0.02, -0.42); var d := -h.basis.z.normalized(); d = (d + G.fwd(yaw) * 0.6).normalized()
	for i in 3: G.fx.emit(Fx.SPARK, m + Fx.rnd(0.06), d * randf_range(4.0, 8.5) + Fx.rnd(0.9) + vel, randf_range(0.4, 0.9), randf_range(0.10, 0.26), -0.8, 2.2, 0.0, [Color("ff9a3c"), Color("ffd36b"), Color("ff6a3a")].pick_random())
	G.fx.emit(Fx.SMOKE, m, d * 4.5 + vel, 0.8, 0.22, -0.3, 2.4, 0.9, Color(1.0, 0.72, 0.40, 0.55))

## Nobody on its back: it stays near whoever it likes, and flies after them if they are quick.
func _live(dt: float) -> void:
	var p := pal; var yard := G.days.home * Vector3(-4.6, 0, 8.4); var mid := G.world.at(yard.x, yard.z) if stays else G.out(p); var quick := 0.0 if stays or House.here(p) else p.vel.length(); var d := G.flat(mid - position); var far := d.length()
	if pet > 0.0:
		yaw = G.damp_ang(yaw, G.yaw_of(d), 4.0, dt); sp = 0.0; vel = Vector3.ZERO
		if randf() < dt * 2.0: G.fx.hearts(position + Vector3.UP * 2.0, 1)
	elif air: # on its way to you
		_air_t += dt; var to := G.world.push_out(mid - d.normalized() * (4.0 if not stays else 0.0) if not _ring else G.world.at(World.ARENA.x - 21.0, World.ARENA.y + 5.0), 0.9); var e := G.flat(to - position); var l := e.length(); var high := _height()
		if l > 1.2: yaw += clampf(wrapf(G.yaw_of(e) - yaw, -PI, PI) * 3.0, -2.6, 2.6) * dt
		sp = G.damp(sp, clampf(l * 1.1, 0.4, 13.0), 2.0, dt); var land := l < 2.2 and (quick < 6.0 or _ring); vy = G.damp(vy, -3.0 if land else clampf((3.6 + minf(l * 0.05, 3.0) - high) * 1.5, -3.0, 4.0), 2.5, dt); if _air_t < 0.6: vy = maxf(vy, 3.0)
		if not G.visit.act in ["", "here"] and high < 6.0 and not land: vy = maxf(vy, 1.0)
		_soar(dt, land); if not air: act = "stay"; t = randf_range(5, 10); _ring = false
	else:
		if G.fight.state != "off" and absf(position.x - World.ARENA.x) < 17.0 and absf(position.z - World.ARENA.y) < 15.0: # not in the middle of somebody's snowball fight. The edge has the better view
			_ring = true; air = true; _air_t = 0.0; vy = 4.0; G.sfx.play("flap", position, -2.0, 0.9); return
		var wait := not stays and (p.in_fight or p.mode in ["sled", "sleigh"]); if far > 60.0 and not wait and not G.seen(position + Vector3.UP, 60.0): var a := p.cam_yaw + randf_range(-0.6, 0.6); var q := World.within(mid.x + sin(a) * 26.0, mid.z + cos(a) * 26.0); if not G.seen(G.world.at(q.x, q.y, 4.0), 60.0): position = G.world.at(q.x, q.y, 4.0); air = true; _air_t = 1.0
		if far > 13.0 and not wait: air = true; _air_t = 0.0; vy = 4.0; G.sfx.play("flap", position, -2.0, 0.9); G.fx.burst(position + Vector3.UP * 0.2, Vector3.UP, 1.4)
		elif act == "stroll":
			var e := G.flat(goal - position); yaw = G.damp_ang(yaw, G.yaw_of(e), 2.6, dt); sp = G.damp(sp, 1.1, 2.0, dt)
			if e.length() < 0.6 or t < 0.0: act = "stay"; t = randf_range(5, 12); sp = 0.0
		elif t < 0.0:
			var r := randf(); t = randf_range(5, 12)
			if r < 0.35 and far < 14.0: var a := randf() * TAU; var i := World.within(mid.x + sin(a) * 5.0, mid.z + cos(a) * 5.0); goal = G.world.push_out(G.world.at(i.x, i.y), 1.0); act = "stroll"
			elif r < 0.55: _breathe(0.5)
			elif r < 0.75: _spread = 1.4
			elif G.far(position) < 14.0: G.sfx.play("chirr", position, -10.0, randf_range(0.95, 1.2)); _open = 0.7
		if act != "stroll": sp = G.damp(sp, 0.0, 4.0, dt); if far < 9.0 and far > 1.2: yaw = G.damp_ang(yaw, G.yaw_of(d), 0.7, dt)
		_tread(dt)
	for k in G.kids: # it is big, so it is the one who makes room
		var e := G.flat(position - k.position); if not air and k.mode in ["free", "roll"] and e.length() < 1.0 and pet <= 0.0 and absf(k.position.y - position.y) < 1.0:
			var q := G.world.push_out(position + (e.normalized() if e.length() > 0.02 else Vector3.RIGHT) * minf(1.0 - e.length(), 2.6 * dt), 0.55); position = G.world.at(q.x, q.z); sp = 0.0

# ---------------------------------------------------------------- how it moves
func _animate(dt: float) -> void:
	scale = Vector3.ONE * grow; var v := vel.length(); var flat := G.flat(vel).length(); var turn := wrapf(yaw - _was_yaw, -PI, PI) / maxf(dt, 0.001); _was_yaw = yaw; _ph += flat * dt / 1.5 if not air else dt * 0.55; _spread = maxf(0.0, _spread - dt); _puff(dt); _open = maxf(0.0, _open - dt * 3.0)
	_bank = G.damp(_bank, clampf(-turn * 0.34, -0.55, 0.55) if air else 0.0, 4.0, dt); var n := G.world.normal(position.x, position.z); _pitch = G.damp(_pitch, clampf(vy * 0.075, -0.45, 0.50) if air else asin(clampf(-n.dot(G.fwd(yaw)), -0.5, 0.5)), 5.0, dt)
	var work := 1.0 if not air else clampf(0.35 + vy * 0.16 + (0.45 if flat < 4.0 else 0.0) + (0.35 if _air_t < 1.2 else 0.0), 0.12, 1.25); var beat := _flap; _flap += dt * (lerpf(5.2, 9.5, clampf(work, 0.0, 1.0)) if air else 2.0)
	if air and fposmod(beat, TAU) > fposmod(_flap, TAU) and work > 0.25: G.sfx.play("flap", position + Vector3.UP, lerpf(-14.0, -3.0, clampf(work, 0.0, 1.0)), randf_range(0.92, 1.08))
	var s := sin(_flap); var late := sin(_flap - 0.95); var spread := 1.0 if air else smoothstep(0.0, 0.5, minf(_spread, 0.7))
	for i in 2:
		var q := -1.0 if i == 0 else 1.0; var up_in := s * 0.72 * work + 0.12; var up_out := late * 0.80 * work - 0.10
		wings[i].rotation = Vector3(0.0, 0.0, q * up_in).lerp(Vector3(0.10, -q * 1.12, q * 0.62), 1.0 - spread); tips[i].rotation = Vector3(0.0, 0.0, q * up_out).lerp(Vector3(0.0, -q * 0.30, -q * 0.35), 1.0 - spread)
	var bob := -s * 0.11 * work if air else absf(sin(_ph * TAU)) * 0.03 * minf(flat, 1.0); body.position = Vector3(0, bob - SQUAT, 0); body.rotation = Vector3(_pitch, yaw, _bank)
	for i in 4: # diagonal pairs on the ground, folded back in the air
		var u := _ph * TAU + (PI if i in [1, 2] else 0.0); var go := smoothstep(0.1, 0.8, flat); var walk := Vector3(sin(u) * 0.50 * go, 0, 0); legs[i].rotation = legs[i].rotation.lerp(walk if not air else Vector3(0.95 if i > 1 else 0.70, 0, 0), 1.0 - exp(-9.0 * dt)); legs[i].position.y = 0.62 + (maxf(0.0, cos(u)) * 0.09 * go if not air else 0.05)
		if not air and flat > 0.4 and G.eye_far(position) < 30.0:
			var on := cos(u) < 0.0; if on and not _beat[i]: var a := position + Basis(Vector3.UP, yaw) * Vector3(legs[i].position.x, 0, legs[i].position.z); G.trails.dab(a, 0.17, 0.95); G.sfx.play("step%d" % (randi() % 5), a, -10.0, 0.6)
			_beat[i] = on
	for i in 5: var k := (i + 1) / 5.0; tail[i].rotation = tail[i].rotation.lerp(Vector3((-0.10 - _pitch * 0.25 + 0.06 * sin(_flap - i * 0.7)) if air else (0.16 if i == 0 else -0.06) + 0.04 * sin(_t * 1.3 - i * 0.8), clampf(-turn * 0.16, -0.35, 0.35) + 0.13 * k * sin(_t * (1.6 if pet <= 0.0 else 6.0) - i * 0.75), 0), 1.0 - exp(-(9.0 - i) * dt))
	var to := Vector2.ZERO; if pal and is_instance_valid(pal) and rider == null: var d := pal.position - position; var f := G.flat(d).length(); if f < 14.0 and f > 0.9: to = Vector2(clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -1.2, 1.2), clampf((d.y + 1.0 - 1.7) / f, -0.6, 0.4))
	if rider and air: to = Vector2(clampf(turn * 0.25, -0.5, 0.5), 0.0)
	_look = _look.lerp(to, 1.0 - exp(-3.5 * dt)); neck.rotation = Vector3((-0.55 if air else 0.0) - _pitch * 0.3 + 0.03 * sin(_t * 1.4) + (0.45 if pet > 0.0 else 0.0), _look.x * 0.55, 0); head.rotation = Vector3((0.45 if air else 0.0) + _look.y + 0.05 * sin(_t * 1.1), _look.x * 0.5, 0.10 * sin(_t * 0.7) if pet <= 0.0 else 0.2 * sin(_t * 5.0)); jaw.rotation.x = -_open * 0.55
	_wink -= dt; if _wink < 0.0: _wink = randf_range(2.0, 5.5)
	eyes.scale.y = G.damp(eyes.scale.y, 0.12 if _wink < 0.12 or pet > 0.0 else 1.0, 26.0, dt); body.visible = met or _hatch > 1.7

func note() -> String: return ["Something warm is lying on top of Big Hill.", "Came out of an egg, and has forgotten it already.", "Knows the hollow from above. So do I, now."][0 if not met else (1 if rides < 3 else 2)]
func dump() -> Dictionary: return {"met": met, "title": title, "offered": offered, "rides": rides}
func restore(d: Dictionary) -> void:
	met = d.get("met", false); title = str(d.get("title", "")).substr(0, 14); offered = d.get("offered", false); rides = int(d.get("rides", 0)); if met: _nestless()
	morning()
