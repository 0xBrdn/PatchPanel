extends SceneTree

const TerminalWindow := preload("res://terminal/terminal_window.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var term := TerminalWindow.new(palette, ui_theme)
	root.add_child(term)

	assert(term.has_split_view())
	assert(term.get_node("Body/Split") is HSplitContainer)
	assert(term.get_node("Body/Split/Diagram") is RichTextLabel)
	assert(term.get_node("Body/Split/ScreenFrame/Output") is RichTextLabel)

	term.open_device("sw1", "sw1>")
	assert(term.port_count() == 0)
	assert(term.topology_count() == 0)

	var ports: Array[Dictionary] = [
		{"name": "Gi0/1", "state": "up", "vlan": "20"},
		{"name": "Gi0/2", "state": "down", "vlan": "1"},
	]
	term.set_ports(ports)
	assert(term.port_count() == 2)
	var diagram := term.get_diagram_text()
	assert(diagram.contains("Gi0/1"))

	term.set_topology([{"id": "sw1", "type": "switch"}, {"id": "pc1", "type": "host"}])
	assert(term.topology_count() == 2)

	term.set_ports([{"name": "Gi0/1", "state": "degraded", "vlan": "20"}])
	assert(term.port_count() == 1)

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	quit(0)
