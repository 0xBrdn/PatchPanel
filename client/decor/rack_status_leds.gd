class_name RackStatusLeds
extends Node2D

signal blink_tick(on: bool)

var _palette: Theme
var _ok_led: Polygon2D
var _warn_led: Polygon2D
var _alarm_led: Polygon2D
var _device_up: int = 0
var _device_total: int = 0
var _siem_alert: bool = false
var _reduced_flashing: bool = false
var _blink_on: bool = false
var _accum: float = 0.0
const BLINK_PERIOD := 0.4


func _init(palette: Theme = null) -> void:
	_palette = palette
	_ok_led = _make_led("OkLed", Vector2(-10, 0))
	_warn_led = _make_led("WarnLed", Vector2(0, 0))
	_alarm_led = _make_led("AlarmLed", Vector2(10, 0))
	_apply()
	set_process(false)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply()


func set_reduced_flashing(enabled: bool) -> void:
	_reduced_flashing = enabled
	if enabled:
		_blink_on = false
		set_process(false)
	_apply()


func set_device_counts(up: int, total: int) -> void:
	_device_up = max(up, 0)
	_device_total = max(total, 0)
	_apply()


func set_siem_alert(active: bool) -> void:
	_siem_alert = active
	if active and not _reduced_flashing:
		_accum = 0.0
		_blink_on = true
		set_process(true)
	else:
		_blink_on = false
		set_process(false)
	_apply()
	blink_tick.emit(_blink_on)


func is_blinking() -> bool:
	return _siem_alert and not _reduced_flashing and _blink_on


func aggregate_ok() -> bool:
	return _device_total > 0 and _device_up == _device_total and not _siem_alert


func _process(delta: float) -> void:
	if not _siem_alert or _reduced_flashing:
		set_process(false)
		return
	_accum += delta
	if _accum >= BLINK_PERIOD:
		_accum = 0.0
		_blink_on = not _blink_on
		_apply()
		blink_tick.emit(_blink_on)


func _make_led(name: String, pos: Vector2) -> Polygon2D:
	var led := Polygon2D.new()
	led.name = name
	led.position = pos
	led.polygon = PackedVector2Array([
		Vector2(-3, -3), Vector2(3, -3), Vector2(3, 3), Vector2(-3, 3)
	])
	add_child(led)
	return led


func _apply() -> void:
	if _palette == null:
		return
	var ok_c: Color = _palette.get_color(&"ok", &"Palette")
	var warn_c: Color = _palette.get_color(&"warn", &"Palette")
	var alarm_c: Color = _palette.get_color(&"alarm", &"Palette")
	ok_c.a = 1.0 if (_device_total > 0 and _device_up == _device_total) else 0.25
	warn_c.a = 1.0 if (_device_total > 0 and _device_up > 0 and _device_up < _device_total) else 0.25
	if _siem_alert:
		alarm_c.a = 1.0 if (_reduced_flashing or _blink_on) else 0.2
	else:
		alarm_c.a = 0.2
	_ok_led.color = ok_c
	_warn_led.color = warn_c
	_alarm_led.color = alarm_c
