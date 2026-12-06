extends SceneTree

const ObjectiveList := preload("res://ui/objective_list.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var list := ObjectiveList.new()
	root.add_child(list)

	var updates: Array[String] = []
	list.objective_updated.connect(func(id: String, done: bool) -> void:
		updates.append("%s:%s" % [id, str(done)])
	)

	list.set_objectives([
		{"id": "plug_pc", "label": "Plug workstation into wall jack", "completed": false},
		{"id": "set_vlan", "label": "Assign port to VLAN 20", "completed": false},
	])
	assert(list.total_count() == 2 and list.completed_count() == 0)

	list.apply_event("ObjectiveCompleted", {"objective_id": "plug_pc"})
	assert(list.completed_count() == 1)
	assert(list.get_objective("plug_pc")["completed"] == true)
	assert(updates == ["plug_pc:true"])

	assert(list.is_row_visible("plug_pc"))
	list.toggle_collapsed()
	assert(list.collapsed and not list.is_row_visible("plug_pc"))
	list.toggle_collapsed()
	assert(not list.collapsed and list.is_row_visible("plug_pc"))

	quit(0)
