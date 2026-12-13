extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var scene := Office.spawn(root)
	var loader = scene.world_loader
	var room: Node3D = loader.get_room_node("lab")
	assert(room.position == Vector3(7.5, 0, 4.5))
	var slab := room.get_node("Slab") as MeshInstance3D
	assert(slab.mesh.size == Vector3(16, .25, 10))
	assert(slab.material_override is ShaderMaterial)
	assert(slab.material_override.get_shader_parameter("room_half") == Vector2(8, 5))

	# Check both sides of the doorway in world space, including the half-tile offset.
	var split: Node3D = loader._build_room("split", {"bounds": [0, 0, 16, 10]}, 0, [[6, 0]])
	scene.add_child(split)
	var ends: Array[float] = []
	for wall in split.get_children():
		if wall.has_node("Skirting") and is_equal_approx(wall.global_position.z, -.5):
			var half: float = wall.get_node("Skirting").mesh.size.x * .5
			ends.append(wall.global_position.x - half)
			ends.append(wall.global_position.x + half)
	ends.sort()
	assert(ends.size() == 4)
	assert(is_equal_approx(ends[1], 5.3) and is_equal_approx(ends[2], 6.7))
	quit(0)
