class_name PropsV1
extends RefCounted

const PROP_IDS: Array[String] = [
	"desk",
	"chair",
	"workstation",
	"wall_jack",
	"switch_rack",
	"patch_panel",
]


static func build_prop(decor_id: String, palette: Theme = null) -> Node3D:
	var root_node := Node3D.new()
	root_node.name = decor_id
	root_node.set_meta("decor_id", decor_id)

	var body_mat := _material(palette, &"steel-700", false)
	var accent_mat := _material(palette, &"blue-team", true)
	var ok_mat := _material(palette, &"ok", true)

	match decor_id:
		"desk":
			_add_box(root_node, "Top", Vector3(1.6, 0.08, 0.8), Vector3(0.0, 0.74, 0.0), body_mat)
		"chair":
			_add_box(root_node, "Seat", Vector3(0.5, 0.08, 0.5), Vector3(0.0, 0.45, 0.0), body_mat)
			_add_box(root_node, "Back", Vector3(0.5, 0.5, 0.08), Vector3(0.0, 0.74, -0.21), body_mat)
		"workstation":
			_add_box(root_node, "Tower", Vector3(0.22, 0.45, 0.45), Vector3(-0.35, 0.225, 0.0), body_mat)
			_add_box(root_node, "Screen", Vector3(0.65, 0.4, 0.05), Vector3(0.1, 0.35, 0.0), accent_mat)
		"wall_jack":
			_add_box(root_node, "Plate", Vector3(0.18, 0.18, 0.04), Vector3.ZERO, body_mat)
			_add_box(root_node, "Led", Vector3(0.04, 0.04, 0.05), Vector3(0.04, 0.04, 0.01), ok_mat)
		"switch_rack":
			_add_box(root_node, "Cabinet", Vector3(0.8, 2.0, 0.8), Vector3(0.0, 1.0, 0.0), body_mat)
			_add_box(root_node, "StatusBar", Vector3(0.6, 0.06, 0.04), Vector3(0.0, 1.75, 0.41), accent_mat)
		"patch_panel":
			_add_box(root_node, "Chassis", Vector3(0.65, 0.16, 0.2), Vector3.ZERO, body_mat)
			_add_box(root_node, "PortRow", Vector3(0.55, 0.05, 0.02), Vector3(0.0, 0.0, 0.11), ok_mat)
		_:
			_add_box(root_node, "Fallback", Vector3(0.5, 0.5, 0.5), Vector3(0.0, 0.25, 0.0), body_mat)
	return root_node


static func _add_box(parent: Node3D, node_name: String, size: Vector3, pos: Vector3, mat: Material) -> void:
	var mesh_inst := MeshInstance3D.new()
	mesh_inst.name = node_name
	var box := BoxMesh.new()
	box.size = size
	mesh_inst.mesh = box
	mesh_inst.position = pos
	mesh_inst.material_override = mat
	parent.add_child(mesh_inst)


static func _material(palette: Theme, token: StringName, emissive: bool) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	var color := palette.get_color(token, &"Palette") if palette != null else Color.WHITE
	mat.albedo_color = color
	if emissive:
		mat.emission_enabled = true
		mat.emission = color
		mat.emission_energy_multiplier = 1.6
	return mat
