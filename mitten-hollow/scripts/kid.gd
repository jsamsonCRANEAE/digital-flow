class_name Kid
extends Node3D
## A bundled-up child: body, movement, footprints, and the layers of Blender-made motion that bring it to life.
## Player and Npc only decide what to do; everything they can do lives here.

const WALK := 3.3
const RUN := 5.6
const SANTA_HAT := 11             # not for sale
const VX := 0.025                # one body voxel, in metres
var kname := "Kid"
var team := 0
var look := {}
var size := 1.0
# intent
var wish := Vector3.ZERO
var run := false
var crouch := false
var face := NAN                  # yaw to face regardless of walking direction
var look_at_p := Vector3.INF
# state
var lap := 0; var _lap_was := 1      # 1 or -1: the cat is on it, head to the left or to the right
var mode := "free"               # free, sit, sled, angel, roll
var vel := Vector3.ZERO
var vy := 0.0
var grounded := true
var yaw := 0.0
var ammo := 3
var pack_t := -1.0
var charge := -1.0
var stun := 0.0
var safe := 0.0
var plop := 0.0; var heavy := 0.0
var mug := 0.0                   # seconds of cocoa left in hand
var warm := 0.0                  # cocoa glow: quicker hands
var zest := 0.0; var spring := 0.0; var steam := 0.0; var petals := 0.0      # what the bakery does to your feet, and flowers behind them (goods.gd)
var wave := 0.0
var cheer := 0.0
var in_fight := false
var catch_t := 0.0; var _reach := 0.0          # mittens out: how long a snowball can still be caught, and until you can try again
var back := false; var special := ""; var loads := 0; var blizzard := 0.0      # a caught ball counts double; "giant" or "triple"; and a while of snow without end
var tally := {}                                # what you did in this match, for the prizes
func note(k: String, n := 1) -> void: tally[k] = int(tally.get(k, 0)) + n
func fresh() -> void: catch_t = 0.0; _reach = 0.0; back = false; special = ""; loads = 0; blizzard = 0.0
var skating := false
var peeking := false             # leaning out from behind something
# rig
const SOLE: Array[Vector3] = [Vector3(0, -0.335, 0.07), Vector3(0, -0.340, -0.06), Vector3(0, -0.325, -0.12), Vector3(0, -0.29, -0.15)]     # heel to toe
var body: Node3D; var head: Node3D; var arm_l: Node3D; var arm_r: Node3D; var leg_l: Node3D; var leg_r: Node3D
var eyes: MeshInstance3D; var cap: MeshInstance3D; var ball_mi: MeshInstance3D; var mug_mi: MeshInstance3D; var tail1: Node3D; var tail2: Node3D
var ring: MeshInstance3D; var mat: ShaderMaterial; var scarf_mat: ShaderMaterial
var W := {}; var _pose := Moves.Pose.new(Moves.KID); var _shot: Moves.Clip; var _shot_t := 0.0; var _shot_k := 0.0; var _shot_cut := false; var _fidget := randf_range(3.0, 9.0)
var _phase := 0.0; var _glide := 0.0; var _foot := 1; var _throw := 9.0; var _wob := 0.0; var _wobv := 0.0; var _blink := 2.0; var _breath := 1.0; var _stride := 0.0
var lift := 0.0; var _t := randf() * 10.0; var _clock := randf() * 10.0; var _squash := 0.0; var _sqv := 0.0; var _tail := Vector2.ZERO; var _capv := 0.0; var _sip := 0.0; var _air := 0.0
var _blow := 0.0; var _from := PackedFloat32Array(); var _done := _pose.v.duplicate(); var _seam := 0.0; var _job := -1; var _todo := []; var _made := []; var _worn: Node3D; var _want := {}      # an outfit being made
var mien: Face
var _hurt := ""; var _fall := ""; var _aside := 0.0; var _back := 0.0; var _step := [1.0, 1.0]; var _toe := [0.0, 0.0]; var _was_toe := [0.0, 0.0]; var _calm := 0.0      # hit from where; how much of a step goes sideways (-1 left, 1 right) and backwards; and the boots' own bearings, for turning on the spot
var ride: Glide = null; var chair := {}      # what they have under their feet on the mountain, and where they sit on the lift
var mount: Variant = null        # the unicorn or the dragon they sit on, or sat on last
var grips := {}                  # where the mittens have to be, when they are busy: cook.gd
var tip := 0.0                   # leaning into a turn on the sled
var giggle := 0.0
var _gait := 0.0; var _fast := 0.0; var _pack_u := 0.0; var _wind_u := 0.0; var _jump_u := 0.0; var _jump_at := 0.0; var _jump_off := 0.0; var _was_low := false; var _look := Vector2.ZERO; var _sway := Vector2.ZERO; var _swayv := Vector2.ZERO; var _was_v := Vector3.ZERO; var _was_yaw := 0.0; var _was_at := Vector3.INF

const SKINS := [Color("f6d3b8"), Color("e8b48f"), Color("c98d66"), Color("8f5d42"), Color("f9dcc6"), Color("f0c4a2"), Color("d9a37b"), Color("ad7550"), Color("704734"), Color("553526")]
const TONES := [4, 0, 5, 1, 6, 2, 7, 3, 8, 9]      # the same ten from light to dark. What somebody chose is their place in this row: outfit[4]
static func tone_of(face: int) -> int: return TONES.find(G.FACES[face][0])      # the one that came with the hair, up to 4.1
static func skin_of(o: Array) -> int: return TONES[clampi(o[4], 0, TONES.size() - 1)] if o.size() > 4 else G.FACES[o[3]][0]

## Building the cubes takes a moment. With `soon` they are made on spare processor cores while you keep wearing the old outfit.
func dress(d: Dictionary, soon := false) -> void:
	if _job >= 0: _want = d; return      # still sewing the last one; this comes next
	look = d; _worn = body
	MK.defer = soon; MK.later = []
	mat = G.lined(0.9); scarf_mat = G.lined(0.9)
	scarf_mat.set_shader_parameter("tint", d.scarf)
	body = Node3D.new(); add_child(body)
	var coat: Color = d.coat; var skin := Color(SKINS[d.skin] as Color, 0.0);     # alpha 0 = keep the ink off: faces stay clean
	var hair: Color = d.hair; var dark := Color("40332f")
	# coat: a soft bell with a fluffy hem and toggles
	var t := MK.new().of(MK.KNIT)
	t.lathe([Vector2(0.001, 0.29), Vector2(0.20, 0.29), Vector2(0.245, 0.31), Vector2(0.243, 0.40), Vector2(0.222, 0.52), Vector2(0.195, 0.64), Vector2(0.155, 0.73), Vector2(0.09, 0.78), Vector2(0.001, 0.79)], Transform3D(Basis.from_scale(Vector3(1.05, 1, 0.94)), Vector3.ZERO), coat, 22)
	t.of(MK.FUR).torus(Vector3(0, 0.315, 0), 0.222, 0.042, Color("f3ead9"), 22, 7, 0, 0, Vector3.ZERO, Vector3(1.05, 0.9, 0.94))
	for k in 3: t.of(MK.WOOD).cyl(Vector3(-0.035, 0.44 + k * 0.095, -0.222 + k * 0.012), Vector3(0.035, 0.44 + k * 0.095, -0.222 + k * 0.012), 0.014, 0.014, Color("f1dfb8"), 7)
	for s: float in [-1.0, 1.0]: t.of(MK.KNIT).box(Transform3D(Basis(Vector3.UP, -s * 0.45), Vector3(s * 0.12, 0.42, -0.202)), Vector3(0.05, 0.04, 0.014), 0.012, coat.darkened(0.14))
	body.add_child(t.cubes(VX, mat, true, true))
	# scarf on its own so teams can recolour it
	var sc := MK.new().of(MK.KNIT)
	sc.torus(Vector3(0, 0.755, 0), 0.135, 0.062, Color.WHITE, 20, 8, 0, 0, Vector3(0.10, 0, 0.05), Vector3(1.08, 0.95, 1.0))
	sc.torus(Vector3(0, 0.80, 0), 0.12, 0.05, Color(0.93, 0.93, 0.93), 20, 8, 0, 0, Vector3(-0.06, 0, -0.06))
	body.add_child(sc.cubes(VX, scarf_mat, true, true))
	tail1 = Node3D.new(); tail1.position = Vector3(-0.09, 0.76, 0.15); body.add_child(tail1)
	tail1.add_child(MK.new().of(MK.CLOTH).box(Transform3D(Basis(), Vector3(0, -0.11, 0)), Vector3(0.052, 0.125, 0.018), 0.017, Color.WHITE).cubes(VX, scarf_mat, true, true))
	tail2 = Node3D.new(); tail2.position = Vector3(0, -0.215, 0); tail1.add_child(tail2)
	var fr := MK.new().of(MK.CLOTH).box(Transform3D(Basis(), Vector3(0, -0.09, 0)), Vector3(0.05, 0.10, 0.017), 0.016, Color(0.86, 0.86, 0.86))
	for k in 4: fr.cyl(Vector3(-0.036 + k * 0.024, -0.18, 0), Vector3(-0.036 + k * 0.024, -0.235, 0), 0.009, 0.007, Color.WHITE, 5)
	tail2.add_child(fr.cubes(VX, scarf_mat, true, true))
	# head
	head = Node3D.new(); head.position = Vector3(0, 0.99, 0); body.add_child(head)
	var h := MK.new().of(MK.SKIN); var R := 0.232
	h.ball(Vector3.ZERO, Vector3(R * 1.07, R * 0.98, R), skin, 22)
	for s: float in [-1.0, 1.0]:
		h.ball(Vector3(s * 0.244, -0.02, 0.01), Vector3(0.03, 0.045, 0.035), skin.darkened(0.05), 8)
	# a face in a handful of pixels: cheeks and a button nose. The mouth and the brows move: see face.gd
	var blush := skin.lerp(Color("f0504f"), 0.45)
	for x: int in [5, 6]: for y: int in [-3, -2]: _face(h, x, y, R, blush); _face(h, -x - 1, y, R, blush)
	for x: int in [-1, 0]: h.dot(Vector3i(x, -2, _surf(x, -2, R) - 1), VX, skin.lerp(Color("ee6a5e"), 0.35))
	h.of(MK.FUR); _hair(h, d.hair_style, hair, R); h.of(MK.KNIT); _hat(h, d.hat, d.hat_col, R)
	head.add_child(h.cubes(VX, mat, true, true))
	var e := MK.new()
	for x: int in [3, 4]:
		for q in 6:
			var z := _surf(x, 0, R) - q / 3; var c := Color.WHITE if x == 4 and q % 3 == 2 else Color("2c2230", 0.0)
			e.dot(Vector3i(x, q % 3 - 1, z), VX, c, 0.25 if c == Color.WHITE else 0.0); e.dot(Vector3i(-x - 1 if c != Color.WHITE else -4, q % 3 - 1, _surf(3, 0, R) - q / 3 if c == Color.WHITE else z), VX, c, 0.25 if c == Color.WHITE else 0.0)
	eyes = e.cubes(VX, mat, false); eyes.position = Vector3(0, 0, 0.6 * VX); head.add_child(eyes)
	cap = MK.new().ball(Vector3(0, 0.05, 0), Vector3(0.2, 0.09, 0.19), G.SNOW, 14).ball(Vector3(0.09, 0.0, -0.10), Vector3(0.09, 0.06, 0.08), G.SNOW, 10).ball(Vector3(-0.11, 0.01, 0.03), Vector3(0.1, 0.07, 0.1), G.SNOW, 10).cubes(VX, G.season.heap_mat())
	cap.position = Vector3(0, 0.24, 0); cap.visible = false; head.add_child(cap)
	# limbs
	var trim := Color("f3ead9")
	for s: float in [-1.0, 1.0]:
		var a := Node3D.new(); a.position = Vector3(s * 0.185, 0.69, 0); body.add_child(a)
		var am := MK.new().of(MK.KNIT).lathe([Vector2(0.001, -0.27), Vector2(0.066, -0.265), Vector2(0.076, -0.18), Vector2(0.07, -0.04), Vector2(0.05, 0.03), Vector2(0.001, 0.05)], Transform3D(), coat.darkened(0.03), 12)
		am.of(MK.FUR).torus(Vector3(0, -0.262, 0), 0.056, 0.024, trim, 12, 6).of(MK.KNIT).ball(Vector3(0, -0.325, 0), Vector3(0.063, 0.072, 0.058), (d.get("blue", d.mitt) if s < 0.0 else d.mitt), 12).ball(Vector3(-s * 0.052, -0.30, -0.02), Vector3(0.026, 0.04, 0.026), (d.get("blue", d.mitt) if s < 0.0 else d.mitt), 8)
		a.add_child(am.cubes(VX, mat, true, true))
		var l := Node3D.new(); l.position = Vector3(s * 0.098, 0.34, 0); body.add_child(l)
		var lm := MK.new().cyl(Vector3(0, -0.2, 0), Vector3(0, 0.04, 0), 0.078, 0.088, d.pants, 11)
		lm.of(MK.LEATHER).lathe([Vector2(0.001, -0.335), Vector2(0.075, -0.335), Vector2(0.085, -0.30), Vector2(0.083, -0.18), Vector2(0.092, -0.165), Vector2(0.092, -0.135), Vector2(0.07, -0.13)], Transform3D(), d.boots, 12).ball(Vector3(0, -0.29, -0.062), Vector3(0.075, 0.05, 0.092), d.boots, 12).of(MK.FUR).torus(Vector3(0, -0.145, 0), 0.078, 0.022, trim, 12, 6)
		l.add_child(lm.cubes(VX, mat, true, true))
		if s < 0: arm_l = a; leg_l = l
		else: arm_r = a; leg_r = l
	ball_mi = MK.new().ball(Vector3.ZERO, Vector3.ONE * 0.085, G.SNOW, 12).cubes(VX, G.snow_mat, true, true); ball_mi.position = Vector3(0, -0.41, -0.02); ball_mi.visible = false; arm_r.add_child(ball_mi)
	var mm := MK.new(); World._mug(mm, Vector3(0, -0.06, 0), Color("e8c25a"), 1.0); mug_mi = mm.cubes(VX, mat, true, true); mug_mi.position = Vector3(-0.02, -0.38, -0.05); mug_mi.rotation.x = -1.35; mug_mi.visible = false; arm_r.add_child(mug_mi)
	if ring == null:
		ring = MeshInstance3D.new(); ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; ring.visible = false; add_child(ring)
	body.scale = Vector3.ONE * size
	MK.defer = false; mien = Face.new(self)
	if in_fight: Badge.wear(self, true)
	if soon:
		_todo = MK.later; _made = []; _made.resize(_todo.size())
		_job = WorkerThreadPool.add_group_task(func(i: int) -> void: var q: Array = _todo[i]; _made[i] = Vox.outward(Vox.new().sample(q[0], q[1]).arrays(q[1]), q[4]), _todo.size(), MK.hands(), true); if _worn == null: _first_clothes()
	elif _worn: _worn.queue_free(); _worn = null
## Somebody new, with nothing on yet: look every picture, also while the game waits.
func _first_clothes() -> void: while _job >= 0 and is_inside_tree(): await get_tree().process_frame; _dressed()
func _dressed() -> void:
	if _job < 0 or not WorkerThreadPool.is_group_task_completed(_job): return
	WorkerThreadPool.wait_for_group_task_completion(_job); _job = -1
	for i in _todo.size(): (_todo[i][2] as MeshInstance3D).mesh = Vox.build(_made[i], _todo[i][3])
	_todo = []; _made = []; if _worn: _worn.queue_free(); _worn = null
	if not _want.is_empty(): var d := _want; _want = {}; dress(d, true)
func _exit_tree() -> void: if _job >= 0: WorkerThreadPool.wait_for_group_task_completion(_job); _job = -1

func _surf(x: int, y: int, R: float) -> int:   # which cube of the round head faces you at this pixel
	var px := (x + 0.5) * VX / (R * 1.07); var py := (y + 0.5) * VX / (R * 0.98)
	return floori((-R * sqrt(maxf(0.05, 1.0 - px * px - py * py)) + VX * 0.3) / VX)
func _face(h: MK, x: int, y: int, R: float, c: Color) -> void:
	for z in 2: h.dot(Vector3i(x, y, _surf(x, y, R) + z), VX, c)

func _hair(h: MK, style: int, c: Color, R: float) -> void:
	for k in 5: h.ball(Vector3((k - 2) * 0.062, 0.098 - absf(k - 2.0) * 0.008, -0.192 + absf(k - 2.0) * 0.022), Vector3(0.045, 0.038, 0.03), c, 8, 0, 0, Vector3(0, 0, (k - 2) * -0.35))
	h.ball(Vector3(0, 0.02, 0.055), Vector3(R * 1.03, R * 0.95, R * 0.88), c, 16)
	match style:
		1:
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.235, -0.10, 0.07), Vector3(0.062, 0.095, 0.06), c, 10, 0, 0, Vector3(0, 0, s * 0.3)); h.torus(Vector3(s * 0.215, -0.03, 0.065), 0.03, 0.016, Color("f0c050"), 10, 6)
		2:
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.20, -0.07, 0.075), Vector3(0.062, 0.13, 0.085), c, 12)
			h.ball(Vector3(0, -0.075, 0.12), Vector3(0.2, 0.15, 0.12), c, 12)
		3:
			for k in 5: h.ball(Vector3((k - 2) * 0.07, -0.12, 0.17 - absf(k - 2.0) * 0.02), Vector3(0.05, 0.05, 0.05), c, 8)

func _hat(h: MK, style: int, c: Color, R: float) -> void:
	var trim := Color("f6efe2")
	var dome := func(col: Color) -> void: h.lathe([Vector2(R * 1.13, 0.085), Vector2(R * 1.12, 0.14), Vector2(R * 0.98, 0.21), Vector2(R * 0.66, 0.268), Vector2(R * 0.3, 0.292), Vector2(0.001, 0.296)], Transform3D(), col, 22)
	var brim := func(col: Color) -> void: h.torus(Vector3(0, 0.105, 0), R * 1.06, 0.036, col, 24, 8, 0, 0, Vector3(0.06, 0, 0), Vector3(1.0, 1.25, 1.0))
	match style:
		0:
			dome.call(c); brim.call(trim)
			h.of(MK.FUR).ball(Vector3(0, 0.335, 0), Vector3.ONE * 0.07, trim, 10)
			for k in 14:
				var a := k * 2.4; var y := 1.0 - 2.0 * (k + 0.5) / 14.0; var r := sqrt(1 - y * y)
				h.ball(Vector3(cos(a) * r, y, sin(a) * r) * 0.052 + Vector3(0, 0.335, 0), Vector3.ONE * 0.034, trim.darkened(0.04 * (k % 3)), 6)
		1:
			dome.call(c); brim.call(c.darkened(0.12)); h.of(MK.EAR)
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.155, 0.27, 0), Vector3(0.075, 0.075, 0.045), c, 12); h.ball(Vector3(s * 0.155, 0.268, -0.03), Vector3(0.045, 0.045, 0.024), trim, 10)
		2:
			dome.call(c); h.of(MK.FUR)
			h.box(Transform3D(Basis(Vector3.RIGHT, -0.25), Vector3(0, 0.165, -0.225)), Vector3(0.155, 0.075, 0.035), 0.033, trim)
			for s: float in [-1.0, 1.0]: h.box(Transform3D(Basis(Vector3.FORWARD, -s * 0.12), Vector3(s * 0.248, -0.005, 0.02)), Vector3(0.036, 0.125, 0.085), 0.034, trim); h.tube([Vector3(s * 0.25, -0.11, 0.02), Vector3(s * 0.235, -0.2, 0.0), Vector3(s * 0.24, -0.25, -0.01)], 0.009, c.darkened(0.2), 5)
			h.torus(Vector3(0, 0.10, 0.02), R * 1.06, 0.03, trim, 22, 7)
		3:
			brim.call(trim)
			h.lathe([Vector2(R * 1.1, 0.09), Vector2(R * 1.02, 0.18), Vector2(R * 0.74, 0.28), Vector2(R * 0.45, 0.37)], Transform3D(), c, 20)
			h.tube([Vector3(0, 0.33, 0), Vector3(0, 0.40, 0.02), Vector3(0.02, 0.455, 0.09), Vector3(0.04, 0.44, 0.17), Vector3(0.05, 0.38, 0.225)], 0.112, c, 14, 0, 0, 0.03); h.of(MK.BRASS).ball(Vector3(0.05, 0.345, 0.235), Vector3.ONE * 0.05, Color("f0c050"), 10)
		4:
			h.ball(Vector3(0, 0.06, 0.02), Vector3(R * 1.09, R * 0.96, R * 1.04), look.hair, 18)
			var arc := []
			for k in 13: var a := PI * k / 12.0; arc.append(Vector3(cos(a) * 0.262, sin(a) * 0.262 + 0.01, 0.0))
			h.tube(arc, 0.017, c.darkened(0.2), 7)
			h.of(MK.FUR)
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.258, 0.0, 0), Vector3(0.05, 0.085, 0.085), c, 12); h.ball(Vector3(s * 0.28, 0.0, 0), Vector3(0.045, 0.06, 0.06), c.lightened(0.15), 10)
		5, 6, 8, 9: # things you wear on your own hair
			h.ball(Vector3(0, 0.06, 0.02), Vector3(R * 1.09, R * 0.96, R * 1.04), look.hair, 18); var arc := []; for k in 13: var a := PI * k / 12.0; arc.append(Vector3(cos(a) * 0.262, sin(a) * 0.262 + 0.01, 0.0))
			if style < 7: h.tube(arc, 0.017, c, 7)
			match style:
				5: for s: float in [-1.0, 1.0]: h.of(MK.WOOD).tube([Vector3(s * 0.10, 0.23, 0), Vector3(s * 0.15, 0.36, 0.01), Vector3(s * 0.26, 0.45, 0.03), Vector3(s * 0.27, 0.62, 0.02)], 0.036, Color("9a6a45"), 8, 0, 0, 0.018).tube([Vector3(s * 0.155, 0.37, 0.01), Vector3(s * 0.09, 0.52, -0.02)], 0.030, Color("9a6a45"), 7, 0, 0, 0.016).tube([Vector3(s * 0.25, 0.44, 0.03), Vector3(s * 0.39, 0.52, 0.0)], 0.028, Color("9a6a45"), 7, 0, 0, 0.016)
				6:
					h.of(MK.EAR).ball(Vector3(-0.10, 0.43, 0), Vector3(0.060, 0.20, 0.042), trim, 12, 0, 0, Vector3(0, 0, 0.12)).ball(Vector3(-0.10, 0.43, -0.028), Vector3(0.032, 0.15, 0.026), Color("f2a7b4"), 10, 0, 0, Vector3(0, 0, 0.12))
					h.ball(Vector3(0.11, 0.34, 0), Vector3(0.058, 0.12, 0.042), trim, 12, 0, 0, Vector3(0, 0, -0.15)).ball(Vector3(0.20, 0.42, -0.02), Vector3(0.115, 0.055, 0.045), trim, 12, 0, 0, Vector3(0, 0, -0.45)).ball(Vector3(0.21, 0.405, -0.045), Vector3(0.075, 0.030, 0.026), Color("f2a7b4"), 10, 0, 0, Vector3(0, 0, -0.45))
				8: h.of(MK.BRASS).lathe([Vector2(R * 1.06, 0.14), Vector2(R * 1.12, 0.145), Vector2(R * 1.14, 0.225), Vector2(R * 1.06, 0.225)], Transform3D(), Color("f0c050"), 24); for k in 7: var a := k * TAU / 7.0 - PI / 2; var d := Vector3(cos(a), 0, sin(a)); h.cyl(d * R * 1.10 + Vector3.UP * 0.21, d * R * 1.16 + Vector3.UP * (0.34 if k else 0.38), 0.050, 0.012, Color("f0c050"), 6); h.of(MK.GLASS).ball(d * R * 1.17 + Vector3.UP * (0.35 if k else 0.40), Vector3.ONE * (0.034 if k else 0.048), Color("fff0b0"), 8, 1.3); h.of(MK.BRASS)
				9: h.of(MK.NEEDLE).torus(Vector3(0, 0.155, 0), R * 1.05, 0.034, Color("5d9a5a"), 26, 7); h.of(MK.EAR); for k in 11: var a := k * TAU / 11.0 - PI / 2; var q := Vector3(cos(a) * R * 1.12, 0.17 + 0.012 * (k % 2), sin(a) * R * 1.12); h.ball(q, Vector3.ONE * (0.058 if k % 2 == 0 else 0.046), [Color("ff9ec2"), Color("fff3f6"), Color("ffd257"), Color("c9a3f0")][k % 4], 9, 0.04).ball(q + Vector3(cos(a), 0.2, sin(a)) * 0.045, Vector3.ONE * 0.020, Color("f0b040") if k % 4 != 2 else Color("e07a3a"), 6)
		7:
			var k := Color("2f2a3d"); h.of(MK.CLOTH).lathe([Vector2(R * 1.10, 0.075), Vector2(R * 1.56, 0.115), Vector2(R * 1.60, 0.145), Vector2(R * 1.02, 0.150), Vector2(R * 0.94, 0.26), Vector2(R * 1.02, 0.475), Vector2(0.001, 0.480)], Transform3D(Basis(Vector3.BACK, -0.07)), k, 24); h.of(MK.KNIT).torus(Vector3(0.012, 0.185, 0), R * 0.98, 0.026, c, 24, 7, 0, 0, Vector3(0, 0, -0.07), Vector3(1, 1.5, 1))
		10:
			var k := Color("4b3f94"); h.of(MK.CLOTH).lathe([Vector2(R * 1.10, 0.080), Vector2(R * 1.72, 0.105), Vector2(R * 1.76, 0.135), Vector2(R * 1.04, 0.155), Vector2(R * 0.80, 0.30), Vector2(R * 0.52, 0.46)], Transform3D(), k, 24)
			h.tube([Vector3(0, 0.42, 0), Vector3(0.01, 0.54, 0.02), Vector3(0.05, 0.64, 0.08), Vector3(0.11, 0.70, 0.17)], 0.125, k, 14, 0, 0, 0.022); h.of(MK.KNIT).torus(Vector3(0, 0.175, 0), R * 1.0, 0.024, Color("f0c050"), 24, 7, 0, 0, Vector3.ZERO, Vector3(1, 1.4, 1))
			h.of(MK.GLASS); for q: Vector3 in [Vector3(-0.09, 0.30, -0.175), Vector3(0.10, 0.36, -0.135), Vector3(-0.02, 0.45, -0.120), Vector3(-0.19, 0.30, 0.05), Vector3(0.19, 0.27, 0.05), Vector3(0.04, 0.32, 0.18)]: h.ball(q, Vector3.ONE * 0.026, Color("ffe9a0"), 6, 1.2)
		11:
			brim.call(Color("fffaf2")); var k := Color("cf3a36"); h.lathe([Vector2(R * 1.1, 0.09), Vector2(R * 1.02, 0.18), Vector2(R * 0.78, 0.28), Vector2(R * 0.50, 0.36)], Transform3D(), k, 20)
			h.tube([Vector3(0, 0.32, 0), Vector3(0.02, 0.41, 0.03), Vector3(0.09, 0.45, 0.10), Vector3(0.18, 0.40, 0.17), Vector3(0.22, 0.29, 0.21)], 0.125, k, 14, 0, 0, 0.040); h.of(MK.FUR).ball(Vector3(0.225, 0.235, 0.215), Vector3.ONE * 0.066, Color("fffaf2"), 10)

func set_team(t: int, on: bool) -> void:
	team = t; in_fight = on; Badge.wear(self, on)
	var c := (G.WARM if t == 0 else G.COOL) if on else (look.scarf as Color)
	scarf_mat.set_shader_parameter("tint", c)

func height_now() -> float: return (0.86 if crouch or mode in ["sit", "sled", "ride", "sleigh", "pillion", "rest", "lift"] or plop > 0.0 or pack_t >= 0.0 else 1.28) * size if mode != "angel" else 0.35
## How high above the snow you are sitting on somebody.
func saddle() -> float: return 0.0
func chest() -> Vector3: return position + Vector3.UP * height_now() * 0.58
func hand() -> Vector3: return position + Basis(Vector3.UP, yaw) * Vector3(0.27, (1.12 if not crouch else 0.92) * size, -0.12)
func can_act() -> bool: return stun <= 0.0 and plop <= 0.0 and mode in ["free", "ride", "lift"]
func max_ammo() -> int: return 6

# ---------------------------------------------------------------- actions
func start_pack() -> bool:
	if pack_t >= 0.0 or ammo >= max_ammo() or not can_act() or charge >= 0.0 or not grounded: return false
	pack_t = 0.0
	G.sfx.play("scoop", position, -4.0, randf_range(0.9, 1.1))
	G.fx.kick(position + G.fwd(yaw) * 0.35 + Vector3.UP * 0.1, Vector3.UP, 4, 0.14)
	G.trails.dab(position + G.fwd(yaw) * 0.45, 0.16, 0.5)
	return true

func throw_at(v: Vector3, gold := false) -> void:
	if ammo <= 0: return
	if in_fight: note("thrown")
	ammo -= 1; charge = -1.0; _throw = 0.0; _shot = null; _shot_k = 0.0; mug = 0.0
	var b := G.balls.spawn(self, hand(), v); b.perfect = gold; b.gold = b.gold or gold; b.back = back; if back: back = false; G.balls.dye(b, Color("ffa94d"))
	if special == "giant": special = ""; G.balls.grow(b)
	elif special == "triple":
		for s: float in [-0.13, 0.13]: var c := G.balls.spawn(self, hand(), v.rotated(Vector3.UP, s)); c.perfect = gold; c.gold = c.gold or gold
		loads -= 1; if loads <= 0: special = ""
	G.sfx.play("throw", hand(), -3.0, randf_range(0.9, 1.15))

## A snowball flying along `dir`: did it come from the front, from behind, from the left or from the right?
func _from_where(dir: Vector3) -> String:
	var l := Basis(Vector3.UP, -yaw) * G.flat(dir); return (("" if l.z >= 0.0 else "_b") if absf(l.z) >= absf(l.x) else ("_l" if l.x > 0.0 else "_r"))
func bonk(dir: Vector3, big := false) -> void:
	_hurt = _from_where(dir)
	_wobv += 9.0 if not big else 13.0
	_sqv -= 4.0
	cap.visible = true; _capv = 1.0
	charge = -1.0; pack_t = -1.0; safe = 1.6; wave = 0.0; mug = 0.0
	vel += G.flat(dir).normalized() * 2.2
	if in_fight: _blow = 0.07
	if in_fight and self is Npc: plop = 1.15
	else: stun = 0.4; act_out("hit" + _hurt)

## Mittens out! Too early is as bad as too late.
func reach_out(window: float) -> void:
	if _reach > 0.0 or not can_act(): return
	catch_t = window; _reach = window + 0.36; pack_t = -1.0; charge = -1.0; act_out("catch"); G.sfx.play("throw", position, -12.0, 1.5)
## Which way you are ready to catch.
func facing() -> float: return yaw
func catches(b: Balls.Ball) -> bool: return catch_t > 0.0 and in_fight and not b.big and G.fwd(facing()).dot(-G.flat(b.v).normalized()) > 0.1
func caught(_b: Balls.Ball) -> void:
	catch_t = 0.0; _reach = 0.12; ammo = mini(ammo + 1, max_ammo()); note("catch"); _sqv += 3.0
	G.sfx.play("caught", position, 0.0); G.fx.sparkle(chest() + G.fwd(facing()) * 0.3, 12)

func hop() -> void:
	if grounded and mode == "free" and stun <= 0.0 and plop <= 0.0: vy = 4.7 if spring <= 0.0 else 6.4; grounded = false; _sqv += 3.0

func lie_down() -> void:
	if G.world.on_water(position.x, position.z): return
	if mode == "free" and grounded and can_act(): mode = "angel"; _air = 0.0; vel = Vector3.ZERO; G.sfx.play("hit1", position, -8.0, 0.8); G.fx.burst(position + Vector3.UP * 0.15, Vector3.UP, 0.8)
func get_up() -> void:
	if mode == "angel": G.trails.angel(position, yaw); _sqv += 4.0
	mode = "free"

# ---------------------------------------------------------------- simulation
func step(dt: float) -> void:
	_t += dt
	if _job >= 0: _dressed()
	stun = maxf(0.0, stun - dt); safe = maxf(0.0, safe - dt); wave = maxf(0.0, wave - dt); cheer = maxf(0.0, cheer - dt); giggle = maxf(0.0, giggle - dt); warm = maxf(0.0, warm - dt)
	if plop > 0.0: plop = maxf(0.0, plop - dt); if plop == 0.0: _sqv += 5.0
	if mug > 0.0: mug = maxf(0.0, mug - dt)
	catch_t = maxf(0.0, catch_t - dt); _reach = maxf(0.0, _reach - dt)
	if blizzard > 0.0:
		blizzard = maxf(0.0, blizzard - dt); ammo = max_ammo(); pack_t = -1.0
		if randf() < dt * 40.0: var a := _t * 7.0 + randf() * 1.4; G.fx.emit(Fx.POWDER, position + Vector3(sin(a) * 0.75, randf_range(0.1, 1.5), cos(a) * 0.75), Vector3(cos(a), 0.35, -sin(a)) * 3.0, 0.55, 0.13, 0.0, 1.2, 0.2, Color(0.86, 0.94, 1.0, 0.75))
	if pack_t >= 0.0:
		pack_t += dt * (1.7 if warm > 0.0 else 1.0)
		if pack_t > 0.5:
			pack_t = -1.0; ammo = mini(ammo + 1, max_ammo()); if self is Player: G.pad.buzz(0.22, 0.0, 0.05, self as Player)
			G.sfx.play("pack", position, -5.0, randf_range(0.92, 1.12))
	if mode == "free" or mode == "roll": _walk(dt)
	elif mode == "angel":
		_air += dt
		if int(_air * 3.0) != int((_air - dt) * 3.0): G.fx.kick(position + Vector3(randf_range(-0.7, 0.7), 0.1, randf_range(-0.7, 0.7)), Vector3.ZERO, 2); G.sfx.play("step%d" % (randi() % 5), position, -9.0, 0.8)
	_blow = maxf(0.0, _blow - dt); _animate(dt if _blow <= 0.0 else dt * 0.15)      # a hit hangs in the air for a blink before the recoil
	if _was_at.distance_squared_to(position) > 1.0: reset_physics_interpolation()     # a jump cut is not a glide
	_was_at = position

## Where the picture shows you right now, between two steps of the simulation.
func shown() -> Vector3: return get_global_transform_interpolated().origin if is_inside_tree() else position

func _walk(dt: float) -> void:
	var ice := G.world.on_ice(position.x, position.z) and grounded
	skating = ice and vel.length() > 0.6
	var top := RUN if run and not crouch else WALK
	if crouch: top = 1.7
	if pack_t >= 0.0: top *= 0.35
	if charge >= 0.0: top = minf(top, WALK) * 0.8
	if mode == "roll": top = minf(top, WALK) * 0.82
	if warm > 0.0: top *= 1.07
	if zest > 0.0: top *= 1.22
	if heavy > 0.0: top *= 1.0 - 0.72 * heavy      # so much snow on you: naughty.gd
	if blizzard > 0.0: top *= 1.14
	if _reach > 0.35: top *= 0.6
	if ice: top *= 1.35
	elif G.world.on_water(position.x, position.z): top *= 0.62      # up to your knees in the pond
	if stun > 0.0 or plop > 0.0: top = 0.0
	var n := G.world.normal(position.x, position.z)
	var w := wish.limit_length(1.0)
	top *= clampf(1.0 + n.dot(w) * 0.9, 0.55, 1.2)
	var k := (1.5 if w.length() > 0.1 else 0.45) if ice else (11.0 if w.length() > 0.1 else 9.0)
	if not grounded: k *= 0.25
	var h := G.dampv(Vector3(vel.x, 0, vel.z), w * top, k, dt)
	vel = Vector3(h.x, 0, h.z)
	var p := position + vel * dt
	p.y = position.y
	for o in G.kids:
		if o == self or o.mode in ["sled", "ride", "sleigh", "pillion", "glide", "lift"]: continue
		var d := G.flat(p - o.position); var dl := d.length()
		if dl < 0.5 and dl > 0.001 and absf(p.y - o.position.y) < 1.0: p += d / dl * (0.5 - dl) * 0.5
	var q := G.world.push_out(p, 0.27 * size)
	if q.distance_to(p) > 0.001:                      # lose the speed that points into the wall
		var pn := G.flat(q - p).normalized(); var into := vel.dot(pn)
		if into < 0.0: vel -= pn * into
	p = q
	var g := G.world.ground(p.x, p.z)
	if grounded:
		if p.y - g > 0.5: grounded = false
		else: p.y = g if g > p.y else lerpf(p.y, g, 1.0 - exp(-24.0 * dt))
	if not grounded:
		vy -= 13.0 * dt; p.y += vy * dt
		if p.y <= g:
			p.y = g; grounded = true
			if vy < -2.5: act_out("land"); if self is Player and G.goods.use.get("pop", false): G.goods.fizz(p)
			if vy < -2.5 and House.here(self): G.sfx.play("board%d" % (randi() % 3), p, -2.0, 0.8)
			elif vy < -2.5: G.fx.kick(p, Vector3.ZERO, 6, 0.2); G.sfx.play("step%d" % (randi() % 5), p, -1.0, 0.8); G.trails.dab(p, 0.26, 0.5)
			vy = 0.0
	position = p
	var sp := Vector2(vel.x, vel.z).length()
	if not is_nan(face): yaw = G.damp_ang(yaw, face, 14.0, dt)
	elif sp > 0.35 and w.length() > 0.05: yaw = G.damp_ang(yaw, G.yaw_of(vel), 10.0, dt)
	if not grounded or sp < 0.2: return
	if ice:
		_glide += sp * dt / (Moves.kid.skate.metres * size); _stride += sp * dt
		if _stride > 0.12: _stride = 0.0; _foot = -1 if fposmod(_glide, 1.0) < 0.5 else 1; G.trails.dab(position + Basis(Vector3.UP, yaw) * Vector3(0.09 * _foot, 0, 0), 0.045, 0.35)
		return
	# the picture, the print and the crunch all come from the same stride
	var C := Moves.kid; var m: float = lerpf(C.walk.metres, C.run.metres, smoothstep(3.7, 5.0, sp)); if crouch: m = C.sneak.metres
	if mode == "roll": m = C.push.metres
	var back := vel.dot(G.fwd(yaw)) < -0.1 * sp; var way := _way(m); if way != Vector3.ZERO: m = way.z      # side steps are shorter
	var was := floori(_phase * 2.0); _phase += sp * dt / (m * size) * (-1.0 if back and way.y <= 0.0 else 1.0); var now := floori(_phase * 2.0)
	if now != was:
		_foot = -1 if posmod(maxi(now, was), 2) == 0 else 1; var ahead := 0.34 * sin(absf(_pose.v[Moves.LL if _foot < 0 else Moves.LR])) * size * (-1.0 if back else 1.0)
		if House.here(self): G.sfx.play("board%d" % (randi() % 3), position, (-13.0 if self is Player else -19.0) + (3.0 if run else 0.0), randf_range(0.90, 1.10)); return
		if G.world.on_water(position.x, position.z): G.season.paddle(self, run); return
		G.trails.boot(position + Basis(Vector3.UP, yaw) * Vector3((0.10 * _foot + 0.34 * sin(_pose.v[Moves.LLZ if _foot < 0 else Moves.LRZ]) * absf(way.x)) * size, 0, -ahead), G.yaw_of(vel) if sp > 0.5 and not back else yaw)
		G.sfx.play("step%d" % (randi() % 5), position, (-7.0 if self is Player else -14.0) + (2.0 if run else 0.0), randf_range(0.88, 1.12))
		if run: G.fx.kick(position + Vector3.UP * 0.05, -vel * 0.4, 3, 0.15)

## How much of what you are doing is a side step (x: -1 left, 1 right) or a step back (y: 0 or 1). Only while you look somewhere else than you go.
func _way(m: float) -> Vector3: # z: how far one whole stride goes that way
	var sp := vel.length(); if sp < 0.2 or mode != "free" or crouch or skating or is_nan(face): return Vector3.ZERO
	var l := Basis(Vector3.UP, -yaw) * vel / sp; var s := absf(l.x) * smoothstep(0.06, 0.28, absf(l.x)); var a: float = absf(l.z) / (m if l.z < 0.0 else Moves.kid.back.metres); var b: float = s / Moves.kid.side_r.metres
	return Vector3(signf(l.x) * b / maxf(a + b, 0.01), 1.0 if l.z > 0.12 else 0.0, 1.0 / maxf(a + b, 0.01))
## A layer's strength eases in and out over `secs`, so no pose ever snaps.
func _w(n: String, on: bool, secs: float, dt: float, out := -1.0) -> float:
	var x := move_toward(W.get(n, 0.0) as float, 1.0 if on else 0.0, dt / (secs if on or out < 0.0 else out)); W[n] = x; return x * x * (3.0 - 2.0 * x)
## Play a one-off move over whatever else is going on.
func act_out(n: String, only_when_free := false) -> void:
	if only_when_free and _shot != null: return
	if _shot != null: _from = _done.duplicate(); _seam = 1.0; _shot_k = 0.0      # cut from one to the next through the pose we are in
	_shot = Moves.kid[n]; _shot_t = 0.0; _shot_cut = false

## Turning on the spot: a boot that stands on the snow stays where it is while you turn, until it has to be put down anew. First one, then the other.
func _pivot(dt: float, k: float) -> void:
	if k < 0.9 or not grounded or mode != "free": _toe = [yaw, yaw]; _step = [1.0, 1.0]; _calm = 0.0; return
	var rate := absf(wrapf(yaw - _was_way, -PI, PI)) / maxf(dt, 0.001); _calm = _calm + dt if rate < 0.35 else 0.0; var lead := 0 if wrapf(yaw - _toe[0], -PI, PI) > 0.0 else 1
	for j in 2:
		var i := lead if j == 0 else 1 - lead; var d := wrapf(yaw - _toe[i], -PI, PI)
		if _step[i] >= 1.0 and (_step[1 - i] >= 1.0 or absf(d) > 1.25) and absf(d) > (0.60 if _calm < 0.18 else 0.10): _step[i] = 0.0; _was_toe[i] = _toe[i]
		if _step[i] < 1.0: _step[i] = minf(1.0, _step[i] + dt / 0.15); _toe[i] = lerp_angle(_was_toe[i], yaw + clampf(wrapf(yaw - _was_way, -PI, PI) / maxf(dt, 0.001) * 0.05, -0.35, 0.35), smoothstep(0.0, 1.0, _step[i])); d = wrapf(yaw - _toe[i], -PI, PI)
		var l: Node3D = [leg_l, leg_r][i]; if absf(d) < 0.001 and _step[i] >= 1.0: continue
		var r := Basis(Vector3.UP, -d); var y := l.position.y + sin(PI * _step[i]) * 0.055; l.position = r * Vector3(-0.098 if i == 0 else 0.098, 0, 0) + Vector3.UP * y; l.rotation.y = -d
var _was_way := 0.0

func _animate(dt: float) -> void:
	lift = G.damp(lift, G.world.lift(position) if grounded and mode not in ["sled", "ride", "sleigh", "pillion", "rest", "lift"] else 0.0, 16.0, dt)
	var C := Moves.kid; var p := _pose; var sp := Vector2(vel.x, vel.z).length() if mode not in ["sit", "ride", "sleigh", "pillion", "rest", "glide", "lift", "queue"] else 0.0; _clock += dt
	_gait = move_toward(_gait, smoothstep(0.12, 1.25, sp) if mode in ["free", "roll", "cook"] else 0.0, dt * 9.0); _fast = move_toward(_fast, smoothstep(3.7, 5.0, sp), dt * 6.0); var go := _gait; var fast := _fast; var u := fposmod(_phase, 1.0); var still := 1.0 - go
	# standing, walking and running share one stride, so feet never swap halfway
	p.mix(C.idle, _clock / C.idle.secs); p.mix(C.walk, u, go * (1.0 - fast)); if fast > 0.0: p.mix(C.run, u, go * fast)
	var way := _way(lerpf(C.walk.metres, C.run.metres, fast)); _aside = move_toward(_aside, way.x, dt * 9.0); _back = move_toward(_back, way.y, dt * 8.0)
	if _back > 0.0: p.mix(C.back, u, go * _back)
	if _aside != 0.0: p.mix(C.side_r if _aside > 0.0 else C.side_l, u, go * absf(_aside))
	var low := _w("crouch", crouch and mode in ["free", "hide"], 0.2, dt)
	if low > 0.0: p.mix(C.crouch, _clock / C.crouch.secs, low); p.mix(C.sneak, u, low * go)
	if crouch and not _was_low and go < 0.5 and mode == "free": act_out("duck")
	_was_low = crouch
	var gl := _w("skate", skating, 0.35, dt); if gl > 0.0: p.mix(C.skate, _glide, gl * smoothstep(0.4, 1.8, sp))
	var pu := _w("push", mode == "roll", 0.25, dt); if pu > 0.0: p.mix(C.push, u, pu)
	var si := _w("sit", mode in ["sit", "sleigh", "lift"], 0.35, dt); if si > 0.0: p.mix(C.sit, _clock / C.sit.secs, si)
	if mode != "sit" or self is Player and G.cat and (G.cat.act != "lap" or G.cat.pal != self): lap = 0
	if lap != 0: _lap_was = lap
	var lp := _w("lap", lap != 0, 0.7, dt, 0.3); if lp > 0.0: p.mix(C.lap if _lap_was > 0 else C.lap_r, _clock / C.lap.secs, lp)      # somebody is asleep on it
	var sl := _w("sled", mode == "sled", 0.3, dt)
	if sl > 0.0: p.mix(C.sled, _clock / C.sled.secs, sl); p.mix(C.sled_whee, _clock / C.sled_whee.secs, sl * _w("whee", mode == "sled" and vel.length() > 11.5, 0.45, dt, 0.7))
	var rd := _w("ride", mode in ["ride", "pillion"], 0.25, dt)
	if rd > 0.0 and is_instance_valid(mount): p.mix(C.ride, fposmod(mount._ph, 1.0), rd); p.mix(C.ride_low, fposmod(mount._ph, 1.0), rd * _w("gallop", mode in ["ride", "pillion"] and vel.length() > 6.0 and charge < 0.0, 0.5, dt, 0.4))
	var gd := _w("glide", mode == "glide", 0.22, dt); if gd > 0.0 and ride: ride.pose(p, gd, C, _clock)
	var pe := _w("peek", peeking, 0.5, dt); if pe > 0.0: p.mix(C.peek, _clock / C.peek.secs, pe)
	var seated := maxf(maxf(maxf(si, sl), rd), gd); var legs := still * (1.0 - seated)
	var hips := p.v[Moves.BY]      # an arm that is drawn back turns the coat, not the boots that walk under it
	# mittens at work
	if pack_t >= 0.0: _pack_u = clampf(pack_t / 0.5, 0.0, 1.0)
	var pk := _w("pack", pack_t >= 0.0, 0.07, dt, 0.16); if pk > 0.0: p.mix(C.pack, _pack_u, pk, Moves.HEAD); p.mix(C.pack, _pack_u, pk, Moves.ARMS); p.mix(C.pack, _pack_u, pk * (1.0 - rd), Moves.BODY); p.mix(C.pack, _pack_u, pk * legs, Moves.LEGS)
	var mg := _w("mug", mug > 0.0, 0.3, dt)
	if mg > 0.0:
		_sip = fposmod(_sip + dt, 4.2); if _sip < dt and mug > 1.0: G.sfx.play("sip", position, -8.0 if self is Player else -16.0)
		p.mix(C.hold, _clock / C.hold.secs, mg, Moves.ARMS); p.mix(C.hold, _clock / C.hold.secs, mg * 0.6, Moves.HEAD)
		var k := mg * smoothstep(0.0, 0.12, _sip) * smoothstep(C.sip.secs, C.sip.secs - 0.2, _sip); p.mix(C.sip, _sip / C.sip.secs, k, Moves.ARMS); p.mix(C.sip, _sip / C.sip.secs, k, Moves.HEAD); p.mix(C.sip, _sip / C.sip.secs, k * 0.7 * (1.0 - seated), Moves.BODY)
	if mg > 0.0 and lp > 0.0: p.v[Moves.AL] += 0.30 * mg * lp; p.v[Moves.AR] += 0.30 * mg * lp      # the mug goes over the cat
	if charge >= 0.0: _wind_u = charge
	var wi := _w("wind", charge >= 0.0, 0.16, dt, 0.06)
	if wi > 0.0:
		var hold := _w("aim", charge >= 1.0, 0.12, dt)
		for q: Array in [[Moves.BODY, wi * (1.0 - 0.75 * low)], [Moves.HEAD, wi], [Moves.ARMS, wi], [Moves.LEGS, wi * legs * (1.0 - low)]]: p.mix(C.windup, _wind_u, q[1], q[0]); if hold > 0.0: p.mix(C.aim, _clock / C.aim.secs, q[1] * hold, q[0])
	# friendly noise
	var wv := _w("wave", wave > 0.0 and charge < 0.0, 0.18, dt); if wv > 0.0: var q: float = _clock / C.wave.secs; p.mix(C.wave, q, wv, Moves.ARM_R); p.mix(C.wave, q, wv * 0.8, Moves.HEAD); p.mix(C.wave, q, wv * legs, Moves.BODY)
	var la := _w("laugh", giggle > 0.0, 0.2, dt); if la > 0.0: var q: float = _clock / C.laugh.secs; p.mix(C.laugh, q, la, Moves.ARMS); p.mix(C.laugh, q, la, Moves.HEAD); p.mix(C.laugh, q, la * (1.0 - seated), Moves.BODY); p.mix(C.laugh, q, la * legs, Moves.LEGS)
	var ch := _w("cheer", cheer > 0.0 and plop <= 0.0, 0.15, dt); if ch > 0.0: var q: float = _clock / C.cheer.secs; p.mix(C.cheer, q, ch, Moves.ARMS); p.mix(C.cheer, q, ch, Moves.HEAD); p.mix(C.cheer, q, ch * (1.0 - seated), Moves.BODY); p.mix(C.cheer, q, ch * legs, Moves.LEGS)
	# off the ground
	if grounded: _jump_u = 0.0
	else:
		var up := _jump_u <= 0.0; _jump_u = minf(1.0, (_jump_u if _jump_u > 0.0 or vy > 2.0 else 0.5) + dt / 0.72)
		_jump_off = (_jump_at - _jump_u if W.get("jump", 0.0) > 0.0 else 0.0) if up else move_toward(_jump_off, 0.0, dt / 0.16)      # off again before the last landing is over: hurry back to the start of the move, never jump there
	var busy := maxf(maxf(wi, pk), maxf(wv, mg)); var ju := _w("jump", not grounded and mode == "free", 0.10, dt, 0.08); if ju > 0.0: if not grounded: _jump_at = clampf(_jump_u + _jump_off, 0.0, 1.0)
	if ju > 0.0: p.mix(C.jump, _jump_at, ju * (1.0 - 0.85 * busy), Moves.ARMS); p.mix(C.jump, _jump_at, ju, Moves.BODY); p.mix(C.jump, _jump_at, ju, Moves.LEGS); p.mix(C.jump, _jump_at, ju * (1.0 - wi), Moves.HEAD)
	# the snap of a throw starts at full strength: the ball has already gone
	if _throw < C.throw.secs:
		var k := smoothstep(C.throw.secs, C.throw.secs - 0.17, _throw); _throw += dt; var q: float = _throw / C.throw.secs
		p.mix(C.throw, q, k, Moves.ARMS); p.mix(C.throw, q, k * (1.0 - 0.6 * low), Moves.BODY); p.mix(C.throw, q, k, Moves.HEAD); p.mix(C.throw, q, k * legs * (1.0 - low) * (1.0 - ju), Moves.LEGS)
	# one-offs: landing, ducking, a snowball to the hat, a look around
	if _shot == null and mode == "free" and go < 0.02 and low <= 0.0 and mg + wv + ch + pk + wi + la <= 0.0 and not in_fight:
		_fidget -= dt; if _fidget < 0.0: _fidget = randf_range(6.0, 15.0); act_out(["idle_cold", "idle_look", "idle_kick"][randi() % 3])
	elif _shot != null and (_shot.name.begins_with("idle_") or _shot.name.begins_with("reach") or _shot.name.begins_with("tell")) and (go > 0.05 or low + mg + wv + ch + pk + wi + la > 0.05): _shot_cut = true
	if _shot != null:
		_shot_t += dt; _shot_k = move_toward(_shot_k, 0.0 if _shot_cut else 1.0, dt / (0.07 if not _shot.name.begins_with("idle_") else 0.18)); var k := _shot_k * smoothstep(_shot.secs, _shot.secs - minf(0.12, _shot.secs * 0.35), _shot_t); var q := _shot_t / _shot.secs
		var top := k * (1.0 - 0.9 * busy) if _shot.name in ["land", "duck", "point"] else k
		p.mix(_shot, q, k * (1.0 - seated), Moves.BODY); p.mix(_shot, q, top, Moves.HEAD); p.mix(_shot, q, top, Moves.ARMS); p.mix(_shot, q, k * legs, Moves.LEGS)
		if _shot_t >= _shot.secs or (_shot_cut and _shot_k <= 0.0): _shot = null; _shot_k = 0.0; _shot_cut = false
	if plop > 0.0 and W.get("plop", 0.0) <= 0.0: _fall = _hurt      # one fall, one way, whatever hits you while you are down
	var pl := _w("plop", plop > 0.0, 0.08, dt, 0.10); if pl > 0.0: p.mix(C["plop" + _fall], 1.0 - plop / 1.15, pl)
	if _seam > 0.0: _seam = maxf(0.0, _seam - dt / 0.1); for i in Moves.KID: p.v[i] = lerpf(p.v[i], _from[i], _seam * _seam)
	# looking at someone, and the way a bundled-up body trails behind its own speed: one loose spring for each
	var want := Vector2.ZERO
	if look_at_p != Vector3.INF and mode != "angel": var d := look_at_p - position; want = Vector2(clampf((d.y - 1.0 * size) / maxf(1.0, G.flat(d).length()), -0.5, 0.6), clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -1.1, 1.1))
	_look = _look.lerp(want, 1.0 - exp(-9.0 * dt))
	var here := Basis(Vector3.UP, -yaw) * vel; var pull := (here - _was_v) / maxf(dt, 0.001) * go; _was_v = here; var turn := wrapf(yaw - _was_yaw, -PI, PI) / maxf(dt, 0.001); _was_yaw = yaw
	var aim := Vector2(clampf(pull.z * 0.010, -0.16, 0.16), clampf(turn * 0.022 * sp / 4.0, -0.16, 0.16)); _swayv += ((aim - _sway) * 150.0 - _swayv * 15.0) * dt; _sway += _swayv * dt
	var v := p.v
	# springs: squash and wobble
	_sqv += (-_squash * 190.0 - _sqv * 13.0) * dt; _squash = clampf(_squash + _sqv * dt, -0.35, 0.35)
	_wobv += (-_wob * 120.0 - _wobv * 7.0) * dt; _wob += _wobv * dt
	var sq := clampf(_squash + v[Moves.SQ], -0.4, 0.4); body.scale = Vector3(1.0 - sq * 0.5, 1.0 + sq, 1.0 - sq * 0.5) * size
	var flat := _w("angel", mode in ["angel", "rest"], 0.28 if mode != "rest" else 0.5, dt); var arms := _w("flap", mode == "angel", 0.28, dt)
	if arms > 0.0: p.mix(C.angel, _clock / C.angel.secs, arms, Moves.ARMS); p.mix(C.angel, _clock / C.angel.secs, arms, Moves.LEGS); p.mix(C.angel, _clock / C.angel.secs, arms, Moves.HEAD)
	var stand := 1.0 - flat
	body.rotation = Vector3(lerpf(v[Moves.BX] + _wob * 0.22 + _sway.x, PI / 2, flat), yaw + v[Moves.BY] * stand, (v[Moves.BZ] + _wob * 0.3 + _sway.y + tip) * stand)
	body.position = Vector3(0, lerpf(v[Moves.Y] * size, 0.16, flat) + lift, 0) + Basis(Vector3.UP, yaw) * Vector3(v[Moves.X] * stand, 0, lerpf(v[Moves.Z], -0.55, flat)) * size
	var eye := _w("lens", self is Player and (self as Player).lens_up, 0.15, dt)
	if eye > 0.0: # both hands on the camera, in front of your face or in front of your belly
		var h: Array = (self as Player).lens_arms; if h.size() < 6: h = [h[0], h[1], h[2], h[0], -h[1], -h[2]]      # with a rod, each hand has its own work
		for q: Array in [[Moves.AL, h[0]], [Moves.AR, h[3]], [Moves.ALZ, h[1]], [Moves.ARZ, h[4]], [Moves.ALY, h[2]], [Moves.ARY, h[5]]]: v[q[0]] = lerpf(v[q[0]], q[1], eye)
	arm_l.rotation = Vector3(v[Moves.AL], v[Moves.ALY], v[Moves.ALZ]); arm_r.rotation = Vector3(v[Moves.AR], v[Moves.ARY], v[Moves.ARZ]); arm_l.scale.y = 1.0 + v[Moves.ALS]; arm_r.scale.y = 1.0 + v[Moves.ARS]
	if not grips.is_empty(): Cook.reach(self)
	leg_l.position.x = -0.098; leg_r.position.x = 0.098; leg_l.position.z = 0.0; leg_r.position.z = 0.0
	leg_l.rotation = Vector3(v[Moves.LL], 0, v[Moves.LLZ]); leg_r.rotation = Vector3(v[Moves.LR], 0, v[Moves.LRZ]); leg_l.position.y = 0.34 + v[Moves.LLY]; leg_r.position.y = 0.34 + v[Moves.LRY]
	if go > 0.0 and absf(hips - v[Moves.BY]) > 0.01: var q := (hips - v[Moves.BY]) * go * stand; for l: Node3D in [leg_l, leg_r]: l.position = Basis(Vector3.UP, q) * l.position; l.rotation.y += q
	_pivot(dt, stand * (1.0 - go) * (1.0 - seated) * (1.0 - pl) * (1.0 - ju))
	head.rotation = Vector3(v[Moves.HX] + _look.x - _sway.x * 0.6, clampf(v[Moves.HY] + _look.y, -1.2, 1.2), v[Moves.HZ] - _wob * 0.25 - _sway.y * 0.6); head.position.y = 0.99 + v[Moves.HYO]
	_was_way = yaw
	_done = v.duplicate()      # the last whole pose: act_out may be called halfway through mixing the next one
	# whatever else is going on, somebody who walks stands on the snow (a run may leave it)
	var plant := go * (1.0 - fast) * (1.0 - pl) * stand * (1.0 - ju)
	if plant > 0.0 and grounded:
		var low_y := INF
		for l: Node3D in [leg_l, leg_r]:
			var x := body.transform * l.transform; for s: Vector3 in SOLE: low_y = minf(low_y, (x * s).y)
		body.position.y -= maxf(0.0, low_y - lift) * plant
	# scarf tail lags behind
	var lag := Vector2(clampf(sp * 0.22 + maxf(0.0, -vy) * 0.1, 0.0, 1.35), sin(_t * 5.0 + sp) * 0.05 * (1.0 + sp))
	_tail = _tail.lerp(lag, 1.0 - exp(-7.0 * dt))
	tail1.rotation = Vector3(-_tail.x - 0.12, 0, _tail.y); tail2.rotation = Vector3(-_tail.x * 0.35 + sin(_t * 6.0) * 0.06 * (1 + sp * 0.5), 0, _tail.y * 1.5)
	# eyes
	_blink -= dt
	if _blink < 0.0: _blink = randf_range(1.6, 4.5)
	var shut := _blink < 0.11 or stun > 0.0 or plop > 0.3 or mode == "angel" or mode == "rest" and self is Player and (self as Player).cozy > 7.0 or giggle > 0.0 or (mug > 0.0 and _sip > 0.4 and _sip < 1.5)
	eyes.scale.y = G.damp(eyes.scale.y, 0.16 if shut else 1.0, 34.0, dt); mien.step(dt)
	if cap.visible:
		_capv -= dt * 0.28; cap.scale = Vector3.ONE * clampf(_capv * 1.6, 0.01, 1.0)
		if _capv <= 0.0: cap.visible = false
	ball_mi.visible = (charge >= 0.0 or pack_t > 0.12) and ammo + int(pack_t > 0.0) > 0 and mug <= 0.0
	ball_mi.scale = Vector3.ONE * (clampf(pack_t * 2.0, 0.2, 1.0) if pack_t >= 0.0 else 1.0 + maxf(charge, 0.0) * 0.25)
	mug_mi.visible = mug > 0.0
	if ring.visible: ring.position = Vector3(0, 0.06 + lift, 0); Badge.keep(self)
	_breath -= dt
	if _breath < 0.0:
		_breath = randf_range(2.2, 3.4) / (1.0 + sp * 0.35)
		if G.cam and G.eye_far(position) < 16.0 and G.season.breath(self) and mode != "angel" and not House.here(self):
			var m := head.global_position + Basis(Vector3.UP, yaw + _look.y) * Vector3(0, -0.06, -0.3)
			var tint := G.goods.breath_of(self); var thick := 0.34 if tint == Color.WHITE else 0.75
			for i in 2: G.fx.emit(Fx.SMOKE, m, Basis(Vector3.UP, yaw + _look.y) * Vector3(0, 0.12, -0.45) + vel * 0.6, 1.1, 0.10, -0.1, 1.5, 0.28, Color(tint, thick))
	if warm > 0.0 and randf() < dt * 1.6: G.fx.emit(Fx.SPARK, chest() + Fx.rnd(0.35), Vector3(0, 0.5, 0), 0.9, 0.06, 0.0, 0.5, 0.0, Color(1, 0.72, 0.35))
	if mug > 0.0 and randf() < dt * 5.0: G.fx.emit(Fx.SMOKE, mug_mi.global_position + Vector3.UP * 0.1, Vector3(0, 0.4, 0), 1.2, 0.07, -0.05, 0.6, 0.16, Color(1, 1, 1, 0.4))
