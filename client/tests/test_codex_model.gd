extends SceneTree

const CodexModel := preload("res://coach/codex_model.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var model := CodexModel.new()
	model.load_from_dictionary({
		"entries": [
			{"id": "vlan", "title": "VLAN", "explanation": ["a", "b", "c"], "diagram": "d", "try_it": "show vlan"},
			{"id": "trunk", "title": "Trunk", "explanation": ["t1", "t2", "t3"], "diagram": "td", "try_it": "show interfaces trunk"},
		]
	})
	assert(model.entry_count() == 2)
	assert(model.unlocked_count() == 0)
	assert(model.on_concept_encountered("vlan"))
	assert(model.is_unlocked("vlan"))
	assert(not model.on_concept_encountered("vlan"))
	assert(model.unlocked_count() == 1)

	var model2 := CodexModel.new()
	model2.load_from_dictionary({
		"entries": [
			{"id": "vlan", "title": "VLAN", "explanation": ["a", "b", "c"], "diagram": "d", "try_it": "show vlan"},
			{"id": "trunk", "title": "Trunk", "explanation": ["t1", "t2", "t3"], "diagram": "td", "try_it": "x"},
		]
	})
	assert(model2.is_unlocked("vlan"))
	assert(model.has_entry("vlan"))

	var pack_model := CodexModel.new()
	assert(pack_model.load_from_json_file("res://codex_pack.json"))
	assert(pack_model.entry_count() == 20)

	var src := FileAccess.get_file_as_string("res://coach/codex_model.gd")
	assert(src.find("Color(") == -1)

	quit(0)
