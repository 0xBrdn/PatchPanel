extends SceneTree

const RackStatusLeds := preload("res://decor/rack_status_leds.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var leds := RackStatusLeds.new(palette)
	root.add_child(leds)
	leds.set_device_counts(4, 4)
	assert(leds.aggregate_ok())
	leds.set_device_counts(2, 4)
	assert(not leds.aggregate_ok())
	leds.set_siem_alert(true)
	assert(leds.is_blinking())
	leds.set_reduced_flashing(true)
	assert(not leds.is_blinking())

	var src := FileAccess.get_file_as_string("res://decor/rack_status_leds.gd")
	assert(src.find("Color(") == -1)

	quit(0)
