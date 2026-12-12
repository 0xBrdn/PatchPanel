extends SceneTree

const StructureBuilder := preload("res://world/structure_builder.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var mat := StandardMaterial3D.new()
	var wall := StructureBuilder.build_wall_segment("w1", Vector3(0, 0, 0), Vector3(4, 0, 0), mat)
	assert(wall.name == "w1" and wall.position.is_equal_approx(Vector3(2.0, 1.25, 0.0)))
	var wall_mesh := wall.get_node("Mesh") as MeshInstance3D
	assert(wall_mesh != null and (wall_mesh.mesh as BoxMesh).size.x == 4.0)

	var corner := StructureBuilder.build_corner_junction("c1", Vector3(4, 0, 0), "t_junction", mat)
	assert(corner.name == "c1" and corner.get_meta("junction_kind") == "t_junction")
	assert(corner.get_node_or_null("Post") != null)

	var door := StructureBuilder.build_door_frame("d1", Vector3(2, 0, 4), 1.4, 2.0, mat)
	assert(door.name == "d1" and door.get_meta("opening_width") == 1.4)
	for part in ["LeftPost", "RightPost", "Lintel"]:
		assert(door.get_node_or_null(part) != null)

	for fixture: Node in [wall, corner, door]:
		fixture.free()
	quit(0)
