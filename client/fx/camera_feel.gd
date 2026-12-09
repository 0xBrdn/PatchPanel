class_name CameraFeel
extends Node

signal hit_stop_started(ms: float)
signal hit_stop_ended

var reduced_motion: bool = false
var trauma: float = 0.0
var offset: Vector2 = Vector2.ZERO
var _hit_stop_left: float = 0.0
var bob_phase: float = 0.0
var bob_enabled: bool = true


func set_reduced_motion(enabled: bool) -> void:
	reduced_motion = enabled
	if enabled:
		trauma = 0.0
		offset = Vector2.ZERO
		_hit_stop_left = 0.0


func add_trauma(amount: float) -> void:
	if reduced_motion:
		return
	trauma = clampf(trauma + amount, 0.0, 1.0)


func request_hit_stop(ms: float = 40.0) -> void:
	if reduced_motion:
		return
	_hit_stop_left = maxf(_hit_stop_left, ms / 1000.0)
	hit_stop_started.emit(ms)


func is_in_hit_stop() -> bool:
	return _hit_stop_left > 0.0


func update_feel(delta: float, moving: bool = false) -> Vector2:
	if reduced_motion:
		offset = Vector2.ZERO
		return offset
	if _hit_stop_left > 0.0:
		_hit_stop_left = maxf(0.0, _hit_stop_left - delta)
		if _hit_stop_left <= 0.0:
			hit_stop_ended.emit()
		offset = Vector2.ZERO
		return offset
	if bob_enabled and moving:
		bob_phase += delta * 8.0
		offset.y = sin(bob_phase) * 1.5
	else:
		offset.y = move_toward(offset.y, 0.0, delta * 8.0)
	if trauma > 0.0:
		var shake := trauma * trauma
		offset.x += (randf() * 2.0 - 1.0) * shake * 4.0
		offset.y += (randf() * 2.0 - 1.0) * shake * 4.0
		trauma = maxf(0.0, trauma - delta * 1.5)
	return offset


func get_offset() -> Vector2:
	return offset
