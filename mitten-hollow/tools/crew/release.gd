extends RefCounted
## What stands between the folder and a stranger's PC.
## groups: release_notices,release_scroll
var T: Node

func _page() -> Thanks:
	T.fresh(); G.main.pause(); await T.frames(2); G.ui.show_settings(G.ui.show_pause); await T.frames(3)
	var b: Array = G.ui.menu.find_children("*", "Button", true, false).filter(func(x: Button) -> bool: return x.text == "Made with" and not x.is_queued_for_deletion())
	T.ok(b.size() == 1, "Settings has a way to the people who made it possible"); if b.is_empty(): return null
	b[0].pressed.emit(); await T.frames(3); return G.ui.menu.find_child("Words", true, false)
func _press(n: String) -> void:
	for x: Button in G.ui.menu.find_children("*", "Button", true, false): if x.text == n and not x.is_queued_for_deletion(): x.pressed.emit(); return
	T.ok(false, "no button called %s" % n)

## Somewhere in the game a player can read whose work it stands on, in full.
func t_release_notices() -> void:
	var t := await _page(); if t == null: return
	T.ok(t.text.contains("Godot") and t.text.contains("FreeType") and t.text.contains("Independent JPEG Group"), "it opens with a thank you")
	_press("Godot Engine"); T.ok(t.text.contains("Permission is hereby granted") and t.text.contains("Godot Engine contributors"), "Godot's own licence is there word for word")
	_press("The fonts"); T.ok(t.text.count("SIL OPEN FONT LICENSE Version 1.1") == 2, "both fonts bring theirs")
	_press("Inside Godot"); var info := Engine.get_copyright_info(); var lic := Engine.get_license_info(); var gone := []
	for c: Dictionary in info: if not t.text.contains("\n%s\n" % c.name): gone.append(c.name)
	for n: String in lic: if not t.text.contains((lic[n] as String).strip_edges()): gone.append(n)
	T.ok(info.size() > 50 and gone.is_empty(), "all %d parts and %d licences of the engine are named %s" % [info.size(), lic.size(), gone])
	var all := Thanks.whole(); T.ok(Thanks.parts().all(func(p: Array) -> bool: return all.contains(p[1])), "and the file in the download says the same")
	_press("Back"); await T.frames(2); T.ok(G.ui._menu_name == "settings", "Back leads to Settings")

## A long text has to be readable with a controller, too.
func t_release_scroll() -> void:
	var t := await _page(); if t == null: return
	_press("Inside Godot"); await T.frames(3); t.grab_focus();
	Input.action_press("ui_down"); await T.sim(1.0); Input.action_release("ui_down"); var y := t.get_v_scroll_bar().value
	T.ok(y > 300.0 and t.has_focus(), "holding down reads on (%d)" % y)
	Input.action_press("ui_up"); await T.sim(1.6); Input.action_release("ui_up"); T.ok(t.get_v_scroll_bar().value < 1.0 and t.has_focus(), "and up goes back to the top"); t.release_focus()

func s_release_thanks() -> void: await _page(); await T.wait(0.6)
func s_release_all() -> void: await _page(); _press("Inside Godot"); await T.wait(0.6)
func s_release_settings() -> void: T.fresh(); G.main.pause(); await T.frames(2); G.ui.show_settings(G.ui.show_pause); await T.wait(0.6)
