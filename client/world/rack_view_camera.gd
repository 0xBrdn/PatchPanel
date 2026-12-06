class_name RackViewCamera
extends Node

enum Mode {
	WORLD,
	DOLLYING_IN,
	RACK_VIEW,
	DOLLYING_OUT,
}

signal mode_changed(mode: Mode)

@export var dolly_duration_sec: float = 0.35

var mode: Mode = Mode.WORLD
var progress: float = 0.0

var _saved_pos: Vector3 = Vector3.ZERO
var _saved_rot: Vector3 = Vector3.ZERO
var _target_pos: Vector3 = Vector3.ZERO
var _target_look: Vector3 = Vector3.ZERO


func enter_rack_view(camera: Camera3D, rack_front_pos: Vector3, rack_look_target: Vector3) -> void:
	if camera == null:
		return
	if mode == Mode.WORLD:
		_saved_pos = camera.position
		_saved_rot = camera.rotation
	_target_pos = rack_front_pos
	_target_look = rack_look_target
	progress = 0.0
	_set_mode(Mode.DOLLYING_IN)


func exit_rack_view(camera: Camera3D) -> void:
	if camera == null or mode == Mode.WORLD:
		return
	progress = 0.0
	_set_mode(Mode.DOLLYING_OUT)


func step(camera: Camera3D, delta: float) -> void:
	if camera == null or delta <= 0.0:
		return
	if mode != Mode.DOLLYING_IN and mode != Mode.DOLLYING_OUT:
		return

	progress = clampf(progress + delta / maxf(dolly_duration_sec, 0.01), 0.0, 1.0)
	var t := smoothstep(0.0, 1.0, progress)
	if mode == Mode.DOLLYING_IN:
		camera.position = _saved_pos.lerp(_target_pos, t)
		if progress >= 1.0:
			camera.position = _target_pos
			if not camera.position.is_equal_approx(_target_look):
				camera.look_at(_target_look, Vector3.UP)
			_set_mode(Mode.RACK_VIEW)
	elif mode == Mode.DOLLYING_OUT:
		camera.position = _target_pos.lerp(_saved_pos, t)
		if progress >= 1.0:
			camera.position = _saved_pos
			camera.rotation = _saved_rot
			_set_mode(Mode.WORLD)


func _set_mode(next_mode: Mode) -> void:
	mode = next_mode
	mode_changed.emit(mode)
