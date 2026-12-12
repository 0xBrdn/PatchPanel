extends SceneTree


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	var main := preload("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	var deadline := Time.get_ticks_msec() + 8000
	while main.store.last_seq < 0 and Time.get_ticks_msec() < deadline:
		await process_frame
	var room: Node3D = main.world_loader.get_room_node("office")
	var camera := root.get_camera_3d()
	var environment := root.world_3d.environment
	if room == null or room.find_children("*", "MeshInstance3D", true, false).is_empty():
		push_error("Chapter 1 office geometry did not load from the bridge")
		quit(1)
	elif environment == null or environment.background_color.to_html(false) != "07090d":
		push_error("Unexpected world background")
		quit(1)
	elif camera.unproject_position(main.player.position).distance_to(root.get_visible_rect().get_center()) > 1.0:
		push_error("Camera is not centered on the player")
		quit(1)
	else:
		quit(0)
