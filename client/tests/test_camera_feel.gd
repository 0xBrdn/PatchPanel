extends SceneTree

const CameraFeel := preload("res://fx/camera_feel.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var cam := CameraFeel.new()
	root.add_child(cam)
	cam.add_trauma(0.5)
	assert(cam.trauma > 0.0)
	cam.request_hit_stop(40.0)
	assert(cam.is_in_hit_stop())
	cam.update_feel(0.05, true)
	cam.set_reduced_motion(true)
	cam.add_trauma(1.0)
	assert(cam.trauma == 0.0)
	var off := cam.update_feel(0.1, true)
	assert(off == Vector2.ZERO)

	var src := FileAccess.get_file_as_string("res://fx/camera_feel.gd")
	assert(src.find("Color(") == -1)

	quit(0)
