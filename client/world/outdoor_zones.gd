class_name OutdoorZones
extends Node2D

var _palette: Theme
var _zones: Dictionary = {}


func _init(palette: Theme = null) -> void:
	_palette = palette


func configure(palette: Theme) -> void:
	_palette = palette
	_restyle()


func clear_zones() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_zones.clear()


func add_zone(id: String, kind: String, rect: Rect2) -> void:
	var poly := Polygon2D.new()
	poly.name = id
	poly.polygon = PackedVector2Array([
		rect.position,
		rect.position + Vector2(rect.size.x, 0),
		rect.position + rect.size,
		rect.position + Vector2(0, rect.size.y),
	])
	poly.set_meta("kind", kind)
	add_child(poly)
	_zones[id] = poly
	_restyle()


func zone_count() -> int:
	return _zones.size()


func has_zone(id: String) -> bool:
	return _zones.has(id)


func zone_kind(id: String) -> String:
	if not _zones.has(id):
		return ""
	return str(_zones[id].get_meta("kind", ""))


func build_default_campus() -> void:
	clear_zones()
	add_zone("parking", "parking", Rect2(Vector2(-200, 80), Vector2(140, 60)))
	add_zone("loading_dock", "loading_dock", Rect2(Vector2(40, 90), Vector2(80, 40)))
	add_zone("fence", "fence", Rect2(Vector2(-220, -20), Vector2(320, 8)))
	add_zone("gate", "gate", Rect2(Vector2(-40, -28), Vector2(40, 16)))


func _token_for(kind: String) -> StringName:
	match kind:
		"parking":
			return &"steel_700"
		"loading_dock":
			return &"steel_500"
		"fence":
			return &"fog"
		"gate":
			return &"warn"
		_:
			return &"ink"


func _restyle() -> void:
	if _palette == null:
		return
	for id: Variant in _zones.keys():
		var poly: Polygon2D = _zones[id]
		var kind := str(poly.get_meta("kind", ""))
		var c: Color = _palette.get_color(_token_for(kind), &"Palette")
		if kind == "fence":
			c.a = 0.70
		elif kind == "parking":
			c.a = 0.45
		else:
			c.a = 0.80
		poly.color = c
