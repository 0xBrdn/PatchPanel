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
	term.open_device("sw1", "sw1>")

	assert(term.get_ghost_text() == "")
	term.set_ghost_suggestion("show vlan brief")
	assert(term.get_ghost_text() == "show vlan brief")
	assert(term.get_node("Body/InputRow/Ghost").text.contains("show vlan brief"))

	var accepted := term.accept_ghost_suggestion()
	assert(accepted == "show vlan brief")
	assert(term.get_ghost_text() == "")
	assert(term.get_node("Body/InputRow/Input").text == "show vlan brief")

	term.set_ghost_suggestion("configure terminal")
	term.clear_ghost_suggestion()
	assert(term.get_ghost_text() == "")

	term.set_ghost_suggestion("enable")
	var cmd := term.submit_line("")
	assert(cmd["action"]["text"] == "enable")
	assert(term.get_ghost_text() == "")

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)

	quit(0)
