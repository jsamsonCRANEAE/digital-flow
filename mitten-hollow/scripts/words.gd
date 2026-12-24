class_name Words
extends Node
## Twelve words that make the hollow look real, each of which can be taken back (Settings, "Twelve words").
## While the page is open a line runs across the picture: left of it the chosen word is missing, right of it everything is there.

const ALL := 4095
#              the word | what it does here | where to look from, where to look at | time of day
const LIST := [
	["Procedural noise", "Wind ripples in the snow, grain in the logs. Nothing is painted; it is all worked out.", Vector3(14.4, 1.5, 9.4), Vector3(19.0, 0.5, 4.4), 0.28],
	["Normal mapping", "Every tiny square leans its own way, so bark, wool and stone catch the light.", Vector3(3.0, 1.5, 13.7), Vector3(2.6, 1.15, 17.0), 0.06],
	["Roughness map", "Brass shines, wool does not. Even one bell is smooth here and tarnished there.", Vector3(15.9, 1.55, 6.9), Vector3(17.5, 1.38, 6.0), 0.10],
	["Ambient occlusion", "Every gap goes a little dark: under a brim, between two logs, round a boot.", Vector3(-3.4, 1.3, 14.4), Vector3(0.2, 1.4, 17.2), 0.12],
	["Soft directional shadows", "Sharp at the foot, soft at the tip. They put everyone's boots on the ground.", Vector3(7.4, 2.4, 8.6), Vector3(0.6, 0.6, 0.0), 0.16],
	["Subsurface scattering", "Light comes through what is thin: a banner, a scarf, the lip of a drift, Biscuit's ears.", Vector3(19.0, 1.7, -5.8), Vector3(21.0, 2.5, -9.1), 0.18],
	["Planar reflection", "Gives you the pond twice, friends and all.", Vector3(-24.0, 0.8, 3.0), Vector3(-40.0, 0.4, 1.0), 0.10],
	["Water caustics", "Sunlight ripples over the stones, under the ice.", Vector3(-29.4, 1.2, 5.0), Vector3(-31.6, -0.6, 3.2), 0.10],
	["Fresnel rim light", "A bright line along every needle, bobble and tail when the sun is behind.", Vector3(14.5, 1.4, -9.0), Vector3(19.0, 2.8, -17.0), 0.20],
	["Volumetric fog", "Snow mist you can walk through. It lies low, drifts, and lets the sun in.", Vector3(-21.0, 1.7, 9.0), Vector3(-38.0, 1.2, 0.0), 0.99],
	["Emissive bloom", "Now it glows: fire, windows, every bulb on the string.", Vector3(6.4, 1.8, 7.6), Vector3(0.0, 1.3, 0.0), 0.64],
	["ACES filmic tone mapping", "Bright and dark in one picture, the way film would keep them.", Vector3(7.0, 1.9, 8.8), Vector3(0.0, 1.8, -2.0), 0.36],
]
enum {NOISE, BUMP, ROUGH, GAPS, CAST, THROUGH, MIRROR, CAUSTIC, RIM, FOG, BLOOM, ACES}

var showing := -1                 # which word the page is showing, -1 = the page is closed
var line := 0.0; var _t := 0.0; var _tod := 0.0; var beat := false; var held := -1.0       # beat: bloom and tone are for the whole picture, so they come and go instead; held: keep the line there (for pictures)

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = 55; apply()

static func on(k: int) -> bool: return (int(G.cfg.words) >> k) & 1 == 1

## Tell every shader which words are spoken, and where the line is.
func apply() -> void:
	var all := int(G.cfg.words); var right := all; var left := all
	if showing >= 0: right |= 1 << showing; left &= ~(1 << showing)
	var split := showing >= 0 and showing < BLOOM; line = _across() if split else 0.0
	Rays.put("g_words", Vector2i(right, left)); Rays.put("g_wipe", line)
	var env := G.world.env; var whole := all if showing < BLOOM else (left if beat else right)
	if G.rays.lens:
		var l := G.rays.lens; var full: bool = G.pace.shown > 0; var fog := G.world.mist if full else 0.0; var ao := 0.85 if full else 0.0; l.line = line
		if showing == FOG: fog = maxf(fog, 0.8)      # show it as it is on a misty morning
		l.mist = fog if (right >> FOG) & 1 else 0.0; l.gaps = ao if (right >> GAPS) & 1 else 0.0
		l.left = Vector2(fog if (left >> FOG) & 1 else 0.0, ao if (left >> GAPS) & 1 else 0.0) if split else Vector2.ZERO
	env.glow_enabled = (G.pace.shown > 0 or G.rays.fancy) and (whole >> BLOOM) & 1 == 1
	World.tone(env, (whole >> ACES) & 1 == 1)

## The line sways a little, so the eye has something to compare. The page itself covers the left of the picture.
func _across() -> float: return held if held >= 0.0 else 0.68 + 0.13 * sin(_t * 0.9)

func open(k: int) -> void:
	if showing < 0: _tod = G.world.tod
	showing = k; _t = 0.0; beat = false; G.world.set_time(LIST[k][4]); apply()
func close() -> void:
	if showing < 0: return
	showing = -1; beat = false; G.world.set_time(_tod); apply()

func view() -> Transform3D:
	var q: Array = LIST[showing]; var e: Vector3 = q[2]; var a: Vector3 = q[3]; var g := G.world
	e.y += g.ground(e.x, e.z); a.y += g.ground(a.x, a.z); var x := Transform3D(Basis(), e).looking_at(a)
	return x.rotated_local(Vector3.UP, 0.20 if held < 0.0 else 0.0)      # the page is on the left, so what matters stands right of the middle

func _process(dt: float) -> void:
	if showing >= 0: _t += dt; beat = showing >= BLOOM and fmod(_t, 3.0) < 1.2; apply()
	elif G.rays.lens and G.rays.lens.mist > 0.0: G.rays.lens.mist = G.world.mist      # it follows the weather and the hour
