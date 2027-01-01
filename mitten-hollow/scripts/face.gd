class_name Face
extends RefCounted
## What a face does: a mouth in five shapes and two brows, a handful of cubes each. They are modelled once and shared by everybody.
## Kid.dress puts one on, Kid._animate keeps it going, and whoever says something (UI.say) moves their mouth for as long as it takes.

enum { SMILE, OPEN, OH, FLAT, OOF }
const LIP := Color("8a3a38", 0.0); const DARK := Color("5b2230", 0.0); const TONGUE := Color("e27a80", 0.0)      # alpha 0 = keep the ink off
## Cubes of each mouth: [x, y, colour]. The middle of the face lies between -1 and 0.
const SHAPES := [
	[[-3, -4, 0], [2, -4, 0], [-2, -5, 0], [-1, -5, 0], [0, -5, 0], [1, -5, 0]],
	[[-3, -4, 0], [-2, -4, 1], [-1, -4, 1], [0, -4, 1], [1, -4, 1], [2, -4, 0], [-2, -5, 1], [-1, -5, 2], [0, -5, 2], [1, -5, 1], [-1, -6, 0], [0, -6, 0]],
	[[-1, -4, 1], [0, -4, 1], [-1, -5, 1], [0, -5, 1], [-2, -4, 0], [-2, -5, 0], [1, -4, 0], [1, -5, 0]],
	[[-2, -5, 0], [-1, -5, 0], [0, -5, 0], [1, -5, 0]],
	[[-3, -5, 0], [2, -5, 0], [-2, -4, 0], [-1, -4, 1], [0, -4, 1], [1, -4, 0], [-1, -5, 1], [0, -5, 1]]]
static var _mouths: Array[ArrayMesh] = []; static var _brows := {}; static var _mat: ShaderMaterial

var k: Kid; var mouth: MeshInstance3D; var brows: Array[MeshInstance3D] = []; var shape := SMILE
var talk := 0.0; var _beat := 0.0; var _asks := false; var _lift := 0.0; var _tilt := 0.0; var _home := 0.0

func _init(kid: Kid) -> void:
	k = kid; if _mat == null: _mat = G.lined(0.9)
	if _mouths.is_empty(): for s: Array in SHAPES: _mouths.append(_mesh(s.map(func(q: Array) -> Array: return [Vector3i(q[0], q[1], k._surf(q[0], q[1], 0.232) - 1), [LIP, DARK, TONGUE][q[2]]])))
	mouth = _put(_mouths[SMILE], Vector3(0, 0, 0.80 * Kid.VX)); var hair: Color = Color((k.look.hair as Color).darkened(0.28), 0.0)
	if not _brows.has(hair): _brows[hair] = _mesh([[Vector3i(-2, 0, 0), hair], [Vector3i(-1, 0, 0), hair], [Vector3i(0, 0, 0), hair], [Vector3i(1, 0, 0), hair]])
	_home = 2.35 * Kid.VX
	for s: float in [-1.0, 1.0]: brows.append(_put(_brows[hair], Vector3(s * 4.1 * Kid.VX, _home, (k._surf(3, 2, 0.232) + 0.1) * Kid.VX))); brows[-1].scale = Vector3(0.75, 0.7, 1.0)
static func _mesh(a: Array) -> ArrayMesh:
	var m := MK.new().of(MK.SKIN); for q: Array in a: m.dot(q[0], Kid.VX, q[1])
	return Vox.build(Vox.outward(Vox.new().sample(m, Kid.VX).arrays(Kid.VX), false), _mat)
func _put(m: ArrayMesh, at: Vector3) -> MeshInstance3D: var i := MeshInstance3D.new(); i.mesh = m; i.position = at; i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; k.head.add_child(i); return i

## A line on its way out: the mouth moves for about as long as it takes to say it, however long it stays to be read.
func speak(t: String) -> void: talk = clampf(t.length() * 0.055, 0.4, 3.4); _asks = t.ends_with("?"); _beat = 0.0

func step(dt: float) -> void:
	var s := SMILE; var lift := 0.0; var tilt := 0.0; talk = maxf(0.0, talk - dt); _beat -= dt
	if k.stun > 0.0 or k.plop > 0.0: s = OOF; lift = 0.35; tilt = 0.30
	elif talk > 0.0: # one shape a syllable, and never the same twice
		s = shape; if _beat <= 0.0: _beat = randf_range(0.085, 0.135); s = [OPEN, OH, FLAT, OPEN].filter(func(q: int) -> bool: return q != shape).pick_random()
		lift = 0.30 if _asks else 0.12 * sin(talk * 5.0); tilt = 0.12 if _asks else 0.0
	elif k.giggle > 0.0 or k.cheer > 0.0 or k.mode in ["sled", "glide"] and k.vel.length() > 9.0: s = OPEN; lift = 0.3
	elif k.mug > 0.0 and k._sip > 0.4 and k._sip < 1.5 or k.pack_t >= 0.0: s = OH if k.mug > 0.0 else FLAT
	elif k.in_fight and k.charge >= 0.0: s = FLAT; lift = -0.30; tilt = -0.30
	if s != shape: shape = s; mouth.mesh = _mouths[s]
	_lift = G.damp(_lift, lift, 16.0, dt); _tilt = G.damp(_tilt, tilt, 16.0, dt)
	for i in 2: brows[i].position.y = _home + _lift * Kid.VX; brows[i].rotation.z = _tilt * (1.0 if i == 0 else -1.0)
