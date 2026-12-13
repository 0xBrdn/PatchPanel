extends SceneTree

const Session := preload("res://menu/menu_session.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := "user://test-team-progression-%d.json" % Time.get_ticks_usec()
	var original_entry := {"completed":true, "best_score":87, "best_stealth":92}
	assert(Session._write_progress(save, {"00-day-one":original_entry}))
	assert(Session.record_result("b01-first-shift", 89, 100, true, {"medal":"Steady hand"}, save))
	assert(Session.record_result("r01-visitor", 82, 93, true, {"track":"Phantom"}, save))
	assert(Session.record_result("b01-first-shift", 6, 100, false, {"track":"Sentinel"}, save))
	var data := Session.load_progress(save)
	assert(data["00-day-one"].best_score == 87 and data["00-day-one"].completed)
	assert(data["b01-first-shift"].best_score == 89 and data["b01-first-shift"].attempts == 2)
	assert(data["b01-first-shift"].medal == "Steady hand" and data["r01-visitor"].wins == 1)
	var broken := FileAccess.open(save, FileAccess.WRITE)
	broken.store_string("{")
	broken.close()
	assert(not Session.record_result("b01-first-shift", 92, 100, true, {}, save))
	assert(FileAccess.get_file_as_string(save) == "{")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(save))

	var menu := preload("res://menu/main_menu.tscn").instantiate()
	menu.splash_enabled = false
	menu.auto_launch = false
	root.add_child(menu)
	await process_frame
	var map = menu.mission_map
	var original: StringName = menu.patch_bay.get_role()
	menu.patch_bay.set_role(&"blue")
	menu.patch_bay.entry_activated.emit(&"missions")
	assert(map.track == "Sentinel" and map.get_node("Nodes").get_child_count() == 6)
	map.get_node("Tracks/Phantom").pressed.emit()
	assert(menu.patch_bay.get_role() == &"red")
	assert(map.track == "Phantom" and map.get_node("Nodes").get_child_count() == 6)
	map.get_node("Nodes/Node_r01-visitor/Body/Select").pressed.emit()
	menu.briefing.start_pressed.emit()
	assert(Session.role == "red" and Session.mission_id == "r01-visitor")
	menu._show("mission_map")
	map.get_node("Tracks/Classics").pressed.emit()
	assert(map.get_node("Nodes").get_child_count() == 16)
	map.get_node("Nodes/Node_00-day-one/Body/Select").pressed.emit()
	assert("Blue" in menu.briefing.get_node("Body/Actions/Start").text)
	menu.briefing.start_pressed.emit()
	assert(Session.role == "blue" and Session.mission_id == "00-day-one")
	assert(menu.patch_bay.get_role() == &"red")
	menu._continue_campaign()
	assert(map.track == "Phantom")
	if menu.current_screen() == "briefing":
		assert(menu.briefing.get_mission_id().begins_with("r0"))
	menu.patch_bay.set_role(original)
	Session.reset()
	menu.queue_free()
	await process_frame
	quit()
