extends "res://tests/capture_trailer.gd"
## Run under a temporary user profile, as in the isolated capture job.

func run() -> void:
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	DirAccess.make_dir_recursive_absolute(destination)
	var part := OS.get_cmdline_user_args()[-1].trim_prefix("--chapter=")
	match part:
		"operator": await wardrobe()
		"patch": await patch()
		"camera": await surveillance()
		"pressure": await pressure()
		_: quit(1); return
	await create_timer(.4).timeout
	quit()


func wardrobe() -> void:
	var settings_path := preload("res://menu/settings_screen.gd").SAVE_PATH
	if FileAccess.file_exists(settings_path):
		push_error("Use an empty Godot profile for wardrobe captures")
		quit(1)
		return
	var palette: Theme = root.get_node("Palette").theme
	var settings := preload("res://menu/settings_screen.gd").new(palette, preload("res://ui/ui_theme.gd").build_from_palette(palette))
	var center := CenterContainer.new()
	root.add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.add_child(settings)
	settings.custom_minimum_size = Vector2(850, 880)
	settings.open()
	settings._tabs[2].pressed.emit()
	for style in [[0,0,0,0], [4,4,1,1], [1,2,2,2], [3,3,2,1]]:
		var i := 0
		for key in ["jacket","lights","headgear","equipment"]:
			settings._choices[key].select(style[i])
			settings._choices[key].item_selected.emit(style[i])
			i += 1
		await shot("skin%d" % style[0])
	center.queue_free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(settings_path))


func patch() -> void:
	await open_office()
	await move_to(19, 7)
	await tap("interact")
	await wait_for(func(): return "operator@" in main.terminal.prompt_text, "workstation")
	await shot("port")
	main.bench._ports.get_child(0).pressed.emit()
	await wait_for(func(): return main.hand_lead.end_pinned, "plug")
	await tap("terminal_close")
	await move_to(19, 5)
	await shot("lead")
	await tap("interact")
	await shot("socket")
	main.bench._ports.get_child(0).pressed.emit()
	await wait_for(func(): return main.objectives.completed_count() == 2, "link up")
	await shot("connected")
	main.queue_free()


func surveillance() -> void:
	Session.begin_mission("", "red", "scenarios/skirmish/05-camera-blind-spot-run.yaml")
	main = create_mission()
	root.add_child(main)
	current_scene = main
	await wait_for(func(): return main.store.last_seq >= 0, "gallery")
	await shot("sweep", .9)
	main.overlays.toggle_panel("cctv")
	await shot("cctv")
	main.overlays.close_all()
	main._camera.change_zoom(-1)
	await shot("cone")
	main.queue_free()


func pressure() -> void:
	await launch("red", "r06-midnight-protocol")
	await shot("watch")
	Input.action_press("run")
	for i in 3:
		await move_to(12, 7)
		await move_to(12, 6)
		if i == 0:
			await shot("alert")
		if main._mission.detection >= 75:
			break
	Input.action_release("run")
	await shot("critical")
	main.overlays.toggle_panel("gadget_wheel")
	await shot("kit")
	main.queue_free()
