class_name ObjectiveBeacon
extends Node2D

signal pulse_tick(alpha: float)

enum Guidance { OFF, HINTS, FULL }

var _palette: Theme
var _guidance: Guidance = Guidance.FULL
var _active: bool = true
var _phase: float = 0.0
var _target: Vector2 = Vector2.ZERO
var _mesh: Polygon2D


func _init(palette: Theme = null) -> void:
	_palette = palette
	_mesh = Polygon2D.new()
	_mesh.name = "Pulse"
	_mesh.polygon = PackedVector2Array([
		Vector2(0, -12), Vector2(10, 0), Vector2(0, 12), Vector2(-10, 0)
	])
	add_child(_mesh)
	_apply_color(1.0)
	set_process(true)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_color(1.0)


func set_guidance(mode: Guidance) -> void:
	_guidance = mode
	visible = _active and mode != Guidance.OFF
	set_process(mode != Guidance.OFF and _active)


func set_target(world_pos: Vector2) -> void:
	_target = world_pos
	position = world_pos


func set_active(active: bool) -> void:
	_active = active
	visible = active and _guidance != Guidance.OFF
	set_process(active and _guidance != Guidance.OFF)


func is_active() -> bool:
	return _active and _guidance != Guidance.OFF


func get_guidance() -> Guidance:
	return _guidance


func _process(delta: float) -> void:
	if not is_active():
		return
	_phase += delta * 3.0
	var alpha: float = 0.45 + 0.55 * abs(sin(_phase))
	_apply_color(alpha)
	pulse_tick.emit(alpha)


func _apply_color(alpha: float) -> void:
	if _palette == null or _mesh == null:
		return
	var c: Color = _palette.get_color(&"blue_team", &"Palette")
	c.a = alpha
	_mesh.color = c
