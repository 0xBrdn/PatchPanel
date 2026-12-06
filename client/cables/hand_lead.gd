class_name HandLead
extends Node3D

@export var segment_count: int = 10
@export var rope_length: float = 1.6
@export var gravity: float = 9.8
@export var constraint_iterations: int = 4

var pin_start: Vector3 = Vector3(0.0, 1.0, 0.0)
var pin_end: Vector3 = Vector3.ZERO
var end_pinned: bool = false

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
