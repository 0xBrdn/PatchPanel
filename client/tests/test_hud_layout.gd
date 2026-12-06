extends SceneTree

const HudLayout := preload("res://ui/hud_layout.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var layout := HudLayout.new()
	root.add_child(layout)

	assert(layout.get_theme_constant(&"margin_left") == 32)
	assert(layout.get_theme_constant(&"margin_top") == 32)

	assert(is_equal_approx(layout.set_ui_scale(0.5), 0.80))
	assert(layout.get_theme_constant(&"margin_left") == 26)

	assert(is_equal_approx(layout.set_ui_scale(2.0), 1.50))
	assert(layout.get_theme_constant(&"margin_right") == 48)

	quit(0)
