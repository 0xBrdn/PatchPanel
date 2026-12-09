extends SceneTree

const CctvWallOverlay := preload("res://overlays/cctv_wall_overlay.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"line", &"accent", &"ok", &"warn", &"alarm", &"void"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))

	var wall := CctvWallOverlay.new(palette)
	root.add_child(wall)
	assert(not wall.is_open())
	wall.toggle()
	assert(wall.is_open())
	wall.set_cameras([{"id": "cam-lobby"}, {"id": "cam-server"}])
	assert(wall.get_active_camera_id() == "cam-lobby")
	wall.set_status("cam-lobby", "ok")
	wall.set_status("cam-server", "lost")
	wall.next_camera()
	assert(wall.get_active_camera_id() == "cam-server")
	wall.prev_camera()
	assert(wall.get_active_camera_id() == "cam-lobby")

	var src := FileAccess.get_file_as_string("res://overlays/cctv_wall_overlay.gd")
	assert(src.find("Color(0.") == -1)
	assert(src.find("Color(1.") == -1)

	var mgr := OverlayManager.new(palette)
	root.add_child(mgr)
	assert(mgr.handle_key(KEY_V))
	assert(mgr.cctv.is_open())

	print("test_cctv_wall_overlay OK")
	quit(0)
