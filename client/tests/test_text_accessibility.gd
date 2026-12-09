extends SceneTree

const TextAccessibility := preload("res://accessibility/text_accessibility.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var text := TextAccessibility.new()
	assert(text.body_font_size() >= 16)
	text.set_ui_scale(0.5)
	assert(is_equal_approx(text.ui_scale, 0.80))
	assert(text.body_font_size() >= 16)
	text.set_ui_scale(2.0)
	assert(is_equal_approx(text.ui_scale, 1.50))
	text.set_dyslexia_font(true)
	assert(text.font_path().find("dyslexia") != -1)
	assert(text.briefing_font_size() >= text.body_font_size())

	var palette := Theme.new()
	palette.set_color(&"ink", &"Palette", Color(0.95, 0.95, 0.95, 1.0))
	palette.set_color(&"panel", &"Palette", Color(0.08, 0.09, 0.12, 1.0))
	var ink: Color = palette.get_color(&"ink", &"Palette")
	var panel: Color = palette.get_color(&"panel", &"Palette")
	assert(text.contrast_ok(ink, panel))

	var label := Label.new()
	root.add_child(label)
	text.apply_to_label(label, palette, "body")
	assert(label.get_theme_font_size("font_size") >= 16)

	var src := FileAccess.get_file_as_string("res://accessibility/text_accessibility.gd")
	assert(src.find("Color(0.") == -1)

	print("test_text_accessibility OK")
	quit(0)
