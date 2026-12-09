extends SceneTree

const BriefingTicket := preload("res://menu/briefing_ticket.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var ticket := BriefingTicket.new(palette, ui_theme)
	root.add_child(ticket)

	assert(not ticket.visible)

	var starts := [0]
	var learns := [0]
	var backs := [0]
	ticket.start_pressed.connect(func() -> void: starts[0] += 1)
	ticket.learn_first_pressed.connect(func() -> void: learns[0] += 1)
	ticket.back_pressed.connect(func() -> void: backs[0] += 1)

	ticket.open_from_node({
		"id": "ch1",
		"title": "Small Office",
		"plain_goal": "Restore the desk link",
		"difficulty": "Standard",
		"concept_chips": ["VLAN", "trunk"],
		"acceptance": ["Link is up", "VLAN 20 assigned"],
	})
	assert(ticket.visible)
	assert(ticket.get_mission_id() == "ch1")
	assert(ticket.get_node("Body/Title").text == "Small Office")
	assert(ticket.get_node("Body/Description").text.contains("Restore the desk link"))
	assert(ticket.get_node("Body/Reporter").text.contains("Network Ops"))
	assert(ticket.get_node("Body/Priority").text.contains("Standard"))
	assert(ticket.get_node("Body/Acceptance").get_child_count() == 2)
	assert(ticket.get_node("Body/Chips").get_child_count() == 2)

	ticket.get_node("Body/Actions/Start").pressed.emit()
	ticket.get_node("Body/Actions/LearnFirst").pressed.emit()
	ticket.get_node("Body/Actions/Back").pressed.emit()
	assert(starts[0] == 1 and learns[0] == 1 and backs[0] == 1)
	assert(not ticket.visible)

	var src := FileAccess.get_file_as_string("res://menu/briefing_ticket.gd")
	assert(src.find("Color(") == -1)

	quit(0)
