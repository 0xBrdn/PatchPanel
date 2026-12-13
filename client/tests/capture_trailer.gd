extends "res://tests/test_live_operations.gd"
## Capture real gameplay with the current renderer. Never use a player's progress key.

var destination := ProjectSettings.globalize_path("res://../build/trailer")
var report_file := destination.path_join("visitor-result.json")
var rehearse := "--rehearse" in OS.get_cmdline_user_args()


func shot(stem: String, delay := .48) -> void:
	print("Preparing ", stem)
	await create_timer(delay).timeout
	if not rehearse:
		if RenderingServer.is_render_loop_enabled():
			await RenderingServer.frame_post_draw
		else:
			# On software renderers only draw the frames we need. Warm the subviewports
			# before reading the main viewport, even when the game clock is still moving.
			await process_frame
			RenderingServer.force_draw(false, 0.016)
			RenderingServer.force_draw(false, 0.016)
		var frame := root.get_texture().get_image()
		if frame == null or frame.is_empty() or frame.save_png(destination.path_join(stem + ".png")) != OK:
			push_error("Cannot save " + stem)
			quit(1)
			return
	print("Shot ", stem)
	await process_frame


func run() -> void:
	if not rehearse and DisplayServer.get_name() == "headless":
		push_error("Use a graphical session for PNG captures or -- --rehearse for a dry run.")
		quit(1)
		return
	if DirAccess.make_dir_recursive_absolute(destination) != OK:
		quit(1)
		return
	if not rehearse and RenderingServer.get_current_rendering_method() != "forward_plus":
		push_error("Use the game's Forward+ renderer to capture the district.")
		quit(1)
		return
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	var chapter := "all"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--chapter="):
			chapter = arg.trim_prefix("--chapter=")
	if chapter not in ["all", "brand", "classic", "plant", "sentinel", "phantom", "report"]:
		quit(1)
		return
	if chapter in ["all", "brand"]:
		await splash()
	if chapter in ["all", "classic"]:
		await classic()
	if chapter in ["all", "plant"]:
		await plant()
	if chapter in ["all", "sentinel"]:
		await sentinel()
	if chapter in ["all", "phantom"]:
		await phantom(chapter == "all")
	if chapter == "report":
		if rehearse:
			await phantom(true)
		else:
			await render_result()
	print("Rehearsal complete" if rehearse else "Captured to " + destination)
	quit()


func splash() -> void:
	var boot := preload("res://menu/boot_splash.gd").new(root.get_node("Palette").theme)
	root.add_child(boot)
	boot.start(12.0)
	await shot("00-launch", .4)
	boot.queue_free()
	await process_frame


func open_office() -> void:
	Session.begin_mission("", "blue", "scenarios/campaign/01-small-office-lan-and-cabling.yaml")
	main = create_mission()
	root.add_child(main)
	current_scene = main
	await wait_for(func(): return main.store.last_seq >= 0, "office")


func classic() -> void:
	await open_office()
	await shot("01-office", 1.0)
	main._camera.change_zoom(1)
	await shot("01b-district", .95)
	main._camera.change_zoom(1)
	await shot("01c-overview", .95)
	main._camera.change_zoom(-2)
	await connect_desk()
	await shot("02-link")
	await move_to(7, 8)
	await tap("interact")
	await wait_for(func(): return main.terminal.prompt_text == "SW1>", "switch")
	main.terminal._input_line.text_submitted.emit("enable")
	await wait_for(func(): return main.terminal.prompt_text == "SW1#", "enabled")
	main.terminal._input_line.text_submitted.emit("show interfaces status")
	await shot("03-rack", 1.0)
	await tap("terminal_close")
	main.queue_free()
	await create_timer(.25).timeout


func plant() -> void:
	await open_office()
	await ride_to("plant")
	main._camera.change_zoom(1)
	await shot("03b-cooling", 1.15)
	main._camera.change_zoom(-2)
	await shot("03c-plant", 1.0)
	main.queue_free()
	await create_timer(.25).timeout


func sentinel() -> void:
	await launch("blue", "b01-first-shift")
	main.overlays.toggle_panel("gadget_wheel")
	await shot("04-dispatch")
	main.overlays.close_all()
	await open_station(12, 7, "desk-pc")
	await command("soc inspect desk-pc", "Verified backup")
	await command("soc isolate desk-pc", "isolated")
	await command("soc restore desk-pc", "restore started")
	await shot("05-restore")
	await wait_for(func(): return main._mission.operation.command == "soc release desk-pc", "repair")
	await command("soc release desk-pc", "released")
	main.terminal._input_line.text_submitted.emit("soc resolve desk-pc")
	await wait_for(func(): return current_scene != null and current_scene != main, "debrief")
	await shot("06-sentinel", .8)
	current_scene.queue_free()
	await create_timer(.25).timeout


func phantom(finish_mission: bool) -> void:
	await launch("red", "r01-visitor")
	await move_to(11, 5)
	await tap("interact")
	main.lift._stops.get_node("gallery").pressed.emit()
	await wait_for(func(): return main.player.in_transit, "lift")
	await shot("07-lift", .08)
	await wait_for(func(): return not main.lift.busy and main._room_id == "gallery", "gallery")
	await shot("08-gallery", .8)
	main._camera.change_zoom(1)
	await shot("08b-skyline", 1.0)
	main._camera.change_zoom(-1)
	await open_station(8, 8, "dispatch")
	await command("op collect", "confirmed")
	await wait_for(func(): return main._goal == "Lift-A", "extraction guide")
	await shot("09-seal")
	if not finish_mission:
		main.queue_free()
		await create_timer(.25).timeout
		return
	await tap("terminal_close")
	await ride_to("office")
	await open_station(12, 7, "desk-pc")
	if rehearse and "--save-result" in OS.get_cmdline_user_args():
		main.tree_exiting.connect(save_result, CONNECT_ONE_SHOT)
	main.terminal._input_line.text_submitted.emit("op extract")
	await wait_for(func(): return current_scene != null and current_scene != main, "extraction")
	await shot("10-phantom", .8)


# The Visitor clock keeps running during offline GPU readbacks. Record a
# separate real-time win and open that exact result in the game's menu.
func save_result() -> void:
	var result := Session.pending_debrief
	if result.get("outcome") != "Won" or result.get("operation", {}).get("track") != "Phantom":
		push_error("Visitor did not end in a Phantom victory.")
		quit(1)
		return
	var file := FileAccess.open(report_file, FileAccess.WRITE)
	if file == null:
		quit(1)
		return
	file.store_string(JSON.stringify(result))
	file.close()


func render_result() -> void:
	var result: Variant = JSON.parse_string(FileAccess.get_file_as_string(report_file))
	if not result is Dictionary or result.get("outcome") != "Won" or result.get("operation", {}).get("track") != "Phantom":
		push_error("Record the Visitor debrief with --rehearse --chapter=report --save-result first.")
		quit(1)
		return
	Session.begin_mission("", "red", "scenarios/operations/r01-visitor.yaml")
	Session.pending_debrief = result
	var menu := preload("res://menu/main_menu.tscn").instantiate()
	root.add_child(menu)
	current_scene = menu
	await shot("10-phantom", .8)


func connect_desk() -> void:
	await move_to(19, 7)
	await tap("interact")
	await wait_for(func(): return "operator@" in main.terminal.prompt_text, "workstation")
	main.bench._ports.get_child(0).pressed.emit()
	await wait_for(func(): return main.hand_lead.end_pinned, "patch")
	await tap("terminal_close")
	await move_to(19, 5)
	await tap("interact")
	main.bench._ports.get_child(0).pressed.emit()
	await wait_for(func(): return main.objectives.completed_count() == 2, "link up")
	await tap("terminal_close")
