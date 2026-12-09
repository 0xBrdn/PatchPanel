extends SceneTree

const CoachPanel := preload("res://coach/coach_panel.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var panel := CoachPanel.new(palette, ui_theme)
	root.add_child(panel)

	panel.set_objective("Assign VLAN 20")
	assert(panel.get_objective() == "Assign VLAN 20")
	assert(panel.get_node("Body/Objective").text.contains("Assign VLAN 20"))

	var accepted: Array[String] = []
	var explained: Array[String] = []
	panel.suggestion_accepted.connect(func(cmd: String) -> void:
		accepted.append(cmd)
	)
	panel.explain_pressed.connect(func(topic: String) -> void:
		explained.append(topic)
	)

	panel.set_suggestion("switchport access vlan 20")
	assert(panel.get_suggestion() == "switchport access vlan 20")
	assert(panel.get_node("Body/Suggestion").text.contains("switchport"))
	panel.get_node("Body/Actions/Accept").pressed.emit()
	assert(accepted == ["switchport access vlan 20"])

	panel.get_node("Body/Actions/Explain").pressed.emit()
	assert(explained == ["Assign VLAN 20"])

	panel.set_guidance_full(false)
	panel.set_suggestion("enable")
	assert(panel.get_suggestion() == "")

	var src := FileAccess.get_file_as_string("res://coach/coach_panel.gd")
	assert(src.find("Color(") == -1)

	quit(0)
