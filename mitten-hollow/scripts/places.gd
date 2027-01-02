class_name Places
extends Node
## Where else you can be. The hollow is always there; of the others there is one at a time, built while somebody is on the way and put away a minute after
## the last one has left. Everybody on the sofa can be somewhere else: some at home, some in the one other place.

const FAR := 1000.0              # from here on south, nothing belongs to the hollow
const AT := Vector3(0, 0, 2048)
const LATER := 60.0
var away: Place; var maps := {"harbour": Harbour}; var been := {}; var _empty := 0.0; var _env: Environment; var _seen := {}; var _share := 0.0

func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE
static func out(z: float) -> bool: return z > FAR
static func there(k: Node3D) -> bool: return k.position.z > FAR
## Can these two see, hear and reach each other? In the same place, and on the same side of the door.
static func same(a: Node3D, b: Node3D) -> bool: return there(a) == there(b) and House.room(a) == House.room(b)
func at(z: float) -> Place: return away if z > FAR else null

## Somebody is on the way. Builds it if it is not there yet. Says no if the other place is a different one, and somebody is still in it.
func call_for(id: String) -> bool:
	if away and away.id == id: _empty = 0.0; return true
	if not maps.has(id) or away and anybody(): return false
	_put_away(); away = Place.make(id, maps[id], AT); add_child(away); away.build(); _empty = 0.0; return true
func ready_(id: String) -> bool: return away != null and away.id == id and away.whole
func anybody() -> bool: return G.players.any(func(p: Player) -> bool: return there(p))
func _put_away() -> void:
	if away == null: return
	G.rays.place(null, {}); remove_child(away); away.queue_free(); away = null; _seen.clear()
## Into it, at one of its spots: [where, which way you look]. Out of it: wherever the caller puts you.
func arrive(p: Player, spot: Array) -> void:
	p.mode = "free"; p.vel = Vector3.ZERO; p.vy = 0.0; p.grounded = true; p.crouch = false; var a: Vector3 = spot[0]; var q := away.push_out(away.O + a + Basis(Vector3.UP, spot[1]) * Vector3([0.0, 0.8, -0.8, 1.6][p.seat], 0, 0), 0.27)
	p.position = Vector3(q.x, away.ground(q.x, q.z), q.z); p.yaw = spot[1]; p.cam_yaw = spot[1]; p.cam_pitch = -0.10; p.reset_physics_interpolation(); been[away.id] = true

func _process(dt: float) -> void:
	if away == null: return
	_empty = 0.0 if anybody() else _empty + dt; if _empty > LATER: _put_away(); return
	# every eye out there gets the air of the place
	if _env == null: _env = G.world.env.duplicate()
	_share -= dt; if _share < 0.0:
		_share = 0.25; for k: String in Peak.SAME: _env.set(k, G.world.env.get(k))
		_env.fog_depth_begin = 60.0; _env.fog_depth_end = 520.0; if away._can("air"): away.map.air(away, _env)
	for p in G.players:
		if not is_instance_valid(p.cam): continue
		var o := p.cam.global_position.z > FAR; if _seen.get(p.cam) != o: _seen[p.cam] = o; p.cam.environment = _env if o else null; p.cam.far = 900.0 if o else 420.0
func step(dt: float) -> void:
	if away == null: return
	if away.whole and away._can("tick"): away.map.tick(away, dt)
	for q: Node3D in [G.dog] + G.pets.all: # whoever keeps to you comes along, and back again
		var p: Variant = q.get("pal"); if q.get("home") or not is_instance_valid(p) or there(p) == there(q) or (p as Player).mode != "free": continue
		var at_ := G.world.push_out((p as Player).position + Basis(Vector3.UP, (p as Player).yaw) * Vector3(randf_range(-0.9, 0.9), 0, randf_range(0.5, 1.1)), 0.2); q.set("vel", Vector3.ZERO); q.position = Vector3(at_.x, G.world.ground(at_.x, at_.z), at_.z); q.reset_physics_interpolation()
## Nobody is in the hollow, and nothing is going on there that needs anybody.
func deserted() -> bool: return away != null and G.main.state == "play" and G.fight.state == "off" and G.visit.act == "" and G.players.all(there)
func offer(p: Player) -> Array: return away.map.offer(away, p) if away and away.whole and there(p) and away._can("offer") else []
## Everybody home: the title page, a night's sleep, starting over.
func home() -> void:
	for p in G.players: if there(p): p.mode = "free"; p.position = G.world.at(G.days.step_out().x + p.seat * 0.8, G.days.step_out().z + 0.6); p.reset_physics_interpolation()
func dump() -> Dictionary: return {"been": been.duplicate(), "sea": SeaLife.dump()}
func restore(d: Dictionary) -> void: been = (d.get("been", {}) as Dictionary).duplicate(); SeaLife.restore(d.get("sea", {}))
func _exit_tree() -> void: _put_away()
