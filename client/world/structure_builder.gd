class_name StructureBuilder
extends RefCounted

const WALL_HEIGHT := 2.5
const WALL_THICKNESS := 0.2


static func build_wall_segment(
	id: String,
	start: Vector3,
	end: Vector3,
	material: Material = null,
) -> Node3D:
	var wall := Node3D.new()
	wall.name = id
	var delta := end - start
	var length := maxf(delta.length(), WALL_THICKNESS)
	var mesh_inst := MeshInstance3D.new()
	mesh_inst.name = "Mesh"
	var box := BoxMesh.new()
	box.size = Vector3(length, WALL_HEIGHT, WALL_THICKNESS)
	mesh_inst.mesh = box
	if material != null:
		mesh_inst.material_override = material
	wall.add_child(mesh_inst)
	wall.position = (start + end) * 0.5 + Vector3(0.0, WALL_HEIGHT * 0.5, 0.0)
	if delta.length_squared() > 0.0001:
		wall.rotation.y = -atan2(delta.z, delta.x)
	return wall


static func build_corner_junction(
	id: String,
	pos: Vector3,
	kind: String = "corner",
	material: Material = null,
) -> Node3D:
	var node := Node3D.new()
	node.name = id
	node.set_meta("junction_kind", kind)
	var mesh_inst := MeshInstance3D.new()
	mesh_inst.name = "Post"
	var box := BoxMesh.new()
	box.size = Vector3(WALL_THICKNESS, WALL_HEIGHT, WALL_THICKNESS)
	mesh_inst.mesh = box
	if material != null:
		mesh_inst.material_override = material
	node.add_child(mesh_inst)
	node.position = pos + Vector3(0.0, WALL_HEIGHT * 0.5, 0.0)
	return node


static func build_door_frame(
	id: String,
	pos: Vector3,
	opening_width: float = 1.2,
	door_height: float = 2.0,
	material: Material = null,
) -> Node3D:
	var frame := Node3D.new()
	frame.name = id
	frame.position = pos
	frame.set_meta("opening_width", opening_width)

	var post_offset := (opening_width + WALL_THICKNESS) * 0.5
	for side: Array in [["LeftPost", -post_offset], ["RightPost", post_offset]]:
		var post := MeshInstance3D.new()
		post.name = side[0]
		var box := BoxMesh.new()
		box.size = Vector3(WALL_THICKNESS, door_height, WALL_THICKNESS)
		post.mesh = box
		post.position = Vector3(float(side[1]), door_height * 0.5, 0.0)
		if material != null:
			post.material_override = material
		frame.add_child(post)

	var lintel := MeshInstance3D.new()
	lintel.name = "Lintel"
	var lintel_height := maxf(WALL_HEIGHT - door_height, 0.2)
	var lintel_box := BoxMesh.new()
	lintel_box.size = Vector3(opening_width + WALL_THICKNESS * 2.0, lintel_height, WALL_THICKNESS)
	lintel.mesh = lintel_box
	lintel.position = Vector3(0.0, door_height + lintel_height * 0.5, 0.0)
	if material != null:
		lintel.material_override = material
	frame.add_child(lintel)
	return frame
