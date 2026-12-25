class_name Lesson
extends Node
## The first few minutes, by doing: walk, pet Biscuit, throw, pack, roll. One line at a time, and it stays until you have done it. What you
## have done before anybody asked is never explained. It steps aside for messages, talks, fights and pages, and every step is remembered.
## Guests who log in get a short one of their own (they know Biscuit from the others).
##
## G.cfg.learned: {whose clothes they are ("0" lives here, "1" to "3" are guests): [what they have done]}. A save from before 4.0 has none: everybody
## in it knows their way about.
##
## For the opening (art): set `hold` to true while it plays and to false when it is over or somebody pressed a button. Until then the lesson does not
## begin, the display is hidden and no message runs out. The same is true for as long as the state is anything but "play".

const STEPS := ["walk", "pet", "throw", "pack", "roll"]; const SHORT := ["walk", "throw", "pack"]
const LINES := {"walk": "Walk with {walk} and look with {look}", "pet": "Biscuit is waiting. Go up to him and press {interact}", "throw": "Hold {throw} to wind up, let go to throw", "pack": "Hold {pack} to pack more snowballs", "roll": "Press {roll} and walk: a snowball grows as it rolls"}
const HUSH := 110.0              # so long everybody else waits with their small talk, however slowly you go
var hold := false
var _on := {}                    # player -> what we have seen them do, and their card
var _t := 0.0

# ---------------------------------------------------------------- who knows what
static func _book(p: Player) -> Array: var b: Variant = G.cfg.learned.get(str(p.peg), []) if G.cfg.get("learned") is Dictionary else null; return b if b is Array else []
static func knows(p: Player, what: String) -> bool: return not G.cfg.has("learned") or what in _book(p)
static func learn(p: Player, what: String) -> void:
	if knows(p, what): return
	if not G.cfg.learned is Dictionary: G.cfg.learned = {}
	G.cfg.learned[str(p.peg)] = _book(p) + [what]; G.main.save_cfg()
static func steps(p: Player) -> Array: return STEPS if p.peg == 0 else SHORT
## The step this player is at, or "".
static func at(p: Player) -> String:
	for s: String in steps(p): if not knows(p, s): return s
	return ""
## The first morning of all, or a morning on which it was not finished.
func begin() -> void: _t = 0.0; G.main._guide = 0 if at(G.players[0]) == "" else 1

func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE
func _process(dt: float) -> void:
	for p: Variant in _on.keys(): if not is_instance_valid(p) or not p in G.players: if is_instance_valid(_on[p].card): _on[p].card.queue_free()
	for p: Variant in _on.keys(): if not is_instance_valid(p) or not p in G.players: _on.erase(p)
	if G.main.state != "play" or hold: return
	_t += dt; if G.main._guide > 0: G.main._guide = 0 if at(G.players[0]) == "" else (1 if _t < HUSH else 2)
	for p in G.players: _watch(p, dt); _show(p, dt)

# ---------------------------------------------------------------- watching
func _of(p: Player) -> Dictionary:
	if not _on.has(p): _on[p] = {"walked": 0.0, "charge": -1.0, "ammo": p.ammo, "flicks": 0, "packing": false, "step": "", "text": "", "ok": 0.0, "rest": 1.2, "card": null, "host": null}
	return _on[p]
func _watch(p: Player, dt: float) -> void:
	var o := _of(p); if not G.cfg.has("learned"): return
	if p.mode == "free" and p.wish.length() > 0.1: o.walked += p.vel.length() * dt; if o.walked > 2.0: learn(p, "walk")
	if G.dog.pet > 0.0 and G.dog.pal == p: learn(p, "pet")
	if o.charge >= 0.0 and p.charge < 0.0 and p.ammo < o.ammo: # a flick of the wrist counts, too, but only the third
		o.flicks += 1; if o.charge >= 0.5 or o.flicks > 2: learn(p, "throw")
	if o.packing and p.ammo > o.ammo: learn(p, "pack")
	if p.mode == "roll" and p.roll.get("r", 0.0) >= 0.24: learn(p, "roll")
	if p.mode == "angel": learn(p, "angel")
	if p.crouch: learn(p, "duck")
	o.charge = p.charge; o.ammo = p.ammo; o.packing = p.pack_t >= 0.0 and p.on("pack")

# ---------------------------------------------------------------- the card
func _show(p: Player, dt: float) -> void:
	var o := _of(p); var host: Node = G.split.panes[p.seat] if G.split.on and p.seat < G.split.panes.size() else G.ui; var step: String = o.step
	if o.ok > 0.0: # done! It stays a moment with a tick in its box
		o.ok -= dt; if o.ok <= 0.0: o.step = ""; o.rest = 0.7
	elif step != "" and knows(p, step): o.ok = 1.1; _tick(o); G.turn(p, func() -> void: G.sfx.ui("done", -7.0, 1.15))
	elif step == "": o.rest -= dt; if o.rest <= 0.0: o.step = at(p)
	var up: bool = o.step != "" and not p.in_fight and p.mode in ["free", "roll"] and G.friends.talker != p and G.ui.news(p, host).idle() and not G.main.photo
	if o.step == "" and not is_instance_valid(o.card): return
	if o.step != "": _write(p, o, host)
	if is_instance_valid(o.card): o.card.modulate.a = move_toward(o.card.modulate.a, 1.0 if up else 0.0, dt * 5.0); o.card.visible = o.card.modulate.a > 0.0
## What it says, with the buttons this player holds in their hand right now.
static func line(p: Player, step: String) -> String:
	var h := Keys.hand(p); var t: String = LINES[step].replace("{walk}", "{%s}" % Keys.said("walk", h)).replace("{look}", "{%s}" % ("Mouse" if h == "k" else Keys.said("look", h)))
	for a: String in ["interact", "throw", "pack", "roll"]: t = t.replace("{%s}" % a, "{%s}" % Keys.of(a, p))
	return t
func _write(p: Player, o: Dictionary, host: Node) -> void:
	var t := line(p, o.step); if is_instance_valid(o.card) and o.text == t and o.host == host: return
	if is_instance_valid(o.card): o.card.queue_free()
	var small: bool = host != G.ui; var c := G.ui.panel(UI.PAPER, 20, 7 if small else 9); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8); c.add_child(h); o.card = c; o.text = t; o.host = host
	h.add_child(_box(o.ok > 0.0)); var sz := 17 if small else 20
	for q: String in t.split("{"):
		var k := q.split("}"); if k.size() > 1: var cap := G.ui.label(k[0], sz - 2, Color.WHITE, 700); cap.add_theme_stylebox_override("normal", UI.sb(UI.ROSE, 9, 5, 0)); cap.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(cap)
		var rest := k[-1].strip_edges(); if rest != "": h.add_child(G.ui.label(rest, sz, UI.INK, 500))
	G.ui.dock(c, Control.PRESET_CENTER_BOTTOM, Vector2(0, -112 if small else -136), host if small else G.ui.hud); c.modulate.a = 0.0
static func _box(done: bool) -> Control: var b := G.ui.tick_row("", done); b.get_child(1).free(); b.size_flags_vertical = Control.SIZE_SHRINK_CENTER; return b
func _tick(o: Dictionary) -> void:
	if not is_instance_valid(o.card): return
	var h: Node = o.card.get_child(0); h.get_child(0).free(); var b := _box(true); h.add_child(b); h.move_child(b, 0)
## What stands on a player's card, for checks: "" when there is none to be seen.
func card(p: Player) -> String: var o := _of(p); return o.text.replace("{", "").replace("}", "") if is_instance_valid(o.card) and o.card.is_visible_in_tree() and o.card.modulate.a > 0.5 else ""
