extends SceneTree

const MapEditorOverlay := preload("res://overlays/map_editor_overlay.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"ok"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))
	var editor := MapEditorOverlay.new(palette)
	root.add_child(editor)
	assert(not editor.validate())
	editor.place_room("lobby", Vector2i(0, 0))
	editor.place_prop("rack-1", Vector2i(1, 0))
	editor.place_port("sw1/gi0", "sw1")
	editor.place_port("pc1/eth0", "pc1")
	editor.wire_cable("c1", "sw1/gi0", "pc1/eth0")
	assert(editor.room_count() == 1)
	assert(editor.cable_count() == 1)
	assert(editor.validate())
	var yaml := editor.export_yaml()
	assert(yaml.find("rooms:") != -1)
	assert(yaml.find("cables:") != -1)
	var src := FileAccess.get_file_as_string("res://overlays/map_editor_overlay.gd")
	assert(src.find("Color(0.") == -1)
	print("test_map_editor_overlay OK")
	quit(0)
