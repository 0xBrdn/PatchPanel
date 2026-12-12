extends RefCounted
## One draw per primitive family, regardless of the number of facade details.
## These meshes never participate in picking, collision, shadow maps or GI.
enum Finish { DARK, METAL, ALLOY, TOWER, ICE, AMBER, SIGN, GRILLE, COPPER,
	FIBRE, WARNING, BEACON, ROTOR, TRACK, WINDOW, WALKWAY, LOUVER, HOUSING,
	DISPLAY, LIGHTBOX, FOLIAGE }
enum Motion { FIXED, TRAIN, NORTH, WEST }
const SURFACE := preload("res://render/exterior.gdshader")
var frame := Transform3D.IDENTITY
var movement := Motion.FIXED
var material: ShaderMaterial
var _boxes: Array[Transform3D] = []
var _rounds: Array[Transform3D] = []
var _box_surface := PackedColorArray()
var _round_surface := PackedColorArray()
var _glows: Array[Transform3D] = []
var _glow_surface := PackedColorArray()
var _detailed: bool


func _init(bounds: Rect2, level: int, motion: bool, detailed: bool) -> void:
	_detailed = detailed
	material = ShaderMaterial.new()
	material.shader = SURFACE
	material.set_shader_parameter("floor_center", bounds.get_center())
	material.set_shader_parameter("half_extent", bounds.size * .5)
	material.set_shader_parameter("deck", level)
	material.set_shader_parameter("animate", motion)
	material.set_shader_parameter("detailed", detailed)


func box(size: Vector3, pos: Vector3, finish: Finish, rot := Vector3.ZERO) -> void:
	_boxes.append(frame * Transform3D(Basis.from_euler(rot).scaled_local(size), pos))
	var seed_value := fposmod(pos.x*.213 + pos.z*.174 + pos.y*.41, 1.)
	_box_surface.append(Color(float(finish),seed_value,float(movement),1.))
	if finish == Finish.BEACON:
		glow(pos, Vector2(1.42,1.12),finish,seed_value)


func tube(start: Vector3, end: Vector3, radius: float, finish: Finish) -> void:
	var axis := end-start
	var alignment := Basis(Quaternion(Vector3.UP, axis.normalized()))
	_rounds.append(frame * Transform3D(alignment.scaled_local(Vector3(radius, axis.length(), radius)), (start+end)*.5))
	var seed_value := fposmod(start.x*.71 + start.z*.35, 1.)
	_round_surface.append(Color(float(finish),seed_value,float(movement),0.))
	if finish == Finish.BEACON:
		glow(end, Vector2(1.64,1.29),finish,seed_value)


func glow(pos: Vector3, size: Vector2, finish: Finish, phase := 0.) -> void:
	if not _detailed:
		return
	var plane := Basis.from_scale(Vector3(size.x,size.y,1.))
	_glows.append(Transform3D(plane,frame*pos))
	_glow_surface.append(Color(float(finish),phase,float(movement),1.))


func flush(root: Node3D) -> void:
	if not _boxes.is_empty():
		_emit(root, "Facade", BoxMesh.new(), _boxes, _box_surface)
	if not _rounds.is_empty():
		var drum := CylinderMesh.new()
		drum.radial_segments = 20
		drum.rings = 0
		drum.top_radius = 1.
		drum.bottom_radius = 1.
		drum.height = 1.
		_emit(root, "Conduits", drum, _rounds, _round_surface)
	if not _glows.is_empty():
		var scatter := ShaderMaterial.new()
		scatter.shader = preload("res://render/exterior_glow.gdshader")
		for key in ["deck","floor_center","half_extent","animate","spacing"]:
			var value: Variant = material.get_shader_parameter(key)
			if value != null:
				scatter.set_shader_parameter(key,value)
		_emit(root, "LampScatter", QuadMesh.new(), _glows, _glow_surface, scatter)


func _emit(root: Node3D, id: String, mesh: Mesh, transforms: Array[Transform3D],
		finishes: PackedColorArray, surface: ShaderMaterial = null) -> void:
	var group := MultiMesh.new()
	group.transform_format = MultiMesh.TRANSFORM_3D
	group.use_custom_data = true
	group.mesh = mesh
	group.instance_count = transforms.size()
	for i in transforms.size():
		group.set_instance_transform(i, transforms[i])
		group.set_instance_custom_data(i, finishes[i])
	var node := MultiMeshInstance3D.new()
	node.name = id
	node.multimesh = group
	node.material_override = surface if surface else material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(node)
