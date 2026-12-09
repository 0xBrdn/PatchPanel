extends SceneTree

const SandboxOverlay := preload("res://overlays/sandbox_overlay.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"ok"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))
	var sandbox := SandboxOverlay.new(palette)
	root.add_child(sandbox)
	assert(not sandbox.save_slot())
	sandbox.set_world_state({"room": "lobby", "cables": 2})
	assert(sandbox.save_slot())
	assert(sandbox.has_slot("slot1"))
	sandbox.set_world_state({})
	assert(sandbox.load_slot())
	assert(sandbox.get_world_state()["room"] == "lobby")
	sandbox.cycle_slot()
	assert(sandbox.get_slot() == "slot2")
	assert(not sandbox.load_slot())
	var src := FileAccess.get_file_as_string("res://overlays/sandbox_overlay.gd")
	assert(src.find("Color(0.") == -1)
	print("test_sandbox_overlay OK")
	quit(0)
