extends Label
## Who has come in with a phone so far.
func _ready() -> void: add_theme_font_size_override("font_size", 18); add_theme_color_override("font_color", UI.ROSE); horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; process_mode = Node.PROCESS_MODE_ALWAYS
func _process(_dt: float) -> void:
	var n: Array = Phones.me.live.keys(); var w := n.map(func(d: int) -> String: var p := G.party.who(d); return p.kname if p else "somebody new"); var s := "" if n.is_empty() else ("One phone is here: " if n.size() == 1 else "%s phones are here: " % Seek.num(n.size())) + ", ".join(w) + "."
	if s != text: text = s
