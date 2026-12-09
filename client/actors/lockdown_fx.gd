class_name LockdownFx
extends Node2D

signal slam_finished
signal strobe_tick(on: bool)

var _palette: Theme
var _door: Polygon2D
var _strobe: Polygon2D
var _reduced_flashing: bool = false
var _reduced_motion: bool = false
var _slamming: bool = false
var _slam_t: float = 0.0
var _strobe_on: bool = false
var _strobe_accum: float = 0.0
const SLAM_DURATION := 0.35
const STROBE_PERIOD := 0.25


func _init(palette: Theme = null) -> void:
	_palette = palette
	_door = Polygon2D.new()
	_door.name = "Door"
	_door.polygon = PackedVector2Array([
		Vector2(-20, -40), Vector2(0, -40), Vector2(0, 40), Vector2(-20, 40)
	])
	add_child(_door)
	_strobe = Polygon2D.new()
	_strobe.name = "Strobe"
	_strobe.polygon = PackedVector2Array([
		Vector2(-80, -60), Vector2(80, -60), Vector2(80, 60), Vector2(-80, 60)
	])
	_strobe.visible = false
	add_child(_strobe)
	_apply_colors()
	set_process(false)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func set_accessibility(reduced_flashing: bool, reduced_motion: bool) -> void:
	_reduced_flashing = reduced_flashing
	_reduced_motion = reduced_motion
	if _reduced_flashing:
		_strobe.visible = false
		_strobe_on = false


func play_door_slam() -> void:
	_slamming = true
	_slam_t = 0.0
	if _reduced_motion:
		_door.rotation = 0.0
		_slamming = false
		slam_finished.emit()
		return
	set_process(true)


func start_strobe() -> void:
	if _reduced_flashing:
		_strobe.visible = false
		_strobe_on = false
		return
	_strobe_accum = 0.0
	_strobe_on = true
	_strobe.visible = true
	set_process(true)
	strobe_tick.emit(true)


func stop_strobe() -> void:
	_strobe_on = false
	_strobe.visible = false
	strobe_tick.emit(false)
	if not _slamming:
		set_process(false)


func is_slamming() -> bool:
	return _slamming


func is_strobing() -> bool:
	return _strobe_on and not _reduced_flashing


func _process(delta: float) -> void:
	if _slamming:
		_slam_t += delta
		var k := clampf(_slam_t / SLAM_DURATION, 0.0, 1.0)
		_door.rotation = -1.2 * (1.0 - k)
		if k >= 1.0:
			_slamming = false
			_door.rotation = 0.0
			slam_finished.emit()
	if _strobe_on and not _reduced_flashing:
		_strobe_accum += delta
		if _strobe_accum >= STROBE_PERIOD:
			_strobe_accum = 0.0
			_strobe.visible = not _strobe.visible
			strobe_tick.emit(_strobe.visible)
	if not _slamming and not _strobe_on:
		set_process(false)


func _apply_colors() -> void:
	if _palette == null:
		return
	_door.color = _palette.get_color(&"steel_500", &"Palette")
	var s: Color = _palette.get_color(&"alarm", &"Palette")
	s.a = 0.18
	_strobe.color = s
