extends SceneTree

const HudTopBar := preload("res://ui/top_bar.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var bar := HudTopBar.new(ui_theme)
	root.add_child(bar)

	bar.set_role("Blue", palette)
	assert(bar.role_label.text == "BLUE")

	bar.set_location("Server Room", 2, true)
	assert(bar.location_label.text == "Server Room · Floor 2")
	bar.set_location("Office", 0, false)
	assert(bar.location_label.text == "Office")

	bar.set_time_seconds(272.0)
	assert(bar.timer_label.text == "04:32")

	bar.set_detection(0.65, "elevated", palette)
	assert(is_equal_approx(bar.detection_bar.value, 65.0))
	assert(bar.detection_label.text == "ELEVATED")

	quit(0)
