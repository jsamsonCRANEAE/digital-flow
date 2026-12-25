class_name Group
extends Node
## The picture at the end of a match: a moment after the last bonk everybody stands round you, the camera has come to the front, and the prizes hang
## beside it instead of over their heads. Only when you play alone (a shared screen has no room for it) and only where there is space for all of them.

const PLACES := [Vector2(-0.80, 0.40), Vector2(0.80, 0.40), Vector2(-1.42, 0.12), Vector2(1.42, 0.12), Vector2(-0.40, 1.15), Vector2(0.45, 1.20), Vector2(-1.25, 1.20), Vector2(1.30, 1.15)]      # beside you and behind you, seen from the camera
const WAIT := 1.0                # the last bonk has a moment of its own
var t := 0.0; static var last := 0      # how many stood in the last picture, for the tests

static func take() -> void: last = 0; if not G.split.on and not G.party.together(): G.main.add_child(Group.new())
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE
func _physics_process(dt: float) -> void:
	t += dt; var p := G.player; if G.fight.state != "end" or p.wish.length() > 0.3 or p.mode != "free": queue_free(); return
	if t < WAIT: return
	_snap(p); queue_free()

func _snap(p: Player) -> void:
	var all: Array[Kid] = []; for k: Kid in G.fight.warm_team + G.fight.cool_team + ([G.fight.fan] if G.fight.fan else []): if k != p: all.append(k)
	all.sort_custom(func(a: Kid, b: Kid) -> bool: return a.team == p.team and b.team != p.team); var best := NAN; var most := all.size() - 1
	for i in 12: # the way you are facing first, then further and further round
		var y := p.yaw + PI + (i + 1) / 2 * (1 if i % 2 else -1) * TAU / 12.0; if not p.clear_view(y, -0.10): continue
		var room := range(all.size()).filter(func(j: int) -> bool: return _free(p, _at(p, y, j))).size(); if room > most: most = room; best = y; if room == all.size(): break
	if is_nan(best): return
	for i in all.size():
		var n := all[i] as Npc; var q := _at(p, best, i); if n == null: continue
		n.position = q; n.goal = q; n.vel = Vector3.ZERO; n.plop = 0.0; n.stun = 0.0; n.crouch = false; n.charge = -1.0; n.yaw = best + PI - 0.20 + (q - p.position).dot(Basis(Vector3.UP, best).x) * -0.16; n.reset_physics_interpolation(); last += 1
	p.yaw = best + PI - 0.22; p.vel = Vector3.ZERO
	if G.cfg.calm: p.cam_yaw = best; p.cam_pitch = -0.10
	else: p.look_in(best, -0.10, 2.0, 5.0)
	G.sfx.ui("point", -4.0, 0.7)
func _at(p: Player, y: float, i: int) -> Vector3: var b := Basis(Vector3.UP, y); var o: Vector2 = PLACES[i]; var q := p.position + b.x * o.x - b.z * o.y; return G.world.at(q.x, q.z)
func _free(p: Player, q: Vector3) -> bool: return G.world.push_out(q, 0.27).distance_to(q) < 0.05 and not G.world.blocked(q + Vector3.UP * 0.9, p.position + Vector3.UP * 0.9)
