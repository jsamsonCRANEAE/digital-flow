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
static var days: Days
static var words: Words
static var mirror: Mirror
static var friends: Friends
static var player: Player
static var dog: Dog
static var cat: Cat
static var kids: Array[Kid] = []
static var cam: Camera3D
static var noise_tex: Texture2D
static var soft_mat: ShaderMaterial
static var snow_mat: ShaderMaterial        # the same, with an ink line round it

static var cfg := {
	"rumble": 1, "buttons": 0,
	"music": 0.7, "sound": 0.9, "sens": 1.0, "invert": false, "fullscreen": true, "aim_help": true,
	"quality": 2, "blur": 1, "ink": 1, "words": 4095, "fps": false, "lens": true, "smooth": true, "difficulty": 1, "time": 0, "coat": 0, "scarf": 0, "hat": 0,
}
const COATS := [Color("c8433f"), Color("e2a13a"), Color("3f7f6b"), Color("4a6fb5"), Color("8a5aa8"), Color("e58ca0"), Color("6b4a3a"), Color("ece2cf")]
const SCARVES := [Color("f3dfb2"), Color("d9534a"), Color("4fa08b"), Color("5f86d1"), Color("f0b040"), Color("a873c4"), Color("f2f2ef"), Color("35405e")]
const HATS := ["Pom-pom beanie", "Bear ears", "Trapper hat", "Elf cap", "Ear muffs"]
const WARM := Color("d9534a")
const COOL := Color("4a78c4")
const SNOW := Color("e4eaf5")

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
