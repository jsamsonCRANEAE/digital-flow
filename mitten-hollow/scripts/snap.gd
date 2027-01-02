class_name Snap
extends Node
## Taking pictures. Everybody raises their own camera, whenever they like, while the others play on. What is in the picture, and what it is doing, is worked
## out from where everybody stands: that is how the film shop knows a good one. What the cameras and films are: gear.gd. How a picture is made: darkroom.gd.

const SLOW := 0.42               # how fast you walk with your eye on the finder
static var here := "user://album"; static var out := ""      # small prints for the wall and the album; the real ones go where the PC keeps its pictures (or to `out`)
var cams := {}; var wall: Array = []; var bags: Array = range(Party.MOST).map(func(_i: int) -> Dictionary: return {"cam": "", "film": "gold"})      # earned and bought by all of you; in whose hands: by colour, like clothes
var album: Array = []; var taken := 0; var of := {}; var views := {}; var errands := Errands.new(); var told := false; var taught := false; var _live := {}

func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE

# ---------------------------------------------------------------- up and down
func up(p: Player) -> bool: return of.has(p)
func bag(p: Player) -> Dictionary: return bags[p.peg]
func cam_of(p: Player) -> String:
	var b := bag(p); if not cams.has(b.cam): b.cam = cams.keys()[-1] if not cams.is_empty() else ""
	return b.cam
func film_of(p: Player) -> String:
	var c: Dictionary = Gear.CAMERAS[cam_of(p)]; if c.has("only"): return c.only
	var b := bag(p); if b.film != "gold" and not G.goods.has("f_" + str(b.film)): b.film = "gold"
	return b.film
static func may(p: Player) -> bool: return p.mode in ["free", "sit", "rest", "lift", "sleigh", "pillion"] and not p.in_fight and not G.naughty.busy(p) and G.fight.state in ["off", "play"] and p.plop <= 0.0 and G.house.tv.holder != p
## The button. Says no if nobody has a camera yet: then it only hides everything, as it always did.
func toggle(p: Player) -> bool:
	if cams.is_empty(): return false
	if p == null: return true
	_who = p; _long = 0.0
	if up(p): lower(p)
	elif may(p): raise_(p)
	return true
func raise_(p: Player) -> void:
	var id := cam_of(p); var c: Dictionary = Gear.CAMERAS[id]; of[p] = {"id": id, "cam": c, "film": Gear.FILMS[film_of(p)], "n": c.stops[mini(1, c.stops.size() - 1)], "focus": 3.0, "real": 3.0, "t": 0.0, "blink": 0.0, "cool": 0.25}; p.charge = -1.0; p.pack_t = -1.0; p.crouch = false
	if not _quiet: G.sfx.play("cam_up", p.position, -12.0)
	if G.friends.talker == p: G.friends.stop()
	_aim(p, 99.0); _glass(p, true); var host: Control = G.split.panes[p.seat] if G.split.on and p.seat < G.split.panes.size() else G.ui.hud
	if views.has(p) and is_instance_valid(views[p]): views[p].queue_free()
	views[p] = Finder.make(p, host); CamBuild.hold(p, id, true)
	if _quiet: return
	if not told: told = true; G.turn(p, func() -> void: G.ui.toast("%s takes the picture, %s puts the camera down." % [Keys.of("throw", p), Keys.of("photo", p)], 6.0))
	elif not taught and c.stops.size() > 1: taught = true; G.turn(p, func() -> void: G.ui.toast("%s holds the focus. %s and %s open and close the lens." % [Keys.of("pack", p), Keys.of("run", p), Keys.of("wall", p)], 7.0))
func lower(p: Player) -> void:
	if not up(p): return
	_glass(p, false); of.erase(p); CamBuild.hold(p, "", false); if not _quiet: G.sfx.play("cam_up", p.position, -16.0, 0.85)
func lose(p: Player) -> void: lower(p); _live.erase(p); if views.has(p): if is_instance_valid(views[p]): views[p].queue_free()
func stop() -> void: for p: Player in of.keys(): lower(p)
## Somebody came or went, and the views have been dealt out anew: every camera that was up is up again, in the right part of the screen.
var _quiet := false
func again() -> void:
	_quiet = true; for p: Variant in of.keys():
		if not is_instance_valid(p) or not p in G.players: of.erase(p); continue
		var o: Dictionary = of[p]; lower(p); raise_(p); for k: String in ["n", "focus", "real", "t", "cool"]: of[p][k] = o[k]
	_quiet = false
## A camera you look through shows what the lens shows, wide open. The others have a window of their own, where everything is sharp.
func _glass(p: Player, on: bool) -> void:
	if not G.rays.fancy: return
	p.cam.compositor = null; var o: Dictionary = of.get(p, {}); var through: bool = on and o.cam.finder in ["split", "waist", "prism"] and G.cfg.quality > 0
	if through and not _live.has(p): var g := Glass.new(); g.plain = true; _live[p] = g
	if through: _live[p].samples = [24.0, 24.0, 40.0, 56.0][clampi(G.cfg.quality, 0, 3)]; _live[p].cam = o.cam; _live[p].film = o.film; _live[p].n = o.cam.f[0]
	if G.split.on and p.seat < G.split.eyes.size():
		var c: Compositor = G.split.eyes[p.seat].compositor; var l: Lens = G.rays.twins[p.seat]; var fx: Array[CompositorEffect] = [l]; if through: fx.append(_live[p])
		if c: c.compositor_effects = fx
	elif through: var c := Compositor.new(); c.compositor_effects = [G.rays.lens, _live[p]]; p.cam.compositor = c

# ---------------------------------------------------------------- hands and eyes
var _who: Player; var _long := 0.0; var news := false; var _hint := 60.0
func step(dt: float) -> void:
	if _who: # keep the button down, and everything on the screen goes away, as it did before there were cameras. Not while others are looking at it, too
		_long += dt; if not is_instance_valid(_who) or not _who.on("photo") or G.party.together(): _who = null
		elif _long > 0.7: lower(_who); G.ui.photo_l.who = _who; G.main.photo = true; _who = null
	if not news and cams.is_empty() and G.goods.been and G.main.state == "play" and G.days.n > 1: # once, and never again
		_hint -= dt; if _hint < 0.0: _hint = 9.0; var q := G.players[0]; if G.ui.quiet() and q.mode == "free" and not q.in_fight and not House.here(q): news = true; G.turn(q, func() -> void: G.ui.toast("Somebody new has moved in on Lantern Lane. The sign says: Silver & Light.", 7.0)); G.main.save_game()
	if _due > 0.0: _due -= dt; if _due <= 0.0: G.main.save_game()
	for p: Variant in of.keys():
		if not is_instance_valid(p) or not p in G.players: of.erase(p); continue
		if not may(p) or G.main.state != "play" or G.fight.state != "off" and p.in_fight: lower(p); continue
		var o: Dictionary = of[p]; o.t += dt; o.cool = maxf(0.0, o.cool - dt); o.blink = maxf(0.0, o.blink - dt * 9.0); _aim(p, dt); if randf() < dt * 0.22: _show_off(p)
var _due := 0.0                  # pictures are written down a moment later, and several of them at once
## Point a camera at a friend for a while, and sooner or later somebody hops.
func _show_off(p: Player) -> void:
	var xf := place(p); var l := G.main.npcs.filter(func(n: Npc) -> bool: var d := n.position + Vector3.UP * 0.7 - xf.origin; return n.mode == "free" and n.grounded and not n.in_fight and n != G.friends.who and n.stun <= 0.0 and House.here(n) == House.here(p) and d.length() < 11.0 and d.normalized().dot(-xf.basis.z) > 0.93)
	if not l.is_empty(): var n: Npc = l.pick_random(); n.hop(); n.cheer = 0.9
## Called instead of everything else a player's hands do.
func hands(p: Player, _dt: float) -> void:
	var o: Dictionary = of[p]; p.wish = p.wish * SLOW if p.mode == "free" else Vector3.ZERO; p.run = false; p.charge = -1.0; p.pack_t = -1.0; p._want_throw = false; o.hold = p.on("pack"); p.idle = 0.0; if p.mode == "free": p.face = p.cam_yaw      # you look where you are looking, and nobody turns your head while you wait for the moment
	var s: Array = o.cam.stops; var i := s.find(o.n)
	if p.hit("wall") and i < s.size() - 1: o.n = s[i + 1]; G.sfx.play("clink", p.position, -18.0, 1.6)
	elif p.hit("run") and i > 0: o.n = s[i - 1]; G.sfx.play("clink", p.position, -18.0, 1.8)
	if p.hit("throw") and o.cool <= 0.0 and o.t > 0.2: shoot(p)
func offer(p: Player) -> Array:
	var o: Dictionary = of[p]; var a := []; var fits := films_for(o.id)
	if fits.size() > 1: a = ["interact", "Film: %s" % Gear.named(Gear.FILMS[fits[(fits.find(film_of(p)) + 1) % fits.size()]]), next_film.bind(p)]
	if cams.size() > 1: a += (["roll"] if a.size() > 0 else ["interact"]) + ["Camera: %s" % Gear.named(Gear.CAMERAS[_after(o.id)]), next_cam.bind(p)]
	return a
func films_for(id: String) -> Array: return [Gear.CAMERAS[id].only] if Gear.CAMERAS[id].has("only") else Gear.ROLLS.filter(func(f: String) -> bool: return f == "gold" or G.goods.has("f_" + f))
func next_film(p: Player) -> void:
	var l := films_for(of[p].id); bag(p).film = l[(l.find(film_of(p)) + 1) % l.size()]; of[p].film = Gear.FILMS[bag(p).film]; G.sfx.play("cam_wind", p.position, -10.0, 1.2); G.ui.toast("%s. %s" % [Gear.named(of[p].film), of[p].film.say], 3.0, true)
func _after(id: String) -> String: var l := Gear.ORDER.filter(func(c: String) -> bool: return cams.has(c)); return l[(l.find(id) + 1) % l.size()]
func next_cam(p: Player) -> void: bag(p).cam = _after(of[p].id); var t: float = of[p].t; lower(p); raise_(p); of[p].t = minf(t, 0.1); G.ui.toast("%s, %s. %s" % [Gear.named(of[p].cam), Gear.lens_of(of[p].cam), of[p].cam.say], 3.5, true)
## Where the eye is. With the one you look down into, the camera hangs in front of your coat.
func place(p: Player) -> Transform3D:
	if G.fish.posing(p): return G.fish.stand(p)
	var h: float = {"sit": 0.74, "rest": 0.42, "lift": 0.80, "sleigh": 1.05, "pillion": 1.0}.get(p.mode, 1.02 if not p.crouch else 0.58); if of[p].cam.finder == "waist" and p.mode == "free": h = 0.74 if not p.crouch else 0.44
	var b := Basis(Vector3.UP, p.cam_yaw) * Basis(Vector3.RIGHT, p.cam_pitch); return Transform3D(b, p.shown() + Vector3.UP * h * p.size + G.fwd(p.cam_yaw) * 0.34)
func view_size(p: Player) -> Vector2: return (G.split.panes[p.seat] as Control).size if G.split.on and p.seat < G.split.panes.size() else get_viewport().get_visible_rect().size
## Sets the player's eye, each time a picture is drawn.
func look(p: Player) -> void:
	var o: Dictionary = of[p]; var k := smoothstep(0.0, 1.0, o.t / 0.22); var sz := view_size(p); p.cam.global_transform = p.cam.global_transform.interpolate_with(place(p), k); p.cam.fov = lerpf(p.cam.fov, Finder.fov(o.cam, sz, o.focus), k)
	if _live.has(p): var g: Glass = _live[p]; g.focus = o.focus; g.across = Finder.box(o.cam, Vector2(1, 1) * 1.0 * sz).size.x / sz.x
## A long lens makes your hands quicker than you think. So they become slower with it.
func steady(p: Player) -> float: return clampf(tan(deg_to_rad(Gear.fov(of[p].cam)) * 0.5) / tan(deg_to_rad(29.0)), 0.25, 1.0) if up(p) else 1.0

# ---------------------------------------------------------------- focus
## Whatever is in the middle, you turn the ring until it is sharp. Hold it, and it stays there while you look elsewhere.
func _aim(p: Player, dt: float) -> void:
	var o: Dictionary = of[p]; var c: Dictionary = o.cam; var xf := place(p); var z := ahead(p, xf); o.real = clampf(z, 0.2, 60.0)
	if c.has("fixed"): o.focus = c.fixed; o.real = o.focus; return
	if o.get("hold", false): return
	var to := clampf(z, float(c.near), 60.0); if o.id == "holga": to = [1.0, 2.0, 6.0, 20.0].reduce(func(a: float, b: float) -> float: return a if absf(1.0 / a - 1.0 / to) < absf(1.0 / b - 1.0 / to) else b)      # four little pictures on the ring: one person, three, a crowd, a mountain
	o.focus = 1.0 / lerpf(1.0 / float(o.focus), 1.0 / to, 1.0 - exp(-7.0 * dt))
## How far it is to what lies in the middle of the picture, straight ahead.
func ahead(p: Player, xf: Transform3D) -> float:
	var f := -xf.basis.z; var best := INF; var room := tan(deg_to_rad(Gear.fov(of[p].cam)) * 0.5) * 0.34      # a face need not be quite in the middle: somebody may be hopping
	for q: Array in everybody(p):
		var d: Vector3 = q[2] - xf.origin; var z := d.dot(f); if z < 0.15 or z > best: continue
		if (d - f * z).length() < float(q[3]) * 0.50 + z * room: best = z
	var t := 0.3; while t < minf(best, 45.0):
		var at := xf.origin + f * t; if House.has(at.x, at.z) == House.here(p) and (at.y < (House.floor_at(at.x, at.z) if House.here(p) else G.world.ground(at.x, at.z)) or not House.here(p) and not G.world.touch(at, 0.03).is_empty() or House.here(p) and not House.clear(at)): return t
		t += 0.12 + t * 0.03
	return best if best < INF else 60.0
## Everybody and everything with a face, or as good as one: [kind, name, where the middle of it is, how tall, the thing itself].
func everybody(but: Player) -> Array:
	var o := []; var inside := House.here(but)
	for k: Kid in G.kids: if k != but and House.here(k) == inside: o.append(["friend" if k is Npc else "player", k.kname, k.position + Vector3.UP * (k.height_now() * 0.62 if k.mode != "angel" else 0.15), k.height_now() * 0.9, k])
	if G.santa.visible: o.append(["santa", "Santa", G.santa.position + Vector3.UP * 0.9, 1.3, G.santa])
	for k: Keeper in G.main.keepers.values(): if k.position.distance_squared_to(but.position) < 900.0 and not inside: o.append(["keeper", k.kname, k.position + Vector3.UP * 0.7, 1.0, k])
	if House.here(G.dog) == inside: o.append(["animal", "Biscuit", G.dog.position + Vector3.UP * 0.32, 0.6, G.dog])
	if G.cat.met and House.here(G.cat) == inside: o.append(["animal", G.cat.title if G.cat.title != "" else "the cat", G.cat.position + Vector3.UP * 0.2, 0.4, G.cat])
	if G.uni.met and not inside: o.append(["animal", G.uni.called(), G.uni.position + Vector3.UP * 0.75, 1.3, G.uni])
	if G.dragon.met and not inside: o.append(["animal", G.dragon.called(), G.dragon.position + Vector3.UP * 1.0, 1.8, G.dragon])
	for w: Node3D in G.herd.out: if not inside: o.append(["wild", w.title if w.met else "a unicorn", w.position + Vector3.UP * 0.75, 1.3, w])
	for q: Node3D in G.pets.all: if House.here(q) == inside: o.append(["animal", str(q.get("title") if q.get("title") else "somebody small"), q.position + Vector3.UP * 0.15, 0.3, q])
	if SeaLife.me and not inside: o.append_array(SeaLife.me.faces(but))      # seals, birds, a whale
	o.append_array(G.grocery.folk.faces(but)); return o + G.fish.subjects(but)

# ---------------------------------------------------------------- click
## How much light there is, the way photographers count it: a sunny snowfield is 15, a room in the evening 6.
func light(p: Player) -> float: return 6.5 if House.here(p) else lerpf(15.0, 5.0, smoothstep(0.0, 0.85, G.world.night))
func secs(p: Player) -> float: var o: Dictionary = of[p]; return Gear.speed(o.cam, o.film, o.n, light(p))
## What is in the picture: who, how large, whether it is sharp, what it is doing, and where in the frame (0 to 1).
func seen(p: Player, xf: Transform3D) -> Array:
	var o: Dictionary = of[p]; var c: Dictionary = o.cam; var half := tan(deg_to_rad(Gear.fov(c, o.focus)) * 0.5); var a: float = (c.film as Vector2).x / (c.film as Vector2).y; var l := []
	for q: Array in everybody(p):
		var v: Vector3 = xf.affine_inverse() * (q[2] as Vector3); var z := -v.z; if z < 0.25: continue
		var at := Vector2(v.x / (z * half * a), -v.y / (z * half)); if absf(at.x) > 1.0 or absf(at.y) > 1.0 or not House.here(p) and G.world.blocked(xf.origin, _front(q)): continue
		l.append({"kind": q[0], "name": q[1], "size": float(q[3]) / (2.0 * z * half), "sharp": Gear.clear(c, o.n, o.focus, z), "at": at * 0.5 + Vector2.ONE * 0.5, "far": z, "doing": Errands.doing(q[4])})
	l.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.size > y.size); return l
## Shopkeepers stand behind their counter, which is inside the shop. What matters is whether you can see in.
func _front(q: Array) -> Vector3: return q[2] if q[0] != "keeper" else q[2] + G.fwd((q[4] as Keeper).yaw) * (1.8 if (q[4] as Keeper).id in ["flowers", "books"] else 0.9)
func shoot(p: Player) -> void:
	var o: Dictionary = of[p]; var xf := place(p); var what := seen(p, xf); var t := secs(p); var id: String = o.id; var film := film_of(p); o.cool = 1.1 if id != "sx70" else 2.2; o.blink = 1.0 if o.cam.finder in ["split", "waist", "prism"] else 0.25
	G.sfx.play({"leica": "cam_soft", "insta": "cam_leaf", "holga": "cam_leaf", "hassel": "cam_big", "sx70": "cam_big"}.get(id, "cam_slr"), p.position, -3.0); G.pad.buzz(0.15, 0.3, 0.07, p); var seat := p.seat; var name_ := p.kname; var n: float = o.n; var focus: float = o.focus
	var place_ := Errands.where(p, xf, what); var im: Image = await G.dark.expose(p.cam, xf, o.cam, o.film, n, focus, 1.0 / t, seat); if im == null or not is_instance_valid(p): return
	G.sfx.play("cam_motor" if id == "sx70" else "cam_wind", p.position, -7.0); _number(); var e := {"n": taken, "cam": id, "film": film, "f": n, "t": t, "by": name_, "day": G.days.n, "who": what.slice(0, 6).map(func(q: Dictionary) -> String: return q.name), "where": place_, "w": im.get_width(), "h": im.get_height()}
	album.append(e); G.cook.photo(p, int(e.n)); if album.size() == 1: _first(e)
	_keep(im, e, func(small: Image) -> void: if views.has(p) and is_instance_valid(views[p]): (views[p] as Finder).show_(ImageTexture.create_from_image(small), caption(e), id == "sx70"))
	G.turn(p, func() -> void: G.main.task("photo"); errands.look(what, place_, e)); _due = 1.5
## The next number that no picture on this PC has had, even if somebody has begun again since, or has an older save back: nothing is ever printed over.
var _seen := ""
func _number() -> void:
	if _seen != here:
		_seen = here; if DirAccess.dir_exists_absolute(here): for f: String in DirAccess.get_files_at(here): taken = maxi(taken, int(f.get_basename()))
		if (not G.main.bot or out != "") and DirAccess.dir_exists_absolute(folder()): for f: String in DirAccess.get_files_at(folder()): if f.begins_with("Mitten Hollow "): taken = maxi(taken, int(f.trim_prefix("Mitten Hollow ").get_slice(",", 0)))
	taken += 1; while FileAccess.file_exists(Snap.file({"n": taken})): taken += 1
## Your first picture hangs itself. Every other one waits to be chosen.
func _first(e: Dictionary) -> void:
	if wall.is_empty(): wall.resize(Gallery.PLACES.size()); wall.fill(0)
	wall[2] = e.n
## What somebody would write under it.
static func caption(e: Dictionary) -> String:
	var l: Array = e.who; var s := ""
	if l.size() == 1: s = Friends._cap(l[0])
	elif l.size() == 2: s = "%s and %s" % [Friends._cap(l[0]), l[1]]
	elif l.size() > 2: s = "%s, %s and %s" % [Friends._cap(l[0]), l[1], ("%d more" % (l.size() - 2)) if l.size() > 3 else l[2]]
	elif e.where != "": s = Friends._cap(Errands.PLACE.get(e.where, [e.where])[0])
	return s if s != "" else "Day %d" % e.day

# ---------------------------------------------------------------- keeping them
static func folder() -> String:
	if out != "": return out
	var d := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES); return d.path_join("Mitten Hollow") if d != "" and DirAccess.dir_exists_absolute(d) else HOME
static func file(e: Dictionary) -> String: return "%s/%04d.jpg" % [here, e.n]
func _keep(im: Image, e: Dictionary, then := Callable()) -> void:
	var write: bool = not G.main.bot or out != ""; var big := folder(); var small := Snap.file(e); var c := ("Mitten Hollow %04d, %s, %s.jpg" % [e.n, Gear.named(Gear.CAMERAS[e.cam]), Gear.named(Gear.FILMS[e.film])]).validate_filename(); if write: e.file = c
	G.dark.aside(Snap._print.bind(im, small, big, c) if write else Snap._small.bind(im, ""), func(s: Variant) -> void:
		if s is Array: _filed(e, s)
		var pic: Image = s[0] if s is Array else s; if then.is_valid(): then.call(pic)
		var i := wall.find(int(e.n)); if i >= 0: G.house.wall.put(i, e, pic))
func _filed(e: Dictionary, s: Array) -> void:
	e.erase("file"); if s[1] != "": e.file = s[1]
	if s[2]: e.home = true; if not _sorry: _sorry = true; G.ui.toast("Windows would not let the game into your Pictures folder, so the picture is in the folder of your save.", 7.0)
var _sorry := false
## Everything in one go, so that a picture is whole even if the game is closed a moment later: [small, name of the large one, kept at home?]
static func _print(im: Image, small: String, dir: String, name_: String) -> Array:
	var s := _small(im, small); var n := _large(im, dir, name_); if n != "": return [s, n, false]
	n = _large(im, HOME, name_); return [s, n, n != ""]
const HOME := "user://pictures"
static func _small(im: Image, to: String) -> Image:
	im.convert(Image.FORMAT_RGB8); var s := im.duplicate() as Image; var k := 560.0 / maxf(s.get_width(), s.get_height()); s.resize(maxi(1, roundi(s.get_width() * k)), maxi(1, roundi(s.get_height() * k)), Image.INTERPOLATE_LANCZOS)
	if to != "": DirAccess.make_dir_recursive_absolute(to.get_base_dir()); s.save_jpg(to, 0.90)
	return s
## The name it got, or nothing if the disk would not have it.
static func _large(im: Image, dir: String, name_: String) -> String:
	DirAccess.make_dir_recursive_absolute(dir); var f := dir.path_join(name_); var i := 1
	while FileAccess.file_exists(f): i += 1; f = dir.path_join("%s (%d).jpg" % [name_.get_basename(), i])
	return f.get_file() if im.save_jpg(f, 0.93) == OK else ""
func dump() -> Dictionary: return {"cams": cams, "wall": wall, "bags": bags, "album": album, "taken": taken, "told": told, "taught": taught, "news": news, "errands": errands.dump()}
func restore(d: Dictionary) -> void:
	stop(); cams = (d.get("cams", {}) as Dictionary).duplicate(); for k: String in cams.keys(): if not Gear.CAMERAS.has(k): cams.erase(k)
	var b: Array = d.get("bags", []); for i in bags.size(): bags[i] = {"cam": str(b[i].get("cam", "")), "film": str(b[i].get("film", "gold"))} if i < b.size() and b[i] is Dictionary else {"cam": "", "film": "gold"}
	album = (d.get("album", []) as Array).filter(func(e: Variant) -> bool: return e is Dictionary and e.has("n") and Gear.CAMERAS.has(e.get("cam", "")) and Gear.FILMS.has(e.get("film", ""))); taken = int(d.get("taken", 0)); _seen = ""; for e: Dictionary in album: taken = maxi(taken, int(e.n))
	told = bool(d.get("told", false)); taught = bool(d.get("taught", false)); news = bool(d.get("news", false)); _hint = 60.0; errands.restore(d.get("errands", {}))
	wall = []; var w: Array = d.get("wall", []); for i in Gallery.PLACES.size(): wall.append(int(w[i]) if i < w.size() and album.any(func(e: Dictionary) -> bool: return int(e.n) == int(w[i])) else 0)
	if G.house: G.house.wall.hang()
