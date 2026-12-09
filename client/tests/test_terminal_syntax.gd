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

	var prompt_fmt := term.format_output_line("sw1>show vlan")
	assert(prompt_fmt.contains("[color="))
	assert(prompt_fmt.contains("[/color]"))

	var err_fmt := term.format_output_line("% Invalid input")
	assert(err_fmt.contains("[color="))

	var ok_fmt := term.format_output_line("line protocol is up")
	assert(ok_fmt.contains("[color="))

	var kw_fmt := term.format_output_line("interface vlan 20")
	assert(kw_fmt.contains("[color="))

	var escaped := term.format_output_line("array[0] = 1")
	assert(escaped.contains("[lb]0[rb]"))
	assert(not escaped.contains("array[0]"))

	term.on_terminal_output("sw1", "% Error: denied", "sw1>", false)
	term.on_terminal_output("sw1", "success ok", "sw1>", false)
	assert(term.scrollback_count() >= 2)

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	quit(0)
