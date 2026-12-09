class_name BadgeReaderFx
extends Node2D

signal feedback_played(granted: bool)

var _palette: Theme
var _reduced_motion: bool = false
var _reduced_flashing: bool = false
var _flash: Polygon2D
var _last_granted: bool = false
var _shake: float = 0.0
var _play_count: int = 0


func _init(palette: Theme = null) -> void:
	_palette = palette
	_flash = Polygon2D.new()
	_flash.name = "Flash"
	_flash.polygon = PackedVector2Array([
		Vector2(-10, -10), Vector2(10, -10), Vector2(10, 10), Vector2(-10, 10)
	])
	_flash.visible = false
	add_child(_flash)


func configure(palette: Theme) -> void:
	_palette = palette


func set_accessibility(reduced_motion: bool, reduced_flashing: bool) -> void:
	_reduced_motion = reduced_motion
	_reduced_flashing = reduced_flashing
	if _reduced_flashing:
		_flash.visible = false


func on_badge_scanned(payload: Dictionary) -> void:
	var granted := bool(payload.get("granted", payload.get("ok", false)))
	_last_granted = granted
	_play_count += 1
	if not _reduced_flashing and _palette != null:
		var token := &"ok" if granted else &"alarm"
		var c: Color = _palette.get_color(token, &"Palette")
		c.a = 0.55
		_flash.color = c
		_flash.visible = true
	if not _reduced_motion:
		_shake = 1.0
	feedback_played.emit(granted)


func is_flash_visible() -> bool:
	return _flash.visible


func get_last_granted() -> bool:
	return _last_granted


func play_count() -> int:
	return _play_count


func get_shake() -> float:
	return _shake
