class_name Turning
extends Node3D
## The small turning of the season, from the morning after the evening with everybody: snowdrops, and a blue mitten on your gatepost.
## House rules: the snow stays, nothing is taken away, and the mitten waits for whoever has not got one yet.

const BLUE := Color("4a6fb5"); const TOP := 1.045
const POST := Vector3(-1.95, 0, 6.0)        # by your door, across from the mailbox
## Where they come up, one after the other: x, z, how many. The first ones by the doors. art: more places are welcome, at the end of the list.
const SPOTS := [[14.6, 15.6, 7], [-1.4, 14.0, 6], [-14.2, 12.0, 6], [2.9, 13.4, 5], [-13.6, -11.6, 6], [10.6, -8.0, 7], [8.0, 12.6, 5], [-9.4, -7.4, 6], [-5.0, 21.5, 7], [16.0, 8.0, 5], [4.6, 23.0, 7], [-19.0, 4.0, 6], [12.6, 21.8, 6], [-8.5, 15.0, 5], [20.8, -6.2, 7], [-23.0, -9.0, 6]]
var post: Vector3; var mitten: Node3D; var beds: Array[Node3D] = []; var _mesh: Array = []; var _t := 0.0

func _ready() -> void:
	var at: Vector3 = G.days.home * POST; post = G.world.at(at.x, at.z)
	# art: the gatepost has always stood there
	var m := MK.new().of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.44, 0)), Vector3(0.085, 0.50, 0.085), 0.02, World.LOG).box(Transform3D(Basis(), Vector3(0, 0.97, 0)), Vector3(0.115, 0.035, 0.115), 0.015, World.LOG2).of(MK.PLAIN).ball(Vector3(0, 1.01, 0), Vector3(0.115, 0.05, 0.115), G.SNOW, 10)
	var n := m.cubes(0.03, G.season.coat("gatepost")); n.position = post; n.rotation.y = G.days.home.basis.get_euler().y; add_child(n); G.world.circle(post.x, post.z, 0.13, 1.0)
	var k := MK.new().of(MK.KNIT).ball(Vector3(0, 0.17, 0), Vector3(0.105, 0.135, 0.065), BLUE, 14).ball(Vector3(0.118, 0.145, 0), Vector3(0.046, 0.085, 0.046), BLUE, 10, 0, 0, Vector3(0, 0, -0.55)).torus(Vector3(0, 0.035, 0), 0.072, 0.034, Color("fff3df"), 14, 7).ball(Vector3(-0.02, 0.18, -0.062), Vector3(0.028, 0.028, 0.012), Color("fff3df"), 8)
	mitten = k.cubes(0.022, G.lined(0.8), true, true); mitten.position = post + Vector3.UP * TOP; mitten.scale = Vector3.ONE * 1.3; mitten.rotation.y = G.yaw_of(G.days.home.basis * Vector3(0.6, 0, -1.0)); mitten.visible = false; add_child(mitten)

func here() -> bool: return G.days.turned > 0 and G.days.n >= G.days.turned
func waits() -> bool: return here() and G.players.any(func(p: Player) -> bool: return not p.peg in G.friends.eve.blue)
## Shows what this day should show.
func refresh() -> void:
	mitten.visible = waits(); var many: int = mini(SPOTS.size(), 4 + (G.days.n - G.days.turned) / 2) if here() else 0
	while beds.size() > many: beds.pop_back().queue_free()
	while beds.size() < many: beds.append(_bed(beds.size()))
# art: snowdrops, a little larger than life so that they can be seen from standing height
func _drop(kind: int) -> Mesh:
	if _mesh.is_empty():
		for v in 3:
			var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 40 + v
			for i: int in int([3, 4, 2][v]):
				var a := i * 2.4 + v; var x := cos(a) * 0.07 * (i % 3 + 0.4); var z := sin(a) * 0.07 * (i % 3 + 0.4); var h := r.randf_range(0.17, 0.25); var lean := Vector3(cos(a), 0, sin(a)) * 0.055; var foot := Vector3(x, -0.02, z); var top := foot + Vector3.UP * h + lean * 0.3
				m.of(MK.NEEDLE).tube([foot, foot + Vector3.UP * h * 0.6, top, top + lean * 0.7 + Vector3.DOWN * 0.012], 0.0095, Color("5f9a55"), 5)
				for s: float in [-1.0, 1.0]: m.tube([foot, foot + Vector3(-lean.z * s, h * 0.35, lean.x * s), foot + Vector3(-lean.z * s * 1.9, h * 0.55, lean.x * s * 1.9)], 0.012, Color("4f8a4c"), 5, 0, 0, 0.005)
				var b := top + lean * 0.8; m.of(MK.EAR).ball(b + Vector3.DOWN * 0.045, Vector3(0.030, 0.042, 0.030), Color("fdfefb"), 9, 0.10).ball(b + Vector3.DOWN * 0.012, Vector3(0.015, 0.014, 0.015), Color("6fae5e"), 6)
			_mesh.append(MK.only(m.cubes(0.0125, G.soft_mat)))
	return _mesh[kind % 3]
func _bed(i: int) -> Node3D:
	var o := Node3D.new(); add_child(o); var q: Array = SPOTS[i]; var r := RandomNumberGenerator.new(); r.seed = 90 + i; var c := G.world.push_out(G.world.at(q[0], q[1]), 0.5)
	for k: int in q[2]:
		var a := r.randf() * TAU; var d := sqrt(r.randf()) * 0.62; var n := MeshInstance3D.new(); n.mesh = _drop(k + i); n.layers = 3; n.position = Vector3(c.x + cos(a) * d, 0, c.z + sin(a) * d); n.position.y = G.world.top(n.position.x, n.position.z); n.rotation.y = r.randf() * TAU; n.scale = Vector3.ONE * r.randf_range(0.9, 1.25); o.add_child(n)
	return o

func _process(dt: float) -> void:
	if not mitten.visible: return
	_t += dt; mitten.position.y = post.y + TOP + 0.012 * sin(_t * 1.6)
	if randf() < dt * 2.0 and G.far(post) < 24.0: G.fx.emit(Fx.SPARK, mitten.position + Vector3.UP * 0.15 + Fx.rnd(0.18), Vector3(0, 0.3, 0), 1.0, 0.09, 0.0, 0.5, 0.0, Color(0.75, 0.86, 1.0))
func offer(p: Player) -> Array:
	if not here() or G.flat(p.position - post).length() > 1.2: return []
	return ["interact", "Take the blue mitten", take.bind(p)] if not p.peg in G.friends.eve.blue else ["interact", "Hang the mitten back", back.bind(p)]
func take(p: Player) -> void:
	var first: bool = G.friends.eve.blue.is_empty(); G.friends.eve.blue.append(p.peg); G.main.dress(p); refresh(); G.sfx.ui("pickup"); G.fx.sparkle(post + Vector3.UP * 1.1, 20); G.turn(p, func() -> void: G.ui.toast("A blue mitten. Just your size.", 4.0))
	if first: G.days.note("Somebody left a blue mitten on the gatepost. Just my size." if not G.party.together() else "Somebody left blue mittens on the gatepost, one for each of us.")
	G.main.save_game()
func back(p: Player) -> void: G.friends.eve.blue.erase(p.peg); G.main.dress(p); refresh(); G.sfx.ui("click"); G.main.save_game()
