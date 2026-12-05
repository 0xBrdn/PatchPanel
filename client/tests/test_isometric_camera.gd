extends SceneTree

const MAIN := preload("res://scenes/main.tscn")
const CAMERA := preload("res://scenes/isometric_camera.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var camera: CAMERA = scene.get_node("IsometricCamera")
	var passed := camera == root.get_camera_3d() and camera.projection == Camera3D.PROJECTION_ORTHOGONAL
	passed = passed and camera.rotation_degrees.is_equal_approx(Vector3(-35.0, 45.0, 0.0))
	passed = passed and camera.project_ray_normal(Vector2.ZERO).is_equal_approx(-camera.basis.z)
	var initial := camera.size
	camera.change_zoom(-10)
	camera.pan_to(Vector2(1000, -1000))
	camera._process(0.05)
	passed = passed and camera.size < initial and camera.size > CAMERA.VIEW_SIZES.front()
	passed = passed and camera.focus.x > 0.0 and camera.focus.x < camera.pan_bounds.end.x
	camera._process(10.0)
	passed = passed and is_equal_approx(camera.size, CAMERA.VIEW_SIZES.front())
	var expected := Vector2(camera.pan_bounds.end.x, camera.pan_bounds.position.y)
	passed = passed and camera.focus.is_equal_approx(expected)
	var center := root.get_visible_rect().size / 2.0
	var ground_hit: Variant = Plane(Vector3.UP).intersects_ray(camera.project_ray_origin(center), -camera.basis.z)
	passed = passed and ground_hit != null and ground_hit.is_equal_approx(Vector3(expected.x, 0, expected.y))
	camera.change_zoom(100)
	camera._process(10.0)
	passed = passed and is_equal_approx(camera.size, CAMERA.VIEW_SIZES.back())
	if not passed:
		push_error("Isometric camera projection, zoom or focus check failed")
	quit(0 if passed else 1)
