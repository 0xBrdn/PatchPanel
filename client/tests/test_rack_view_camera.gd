extends SceneTree

const RackViewCamera := preload("res://world/rack_view_camera.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var cam := Camera3D.new()
	cam.position = Vector3(10, 10, 10)
	cam.rotation = Vector3(-0.6, 0.7, 0.0)
	root.add_child(cam)

	var rack_cam := RackViewCamera.new()
	rack_cam.dolly_duration_sec = 0.2
	root.add_child(rack_cam)

	var modes: Array[int] = []
	rack_cam.mode_changed.connect(func(m: int) -> void: modes.append(m))

	rack_cam.enter_rack_view(cam, Vector3(0, 1.5, 2.0), Vector3(0, 1.5, 0.0))
	assert(rack_cam.mode == RackViewCamera.Mode.DOLLYING_IN)

	rack_cam.step(cam, 0.1)
	assert(rack_cam.mode == RackViewCamera.Mode.DOLLYING_IN)
	rack_cam.step(cam, 0.15)
	assert(rack_cam.mode == RackViewCamera.Mode.RACK_VIEW)
	assert(cam.position.is_equal_approx(Vector3(0, 1.5, 2.0)))

	rack_cam.exit_rack_view(cam)
	assert(rack_cam.mode == RackViewCamera.Mode.DOLLYING_OUT)
	rack_cam.step(cam, 0.25)
	assert(rack_cam.mode == RackViewCamera.Mode.WORLD)
	assert(cam.position.is_equal_approx(Vector3(10, 10, 10)))

	assert(modes == [
		RackViewCamera.Mode.DOLLYING_IN,
		RackViewCamera.Mode.RACK_VIEW,
		RackViewCamera.Mode.DOLLYING_OUT,
		RackViewCamera.Mode.WORLD,
	])
	quit(0)
