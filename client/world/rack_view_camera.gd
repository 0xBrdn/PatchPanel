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
var _saved_size := 0.0
var _start_transform: Transform3D
var _start_size := 0.0
var _target_pos: Vector3 = Vector3.ZERO
var _target_look: Vector3 = Vector3.ZERO


func enter_rack_view(camera: Camera3D, rack_front_pos: Vector3, rack_look_target: Vector3) -> void:
	if camera == null:
		return
	if mode == Mode.WORLD:
		_saved_pos = camera.position
		_saved_rot = camera.rotation
		_saved_size = camera.size
	_start_transform = camera.transform
	_start_size = camera.size
	_target_pos = rack_front_pos
	_target_look = rack_look_target
	progress = 0.0
	_set_mode(Mode.DOLLYING_IN)


func exit_rack_view(camera: Camera3D) -> void:
	if camera == null or mode == Mode.WORLD:
		return
	_start_transform = camera.transform
	_start_size = camera.size
	progress = 0.0
	_set_mode(Mode.DOLLYING_OUT)


func step(camera: Camera3D, delta: float) -> void:
	if camera == null or delta <= 0.0:
		return
	if mode != Mode.DOLLYING_IN and mode != Mode.DOLLYING_OUT:
		return

	progress = clampf(progress + delta / maxf(dolly_duration_sec, 0.01), 0.0, 1.0)
	var t := smoothstep(0.0, 1.0, progress)
	var entering := mode == Mode.DOLLYING_IN
	var goal := Transform3D(Basis.from_euler(_saved_rot), _saved_pos)
	if entering:
		goal.origin = _target_pos
		if not _target_pos.is_equal_approx(_target_look):
			goal = goal.looking_at(_target_look, Vector3.UP)
	camera.transform = _start_transform.interpolate_with(goal, t)
	camera.size = lerpf(_start_size, 4.8 if entering else _saved_size, t)
	if progress >= 1.0:
		_set_mode(Mode.RACK_VIEW if entering else Mode.WORLD)


func _set_mode(next_mode: Mode) -> void:
	mode = next_mode
	mode_changed.emit(mode)
