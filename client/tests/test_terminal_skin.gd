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

	assert(term.has_scanlines())
	assert(term.is_bbcode_enabled())
	assert(term.is_text_crisp())
	assert(term.get_node("Body/Split/ScreenFrame/Output") is RichTextLabel)
	assert(term.get_node("Body/Split/ScreenFrame/Scanlines") != null)
	assert(term.get_node("Body/InputRow/Input") is LineEdit)

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	term.open_device("sw1", "sw1>")
	assert(term.visible)
	assert(term.device_id == "sw1")

	quit(0)
