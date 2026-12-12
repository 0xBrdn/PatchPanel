extends "res://tests/test_live_mission.gd"


var sounds: Array[String] = []


func ride(to: String, level: int) -> void:
	var zoom: int = main._camera.zoom_index
	await tap("interact")
	assert(main.lift.visible and not main.lift.busy and main.lift._shade.visible)
	assert(main.lift.get_viewport_rect().encloses(main.lift.get_global_rect()))
	var button: Button = main.lift._stops.get_node(to)
	assert(not button.disabled)
	sounds.clear()
	button.pressed.emit()
	await wait_for(func(): return main.player.in_transit, "boarding")
	assert(main.lift.busy and main.player.position.z < 4.5)
	assert(not main.world_loader.lifts["Lift-A"].is_open())
	assert(main._camera.size < 4)
	assert(main.player.visible and main.world_loader.lifts["Lift-A"].get_node("DoorL").position.x > -.55)
	assert(main._camera.is_position_in_frustum(main.player.global_position + Vector3.UP))
	await wait_for(func(): return main._room_id == to, "arrival in " + to)
	await wait_for(func(): return not main.lift.busy, "exit cabin")
	assert(main.world_loader.lifts["Lift-A"].is_open() and main._camera.is_processing())
	assert(not main.player.in_transit and not main.lift.visible)
	assert(sounds == ["lift_close", "lift_travel", "lift_bell", "lift_open"])
	assert(main._floor.level == level and main._minimap.room_count() == 1)
	assert(main._camera.zoom_index == zoom)
	assert(is_equal_approx(main._camera.size, main._camera.framing_size()))
	assert(main._camera.get_node("District").mesh.material.get_shader_parameter("deck") == level)
	var decor: Node3D = main.world_loader.get_node("Details/Exterior")
	assert(decor.get_node("Facade").material_override.get_shader_parameter("deck") == level)
	assert(main.world_loader.find_children("Exterior", "Node3D", true, false).size() == 1)
	assert(main.world_loader.get_room_node(to).position.y == 0)
	assert(main.player.position == Vector3(11, 0, 5))
	await process_frame


func run() -> void:
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	Session.begin_mission("", "blue", "scenarios/campaign/01-small-office-lan-and-cabling.yaml")
	main = preload("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	current_scene = main
	main.audio.cue_played.connect(func(cue: String) -> void:
		if cue.begins_with("lift_"):
			sounds.append(cue)
	)
	await wait_for(func(): return main.store.last_seq >= 0, "office")
	assert(not main._connection_status.visible)
	assert(main._key_light.shadow_enabled and main.get_node("WorldEnvironment").environment.ssao_enabled)
	main.overlays.map_editor.place_prop("draft", Vector2i(12, 12))
	Input.action_press("run")
	await move_to(11, 5)
	await tap("interact")
	assert(main.lift.visible)
	await tap("terminal_close")
	assert(not main.lift.visible)
	main._camera.change_zoom(1)
	await ride("plant", -1)
	var plant: Node3D = main.world_loader.get_room_node("plant")
	assert(plant.find_children("Turbine*", "Node3D", true, false).size() == 4)
	assert(plant.find_children("*", "GPUParticles3D", true, false).size() == 3)
	assert(main.wiring.is_plugged("coolant-feed") and not main.wiring.is_plugged("rack-lead"))
	assert(main.world_loader.get_device_node("SW1") == null)
	await move_to(15, 8)
	await tap("interact")
	await wait_for(func(): return "operator@" in main.terminal.prompt_text, "plant console")
	await tap("terminal_close")
	await move_to(11, 5)
	await ride("gallery", 1)
	assert(main.wiring.is_plugged("ops-feed") and not main.wiring.is_plugged("coolant-feed"))
	assert(main._minimap.device_count() == 4)
	main._camera.change_zoom(-1)
	await ride("office", 0)
	assert(main.overlays.map_editor._props.back().id == "draft")
	assert(main.get_node("LightBudget")._lights.size() <= 32)
	assert(main.wiring.is_plugged("rack-lead") and main._port_positions.has("PP1:A1"))
	assert(main.world_loader.get_node("Devices").get_child_count() == 3)
	Input.action_release("run")
	main.queue_free()
	await create_timer(.2).timeout
	print("Live round trip passed")
	quit()
