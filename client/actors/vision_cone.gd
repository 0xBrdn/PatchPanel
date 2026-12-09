class_name VisionCone
extends Node2D

const STATES: Array[String] = ["online", "looped", "offline", "alerted"]

var _palette: Theme
var _state: String = "online"
var _poly: Polygon2D
var _radius: float = 48.0
var _half_angle: float = 0.55


func _init(palette: Theme = null) -> void:
	_palette = palette
	_poly = Polygon2D.new()
	_poly.name = "Cone"
	add_child(_poly)
	_rebuild()
	_apply_state()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_state()


func set_state(state: String) -> void:
	if state not in STATES:
		state = "offline"
	_state = state
	_apply_state()


func get_state() -> String:
	return _state


func set_geometry(radius: float, half_angle: float) -> void:
	_radius = maxf(8.0, radius)
	_half_angle = clampf(half_angle, 0.1, PI)
	_rebuild()


func _token_for(state: String) -> StringName:
	match state:
		"online":
			return &"ok"
		"looped":
			return &"blue_team"
		"offline":
			return &"fog"
		"alerted":
			return &"alarm"
		_:
			return &"fog"


func _rebuild() -> void:
	var pts: PackedVector2Array = PackedVector2Array([Vector2.ZERO])
	var steps := 8
	for i in range(steps + 1):
		var t := float(i) / float(steps)
		var ang := -_half_angle + t * (_half_angle * 2.0)
		pts.append(Vector2(cos(ang), sin(ang)) * _radius)
	_poly.polygon = pts


func _apply_state() -> void:
	if _palette == null or _poly == null:
		return
	var c: Color = _palette.get_color(_token_for(_state), &"Palette")
	c.a = 0.28
	_poly.color = c
