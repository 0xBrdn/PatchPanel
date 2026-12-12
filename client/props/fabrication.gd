extends RefCounted
## Group repeated machined parts by finish, keeping the draw count per assembly low.
var parent: Node3D
var palette: Theme
var _groups := {}
var _materials := {}


func _init(node: Node3D, colors: Theme) -> void:
	parent = node
	palette = colors


func finish(token: StringName, emission := 0.0) -> StandardMaterial3D:
	var key := "%s/%s" % [token, emission]
	if not _materials.has(key):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = palette.get_color(token, &"Palette") if palette != null else Color.WHITE
		mat.metallic = .28
		mat.roughness = .39
		if emission > 0:
			mat.emission_enabled = true
			mat.emission = mat.albedo_color
			mat.emission_energy_multiplier = emission
		_materials[key] = mat
	return _materials[key]


func part(size: Vector3, pos: Vector3, mat: Material, rotation := Vector3.ZERO) -> void:
	# Displays and windows need a full 0..1 UV rectangle on the front face.
	if mat is ShaderMaterial and not mat.get_meta("diodes",false):
		var panel := MeshInstance3D.new()
		var plane := QuadMesh.new()
		plane.size = Vector2(size.x,size.y)
		plane.material = mat
		panel.mesh = plane
		panel.position = pos + Vector3.BACK*size.z*.5
		panel.rotation = rotation
		panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(panel)
		return
	if not _groups.has(mat):
		_groups[mat] = []
	_groups[mat].append(Transform3D(Basis.from_euler(rotation).scaled_local(size),pos))


func flush() -> void:
	for mat: Material in _groups:
		var inst := MultiMeshInstance3D.new()
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = BoxMesh.new()
		batch.mesh.material = mat
		var transforms: Array = _groups[mat]
		batch.instance_count = transforms.size()
		for i in transforms.size():
			batch.set_instance_transform(i, transforms[i])
		inst.multimesh = batch
		parent.add_child(inst)
	_groups.clear()


func lettering(text: String, height: float, pos: Vector3, token := &"text") -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.font_size = 64
	label.outline_size = 0
	label.pixel_size = height / 48.0
	label.position = pos
	if palette:
		label.modulate = palette.get_color(token, &"Palette")
	parent.add_child(label)
	return label


func drum(radius: float, height: float, pos: Vector3, mat: Material) -> MeshInstance3D:
	var inst := MeshInstance3D.new()
	var shape := CylinderMesh.new()
	shape.top_radius = radius
	shape.bottom_radius = radius
	shape.height = height
	shape.radial_segments = 48
	shape.material = mat
	inst.mesh = shape
	inst.position = pos
	parent.add_child(inst)
	return inst
