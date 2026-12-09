extends SceneTree

const AssistAclBuilder := preload("res://coach/assist_acl_builder.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var panel := AssistAclBuilder.new(palette, null)
	root.add_child(panel)

	var cmds: Array[String] = []
	panel.command_emitted.connect(func(cmd: String) -> void:
		cmds.append(cmd)
	)

	panel.open_builder()
	assert(panel.visible)
	panel.get_node("Body/AclName").text = "STAFF_OUT"
	panel.get_node("Body/Action").select(1)
	panel.get_node("Body/Proto").select(1)
	panel.get_node("Body/Src").text = "10.0.0.0"
	panel.get_node("Body/Dst").text = "any"

	var built := panel.build_cli_commands()
	assert(built[1].contains("STAFF_OUT"))
	assert(built[2].begins_with("deny tcp"))
	panel.apply_to_terminal()
	assert(cmds.size() == built.size())
	assert(panel.handle_back())
	assert(not panel.visible)

	var src := FileAccess.get_file_as_string("res://coach/assist_acl_builder.gd")
	assert(src.find("Color(") == -1)

	quit(0)
