class_name DeviceFactory
extends RefCounted

const PLACEHOLDER_COLOR := Color(0.95, 0.2, 0.75, 1.0)

var _scenes: Dictionary = {}
var _paths: Dictionary = {}


func register_scene(decor_id: String, scene: PackedScene) -> void:
	if decor_id.is_empty() or scene == null:
		return
	_scenes[decor_id] = scene


func register_path(decor_id: String, res_path: String) -> void:
	if decor_id.is_empty() or res_path.is_empty():
		return
	_paths[decor_id] = res_path


func has_asset(decor_id: String) -> bool:
	if _scenes.has(decor_id):
		return true
	if _paths.has(decor_id):
		return ResourceLoader.exists(str(_paths[decor_id]))
	return false


func create_device_node(device_id: String, decor_id: String, fields: Dictionary = {}) -> Node3D:
	var node: Node3D = null
	var is_placeholder := false

	if _scenes.has(decor_id):
		var packed: PackedScene = _scenes[decor_id]
		var inst := packed.instantiate()
		if inst is Node3D:
			node = inst
	elif _paths.has(decor_id):
		var path: String = str(_paths[decor_id])
		if ResourceLoader.exists(path):
			var loaded := ResourceLoader.load(path)
			if loaded is PackedScene:
				var inst := (loaded as PackedScene).instantiate()
				if inst is Node3D:
					node = inst

	if node == null:
		node = _build_placeholder()
		is_placeholder = true

	node.name = device_id
	node.set_meta("decor_id", decor_id)
	node.set_meta("is_placeholder", is_placeholder)
	if fields.has("device_kind"):
		node.set_meta("device_kind", str(fields["device_kind"]))
	return node


static func _build_placeholder() -> Node3D:
	var root_node := Node3D.new()
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.name = "PlaceholderMesh"
	var box := BoxMesh.new()
	box.size = Vector3(0.8, 0.8, 0.8)
	mesh_instance.mesh = box
	var mat := StandardMaterial3D.new()
	mat.albedo_color = PLACEHOLDER_COLOR
	mesh_instance.material_override = mat
	root_node.add_child(mesh_instance)
	return root_node
