extends SceneTree

const DebugOverlay := preload("res://ui/debug_overlay.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var overlay := DebugOverlay.new(palette, ui_theme)
	root.add_child(overlay)

	assert(not overlay.visible)
	assert(not overlay.is_overlay_visible())

	overlay.set_frame_time_ms(16.7)
	assert(overlay.get_frame_text() == "Frame: 16.7 ms")

	overlay.set_extra("entities=42")
	assert(overlay.get_node("Body/Extra").text == "entities=42")

	var shown := overlay.toggle()
	assert(shown and overlay.visible and overlay.is_overlay_visible())

	var hidden := overlay.toggle()
	assert(not hidden and not overlay.visible and not overlay.is_overlay_visible())

	overlay.show_overlay()
	assert(overlay.is_overlay_visible())
	overlay.hide_overlay()
	assert(not overlay.is_overlay_visible())

	var key := InputEventKey.new()
	key.keycode = KEY_F10
	key.pressed = true
	assert(overlay.handle_key_event(key))
	assert(overlay.is_overlay_visible())
	assert(overlay.handle_key_event(key))
	assert(not overlay.is_overlay_visible())

	var other := InputEventKey.new()
	other.keycode = KEY_F9
	other.pressed = true
	assert(not overlay.handle_key_event(other))

	var src := FileAccess.get_file_as_string("res://ui/debug_overlay.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	quit(0)
