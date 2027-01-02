extends RefCounted
## Cameras, lenses and films: gear.gd, glass.gd, darkroom.gd
## groups: cam_sums,cam_names cam_take,cam_each cam_four,cam_join cam_errands,cam_wild cam_pages,cam_save,cam_close
var T: Node

func near(a: float, b: float, by: float) -> bool: return absf(a - b) <= by
func start(n := 1, cams := ["insta"]) -> void:
	T.fresh(); T._hands(); practice(); G.snap.restore({}); G.goods.own = {}; await T.crew(n); T.play(); G.main.using_pad = false; for c: String in cams: G.snap.cams[c] = true
	for i in G.players.size(): var p := G.players[i]; p.mode = "free"; p.position = G.world.at(2.0 + i * 2.0, 14.0); p.cam_yaw = 0.0; p.cam_pitch = 0.0
	await T.sim(0.2)
func end() -> void: practice(); Snap.here = "user://album"; Snap.out = ""; G.snap.restore({}); G.goods.own = {}; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func pal(n: String) -> Npc: return G.friends.npc(n)
## Stands somebody in front of a player's lens, so many metres away.
func pose(n: Kid, p: Player, far: float, side := 0.0) -> void: n.mode = "free"; n.vel = Vector3.ZERO; n.stun = 0.0; n.plop = 0.0; var f := G.fwd(p.cam_yaw); var q := p.position + f * far + f.cross(Vector3.UP) * side; n.position = G.world.at(q.x, q.z); n.yaw = p.cam_yaw + PI; if n is Npc: n.act = "idle"; n.act_t = 50.0; n.rascal = 0.0

# ---------------------------------------------------------------- sums that can be looked up
func t_cam_sums() -> void:
	var L: Dictionary = Gear.CAMERAS.leica; var N: Dictionary = Gear.CAMERAS.nikon; var H: Dictionary = Gear.CAMERAS.hassel; var C: Dictionary = Gear.CAMERAS.canon
	var across := func(c: Dictionary) -> float: return rad_to_deg(2.0 * atan((c.film as Vector2).x * 0.5 / c.mm))
	var corner := func(c: Dictionary) -> float: return rad_to_deg(2.0 * atan((c.film as Vector2).length() * 0.5 / c.mm))
	T.ok(near(Gear.fov(L), 27.0, 0.05) and near(across.call(L), 39.6, 0.05) and near(corner.call(L), 46.8, 0.05), "50 mm on 24 x 36: 27.0, 39.6 and 46.8 degrees (%.1f, %.1f, %.1f)" % [Gear.fov(L), across.call(L), corner.call(L)]); T.ok(near(across.call(N), 19.5, 0.1) and near(corner.call(H), 52.7, 0.3), "105 mm: %.1f across. 80 mm on 6 x 6: %.1f from corner to corner, 52 on Zeiss's own sheet" % [across.call(N), corner.call(H)])
	# a point at infinity, lens focused on s: the disc is f*f / (N * (s - f))
	T.ok(near(Gear.blur(C, 1.4, 2.0, 1e6), 0.9158, 0.001) and near(Gear.blur(L, 2.0, 2.0, 1e6), 0.6410, 0.001), "50 mm at f/1.4 and two metres: a far lamp is a disc of %.2f mm, at f/2 of %.2f" % [Gear.blur(C, 1.4, 2.0, 1e6), Gear.blur(L, 2.0, 2.0, 1e6)]); T.ok(Gear.blur(L, 2.0, 3.0, 3.0) == 0.0 and Gear.blur(L, 2.0, 3.0, 2.0) < 0.0, "nothing where it is sharp, and the other way round in front of it"); T.ok(near(Gear.blur(L, 4.0, 2.0, 50.0) * 2.0, Gear.blur(L, 2.0, 2.0, 50.0), 1e-4), "two stops down, half as wide")
	var d := Gear.sharp(L, 16.0, 5.0); var k := 0.0288444; var hy := 2500.0 / (16.0 * k) / 1000.0 + 0.05; T.ok(near(hy, 5.47, 0.02) and near(d.x, 2.62, 0.03) and d.y > 50.0, "f/16 on five metres: sharp from %.1f m almost to the end of the world (%.0f m)" % [d.x, d.y]); var e := Gear.sharp(C, 1.4, 1.0); T.ok(e.y - e.x < 0.035, "f/1.4 on one metre: %.0f mm, no more" % ((e.y - e.x) * 1000.0)); T.ok(Gear.sharp(Gear.CAMERAS.insta, 11.0, 6.7).y == INF or Gear.sharp(Gear.CAMERAS.insta, 11.0, 6.7).y > 200.0, "the first camera needs no focusing: sharp from %.1f m on" % Gear.sharp(Gear.CAMERAS.insta, 11.0, 6.7).x)
	T.ok(Gear.clear(Gear.CAMERAS.insta, 11.0, 6.7, 2.4) and not Gear.clear(Gear.CAMERAS.insta, 11.0, 6.7, 1.6) and not Gear.clear(C, 1.4, 2.0, 3.0), "on a small print: a friend at 2.4 m is sharp in the first camera, and at 1.6 m is not")
	# light and grain
	T.ok(near(Gear.falloff(L, 16.0, 21.63), 0.499, 0.01) and Gear.falloff(L, 2.0, 21.63) > 1.6, "corners: %.2f stops darker at f/16, %.2f wide open" % [Gear.falloff(L, 16.0, 21.63), Gear.falloff(L, 2.0, 21.63)]); var g35 := Gear.grain(L, Gear.FILMS.trix, 1620); var g66 := Gear.grain(H, Gear.FILMS.trix, 1620); T.ok(near(g35, 0.0325, 0.0005) and near(g35 / g66, 56.0 / 36.0, 0.01), "the same film, %.3f grain on small film and %.3f on large" % [g35, g66]); T.ok(near(Gear.grain(L, Gear.FILMS.trix, 810) * 2.0, g35, 1e-4), "twice the size of the dots, half the grain")
	T.ok(Gear.spoken(Gear.speed(L, {"iso": 100}, 16.0, 15.0)) == "1/125", "sunny sixteen: f/16, ISO 100, %s" % Gear.spoken(Gear.speed(L, {"iso": 100}, 16.0, 15.0))); T.ok(Gear.spoken(Gear.speed(L, {"iso": 400}, 2.0, 5.0)) in ["1/30"], "a street lamp, ISO 400, f/2: %s" % Gear.spoken(Gear.speed(L, {"iso": 400}, 2.0, 5.0)))
	T.ok(Gear.spoken(90.0) == "1/90" and Gear.spoken(100.0) == "1/100" and Gear.spoken(0.5) == "2 s", "cameras with one speed say which"); T.ok(Finder.box(H, Vector2(640, 359)).get_center().distance_to(Vector2(320, 179.5)) < 0.01, "the frame is in the middle, where the lens looks")
	# what goes to the card says the same
	var gl := Glass.new(); gl.cam = C; gl.film = Gear.FILMS.trix; gl.n = 1.4; gl.focus = 2.0; var v := gl.sums(Vector2(1620, 1080)); T.ok(v.size() == 44 and near(v[1] * Glass.room(C), 0.9158 * 45.0, 0.1) and v[5] == 1.0 and near(v[23], g35, 1e-5), "%.0f dots of blur at the far end" % v[1]); gl.n = 4.0; T.ok(gl.sums(Vector2(1620, 1080))[5] == 0.0, "stopped down, the blades show"); gl.plain = true; gl.across = 0.5; v = gl.sums(Vector2(1000, 600)); T.ok(v[9] == 0.0 and v[11] == 0.0, "a finder only shows the focus")
func t_cam_names() -> void:
	T.ok(Gear.CAMERAS.size() == 7 and Gear.ORDER.size() == 7 and Errands.LIST.size() == 6 and CamPage.FACTS.size() == 7, "seven cameras, six to earn"); for c: String in Gear.CAMERAS: var q: Dictionary = Gear.CAMERAS[c]; if q.stops[0] != q.f[0] or q.name == q.plain or q.near * 1000.0 <= q.mm: T.ok(false, "%s is not in order" % c)
	for f: String in Gear.FILMS: var q: Dictionary = Gear.FILMS[f]; if q.name == q.plain or not q.has("ev") or (q.cast as Array).size() != 6: T.ok(false, "%s is not in order" % f)
	var src := ""; for s: String in ["snap", "errands", "cam_build", "finder", "glass", "darkroom", "gallery"]: src += FileAccess.get_file_as_string("res://scripts/%s.gd" % s); for w: String in ["Leica M4", "Canon", "Nikon", "Hasselblad", "Polaroid", "Kodak", "Fujichrome"]: if w in src: T.ok(false, "%s is written somewhere else as well" % w)
	T.ok(true, "real names stand in one place, and can be changed there")

# ---------------------------------------------------------------- taking one
func t_cam_take() -> void:
	await start(1, []); var p := G.player; var s := G.snap; T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); T.ok(G.main.photo and not s.up(p), "without a camera the button hides everything, as before"); G.main.photo = false; s.cams.leica = true; s.cams.canon = true; G.goods.own["f_trix"] = true; s.bag(p).cam = "leica"
	T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); await T.sim(0.4); T.ok(s.up(p) and not G.main.photo, "up it goes"); T.ok(s.views[p].glass.visible and not G.ui.ammo.visible and not G.ui.dot.visible, "nothing else in the way"); var n := pal("Pip"); pose(n, p, 3.0); await T.sim(1.2); pose(n, p, 3.0); await T.sim(0.05); var z: float = s.of[p].focus; T.ok(near(z, 2.66, 0.15), "the ring turns until Pip is sharp (%.2f m)" % z)
	var b := Finder.box(s.of[p].cam, s.view_size(p)); var half := tan(deg_to_rad(p.cam.fov) * 0.5); var pic := tan(deg_to_rad(Gear.fov(s.of[p].cam, z)) * 0.5); T.ok(near(b.size.y / s.view_size(p).y, pic / half, 0.004), "what is inside the lines is the picture (%.3f and %.3f)" % [b.size.y / s.view_size(p).y, pic / half])
	var what: Array = s.seen(p, s.place(p)); T.ok(what.size() >= 1 and what[0].name == "Pip" and what[0].sharp and what[0].size > 0.5, "it knows who that is (%s)" % [what.map(func(q: Dictionary) -> String: return "%s %.2f %s" % [q.name, q.size, q.sharp])]); var at := p.position; Input.action_press(p.act("up"), 1.0); await T.sim(0.5); Input.action_release(p.act("up")); T.ok(p.position.distance_to(at) > 0.3 and p.position.distance_to(at) < 1.1, "slow steps with an eye on the glass (%.2f m)" % p.position.distance_to(at))
	# hold the focus, turn away, and it stays
	pose(n, p, 2.5); await T.sim(0.8); Input.action_press(p.act("pack"), 1.0); await T.sim(0.1); z = s.of[p].focus; p.cam_yaw += 1.2; await T.sim(0.5); T.ok(near(s.of[p].focus, z, 0.01), "held"); Input.action_release(p.act("pack")); await T.sim(0.8); T.ok(absf(s.of[p].focus - z) > 0.3, "and let go (%.1f m)" % s.of[p].focus); p.cam_yaw -= 1.2
	var f0: float = s.of[p].n; Input.action_press(p.act("wall"), 1.0); await T.sim(0.05); Input.action_release(p.act("wall")); await T.sim(0.05); T.ok(s.of[p].n == 4.0 and f0 == 2.8, "one click on the ring: %s" % Gear.stop(s.of[p].n)); var o: Array = G.main.options(); T.ok(o[1] == "Film: Kodak Tri-X 400" and o[4] == "Camera: Canon AE-1", "%s" % [[o[1], o[4]]]); G.turn(p, o[2]); T.ok(s.film_of(p) == "trix", "another film"); pose(n, p, 3.0); await T.sim(0.8)
	G.days.today = ["photo", "skate"]; G.days.got = {}; var balls := p.ammo; for i in 3:
		pose(n, p, 3.0); Input.action_press(p.act("throw"), 1.0); await T.sim(0.05); Input.action_release(p.act("throw")); for k in 60: await T.frames(1); if s.album.size() > i: break
		await T.sim(1.3)
	T.ok(s.album.size() == 3 and s.album[0].film == "trix" and s.album[0].cam == "leica" and "Pip" in s.album[0].who and s.taken == 3, "three pictures (%s)" % [s.album.slice(0, 1)]); T.ok(G.days.done("photo"), "and the list has noticed"); T.ok(s.wall.size() == Gallery.PLACES.size() and s.wall[2] == 1 and s.wall.count(0) == 9, "the first one hangs at home, the others wait to be chosen"); for k in 200: if not G.dark._jobs.is_empty(): await T.frames(1)
	T.ok(G.dark._jobs.is_empty(), "nothing is left lying in the darkroom"); T.ok(s.album.all(func(e: Dictionary) -> bool: return e.has("file") and FileAccess.file_exists(Snap.out.path_join(e.file)) and FileAccess.file_exists(Snap.file(e))), "all three are on the disk, large and small, in a folder for practice"); T.ok(p.ammo == balls and G.balls.live.is_empty(), "and nobody throws a snowball by mistake")
	T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); await T.sim(0.2); T.ok(not s.up(p) and G.ui.ammo.visible and p.cam.compositor == null, "down again, and everything is back")
	T.key(KEY_H, true); await T.sim(0.9); T.ok(G.main.photo and not s.up(p), "keep the button down: everything goes away, as before"); T.key(KEY_H, false); await T.frames(2); T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); await T.sim(0.2); T.ok(not G.main.photo and not s.up(p), "and comes back"); await end()
func t_cam_each() -> void: # every camera with every film that fits, and nothing breaks; and when somebody has to stop
	await start(1, Gear.ORDER); var p := G.player; var s := G.snap; for f: String in Gear.ROLLS: G.goods.own["f_" + f] = true
	G.turn(p, s.raise_.bind(p)); await T.sim(0.3); var seen := []
	for i in 7:
		seen.append(s.of[p].id); var l: Array = s.films_for(s.of[p].id)
		if l.size() > 1: for f in l.size(): G.turn(p, s.next_film.bind(p)); await T.sim(0.04)
		G.turn(p, s.next_cam.bind(p)); await T.sim(0.3)
	var u := {}; for c: String in seen: u[c] = true
	T.ok(u.size() == 7, "seven cameras, one after the other (%s)" % [seen]); T.ok(s.up(p), "still up"); G.fight.begin(); await T.sim(0.3); T.ok(not s.up(p), "the bell rings: hands free"); G.fight.leave(); await T.sim(0.3); G.turn(p, s.raise_.bind(p)); await T.sim(0.2); G.house.go(p, true); await T.sim(1.2); T.ok(House.here(p), "indoors, too"); await T.sim(0.5); T.ok(s.up(p) and s.of[p].focus < 12.0, "and it focuses on the wall (%.1f m)" % s.of[p].focus); G.main.to_title(); T.ok(s.of.is_empty(), "nobody holds a camera on the title page"); await end()
func t_cam_join() -> void: # a camera is up when somebody comes, and when somebody goes
	await start(1, Gear.ORDER); var s := G.snap; var p := G.players[0]; s.bag(p).cam = "canon"; G.turn(p, s.raise_.bind(p)); await T.sim(0.3); s.of[p].n = 8.0; T.ok(s.views[p].get_parent() == G.ui.hud, "alone, the finder is the whole screen"); await T.crew(3); await T.sim(0.3); var P := G.players
	T.ok(s.up(p) and s.views[p].get_parent() == G.split.panes[0] and s.of[p].n == 8.0, "two more come: still up, as it was, but only in the first part of the screen"); T.ok(p.cam.compositor == null, "and nothing stays on the old eye"); s.bag(P[2]).cam = "hassel"; G.turn(P[2], s.raise_.bind(P[2])); await T.sim(0.3); var q := P[2]; G.party.leave(P[1]); await T.sim(0.3)
	T.ok(s.up(q) and q.seat == 1 and is_instance_valid(s.views[q]) and s.views[q].get_parent() == G.split.panes[1] and s.up(p), "one goes: everybody else still sees through their own"); T.ok((CamBuild._held[q] as VisualInstance3D).layers & (1 << (10 + q.seat)) == 0, "and not their own camera from behind"); s.lower(p); G.party.leave(q); await T.sim(0.3); T.ok(not s.up(p) and p.cam.compositor == null and p.cam.fov > 50.0, "alone again, and all is as sharp as before"); await end()
func t_cam_four() -> void: # one takes pictures, three play on
	await start(4, Gear.ORDER); var P := G.players; var s := G.snap; G.turn(P[1], s.raise_.bind(P[1])); await T.sim(0.4); T.ok(s.up(P[1]) and G.split.panes[0].ammo.visible and G.split.panes[0].dot.visible and not G.split.panes[1].dot.visible, "one looks through a camera, the others see what they always see"); T.ok(near(G.split.eyes[1].fov, P[1].cam.fov, 0.01) and G.split.eyes[0].fov > 50.0, "only that view is a lens (%.0f and %.0f degrees)" % [G.split.eyes[1].fov, G.split.eyes[0].fov])
	var at := P[0].position; Input.action_press(P[0].act("up"), 1.0); await T.sim(0.5); Input.action_release(P[0].act("up")); T.ok(P[0].position.distance_to(at) > 1.0, "and play on"); T.ok(P[1].lens_up and CamBuild._held.has(P[1]), "they can see who is taking pictures"); for i in [0, 2, 3]: s.bag(P[i]).cam = ["canon", "", "hassel", "holga"][i]; G.turn(P[i], s.raise_.bind(P[i]))
	await T.sim(0.5); T.ok(P.all(func(p: Player) -> bool: return s.up(p)) and s.of[P[2]].id == "hassel", "all four, each with their own"); G.party.leave(P[2]); await T.sim(0.3); T.ok(G.players.size() == 3 and s.of.size() == 3, "somebody goes home with theirs"); await end()

# ---------------------------------------------------------------- earning them
func t_cam_errands() -> void:
	await start(1); var p := G.player; var s := G.snap; var e := s.errands;
	var q := func(n: String, kind: String, size: float, sharp: bool, doing: Array) -> Dictionary: return {"name": n, "kind": kind, "size": size, "sharp": sharp, "doing": doing, "at": Vector2(0.5, 0.5), "far": 3.0}
	var k := [0]; var shot := func(l: Array, where := "") -> void: k[0] += 1; G.turn(p, func() -> void: e.look(l, where, {"n": k[0]}))
	G.world.set_time(0.2); shot.call([q.call("Pip", "friend", 0.3, true, ["air"])]); shot.call([q.call("Pip", "friend", 0.3, false, ["air"])]); T.ok(e.count("canon") == 1, "somebody in the air counts, a blurred one does not"); T.ok("1 of 3" in G.ui.toast_l.text, G.ui.toast_l.text); shot.call([q.call("Wren", "friend", 0.3, true, ["air"])]); shot.call([q.call("you", "player", 0.3, true, ["air"])]); T.ok(e.ready_("canon") and "film shop" in G.ui.toast_l.text, G.ui.toast_l.text.replace("\n", " "))
	for n: String in ["Juniper", "Bram", "Wren", "Otis", "Otis"]: shot.call([q.call(n, "friend", 0.5, true, [])])
	T.ok(e.count("nikon") == 4 and e.left("nikon") == "Not yet: Pip.", "four faces, and it says who is missing (%s)" % e.left("nikon")); shot.call([q.call("Pip", "friend", 0.2, true, [])]); T.ok(e.count("nikon") == 4, "too far away is no portrait"); shot.call([q.call("Pip", "friend", 0.5, true, [])]); T.ok(e.ready_("nikon"), "five faces")
	shot.call([], "pond"); shot.call([q.call("Pip", "friend", 0.2, true, [])], "pine"); T.ok(e.count("hassel") == 1, "nobody there means nobody"); for w: String in ["pine", "lane", "peak"]: shot.call([], w)
	T.ok(e.ready_("hassel"), "four quiet places"); shot.call([], "fire"); T.ok(e.count("holga") == 0, "a fire by day is not a light after dark"); G.world.set_time(0.62); for w: String in ["fire", "pine", "lane"]: shot.call([], w)
	T.ok(e.ready_("holga"), "three lights at night"); shot.call([q.call("a", "friend", 0.2, true, ["laugh", "throw"]), q.call("b", "friend", 0.2, true, ["run"]), q.call("c", "friend", 0.2, true, ["fall"]), q.call("d", "player", 0.2, true, ["wave"])]); T.ok(e.ready_("leica") and e.ready_("sx70"), "one lucky picture can do two at once"); CamPage.claim("leica", G.main.resume); await T.frames(2); T.ok(s.cams.has("leica") and s.bag(p).cam == "leica" and not e.ready_("leica"), "picked up, and in your hands"); G.main.resume()
	# and nobody has to help: point a camera at a friend, and wait
	s.restore({}); s.cams.insta = true; G.world.set_time(0.2); var b := pal("Wren"); for m: Npc in G.main.npcs: m.position = G.world.at(-30, 20 + m.get_index() % 5)
	G.turn(p, s.raise_.bind(p)); seed(3); var up_ := false; for i in 240: pose(b, p, 3.4) if b.grounded else null; await T.sim(0.1); if not b.grounded: up_ = s.seen(p, s.place(p)).any(func(w: Dictionary) -> bool: return w.name == "Wren" and "air" in w.doing and w.sharp); if up_: break
	T.ok(up_, "alone in the snow, a friend hops by themselves, and in the picture"); s.lower(p)
	# the real thing: a hop, caught
	G.world.set_time(0.2); s.restore({}); s.cams.insta = true; var n := pal("Bram"); pose(n, p, 3.2); G.turn(p, s.raise_.bind(p)); await T.sim(0.9); pose(n, p, 3.2); await T.sim(0.1); n.grounded = true; n.hop(); await T.sim(0.22); var what: Array = s.seen(p, s.place(p)); T.ok(what.size() > 0 and what[0].name == "Bram" and "air" in what[0].doing and what[0].sharp, "Bram, off the ground (%s)" % [what.slice(0, 1)])
	T.ok(Errands.where(p, s.place(p), what) in ["", "fire", "pine"], "somewhere near the fire (%s)" % Errands.where(p, s.place(p), what)); s.lower(p); p.position = Downhill.gate() + Vector3(0, 0, 2); p.cam_yaw = PI; p.cam_pitch = -0.1; await T.sim(0.1); G.turn(p, s.raise_.bind(p)); await T.sim(0.1); T.ok(Errands.where(p, s.place(p), []) == "peak", "and the view from up there"); await end()
## The page that is open, on the smallest screen there is: 1280 x 720.
func fits() -> bool: var r := (G.ui.menu.get_child(-1) as Control).size; return r.x <= 1280.0 and r.y <= 720.0
func t_cam_pages() -> void:
	await start(1, []); var p := G.player; var s := G.snap; var shop := Lane.shop("film"); var f := Lane.front(shop); p.position = G.world.at(f.x, f.z); await T.sim(0.3); T.ok(G.world.push_out(f, 0.27).distance_to(f) < 0.05, "you can stand at the counter"); var o: Array = G.main.options(); T.ok(o.size() > 2 and "Silver & Light" in o[1], "%s" % [o.slice(0, 2)]); (o[2] as Callable).call(); await T.frames(3); T.ok(G.ui._menu_name == "camgift" and s.cams.has("insta"), "the first one is a present"); var texts: String = T._texts(); T.ok("Instamatic" in texts, texts.left(90))
	for page: Callable in [CamPage.errands.bind(G.main.resume), CamPage.cameras.bind(G.main.resume, "insta"), CamPage.album.bind(G.main.resume, 0), Shelf.open.bind("film")]: page.call(); await T.frames(3); var bs: Array = G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.is_visible_in_tree() and not b.is_queued_for_deletion()); T.ok(bs.size() > 0 and fits(), "%s: %d buttons, %s" % [G.ui._menu_name, bs.size(), (G.ui.menu.get_child(-1) as Control).size])
	# and when you have everything: all cameras, every film, more pictures than one page holds, and the longest names
	for c: String in Gear.ORDER: s.cams[c] = true
	for r: String in Gear.ROLLS: G.goods.own["f_" + r] = true
	s.album = range(20).map(func(i: int) -> Dictionary: return {"n": i + 1, "cam": "hassel", "film": "velvia", "f": 2.8, "t": 125.0, "by": "Juniper", "day": 12, "who": ["Juniper", "the cat", "Biscuit", "Otis"], "where": "pond", "w": 1280, "h": 1280, "file": "x.jpg"})
	for page: Callable in [CamPage.cameras.bind(G.main.resume, "leica", "It's yours. It has been waiting for somebody like you."), CamPage.album.bind(G.main.resume, 1), CamPage.picture.bind(G.main.resume, s.album[0], 1), CamPage.errands.bind(G.main.resume), Shelf.open.bind("film"), G.ui.show_pause]: page.call(); await T.frames(3); T.ok(fits(), "with everything: %s, %s" % [G.ui._menu_name, (G.ui.menu.get_child(-1) as Control).size])
	s.cams = {"insta": true}; for c: String in Errands.LIST: s.errands.got[c] = {}; for i in int(Errands.LIST[c].need): s.errands.got[c][str(i)] = 1
	CamPage.errands(G.main.resume); await T.frames(3); T.ok(fits(), "six cameras waiting at once: %s" % (G.ui.menu.get_child(-1) as Control).size); s.errands.got = {}; s.album = []; G.goods.own = {}; s.bag(p).film = "gold"
	G.goods.cones = 60; G.turn(p, func() -> void: G.goods.take("f_kchrome")); T.ok(G.goods.has("f_kchrome") and G.goods.cones == 40 and s.film_of(p) == "kchrome", "a film, paid for, and in the camera"); G.main.resume(); await end()
func t_cam_save() -> void:
	await start(1, ["insta", "holga"]); var s := G.snap; s.album = [{"n": 1, "cam": "insta", "film": "gold", "f": 11.0, "t": 60.0, "by": "You", "day": 1, "who": ["Pip"], "where": "", "w": 1280, "h": 1280}, {"n": 2, "cam": "holga", "film": "gold", "f": 8.0, "t": 100.0, "by": "You", "day": 2, "who": [], "where": "pond", "w": 1280, "h": 1280}]; s.taken = 2; s.wall = [2, 0, 1, 0, 0, 0, 0, 0, 0, 0]; s.errands.got = {"canon": {"1": 1}}; s.bags[0].cam = "holga"
	var path := "user://camera_test.cfg"; var d := s.dump().duplicate(true); Store.new().save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "snap": d}}); var back: Dictionary = Store.new().open(path).day.get("snap", {}); s.restore(back); T.ok(s.cams.size() == 2 and s.album.size() == 2 and s.wall == [2, 0, 1, 0, 0, 0, 0, 0, 0, 0] and s.errands.count("canon") == 1 and s.bags[0].cam == "holga" and s.taken == 2, "through the save and back (%s)" % [[s.cams.size(), s.album.size(), s.wall, s.errands.got, s.bags[0]]])
	T.ok(Snap.caption(s.album[0]) == "Pip" and Snap.caption(s.album[1]) == "The pond", "%s / %s" % [Snap.caption(s.album[0]), Snap.caption(s.album[1])]); s.restore({}); T.ok(s.cams.is_empty() and s.album.is_empty(), "an older save has no cameras yet"); s.restore({"cams": {"leica": true, "toaster": true}, "album": [7, {"n": 3}, {"n": 4, "cam": "x", "film": "y"}], "wall": ["a", 99], "bags": [1, {}], "errands": {"got": {"canon": 3, "moon": {}}}}); T.ok(s.cams == {"leica": true} and s.album.is_empty() and s.wall.all(func(i: int) -> bool: return i == 0), "nonsense in a save does no harm"); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); await end()

## Whole pictures, as large as they are saved.
func s_cam_big() -> void:
	G.dark.glass.samples = 160.0; var xf: Transform3D = await stage(0.16); await T.frames(3); await shoot("big_nikon", xf, "nikon", "kchrome", 2.5, 2.8); await shoot("big_leica", xf.rotated_local(Vector3.UP, 0.08), "leica", "trix", 2.8, 2.8)
func s_cam_big2() -> void:
	G.dark.glass.samples = 160.0; var xf: Transform3D = await stage(0.62); await T.frames(3); await shoot("big_canon", xf, "canon", "cine", 1.4, 2.8); await shoot("big_hassel", xf, "hassel", "portra", 4.0, 2.8)
func t_cam_wild() -> void: # a day like any other: somebody hides in the pines, somebody has come home, and everybody else is out as well
	await start(1, ["insta"]); var p := G.player; var s := G.snap; var H := G.herd; G.days.n = 5; H.restore({"found": ["rosehip"], "about": ["fern"], "day": 5}); H.morning(); var was := [G.uni.met, G.dragon.met]; G.uni.met = true; G.dragon.met = true; G.pets.add("fox", "Pepper")
	T.ok(H.out.size() == 2, "one stranger and one friend among the pines (%s)" % [H.out.map(func(w: Wild) -> String: return w.id)]); T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); await T.sim(0.4); T.ok(s.up(p) and s.views.has(p) and is_instance_valid(s.views[p]), "up comes the camera, with a finder in front of it")
	var all: Array = s.everybody(p); var names: Array = all.map(func(q: Array) -> String: return q[1]); T.ok("a unicorn" in names and Herd.KINDS.rosehip.name in names and "Pepper" in names and "Biscuit" in names and not "" in names, "who is about: %s" % [names]); T.ok(all.all(func(q: Array) -> bool: return Errands.doing(q[4]) is Array), "and what each of them is doing")
	for w: Wild in H.out: # right in front of the lens, one after the other
		for n: Npc in G.main.npcs: n.position = G.world.at(-30, 20)
		w.position = p.position + G.fwd(p.cam_yaw) * 4.0; w.vel = Vector3.ZERO; w.yaw = PI / 2; var l: Array = s.seen(p, s.place(p)); T.ok(l.any(func(q: Dictionary) -> bool: return q.kind == "wild" and q.name == ("a unicorn" if not w.met else w.title)), "in the picture: %s" % [l.map(func(q: Dictionary) -> String: return q.name)]); w.position = G.world.at(-30, 24)
	s.lower(p); G.uni.met = was[0]; G.dragon.met = was[1]; G.pets.restore({}); H.found = []; H.about = []; for w: Wild in H.out.duplicate(): H._send_off(w)
	H.day = 0; await end()

func t_cam_close() -> void: # somebody closes the game while cameras are being built and a picture is on its way to the disk
	await start(1); var e := {"n": 9001, "cam": "leica", "film": "gold"}; G.snap._keep(Image.create(1620, 1080, false, Image.FORMAT_RGBA8), e); var l := Gear.ORDER.map(func(c: String) -> Node: var m := CamBuild.model(c, 0.0047); T.add_child(m); return m)
	var k := 0; while k < 20 and MK._jobs.is_empty(): k += 1; await T.frames(1)
	T.ok(MK._jobs.size() > 0, "%d of them still at work" % MK._jobs.size()); var t0 := Time.get_ticks_msec(); MK.settle(); G.dark.settle(); T.ok(MK._jobs.is_empty() and G.dark._jobs.is_empty(), "everybody puts the tools down (%d ms)" % (Time.get_ticks_msec() - t0)); T.ok(FileAccess.file_exists(Snap.file(e)) and FileAccess.file_exists(Snap.out.path_join("Mitten Hollow 9001, %s, %s.jpg" % [Gear.named(Gear.CAMERAS.leica), Gear.named(Gear.FILMS.gold)])), "and the picture is on the disk, small and large")
	for m: Node in l: m.queue_free()
	await T.frames(3); await end()

# ---------------------------------------------------------------- pictures: the same moment through every lens, and on every film
func stage(tod := 0.14) -> Transform3D:
	T.fresh(); T.play(); G.world.set_time(tod); var w := G.world; var k: Array = G.main.npcs; G.main.bot = true; G.player.position = w.at(9, 18); await T.sim(0.6)
	var row := [Vector2(0.0, 9.6), Vector2(-1.25, 7.4), Vector2(1.5, 6.2), Vector2(-2.4, 2.6), Vector2(3.0, 1.0)]; var who := ["Juniper", "Bram", "Pip", "Wren", "Otis"]; for i in 5: var n: Npc = G.friends.npc(who[i]); n.position = w.at(row[i].x, row[i].y); n.act = "idle"; n.act_t = 99.0; n.mode = "free"; n.vel = Vector3.ZERO; n.wish = Vector3.ZERO; n.yaw = PI + 0.2 * (i - 2); n.look_at_p = Vector3.INF; n.reset_physics_interpolation()
	G.main.set_physics_process(false); for i in 5: G.friends.npc(who[i]).step(0.016)
	await T.frames(2); var at := w.at(0.15, 12.4) + Vector3.UP * 1.12; return Transform3D(Basis.looking_at(w.at(0.0, 9.6) + Vector3.UP * 0.95 - at), at)
func shoot(name_: String, xf: Transform3D, c: String, f: String, n: float, s: float) -> void:
	var im: Image = await G.dark.expose(G.cam, xf, Gear.CAMERAS[c], Gear.FILMS[f], n, s, 1.0 / 250.0, -1); if im: im.save_png(T.out.path_join("cam_%s.png" % name_)); print("    shot ", name_, " ", im.get_size())
func s_cam_lenses() -> void:
	Darkroom.wide = 800; G.dark.glass.samples = 110.0; var xf: Transform3D = await stage(); await T.frames(3)
	for c: String in ["leica", "canon", "nikon", "hassel", "holga", "sx70"]: await shoot("lens_" + c, xf, c, "portra" if c != "sx70" else "sx70", Gear.CAMERAS[c].f[0], 2.8)
func s_cam_night() -> void:
	Darkroom.wide = 800; G.dark.glass.samples = 140.0; var xf: Transform3D = await stage(0.62); await T.frames(3)
	for q: Array in [["canon_open", "canon", "cine", 1.4], ["canon_shut", "canon", "cine", 4.0], ["hassel_shut", "hassel", "cine", 5.6], ["nikon", "nikon", "cine", 2.5]]: await shoot("night_" + q[0], xf, q[1], q[2], q[3], 2.8)
func s_cam_films() -> void:
	Darkroom.wide = 800; G.dark.glass.samples = 90.0; var xf: Transform3D = await stage(); await T.frames(3); for f: String in Gear.ROLLS: await shoot("film_" + f, xf, "leica", f, 4.0, 2.8)
## Pictures go into a folder of their own while the robot plays, never to yours.
func practice() -> void:
	Snap.here = "user://album_test"; Snap.out = "user://pictures_test"; for d: String in [Snap.here, Snap.out]: if DirAccess.dir_exists_absolute(d): for f: String in DirAccess.get_files_at(d): DirAccess.remove_absolute(d.path_join(f))
## A camera in everybody's hands, and everybody in front of it.
func s_cam_finder() -> void: await finders(["leica"])
func s_cam_finders4() -> void: await finders(["canon", "hassel", "sx70", "holga"])
func finders(l: Array) -> void:
	Darkroom.wide = 800; var xf: Transform3D = await stage(); G.main.set_physics_process(true); await T.crew(l.size()); G.world.set_time(0.14); G.ui.list_open = false; G.ui.refresh_list(); for c: String in Gear.CAMERAS: G.snap.cams[c] = true
	for i in l.size():
		var p := G.players[i]; G.snap.bag(p).cam = l[i]; p.position = G.world.at(0.15 + [0.0, -1.6, 1.5, 3.0][i], 12.7); p.cam_yaw = atan2(p.position.x - 0.0, p.position.z - 9.6); p.cam_pitch = -0.02; p.yaw = p.cam_yaw; p.reset_physics_interpolation(); p.mode = "free"
	await T.sim(0.1); for p in G.players: G.turn(p, G.snap.raise_.bind(p))
	await T.sim(0.16); for p in G.players: G.snap.shoot(p)
	for i in 60: await T.frames(1); if G.snap.album.size() >= l.size(): break
	for p in G.players: G.snap.of[p].blink = 0.0
	G.main.set_physics_process(false); await T.frames(8)
func s_cam_models() -> void:
	T.fresh(); T.play(); G.world.set_time(0.16); G.main.set_physics_process(false); var i := 0; var at := G.world.at(4, 12) + Vector3.UP * 14.0; for c: String in ["leica", "canon", "nikon", "hassel", "sx70", "holga", "insta"]:
		for side in 2: var n := CamBuild.shape(c).scaled(CamBuild.BIG).cubes(0.0032, G.lined(0.35), true, true); G.main.add_child(n); n.position = at + Vector3((i - 3) * 0.36, 0.36 * side - 0.30, 0.0); n.rotation = Vector3(0.28, PI + 0.55 if side == 0 else 0.45, 0)
		i += 1
	var k := Camera3D.new(); k.fov = 38.0; k.near = 0.05; T.add_child(k); k.global_position = at + Vector3(0, 0.05, 3.1); k.look_at(at + Vector3(0, -0.02, 0)); k.make_current(); G.ui.visible = false; G.main.photo = true; await T.frames(6)
func eye(from: Vector3, to: Vector3, fov := 50.0) -> void: var k := Camera3D.new(); k.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; k.fov = fov; k.near = 0.05; k.far = 300.0; k.set_cull_mask_value(9, false); T.add_child(k); k.global_position = from; k.look_at(to); k.make_current(); G.ui.visible = false
func s_cam_glint() -> void: # who runs the shop, by day
	T.fresh(); T.play(); G.world.set_time(0.2); G.player.position = G.world.at(40, 36); await T.sim(0.6); var at: Vector3 = (G.main.keepers.film as Node3D).global_position; eye(at + Vector3(0.35, 1.25, 1.75), at + Vector3(0.05, 0.85, 0), 42.0); await T.frames(8)
func s_cam_row() -> void: # the bookcase, close
	await rolls(); for e: Dictionary in G.snap.album: CamPage.hang(e)
	G.house.wall.cameras(); var p := G.player; p.position = House.O + Vector3(3.0, 0, 1.0); await T.sim(0.8); eye(House.O + Vector3(0.0, 2.15, 2.9), House.O + Vector3(0.0, 2.35, 5.5), 56.0); await T.frames(14)
func s_cam_shop() -> void:
	T.fresh(); T.play(); G.world.set_time(0.55); var f := Lane.front(Lane.shop("film")); G.player.position = G.world.at(f.x - 0.9, f.z + 0.5); G.player.yaw = PI; await T.sim(1.5); var at := G.world.at(50.5, 30.2); eye(at + Vector3(-1.6, 2.1, 6.6), at + Vector3(0.2, 1.75, 0.0)); await T.frames(8)
func s_cam_hold() -> void:
	T.fresh(); T.play(); G.world.set_time(0.16); G.main.bot = true; for c: String in Gear.CAMERAS: G.snap.cams[c] = true
	await T.crew(4); var l := ["leica", "hassel", "sx70", "nikon"]; for i in 4: var p := G.players[i]; p.mode = "free"; p.position = G.world.at(-1.8 + i * 1.2, 13.0); p.yaw = 0.25 - 0.2 * i; p.cam_yaw = p.yaw; p.cam_pitch = 0.0; G.snap.bag(p).cam = l[i]; p.reset_physics_interpolation()
	await T.sim(0.2); for p in G.players: G.turn(p, G.snap.raise_.bind(p))
	await T.sim(0.5); G.main.set_physics_process(false); for p in G.players: p.visible = true; for m: VisualInstance3D in p.find_children("*", "VisualInstance3D", true, false): m.layers = 1
	var at := G.world.at(0.0, 13.0); eye(at + Vector3(0.9, 1.25, -3.4), at + Vector3(0, 0.75, 0), 54.0); var k := Camera3D.new(); G.split.visible = false; k.free(); var sv := SubViewport.new(); sv.size = Vector2i(1280, 720); sv.world_3d = G.main.get_viewport().world_3d; sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; T.add_child(sv); var e := Camera3D.new(); e.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; e.fov = 50.0; sv.add_child(e); e.global_position = at + Vector3(0.9, 1.25, -3.4); e.look_at(at + Vector3(0, 0.75, 0)); e.current = true; await T.frames(8); sv.get_texture().get_image().save_png(T.out.path_join("cam_hold_eye.png"))
func written(n: int) -> void: var k := 0; while k < 100 and not FileAccess.file_exists(Snap.file({"n": n})): k += 1; await T.get_tree().create_timer(0.05).timeout
func rolls() -> void: # seven pictures, taken with seven cameras
	practice(); 	Darkroom.wide = 800; G.dark.glass.samples = 90.0; var xf: Transform3D = await stage(0.16); G.snap.restore({}); for c: String in Gear.ORDER: G.snap.cams[c] = true
	for f: String in Gear.ROLLS: G.goods.own["f_" + f] = true
	var i := 0; for q: Array in [["insta", "gold", 11.0], ["leica", "trix", 2.8], ["canon", "kchrome", 1.4], ["nikon", "velvia", 2.5], ["hassel", "portra", 2.8], ["sx70", "sx70", 8.0], ["holga", "ektar", 13.0], ["leica", "cine", 2.0]]:
		i += 1; var im: Image = await G.dark.expose(G.cam, xf.rotated_local(Vector3.UP, [0.0, 0.10, -0.06, 0.03, 0.14, -0.12, 0.08, -0.25][i - 1]), Gear.CAMERAS[q[0]], Gear.FILMS[q[1]], q[2], 2.8, 1.0 / 250.0, -1); if im == null: continue
		var e := {"n": i, "cam": q[0], "film": q[1], "f": q[2], "t": 250.0, "by": "You", "day": i, "who": ["Juniper", "Bram", "Pip"].slice(0, 1 + i % 3), "where": "fire", "w": im.get_width(), "h": im.get_height()}; G.snap.album.append(e); G.snap._keep(im, e)
	G.snap.taken = i; await T.frames(4); await written(i)
	G.main.set_physics_process(true)
func s_cam_gallery() -> void:
	await rolls(); for e: Dictionary in G.snap.album: CamPage.hang(e)
	G.house.wall.hang(); var p := G.player; p.position = House.O + Vector3(2.0, 0, 3.0); p.yaw = PI; await T.sim(0.8); eye(House.O + Vector3(0.9, 2.1, -0.4), House.O + Vector3(0.0, 2.25, 5.5), 60.0); await T.frames(14); G.player = p
func s_cam_album() -> void: await rolls(); CamPage.album(G.main.resume, 0); await T.frames(8)
func s_cam_pages() -> void:
	T.fresh(); T.play(); G.snap.restore({}); G.snap.cams = {"insta": true, "canon": true, "leica": true, "hassel": true}; G.goods.cones = 64; G.goods.own["f_trix"] = true; G.snap.errands.got = {"nikon": {"Pip": 1, "Wren": 1, "Otis": 1}, "holga": {"fire": 1, "pine": 1, "lane": 1}}; for q: Array in [["errands", CamPage.errands.bind(G.main.resume)], ["one", CamPage.cameras.bind(G.main.resume, "leica")], ["shelf", Shelf.open.bind("film")]]: (q[1] as Callable).call(); await T.frames(14); G.main.get_viewport().get_texture().get_image().save_png(T.out.path_join("cam_page_%s.png" % q[0]))
