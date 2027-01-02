class_name Swimmer
extends Animal
## Long ones that swim: every part of the body passes where the nose has passed, as a train follows its engine. That alone bends it over a leap or a wave.

var line := PackedVector3Array(); var parts: Array = []; var bank := 0.0      # where the nose was, newest first, GRAIN metres apart | [part, how far behind the nose] | rolled over
const GRAIN := 0.10; const LONG := 48
func in_water() -> bool: return true
## Start afresh: lying straight behind the nose.
func lay(nose: Vector3, dir: Vector3) -> void:
	position = nose; line.resize(LONG); for i in LONG: line[i] = nose - dir * GRAIN * i
func swim_to(nose: Vector3) -> void:
	if line.is_empty(): lay(nose, G.fwd(yaw))
	var n := 0; while line[0].distance_to(nose) >= GRAIN and n < 12: # a step may be longer than the grain
		n += 1; var q := line[0] + (nose - line[0]).normalized() * GRAIN; line.insert(0, q); line.resize(LONG)
	position = nose
func behind(d: float) -> Vector3: var f := maxf(0.0, d - line[0].distance_to(position)) / GRAIN; var i := mini(int(f), LONG - 2); return line[i].lerp(line[i + 1], minf(f - i, 1.0)) if d > 0.001 else position
## A part that looks along the line, upright as far as that goes.
func set_part(n: Node3D, at: Vector3, f: Vector3, roll: float, twist := 0.0) -> void:
	var x := Basis(Vector3.UP, yaw + twist).x; x = (x - f * x.dot(f)).normalized(); n.basis = Basis(x, x.cross(f), -f) * Basis(Vector3.BACK, roll); n.position = at - position
