class_name AmbientLife
extends Node2D

signal npc_idle_tick(index: int)

var _palette: Theme
var _reduced_motion: bool = false
var _reduced_flashing: bool = false
var _dust: CPUParticles2D
var _monitor: Polygon2D
var _flicker_accum: float = 0.0
var _npc_accum: float = 0.0
var _npc_count: int = 0
var _flicker_on: bool = true


func _init(palette: Theme = null) -> void:
	_palette = palette
	_dust = CPUParticles2D.new()
	_dust.name = "Dust"
	_dust.amount = 12
	_dust.lifetime = 3.0
	_dust.emitting = true
	add_child(_dust)
	_monitor = Polygon2D.new()
	_monitor.name = "MonitorGlow"
	_monitor.polygon = PackedVector2Array([
		Vector2(-8, -6), Vector2(8, -6), Vector2(8, 6), Vector2(-8, 6)
	])
	add_child(_monitor)
	_apply()
	set_process(true)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply()


func set_accessibility(reduced_motion: bool, reduced_flashing: bool) -> void:
	_reduced_motion = reduced_motion
	_reduced_flashing = reduced_flashing
	_dust.emitting = not _reduced_motion
	if _reduced_flashing:
		_flicker_on = true
	_apply()


func set_npc_count(count: int) -> void:
	_npc_count = max(count, 0)


func is_dust_emitting() -> bool:
	return _dust.emitting


func is_monitor_flickering() -> bool:
	return not _reduced_flashing


func _process(delta: float) -> void:
	if not _reduced_flashing:
		_flicker_accum += delta
		if _flicker_accum >= 0.35:
			_flicker_accum = 0.0
			_flicker_on = not _flicker_on
			_apply()
	if not _reduced_motion and _npc_count > 0:
		_npc_accum += delta
		if _npc_accum >= 1.0:
			_npc_accum = 0.0
			npc_idle_tick.emit(randi() % _npc_count)


func _apply() -> void:
	if _palette == null:
		return
	var c: Color = _palette.get_color(&"blue_team", &"Palette")
	c.a = 0.55 if _flicker_on else 0.25
	if _reduced_flashing:
		c.a = 0.40
	_monitor.color = c
	_dust.color = _palette.get_color(&"fog", &"Palette")
