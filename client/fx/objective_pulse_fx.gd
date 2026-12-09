class_name ObjectivePulseFx
extends Node2D

signal pulse_started(target_id: String)
signal sting_requested(cue: String)

var _palette: Theme
var _reduced_motion: bool = false
var _reduced_flashing: bool = false
var _pulse: Polygon2D
var _active: bool = false
var _t: float = 0.0
var _target_id: String = ""
const PULSE_DURATION := 0.6


func _init(palette: Theme = null) -> void:
	_palette = palette
	_pulse = Polygon2D.new()
	_pulse.name = "Pulse"
	_pulse.polygon = PackedVector2Array([
		Vector2(-16, -16), Vector2(16, -16), Vector2(16, 16), Vector2(-16, 16)
	])
	_pulse.visible = false
	add_child(_pulse)
	set_process(false)


func configure(palette: Theme) -> void:
	_palette = palette


func set_accessibility(reduced_motion: bool, reduced_flashing: bool) -> void:
	_reduced_motion = reduced_motion
	_reduced_flashing = reduced_flashing
	if reduced_flashing or reduced_motion:
		_active = false
		_pulse.visible = false
		set_process(false)


func on_objective_completed(payload: Dictionary) -> void:
	_target_id = str(payload.get("target_id", payload.get("id", "objective")))
	sting_requested.emit(str(payload.get("sting", "objective_complete")))
	pulse_started.emit(_target_id)
	if _reduced_motion or _reduced_flashing:
		return
	_active = true
	_t = 0.0
	_pulse.visible = true
	if _palette != null:
		var c: Color = _palette.get_color(&"ok", &"Palette")
		c.a = 0.5
		_pulse.color = c
	set_process(true)


func is_pulsing() -> bool:
	return _active


func get_target_id() -> String:
	return _target_id


func _process(delta: float) -> void:
	if not _active:
		set_process(false)
		return
	_t += delta
	var k := clampf(_t / PULSE_DURATION, 0.0, 1.0)
	if _palette != null:
		var c: Color = _palette.get_color(&"ok", &"Palette")
		c.a = 0.5 * (1.0 - k)
		_pulse.color = c
	if k >= 1.0:
		_active = false
		_pulse.visible = false
		set_process(false)
