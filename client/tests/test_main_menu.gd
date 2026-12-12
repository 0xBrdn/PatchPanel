extends SceneTree

const MainMenu := preload("res://menu/main_menu.gd")
const MenuSession := preload("res://menu/menu_session.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	assert(ProjectSettings.get_setting("application/run/main_scene") == "res://menu/main_menu.tscn")
	var scene: PackedScene = load("res://menu/main_menu.tscn")
	var menu: MainMenu = scene.instantiate()
	menu.auto_launch = false
	root.add_child(menu)
	await process_frame

	assert(menu.current_screen() == "splash")
	menu.flow.get_node("BootSplash").skip()
	assert(menu.current_screen() == "patch_bay")
	assert(menu.patch_bay.visible)
	assert(menu.flow.mouse_filter == Control.MOUSE_FILTER_IGNORE)
	var jack: Button = menu.patch_bay.get_node("Root/Stage/Rack/RackBody/Jack_missions")
	jack.pressed.emit()
	assert(menu.current_screen() == "mission_map")
	menu._show("patch_bay")

	menu.patch_bay.entry_activated.emit(&"missions")
	assert(menu.current_screen() == "mission_map" and menu.mission_map.visible)
	menu.mission_map.mission_selected.emit("ch0")
	assert(menu.current_screen() == "briefing" and menu.briefing.get_mission_id() == "ch0")

	var launches: Array = []
	menu.launch_requested.connect(func(mode: String, id: String) -> void: launches.append([mode, id]))
	menu.briefing.start_pressed.emit()
	assert(launches == [["mission", "ch0"]])
	assert(MenuSession.mode == "mission" and MenuSession.mission_id == "ch0")

	menu._show("patch_bay")
	menu.patch_bay.entry_activated.emit(&"sandbox")
	assert(menu.current_screen() == "sandbox" and menu.sandbox.visible)
	menu.sandbox.start_pressed.emit(menu.sandbox.get_options())
	assert(launches.size() == 2 and launches[1][0] == "sandbox")

	menu._show("patch_bay")
	menu.patch_bay.entry_activated.emit(&"settings")
	assert(menu.current_screen() == "settings")
	assert(menu.flow.get_node("Settings").visible)
	menu.flow.get_node("Settings").close()
	assert(menu.current_screen() == "patch_bay")

	# Campaign pack comes from scenarios; locked missions stay locked, scenario is passed on.
	menu._show("mission_map")
	var first: Dictionary = menu.mission_map.get_node_data("00-day-one")
	assert(not first.is_empty() and first["scenario"] == "scenarios/campaign/00-day-one.yaml")
	menu._open_briefing("00-day-one")
	menu.briefing.start_pressed.emit()
	assert(MenuSession.scenario == "scenarios/campaign/00-day-one.yaml")

	# Settings gear works from any screen and returns there.
	menu._show("mission_map")
	menu._gear.pressed.emit()
	assert(menu.current_screen() == "settings")
	menu.flow.get_node("Settings").close()
	assert(menu.current_screen() == "mission_map")

	# Learn first opens a codex entry for the mission's concept chips.
	menu._open_briefing("01-small-office-lan-and-cabling")
	menu.briefing.learn_first_pressed.emit()
	assert(menu._codex.visible)

	# EDITOR launches the sandbox with the map editor overlay requested.
	menu._show("patch_bay")
	menu.patch_bay.entry_activated.emit(&"editor")
	assert(MenuSession.start_overlay == "map_editor" and MenuSession.mode == "sandbox")

	# A finished mission returns to the menu with its Debrief.
	MenuSession.pending_debrief = {"score": 100, "objectives": [{"id": "a", "label": "A", "completed": true}], "stealth": 1.0, "alert_fatigue": 0.0, "events": []}
	var again: MainMenu = scene.instantiate()
	again.auto_launch = false
	root.add_child(again)
	await process_frame
	assert(again.current_screen() == "debrief")
	MenuSession.reset()

	quit(0)
