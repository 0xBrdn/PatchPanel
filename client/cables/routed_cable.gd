extends Node3D

const Patterns := preload("res://accessibility/vlan_pattern_draw.gd")
const JACKET := preload("res://cables/routed_cable.gdshader")
const RADIUS := 0.045
const Sleeve := preload("res://cables/sleeve.gd")

var rounded := false
var linked := true
var radius := RADIUS
var _jacket := ShaderMaterial.new()
var _burst := 0.0
var _direction := 1.0

@export var route: PackedVector3Array
@export_range(0, 7) var vlan_slot := 0
@export_range(0.0, 1.0) var traffic := 0.5

var _path := Curve3D.new()
var _packets: Array[MeshInstance3D] = []
var _distance := 0.0


func _ready() -> void:
	var palette := get_node("/root/Palette")
	var tint: Color = palette.vlan_colors[vlan_slot]
	if route.size() < 2:
		set_process(false)
		return
	_jacket.shader = JACKET
	_jacket.set_shader_parameter("vlan_color", tint)
	if palette.color_blind_safe:
		var pattern := Patterns.pattern_for(vlan_slot)
		_jacket.set_shader_parameter("marks", Patterns.dash_lengths(pattern))
	_jacket.set_shader_parameter("flow", traffic)
	_jacket.set_shader_parameter("linked", linked)
	_jacket.set_shader_parameter("phase", float(hash(name)%997)/997.0)
	var points := Sleeve.fillet(route) if rounded else route
	_path.up_vector_enabled = false
	_path.bake_interval = .025
	for point in points:
		_path.add_point(point)
	var length_so_far := _path.get_baked_length()
	if length_so_far < .001:
		set_process(false)
		return
	# Molded protective boots, staggered collars and metal ferrules.
	var boot := CylinderMesh.new()
	boot.material = _jacket
	boot.height = radius*3.4
	boot.top_radius = radius*1.12
	boot.bottom_radius = radius*1.55
	boot.radial_segments = 12
	var alloy := StandardMaterial3D.new()
	alloy.albedo_color = palette.theme.get_color(&"fog", &"Palette")
	alloy.metallic = .6
	var ferrule := BoxMesh.new()
	ferrule.material = alloy
	ferrule.size = Vector3(radius*3, radius*1.35, radius*2.35)
	for end in [0, -1]:
		var origin := points[end]
		var unit := (points[1 if end == 0 else -2]-origin).normalized()
		var turn := Quaternion(Vector3.UP,unit)
		_piece(boot, origin+unit*radius*2.9).quaternion = turn
		_piece(ferrule, origin+unit*radius*.65).quaternion = turn
	_piece(Sleeve.tube(points, radius, _jacket), Vector3.ZERO)
	if traffic <= 0.0:
		set_process(false)
		return
	var light := StandardMaterial3D.new()
	light.albedo_color = tint
	light.emission_enabled = true
	light.emission = tint.lerp(palette.theme.get_color(&"text", &"Palette"), 0.65)
	light.emission_energy_multiplier = 3.0
	var pulse := SphereMesh.new()
	pulse.radius = radius * 1.24
	pulse.radial_segments = 10
	pulse.rings = 5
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


func signal_frame(outgoing: bool) -> void:
	if traffic > 0.0:
		_burst = 1.0
		_direction = 1.0 if outgoing else -1.0
		_jacket.set_shader_parameter("direction", _direction)


func _process(delta: float) -> void:
	if _burst > 0:
		_burst = maxf(0, _burst - delta*1.2)
		_jacket.set_shader_parameter("burst", _burst)
	var length := _path.get_baked_length()
	if length <= .001:
		return
	_distance = fposmod(_distance + _direction * delta * (1.0 + 3.0 * traffic), length)
	for i in _packets.size():
		var offset := fposmod(_distance + length * i / _packets.size(), length)
		_packets[i].position = _path.sample_baked(offset)
