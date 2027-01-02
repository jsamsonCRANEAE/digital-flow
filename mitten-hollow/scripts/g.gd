class_name G
extends RefCounted
## Shared references, colours and settings.

static var main: Main
static var world: World
static var trails: Trails
static var fx: Fx
static var balls: Balls
static var builds: Builds
static var fight: Fight
static var ui: UI
static var sfx: Sfx
static var rays: Rays
static var pace: Pace
static var near: Near
static var ink: Ink
static var pad: Pad
static var days: Days; static var season: Season
static var words: Words
static var mirror: Mirror
static var friends: Friends
static var party: Party
static var split: Split
static var players: Array[Player] = []     # everybody who plays, whoever lives here first; usually that is just you
static var player: Player                  # the one this moment is about: see be()
static var acting := false                 # are we in the middle of one player's turn? Then small messages are for them alone
static var dog: Dog
static var cat: Cat; static var santa: Santa; static var visit: Visit
static var goods: Goods
static var uni: Unicorn; static var dragon: Dragon; static var herd: Herd; static var house: House; static var lift: Lift; static var peak_game: Downhill; static var naughty: Naughty; static var dark: Darkroom; static var snap: Snap; static var places: Places; static var larder := Larder.new(); static var cook: Cook; static var feast: Feast; static var line: Line; static var grocery: Grocery
static var pets: Pets; static var fish: Fishing
static var kids: Array[Kid] = []
static var cam: Camera3D
static var noise_tex: Texture2D
static var soft_mat: ShaderMaterial
static var snow_mat: ShaderMaterial        # the same, with an ink line round it

static var cfg := {
	"rumble": 1, "buttons": 0, "keys": {}, "talk": 1, "words_at": 0, "ghost": true, "mischief": true, "calm": false, "raw": false, "raw_had": 0, "raw_by": "", "phones": false, "tv_asked": [], "phone_key": "",      # keys: only the buttons you changed (keys.gd); talk: how long words stay (friends.gd); calm: a still picture
	"music": 0.7, "sound": 0.9, "voices": 0.9, "around": 0.9, "menu": 0.9, "even": false, "sens": 1.0, "invert": false, "fullscreen": true, "aim_help": true,
	"quality": 2, "blur": 1, "ink": 1, "words": 4095, "fps": false, "lens": true, "smooth": true, "vsync": true, "limit": 0, "difficulty": 1, "time": 0, "coat": 0, "scarf": 0, "hat": 0, "face": 0, "tone": -1,
	"guests": [[3, 4, 1, 1], [1, 2, 4, 2], [5, 6, 3, 3]], "rivals": false, "game": 0, "close": true, "stacked": false,      # what friends wore last time (coat, scarf, hat, face); one team or two; two views side by side or stacked
}
const COATS := [Color("c8433f"), Color("e2a13a"), Color("3f7f6b"), Color("4a6fb5"), Color("8a5aa8"), Color("e58ca0"), Color("6b4a3a"), Color("ece2cf"), Color("86d6b4"), Color("2e3563"), Color("f07d2e"), Color("b7a2e2")]      # the first eight have always been yours; the others hang in the shops, see goods.gd
const SCARVES := [Color("f3dfb2"), Color("d9534a"), Color("4fa08b"), Color("5f86d1"), Color("f0b040"), Color("a873c4"), Color("f2f2ef"), Color("35405e"), Color("b9d94c"), Color("2fb0bd"), Color("ff7f6a"), Color("5d2c56")]
const HATS := ["Pom-pom beanie", "Bear ears", "Trapper hat", "Elf cap", "Ear muffs", "Antlers", "Rabbit ears", "Top hat", "Star crown", "Flower wreath", "Wizard's hat", "Red felt hat"]
const WARM := Color("d9534a")
const COOL := Color("4a78c4")
const SNOW := Color("e4eaf5")

const FACES := [[1, "6b3f2a", 2], [3, "1f1a1c", 0], [0, "d8a95a", 1], [2, "2c211d", 3], [4, "a34a2f", 0], [1, "8d8792", 2], [3, "2c211d", 2], [2, "6b3f2a", 1]]      # skin, hair, how it is cut
const NAMES := ["Red", "Honey", "Pine", "Blue", "Plum", "Rose", "Cocoa", "Cream", "Mint", "Midnight", "Tangerine", "Lilac"]      # what a coat makes you, when several play

## One to four can play. `player` and `cam` mean whoever is acting; the code that asks only ever has to think of one of them.
static func be(p: Player) -> void: player = p; cam = p.cam; acting = true
## Do something as if it were `p`'s turn, then hand the turn back.
static func turn(p: Player, what: Callable) -> void:
	var was := player; var a := acting; be(p); what.call(); player = was; cam = was.cam; acting = a
static func home() -> void: player = players[0]; cam = player.cam; acting = false
static func nearest(at: Vector3) -> Player:
	var o: Player = null; var inside := House.where(at.x, at.z)      # whoever is on the other side of a door is not near, however few metres it may be
	for p in players: if House.room(p) == inside and (p.position.z > Places.FAR) == (at.z > Places.FAR) and (o == null or p.position.distance_squared_to(at) < o.position.distance_squared_to(at)): o = p
	return o if o else players[0]
## Where somebody is, for everybody out here: whoever has gone in is at the door.
static func out(p: Player) -> Vector3:
	if line and House.room(p) == 2: return line.waiting()
	if grocery and House.room(p) == 3: return grocery.step_out()
	if days and House.here(p): return days.step_out()
	return lift.waiting() if lift and away(p) else p.position      # animals do not take the lift: they wait at the bottom of it
static func away(p: Player) -> bool: return p.mode == "lift" or Peak.on(p) and p.mode not in ["ride", "pillion"]
## Whoever is in the hollow or at home: the ones a bell, a fight or a knock on the door can reach.
static func about() -> Array[Player]: return players.filter(func(p: Player) -> bool: return not Places.there(p) and not (line and line.on_the_way(p))) if places and (places.away or line and line.act == "go") else players
## How far away the nearest player is; how far the nearest eye; and whether anybody can see that spot.
static func far(at: Vector3) -> float: return nearest(at).position.distance_to(at)
static func eyes() -> Array[Camera3D]: return split.eyes if split and split.on else ([players[0].cam] as Array[Camera3D])
static func eye_far(at: Vector3) -> float:
	var o := INF
	for c in eyes(): if c.is_inside_tree(): o = minf(o, c.global_position.distance_to(at))
	return o
static func seen(at: Vector3, within := INF) -> bool:
	for c in eyes(): if c.is_inside_tree() and c.global_position.distance_to(at) < within and c.is_position_in_frustum(at): return true
	return false

static func damp(a: float, b: float, k: float, dt: float) -> float: return lerpf(a, b, 1.0 - exp(-k * dt))
static func dampv(a: Vector3, b: Vector3, k: float, dt: float) -> Vector3: return a.lerp(b, 1.0 - exp(-k * dt))
static func damp_ang(a: float, b: float, k: float, dt: float) -> float: return lerp_angle(a, b, 1.0 - exp(-k * dt))
static func flat(v: Vector3) -> Vector3: return Vector3(v.x, 0, v.z)
static func fwd(yaw: float) -> Vector3: return Vector3(-sin(yaw), 0, -cos(yaw))
static func yaw_of(d: Vector3) -> float: return atan2(-d.x, -d.z)

static func soft(fuzz := 0.5) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/soft.gdshader")
	m.set_shader_parameter("fuzz", fuzz)
	return m
static func lined(fuzz := 0.5) -> ShaderMaterial: var m := soft(fuzz); m.next_pass = Ink.hull(); return m
