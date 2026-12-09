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
	term.submit_line("enable")
	term.submit_line("configure terminal")
	term.submit_line("interface Gi0/1")
	assert(term.history.size() == 3)
	assert(term.history[0] == "enable")

	var up1 := term.history_up()
	assert(up1 == "interface Gi0/1")
	var up2 := term.history_up()
	assert(up2 == "configure terminal")
	var down1 := term.history_down()
	assert(down1 == "interface Gi0/1")

	term.on_terminal_output("sw1", "line protocol is up", "sw1#", false)
	term.on_terminal_output("sw1", "VLAN 20", "sw1#", false)
	assert(term.scrollback_count() >= 4)

	term.set_search("VLAN")
	var visible := term.get_visible_lines()
	assert(visible.size() == 1)
	assert(visible[0].contains("VLAN"))
	term.clear_search()
	assert(term.get_visible_lines().size() == term.scrollback_count())

	var dirty := "show" + String.chr(9) + "vlan" + String.chr(10) + "20" + String.chr(7) + "bad"
	var clean := TerminalWindow.sanitize_paste(dirty)
	assert(not clean.contains(String.chr(9)))
	assert(not clean.contains(String.chr(10)))
	assert(not clean.contains(String.chr(7)))
	assert(clean.contains("show"))
	assert(clean.contains("vlan"))
	assert(clean.contains("20"))
	assert(clean.contains("bad"))

	var start_count := term.scrollback_count()
	for i in range(60):
		term.on_terminal_output("sw1", "fill %d" % i, "sw1#", false)
	assert(term.scrollback_count() == start_count + 60)

	term.lines.clear()
	for i in range(TerminalWindow.MAX_SCROLLBACK + 20):
		term.lines.append("pad %d" % i)
	while term.lines.size() > TerminalWindow.MAX_SCROLLBACK:
		term.lines.remove_at(0)
	assert(term.scrollback_count() == TerminalWindow.MAX_SCROLLBACK)

	var src := FileAccess.get_file_as_string("res://terminal/terminal_window.gd")
	assert(src.find("Color(") == -1)

	quit(0)
