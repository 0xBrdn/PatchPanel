extends SceneTree

const InteractionPrompt := preload("res://ui/interaction_prompt.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var prompt := InteractionPrompt.new(palette, ui_theme)
	root.add_child(prompt)

	assert(not prompt.visible)

	var completed := [false]
	prompt.hold_completed.connect(func() -> void:
		completed[0] = true
	)

	prompt.set_prompt(&"interact", "Open switch", "E")
	assert(prompt.visible)
	assert(prompt.get_action() == &"interact")
	assert(prompt.get_verb() == "Open switch")
	assert(prompt.get_node("GlyphPanel/Glyph").text == "E")
	assert(prompt.get_node("Verb").text == "Open switch")
	assert(is_equal_approx(prompt.get_hold_progress(), 0.0))
	assert(not prompt.is_holding())
	assert(not prompt.get_node("HoldRing").visible)

	prompt.set_hold_progress(0.4)
	assert(is_equal_approx(prompt.get_hold_progress(), 0.4))
	assert(prompt.is_holding())
	assert(prompt.get_node("HoldRing").visible)
	assert(not completed[0])

	prompt.set_hold_progress(1.0)
	assert(is_equal_approx(prompt.get_hold_progress(), 1.0))
	assert(completed[0])

	prompt.set_hold_progress(-0.5)
	assert(is_equal_approx(prompt.get_hold_progress(), 0.0))

	prompt.set_prompt(&"plug", "Plug cable")
	assert(prompt.get_node("GlyphPanel/Glyph").text == "PLUG")
	assert(prompt.get_verb() == "Plug cable")

	prompt.clear_prompt()
	assert(not prompt.visible)
	assert(prompt.get_action() == &"")
	assert(prompt.get_verb() == "")

	var src := FileAccess.get_file_as_string("res://ui/interaction_prompt.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	quit(0)
