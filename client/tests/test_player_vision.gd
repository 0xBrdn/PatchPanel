extends SceneTree

const PlayerVision := preload("res://actors/player_vision.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var vision := PlayerVision.new(palette)
	root.add_child(vision)
	assert(vision.is_shadow_casting())
	vision.set_shadow_casting(false)
	assert(not vision.is_shadow_casting())
	vision.set_shadow_casting(true)
	vision.apply_los_snapshot([
		{"x": 40, "y": -10},
		{"x": 50, "y": 0},
		{"x": 40, "y": 10},
	], 50.0)
	assert(vision.segment_count() == 3)
	assert(vision.get_node("LosCone").polygon.size() >= 3)

	var src := FileAccess.get_file_as_string("res://actors/player_vision.gd")
	assert(src.find("Color(") == -1)

	quit(0)
