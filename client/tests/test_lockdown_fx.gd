extends SceneTree

const LockdownFx := preload("res://actors/lockdown_fx.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var fx := LockdownFx.new(palette)
	root.add_child(fx)

	var finished := [false]
	fx.slam_finished.connect(func() -> void:
		finished[0] = true
	)

	fx.set_accessibility(false, true)
	fx.play_door_slam()
	assert(finished[0])
	assert(not fx.is_slamming())

	fx.set_accessibility(true, false)
	fx.start_strobe()
	assert(not fx.is_strobing())

	fx.set_accessibility(false, false)
	fx.start_strobe()
	assert(fx.is_strobing())
	fx.stop_strobe()
	assert(not fx.is_strobing())

	var src := FileAccess.get_file_as_string("res://actors/lockdown_fx.gd")
	assert(src.find("Color(") == -1)

	quit(0)
