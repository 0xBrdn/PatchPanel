extends Node3D

const JACKET := preload("res://cables/routed_cable.gdshader")
const RADIUS := 0.045

@export var route: PackedVector3Array
@export_range(0, 7) var vlan_slot := 0
@export_range(0.0, 1.0) var traffic := 0.5

var _path := Curve3D.new()
var _packets: Array[MeshInstance3D] = []
var _distance := 0.0


func _ready() -> void:
	var palette := get_node("/root/Palette")
	var tint: Color = palette.vlan_colors[vlan_slot]
	var jacket := ShaderMaterial.new()
	jacket.shader = JACKET
	jacket.set_shader_parameter("vlan_color", tint)
	jacket.set_shader_parameter("mark_width", 0.18 + 0.08 * vlan_slot)
	var joint := SphereMesh.new()
	joint.radius = RADIUS
	joint.height = RADIUS * 2.0
	joint.material = jacket
	var length_so_far := 0.0
	for i in route.size():
		_path.add_point(route[i])
		if i == 0:
			continue
		var offset := route[i] - route[i - 1]
		var length := offset.length()
		var tube := CylinderMesh.new()
		tube.top_radius = RADIUS
		tube.bottom_radius = RADIUS
		tube.height = length
		tube.radial_segments = 8
		tube.rings = 0
		tube.material = jacket
		var segment := _piece(tube, (route[i - 1] + route[i]) * 0.5)
		segment.quaternion = Quaternion(Vector3.UP, offset.normalized())
		segment.set_instance_shader_parameter("segment_length", length)
		segment.set_instance_shader_parameter("segment_start", length_so_far)
		length_so_far += length
		if i < route.size() - 1:
			_piece(joint, route[i]).set_instance_shader_parameter("segment_start", length_so_far)
	if traffic <= 0.0 or length_so_far == 0.0:
		set_process(false)
		return
	var light := StandardMaterial3D.new()
	light.albedo_color = tint
	light.emission_enabled = true
	light.emission = tint.lerp(palette.theme.get_color(&"text", &"Palette"), 0.65)
	light.emission_energy_multiplier = 3.0
	var pulse := SphereMesh.new()
	pulse.radius = RADIUS * 1.6
	pulse.height = pulse.radius * 2.0
	pulse.material = light
	for i in ceili(length_so_far * traffic / 3.0):
		_packets.append(_piece(pulse, route[0]))
	_process(0.0)


func _piece(mesh: Mesh, point: Vector3) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.mesh = mesh
	piece.position = point
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(piece)
	return piece


func _process(delta: float) -> void:
	var length := _path.get_baked_length()
	_distance = fposmod(_distance + delta * (1.0 + 3.0 * traffic), length)
	for i in _packets.size():
		var offset := fposmod(_distance + length * i / _packets.size(), length)
		_packets[i].position = _path.sample_baked(offset)
