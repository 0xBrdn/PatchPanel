extends SceneTree

const InputLayer := preload("res://input/input_layer.gd")
const UiTheme := preload("res://ui/ui_theme.gd")
const UiWidgetsDisplay := preload("res://ui/widgets_display.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var ring := UiWidgetsDisplay.make_progress_ring(palette, 0.5)
	assert(is_equal_approx(ring.progress, 0.5))
	ring.progress = 1.5
	assert(is_equal_approx(ring.progress, 1.0))

	var input_layer := InputLayer.new()
	root.add_child(input_layer)
	input_layer.register_defaults()

	var glyph := UiWidgetsDisplay.make_key_glyph(&"interact", input_layer, palette, ui_theme)
	assert(glyph.get_node("Glyph").text == "E")

	var joy := InputEventJoypadButton.new()
	joy.button_index = JOY_BUTTON_A
	input_layer.observe_input(joy)
	assert(glyph.get_node("Glyph").text == "A")

	var row := UiWidgetsDisplay.make_list_row("VLAN 20", "10.0.20.0/24", ui_theme)
	assert(row.get_node("Title").text == "VLAN 20")
	assert(row.get_node("Detail").text == "10.0.20.0/24")

	quit(0)
