extends SceneTree

const Chapter0Controller := preload("res://coach/chapter0_controller.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var ctrl := Chapter0Controller.new()
	root.add_child(ctrl)

	assert(ctrl.step_count() == 8)
	var changes: Array[String] = []
	var completed_flag := [false]
	ctrl.step_changed.connect(func(id: String, _i: int) -> void:
		changes.append(id)
	)
	ctrl.chapter_completed.connect(func() -> void:
		completed_flag[0] = true
	)

	ctrl.start()
	assert(ctrl.current_step_id() == "look_around")
	assert(changes.has("look_around"))

	ctrl.handle_event("moved")
	assert(ctrl.current_step_id() == "open_inventory")
	ctrl.handle_event("inventory_opened")
	ctrl.handle_event("near_rack")
	ctrl.handle_event("cable_plugged")
	ctrl.handle_event("terminal_opened")
	ctrl.handle_event("command_enable")
	ctrl.handle_event("vlan_assigned")
	ctrl.handle_event("objective_complete")
	assert(ctrl.is_finished())
	assert(completed_flag[0])

	var src := FileAccess.get_file_as_string("res://coach/chapter0_controller.gd")
	assert(src.find("Color(") == -1)

	quit(0)
