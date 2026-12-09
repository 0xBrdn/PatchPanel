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

	var completes: Array[String] = []
	var helps: Array[String] = []
	term.completion_requested.connect(func(prefix: String) -> void:
		completes.append(prefix)
	)
	term.help_requested.connect(func(token: String) -> void:
		helps.append(token)
	)

	term.get_node("Body/InputRow/Input").text = "sh"
	term.request_tab_completion()
	assert(completes == ["sh"])

	term.on_completion_response(["show", "shutdown"])
	assert(term.get_completion_candidates().size() == 2)
	assert(term.scrollback_count() >= 1)

	term.on_completion_response(["show vlan"])
	assert(term.get_node("Body/InputRow/Input").text == "show vlan")

	term.request_help("show")
	assert(helps == ["show"])
	term.on_help_response(["show vlan", "show interfaces"])
	assert(term.scrollback_count() >= 3)

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)

	quit(0)
