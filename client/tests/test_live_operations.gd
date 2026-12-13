extends "res://tests/test_live_mission.gd"
## Play both campaign openers through Godot and the actual sidecar. No progress key.


func launch(team: String, code: String) -> void:
	Session.begin_mission("", team, "scenarios/operations/" + code + ".yaml")
	main = preload("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	current_scene = main
	await wait_for(func(): return main._mission.has("operation"), "operation snapshot")
	assert(main._mission.role.to_lower() == team)
	assert(main.overlays.toggle_panel("gadget_wheel"))
	assert(main.overlays.board.visible)
	if team == "red":
		main.overlays.board.kit_requested.emit("courier")
		await wait_for(func(): return main._mission.operation.charges == 3, "kit choice")
		assert(not main.overlays.toggle_panel("siem"))
		assert(main._minimap.room_count() == 1)
	main.overlays.close_all()


func open_station(x: int, y: int, host: String) -> void:
	await move_to(x,y)
	await tap("interact")
	await wait_for(func(): return main.terminal.device_id == host and "operator@" in main.terminal.prompt_text, host)
	assert(main.terminal.team_console == main._mission.operation.track)


func command(text: String, response: String) -> void:
	var line: LineEdit = main.terminal._input_line
	line.text_submitted.emit(text)
	await wait_for(func(): return response in "\n".join(main.terminal.lines), response)
	assert(line.has_focus() and line.is_editing())


func ride_to(destination: String) -> void:
	await move_to(11,5)
	await tap("interact")
	main.lift._stops.get_node(destination).pressed.emit()
	await wait_for(func(): return not main.lift.busy and main._room_id == destination, "lift to " + destination)


func check_result(track: String) -> void:
	await wait_for(func(): return main._mission.outcome == "Won", track + " victory")
	await wait_for(func(): return current_scene != main and current_scene != null, "result")
	assert(current_scene.current_screen() == "debrief")
	assert(track in current_scene.flow.get_node("Debrief/Body/Score").text)
	current_scene.queue_free()
	await create_timer(.2).timeout


func run() -> void:
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	await launch("blue", "b01-first-shift")
	await open_station(12,7,"desk-pc")
	var line: LineEdit = main.terminal._input_line
	line.text = "soc insp"
	line.caret_column = line.text.length()
	await press_tab()
	await wait_for(func(): return line.text == "soc inspect desk-pc", "team completion")
	await command(line.text, "Verified backup")
	await command("soc isolate desk-pc", "isolated")
	await command("soc restore desk-pc", "restore started")
	await wait_for(func(): return main._mission.operation.command == "soc release desk-pc", "repair timer")
	await command("soc release desk-pc", "released")
	main.terminal._input_line.text_submitted.emit("soc resolve desk-pc")
	await check_result("Sentinel")
	await launch("red", "r01-visitor")
	assert(main._goal == "Lift-A")
	await ride_to("gallery")
	assert(main._goal == "dispatch")
	await open_station(8,8,"dispatch")
	await command("op collect", "confirmed")
	await wait_for(func(): return main._goal == "Lift-A", "extraction guide")
	await tap("terminal_close")
	await ride_to("office")
	await open_station(12,7,"desk-pc")
	main.terminal._input_line.text_submitted.emit("op extract")
	await check_result("Phantom")
	await launch("red", "r06-midnight-protocol")
	assert(main.world_loader._signal_tiles.get_child_count() == 8)
	await move_to(12,7)
	await wait_for(func(): return main._mission.detection > 25, "striped tile")
	assert(main._mission.operation.level == "Watch")
	main.queue_free()
	await create_timer(.2).timeout
	print("Sentinel and Phantom passed")
	quit()
