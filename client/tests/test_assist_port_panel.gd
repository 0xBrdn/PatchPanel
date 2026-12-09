extends SceneTree

const AssistPortPanel := preload("res://coach/assist_port_panel.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var panel := AssistPortPanel.new(palette, null)
	root.add_child(panel)

	var cmds: Array[String] = []
	panel.command_emitted.connect(func(cmd: String) -> void:
		cmds.append(cmd)
	)

	panel.open_for_port("Gi0/1", [10, 20, 30] as Array[int])
	assert(panel.visible)
	assert(panel.get_port_id() == "Gi0/1")
	var dd: OptionButton = panel.get_node("Body/VlanDropdown")
	for i in dd.item_count:
		if dd.get_item_id(i) == 20:
			dd.select(i)
			break
	var built := panel.build_cli_commands()
	assert(built.size() >= 4)
	assert(built[1].contains("Gi0/1"))
	panel.apply_to_terminal()
	assert(cmds.size() == built.size())
	assert(panel.handle_back())
	assert(not panel.visible)

	var src := FileAccess.get_file_as_string("res://coach/assist_port_panel.gd")
	assert(src.find("Color(") == -1)

	quit(0)
