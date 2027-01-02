class_name Stuff
extends RefCounted
## What you pack, throw, roll and build with. In winter and in the first thaw that is snow. In summer it is hay, in autumn leaves: as soft, as harmless, and it
## flies just the same, so every game stays as it was. Up on the hill there is always snow. The cubes are recoloured where they are (`thaws` 4 in soft.gdshaderinc),
## so whatever you have built turns into the other thing as the season walks past it, and back again. Here are its colours, its bits, and its names.

enum {SNOW, HAY, LEAVES}
const BITS := {HAY: [Color("d9b45a"), Color("c09a3c"), Color("ead08a"), Color("a8bb4c")], LEAVES: [Color("d2702a"), Color("b8401e"), Color("e3a53a"), Color("8a5230"), Color("d88f2c")]}
static func at(p: Vector3) -> int:
	var z := G.season; if z == null or z.idle(): return SNOW
	var s := z.at(p.x, p.z); return SNOW if s < Season.SUMMER or Season.hill(p.x, p.z) > 0.5 else (HAY if s == Season.SUMMER else LEAVES)
static func bit(kind: int) -> Color: return (BITS[kind] as Array).pick_random()

## The balls in the corner of the screen: the light side and the dark one.
static func tone(k: Kid, light: bool) -> Color: return [[Color("b9cbee"), Color.WHITE], [Color("c09a3c"), Color("ecd28a")], [Color("b8481e"), Color("eb9a3c")]][at(k.position)][int(light)]

## What flies when a ball bursts, a wall gives way, or somebody throws themselves into it. False: it is snow, and fx.gd knows how that looks.
static func burst(p: Vector3, n: Vector3, power: float) -> bool:
	var k := at(p); if G.world.on_water(p.x, p.z) and p.y < World.ICE_Y + 0.25: G.fish.view.splash(Vector3(p.x, World.ICE_Y, p.z), clampf(power * 0.6, 0.3, 1.2)); return true
	if k == SNOW: return false
	for i in int(17 * power): G.fx.emit(Fx.CLUMP, p + Fx.rnd(0.12), n * randf_range(0.4, 1.9) + Fx.rnd(1.7) * power + Vector3.UP * randf_range(0.5, 1.8), randf_range(0.6, 1.5), randf_range(0.022, 0.062) * minf(power, 1.5), 2.6, 1.9, 0.0, bit(k))
	return true

# ---------------------------------------------------------------- what it is called
## The same words in the same places all year, and here is what they are called now. Longer ones first.
const NAMES := {
	HAY: [["knock the snow off", "knock the straw off"], ["snowball fight", "hay fight"], ["snowballs", "hay balls"], ["snowball", "hay ball"], ["snowmen", "scarecrows"], ["snowman", "scarecrow"], ["snow walls", "hay walls"], ["snow wall", "hay wall"], ["snow angel", "grass angel"], ["pack snow,", "pack hay,"], ["out of snow", "out of hay"], ["deeper snow", "dry grass"], ["the most snow", "the most grass"], ["cold noses", "warm noses"]],
	LEAVES: [["knock the snow off", "knock the leaves off"], ["snowball fight", "leaf fight"], ["snowballs", "leaf balls"], ["snowball", "leaf ball"], ["snowmen", "leaf men"], ["snowman", "leaf man"], ["snow walls", "leaf walls"], ["snow wall", "leaf wall"], ["snow angel", "leaf angel"], ["pack snow,", "pack leaves,"], ["out of snow", "out of leaves"], ["deeper snow", "dry ground"], ["the most snow", "the most leaves"]]}
static var plain := false        # true while a page is written that is about another day: a snowman in the diary stays one
static func of_season(s: int) -> int: return HAY if s == Season.SUMMER else (LEAVES if s == Season.AUTUMN else SNOW)
## Any line that is shown now, in today's words.
static func re(s: String) -> String:
	if plain or G.season == null or G.season.now < Season.SUMMER: return s
	if G.player and G.main.state == "play" and Season.hill(G.player.position.x, G.player.position.z) > 0.5: return s      # there is snow where you are
	return called(s, of_season(G.season.now))
## The same for a day that has its season written down.
static func as_of(s: String, season: String) -> String: return called(s, of_season(maxi(0, Season.NAMES.find(season))))
static func called(s: String, kind: int) -> String:
	if kind == SNOW or not s.containsn("snow"): return s
	var old := " once " in s or "first morning" in s      # somebody remembers a winter
	for q: Array in NAMES[kind]:
		if old and (q[0] as String).begins_with("snowm"): continue
		s = s.replace(q[0], q[1]).replace((q[0] as String).to_upper(), (q[1] as String).to_upper()).replace((q[0] as String).substr(0, 1).to_upper() + (q[0] as String).substr(1), (q[1] as String).substr(0, 1).to_upper() + (q[1] as String).substr(1))
	return s
