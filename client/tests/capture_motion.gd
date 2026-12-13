extends "res://tests/capture_trailer.gd"
## Render a fixed-step take from the real mission scene, without covering it with HUD.
## Use --fixed-fps 30 --disable-render-loop and one --take= argument.

const TAKES := ["office", "plant", "walk", "lift", "gallery", "rack"]
const FRAME_COUNT := 84


func run() -> void:
	var take := ""
	var rehearsal := "--rehearse" in OS.get_cmdline_user_args()
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--take="):
			take = argument.trim_prefix("--take=")
	if take not in TAKES or (not rehearsal and (
			RenderingServer.get_current_rendering_method() != "forward_plus"
			or RenderingServer.is_render_loop_enabled() or DisplayServer.get_name() == "headless")):
		push_error("Select a take and use the Forward+ capture settings in docs/trailer.md.")
		quit(1)
		return
	var path := ProjectSettings.globalize_path("res://../build/trailer/" + take)
	if not rehearsal and DirAccess.make_dir_recursive_absolute(path) != OK:
		quit(1)
		return
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	if take in ["lift", "gallery"]:
		await launch("red", "r01-visitor")
	else:
		Session.begin_mission("", "blue", "scenarios/campaign/01-small-office-lan-and-cabling.yaml")
		main = preload("res://scenes/main.tscn").instantiate()
		root.add_child(main)
		current_scene = main
		await wait_for(func(): return main.store.last_seq >= 0, "office")
	match take:
		"plant", "gallery":
			await ride_to(take)
		"lift":
			await move_to(11, 5)
			await tap("interact")
		"rack":
			await connect_desk()
			await move_to(7, 8)
	await create_timer(.6).timeout
	if take != "rack":
		main.get_node("HUD").hide()
	var cam = main._camera
	var start: Vector2 = cam.focus
	var span: float = cam.framing_size()
	if take == "walk":
		cam.change_zoom(-1)
		await create_timer(.65).timeout
	if not rehearsal:
		RenderingServer.force_draw(false, 0.)
		RenderingServer.force_draw(false, 0.)
	if take == "lift":
		main.lift._stops.get_node("gallery").pressed.emit()
	if take == "walk":
		Input.action_press("move_right")
	if take == "rack":
		main._activate_interaction("SW1")
		await wait_for(func(): return main.terminal.prompt_text == "SW1>", "switch")
	for i in FRAME_COUNT:
		await process_frame
		var t := float(i) / (FRAME_COUNT - 1)
		if take in ["plant", "gallery", "office"]:
			var weight := smoothstep(-.15, 1.15, t)
			if take == "gallery":
				weight = 1. - weight
			cam.focus = start + Vector2(1., -1.) * lerpf(-2.2, 1.4, weight)
			cam.size = span * lerpf(1.47, .76, weight)
			cam.update_position()
		elif take == "walk" and i == 43:
			Input.action_release("move_right")
		elif take == "rack":
			var line: LineEdit = main.terminal._input_line
			if i == 8:
				line.text_submitted.emit("enable")
			elif i >= 16 and i < 38:
				line.text = "show interfaces status".left(i - 15)
				line.caret_column = line.text.length()
			elif i == 42:
				line.text_submitted.emit("show interfaces status")
		if not rehearsal:
			RenderingServer.force_draw(false, 1. / 30.)
			var frame := root.get_texture().get_image()
			if frame == null or frame.is_empty() or frame.save_jpg(path.path_join("%03d.jpg" % i), .986) != OK:
				push_error("Frame write failed for " + take)
				quit(1)
				return
		if i % 12 == 0:
			print(take, " ", i, " / ", FRAME_COUNT)
	print("Complete ", take, " ", main._room_id, " ", main.player.position)
	main.queue_free()
	await create_timer(.2).timeout
	quit()
