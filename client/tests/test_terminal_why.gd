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

	term.load_explanations({
		"invalid_input": "The command syntax is wrong. Check spelling and order.",
		"access_denied": "You need higher privilege. Try enable.",
		"default": "Something went wrong. Read the message carefully.",
	})

	assert(not term.is_why_visible())
	assert(term.explanation_for("invalid_input").contains("syntax"))
	assert(term.explanation_for("missing_key").contains("Something went wrong"))

	var toggles: Array[String] = []
	term.why_toggled.connect(func(key: String, vis: bool) -> void:
		toggles.append("%s:%s" % [key, str(vis)])
	)

	term.show_why("invalid_input")
	assert(term.is_why_visible())
	assert(term.get_node("Body/WhyPanel/WhyText").text.contains("syntax"))
	assert(toggles.has("invalid_input:true"))

	term.hide_why()
	assert(not term.is_why_visible())

	var fmt := term.format_output_line("% Invalid input detected")
	assert(fmt.contains("Why?"))
	assert(fmt.contains("why:invalid_input"))

	assert(not term.load_explanations_from_yaml("res://does_not_exist.json"))
	assert(term.explanation_for("x").contains("No explanation"))

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)

	quit(0)
