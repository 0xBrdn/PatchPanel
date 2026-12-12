class_name HandLead
extends Node3D

@export var segment_count: int = 10
@export var rope_length: float = 1.6
@export var gravity: float = 9.8
@export var constraint_iterations: int = 4

var pin_start: Vector3 = Vector3(0.0, 1.0, 0.0)
var pin_end: Vector3 = Vector3.ZERO
var end_pinned: bool = false

var _plug := MeshInstance3D.new()
var _rope := ImmediateMesh.new()
var _material := StandardMaterial3D.new()

func _ready() -> void:
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = _rope
	mesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mesh_instance)
	var palette: Theme = get_node("/root/Palette").theme
	_material.albedo_color = palette.get_color(&"warn", &"Palette")
	_material.emission_enabled = true
	_material.emission = _material.albedo_color
	_material.emission_energy_multiplier = .38
	_material.roughness = .4
	_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var connector := BoxMesh.new()
	connector.size = Vector3(.093,.131,.079)
	_plug.mesh = connector
	_plug.material_override = preload("res://props/props_v1.gd")._material(palette,&"fog",false)
	add_child(_plug)
	preload("res://props/props_v1.gd")._add_box(_plug,"Boot",Vector3(.108,.077,.10),Vector3(0,-.077,0),_material)


func draw_lead() -> void:
	if _points.size() < 2:
		return
	_rope.clear_surfaces()
	var previous := PackedVector3Array()
	var axis := Vector3.RIGHT
	var last := Vector3.ZERO
	for i in _points.size():
		var tangent := (_points[mini(i+1,_points.size()-1)] - _points[maxi(i-1,0)]).normalized()
		if tangent.is_zero_approx():
			tangent = last if i else Vector3.UP
		axis = axis.slide(tangent).normalized()
		if axis.is_zero_approx():
			axis = tangent.cross(Vector3.UP if absf(tangent.y) < .8 else Vector3.RIGHT).normalized()
		last = tangent
		var normal := tangent.cross(axis)
		var ring := PackedVector3Array()
		if i:
			_rope.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP,_material)
		for j in 9:
			var n := axis*cos(j*PI*.25)+normal*sin(j*PI*.25)
			ring.append(n)
			if i:
				_rope.surface_set_normal(previous[j])
				_rope.surface_add_vertex(_points[i-1]+previous[j]*.036)
				_rope.surface_set_normal(n)
				_rope.surface_add_vertex(_points[i]+n*.036)
		if i:
			_rope.surface_end()
		previous = ring
	_plug.position = _points[-1]
	_plug.quaternion = Quaternion(Vector3.UP,last)


var _points: PackedVector3Array = PackedVector3Array()
var _prev_points: PackedVector3Array = PackedVector3Array()


func _init() -> void:
	reset(pin_start)


func reset(start_pos: Vector3) -> void:
	pin_start = start_pos
	_points.resize(segment_count + 1)
	_prev_points.resize(segment_count + 1)
	var step_len := rope_length / float(segment_count)
	for i in segment_count + 1:
		var p := start_pos + Vector3(0.0, -step_len * float(i) * 0.5, step_len * float(i) * 0.5)
		_points[i] = p
		_prev_points[i] = p


func get_points() -> PackedVector3Array:
	return _points


func step(delta: float) -> void:
	if delta <= 0.0 or _points.size() < 2:
		return
	var dt := minf(delta, 0.05)
	var grav := Vector3(0.0, -gravity * dt * dt, 0.0)
	for i in range(1, _points.size()):
		if end_pinned and i == _points.size() - 1:
			continue
		var curr := _points[i]
		var vel := (curr - _prev_points[i]) * 0.98
		_prev_points[i] = curr
		_points[i] = curr + vel + grav

	var seg_len := rope_length / float(segment_count)
	for _iter in constraint_iterations:
		_points[0] = pin_start
		if end_pinned:
			_points[_points.size() - 1] = pin_end
		for i in _points.size() - 1:
			var a := _points[i]
			var b := _points[i + 1]
			var diff := b - a
			var dist := diff.length()
			if dist < 0.0001:
				continue
			var correction := diff * ((dist - seg_len) / dist)
			if i == 0:
				_points[i + 1] = b - correction
			elif end_pinned and i + 1 == _points.size() - 1:
				_points[i] = a + correction
			else:
				_points[i] = a + correction * 0.5
				_points[i + 1] = b - correction * 0.5
		for i in range(1, _points.size()):
			if _points[i].y < 0.02:
				_points[i].y = 0.02
