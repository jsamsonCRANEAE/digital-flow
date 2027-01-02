class_name Animal
extends Node3D
## What everybody who lives by the sea has in common: a place of its own, eyes that find you, a back that can be stroked, and a body that hangs on springs.
## House rules: nobody is ever caught, hurt or hungry. Whoever is frightened only goes for a swim, or for a little flight, and comes back.
## It only lives while somebody is near enough to see it (SeaLife asks). What it does and how it looks: seal.gd, otter.gd, shorebird.gd, crab.gd, swimmer.gd

var kind := "animal"; var called := "an animal"; var life: SeaLife
var sees := 48.0                 # from so many metres on nobody can make it out: it is not drawn, and does nothing
var tall := 0.5; var mid := 0.25 # for photographs: how large it is, and how high its middle
var room := 0.35                 # nobody else of its kind comes nearer than this to its middle
var near := 1.5                  # how close you have to be to stroke it
var act := "rest"; var t := 0.0; var yaw := 0.0; var vel := Vector3.ZERO; var pet := 0.0; var pal: Player; var high := 0.0      # high: how far above the ground, or above the water
var body := Node3D.new(); var head: Node3D; var eyes: Node3D
var _t := randf() * 50.0; var _wink := randf() * 4.0; var _said := 0.0; var _look := Vector2.ZERO
var Q := PackedFloat32Array(); var V := PackedFloat32Array()      # every joint: how far it is bent, and how fast it is bending

func make(l: SeaLife, _spot: Dictionary) -> Animal: life = l; add_child(body); return self
func step(_dt: float) -> void: pass
## Somebody has come back after a while: it is where it belongs.
func wake() -> void: pass
## What you did just now ("wave", "hop", "lie"), seen from where it is.
func saw(_p: Player, _what: String) -> void: pass
func can_pet(_p: Player) -> bool: return false
func in_water() -> bool: return false
## Words for the photographer's list (Errands): air, run, and what else it is up to.
func doing() -> Array: return []

# ---------------------------------------------------------------- hands
func offer(p: Player) -> Array: return ["interact", "Pet %s" % called.replace("a ", "the ").replace("an ", "the "), do_pet] if pet <= 0.0 and can_pet(p) else []
func do_pet() -> void:
	var p := G.player; pal = p; pet = 2.6; p.pack_t = -1.0; G.fx.hearts(position + Vector3.UP * (tall * 0.8 + high), 5); voice(-3.0); G.days.tally("petted")
	if p.mode == "free": p.act_out("reach" if position.y + high - p.position.y < 0.5 else "reach_up")
	life.told(self, p)
## The sound it makes: its own if there is one, or the nearest thing in the box.
func voice(_db := -6.0) -> void: pass
func say(own: String, instead: String, db := -6.0, pitch := 1.0, rest := 1.2) -> void:
	if _said > 0.0: return
	_said = rest; var has: bool = G.sfx.bank.has(own) or G.sfx.bank.has(own + "0"); G.sfx.play((own if G.sfx.bank.has(own) else own + "0") if has else instead, position + Vector3.UP * high, db, randf_range(0.94, 1.06) * (1.0 if has else pitch))

# ---------------------------------------------------------------- bodies
## One mesh for all that look alike, made once, on a spare core.
static var shapes := {}; static var asked := {}; static var waiting: Array = []; static var _fur: ShaderMaterial
static func fur() -> ShaderMaterial:
	if _fur == null: _fur = G.lined(1.0)
	return _fur
static func part(on: Node3D, key: String, v: float, form: Callable, shadow := true) -> MeshInstance3D:
	var m: MeshInstance3D
	if shapes.has(key) or asked.has(key): m = MeshInstance3D.new(); m.layers = 3 if shadow else 1; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if shapes.has(key): m.mesh = shapes[key]
	elif asked.has(key): waiting.append([m, key])
	else: m = (form.call() as MK).cubes(v, fur(), shadow, shadow and v > 0.0135); asked[key] = m      # eyes, whiskers and crabs get no ink line: they would be nothing but line
	on.add_child(m); return m
## The cubes are there: everybody gets theirs.
static func handed_out() -> void:
	for k: String in asked: if is_instance_valid(asked[k]) and (asked[k] as MeshInstance3D).mesh: shapes[k] = (asked[k] as MeshInstance3D).mesh
	asked.clear()
	for q: Array in waiting: if is_instance_valid(q[0]) and shapes.has(q[1]): (q[0] as MeshInstance3D).mesh = shapes[q[1]]
	waiting.clear()
## Freckles: single cubes on a round shape (its middle and its half widths) that change colour and nothing else. Only on the upper side.
static func freckles(m: MK, at: Vector3, r: Vector3, v: float, n: int, seed_: int, c: Color) -> void:
	for i in n:
		var a := fmod((i + seed_) * 2.39996, TAU); var u := 0.05 + 0.9 * fmod((i * 7 + seed_) * 0.618, 1.0)
		for k in 1 + (i * 5 + seed_) % 4: var b := a + 0.16 * (k % 2); var w := clampf(u - 0.13 * (k / 2), 0.0, 1.0); var d := Vector3(cos(b) * sqrt(1.0 - w * w), w, sin(b) * sqrt(1.0 - w * w)); m.dot(Vector3i(((at + d * (r - Vector3.ONE * v * 0.45)) / v).floor()), v, c)
## Everybody has gone home: nobody needs to remember what they look like.
static func forget() -> void: shapes.clear(); asked.clear(); waiting.clear(); _fur = null
static func joint(on: Node3D, at: Vector3) -> Node3D: var n := Node3D.new(); n.position = at; on.add_child(n); return n

# ---------------------------------------------------------------- springs
## Everything that bends arrives a little late, goes a little too far, and settles: that is what weight looks like. `to`: where each joint wants to be,
## `quick`: how fast it follows (turns a second), `loose`: 1 stops dead, 0.3 wobbles for a while.
func bend(to: PackedFloat32Array, quick: PackedFloat32Array, loose: float, dt: float) -> void:
	if Q.size() != to.size(): Q = to.duplicate(); V.resize(to.size()); V.fill(0.0)
	for i in to.size():
		var w := quick[i] * TAU * dt; V[i] = (V[i] + (to[i] - Q[i]) * w * w / dt) / (1.0 + 2.0 * loose * w + w * w); Q[i] += V[i] * dt      # reckoned backwards: a long step makes it stiff, never wild
## How far to turn the head to look at somebody, left and up, as far as a neck goes.
func look_at_(p: Vector3, most := 1.1) -> Vector2:
	var d := p - position - Vector3.UP * (mid + high); var side := wrapf(G.yaw_of(d) - yaw, -PI, PI); if absf(side) > most * 2.0: return Vector2(signf(side) * most, 0.0)
	return Vector2(clampf(side, -most, most), clampf(atan2(d.y, maxf(G.flat(d).length(), 0.3)), -0.5, 0.8))
func face_of(p: Player) -> Vector3: return p.position + Vector3.UP * p.height_now() * 0.85
func blink(shut: float, dt: float) -> void:
	_wink -= dt; if _wink < -0.12: _wink = randf_range(2.0, 6.0)
	eyes.scale.y = G.damp(eyes.scale.y, minf(1.0 - shut * 0.9, 0.1 if _wink < 0.0 else 1.0), 26.0, dt)
## Every step, before anything else.
func tick(dt: float) -> void: _t += dt; t -= dt; pet = maxf(0.0, pet - dt); _said = maxf(0.0, _said - dt)
func turn_to(y: float, k: float, dt: float) -> void: yaw = G.damp_ang(yaw, y, k, dt)
## How steep the ground is along the way it faces.
func slope() -> float: var f := G.fwd(yaw) * 0.35; return atan2(G.world.ground(position.x + f.x, position.z + f.z) - G.world.ground(position.x - f.x, position.z - f.z), 0.7)
