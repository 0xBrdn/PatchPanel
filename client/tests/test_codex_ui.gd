extends SceneTree

const CodexModel := preload("res://coach/codex_model.gd")
const CodexUI := preload("res://coach/codex_ui.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme

	var model := CodexModel.new()
	model.load_from_dictionary({
		"entries": [
			{"id": "vlan", "title": "VLAN", "explanation": ["Line one", "Line two", "Line three", "extra"], "diagram": "vlan_segments", "try_it": "show vlan brief"},
		]
	})
	model.unlock("vlan")

	var ui := CodexUI.new(palette, null)
	ui.set_model(model)
	root.add_child(ui)

	assert(not ui.visible)
	assert(ui.open_entry("vlan"))
	assert(ui.visible)
	assert(ui.get_current_id() == "vlan")
	assert(ui.get_node("Body/Title").text == "VLAN")
	assert(ui.get_node("Body/Lines").get_child_count() == 3)
	assert(ui.get_node("Body/Diagram").text.contains("vlan_segments"))
	assert(ui.get_node("Body/TryIt").visible)

	var tries: Array[String] = []
	ui.try_it_pressed.connect(func(id: String) -> void:
		tries.append(id)
	)
	ui.get_node("Body/TryIt").pressed.emit()
	assert(tries == ["vlan"])

	assert(ui.handle_back())
	assert(not ui.visible)

	var src := FileAccess.get_file_as_string("res://coach/codex_ui.gd")
	assert(src.find("Color(") == -1)

	quit(0)
