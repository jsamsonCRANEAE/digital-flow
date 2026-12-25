extends SceneTree
## Writes LICENSES.txt for the download: godot --headless --path . --script res://tools/notices.gd -- <file>
func _init() -> void:
	var to := OS.get_cmdline_user_args()[0]; var f := FileAccess.open(to, FileAccess.WRITE); if f == null: printerr("cannot write ", to); quit(1); return
	f.store_string((load("res://scripts/thanks.gd") as GDScript).whole()); f.close(); quit()
