class_name PlayerVision
extends Node2D

signal los_updated(segment_count: int)

var _palette: Theme
var _cone: Polygon2D
var _light: PointLight2D
var _segments: Array = []
var _shadow_casting: bool = true
var _radius: float = 64.0


func _init(palette: Theme = null) -> void:
	_palette = palette
	_cone = Polygon2D.new()
	_cone.name = "LosCone"
	add_child(_cone)
	_light = PointLight2D.new()
	_light.name = "SoftLight"
	_light.energy = 0.85
	_light.texture_scale = 1.2
	_light.shadow_enabled = true
	add_child(_light)
	_apply_colors()
	_rebuild_default_cone()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func set_shadow_casting(enabled: bool) -> void:
	_shadow_casting = enabled
	_light.shadow_enabled = enabled


func is_shadow_casting() -> bool:
	return _shadow_casting


func apply_los_snapshot(segments: Array, radius: float = 64.0) -> void:
	_segments = segments.duplicate()
	_radius = maxf(8.0, radius)
	if _segments.is_empty():
		_rebuild_default_cone()
	else:
		var pts: PackedVector2Array = PackedVector2Array([Vector2.ZERO])
		for seg: Variant in _segments:
			if typeof(seg) != TYPE_DICTIONARY:
				continue
			var x := float(seg.get("x", 0.0))
			var y := float(seg.get("y", 0.0))
			pts.append(Vector2(x, y))
		if pts.size() < 3:
			_rebuild_default_cone()
		else:
			_cone.polygon = pts
	los_updated.emit(_segments.size())


func segment_count() -> int:
	return _segments.size()


func _rebuild_default_cone() -> void:
	var pts: PackedVector2Array = PackedVector2Array([Vector2.ZERO])
	var half := 0.6
	for i in range(9):
		var t := float(i) / 8.0
		var ang := -half + t * (half * 2.0)
		pts.append(Vector2(cos(ang), sin(ang)) * _radius)
	_cone.polygon = pts


func _apply_colors() -> void:
	if _palette == null:
		return
	var c: Color = _palette.get_color(&"blue_team", &"Palette")
	c.a = 0.22
	_cone.color = c
	_light.color = _palette.get_color(&"text", &"Palette")
