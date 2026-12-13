extends SceneTree

const MissionMap := preload("res://menu/mission_map.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var map := MissionMap.new(palette, ui_theme)
	root.add_child(map)

	var selected: Array[String] = []
	map.mission_selected.connect(func(id: String) -> void:
		selected.append(id)
	)

	map.apply_campaign_progress({
		"nodes": [
			{"id": "ch0", "title": "Day One", "plain_goal": "Plug a cable", "duration_seconds": 300, "difficulty": "Story", "role": "Blue", "concept_chips": ["VLAN"], "unlocked": true, "completed": false, "best_score": 0, "best_stealth": 0},
			{"id": "ch1", "title": "Small Office", "plain_goal": "Restore link", "duration_seconds": 90, "difficulty": "Standard", "role": "Blue", "concept_chips": ["trunk"], "unlocked": false, "completed": false, "best_score": 0, "best_stealth": 0},
		],
		"links": [{"source": "ch0", "target": "ch1", "state": "locked"}],
	})
	assert(map.node_count() == 2)
	assert("05:00" in map.get_node("Nodes/Node_ch0/Body/Meta").text)
	assert("01:30" in map.get_node("Nodes/Node_ch1/Body/Meta").text)
	assert(map.link_count() == 1)
	assert(not map.is_link_ok("ch0", "ch1"))
	assert(map.get_node("Nodes/Node_ch0/Body/Select") != null)
	assert(map.get_node("Nodes/Node_ch1/Body/Locked") != null)

	map.get_node("Nodes/Node_ch0/Body/Select").pressed.emit()
	assert(selected == ["ch0"])
	assert(map.get_selected_id() == "ch0")

	map.apply_campaign_progress({
		"nodes": [
			{"id": "ch0", "title": "Day One", "unlocked": true, "completed": true, "best_score": 100, "best_stealth": 90, "plain_goal": "done", "concept_chips": []},
			{"id": "ch1", "title": "Small Office", "unlocked": true, "completed": false, "best_score": 0, "best_stealth": 0, "plain_goal": "next", "concept_chips": ["ACL"]},
		],
		"links": [{"source": "ch0", "target": "ch1", "state": "ok"}],
	})
	assert(map.is_link_ok("ch0", "ch1"))
	assert(map.get_node("Nodes/Node_ch0/Body/Score").text.contains("100"))

	var src := FileAccess.get_file_as_string("res://menu/mission_map.gd")
	assert(src.find("Color(") == -1)

	quit(0)
