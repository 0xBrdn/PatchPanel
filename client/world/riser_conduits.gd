class_name RiserConduits
extends Node2D

var _palette: Theme
var _risers: Dictionary = {}


func _init(palette: Theme = null) -> void:
	_palette = palette


func configure(palette: Theme) -> void:
	_palette = palette
	_restyle()


func clear_risers() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_risers.clear()


func add_riser(id: String, bottom: Vector2, top: Vector2, from_floor: int, to_floor: int) -> void:
	var line := Line2D.new()
	line.name = "Riser_%s" % id
	line.width = 3.0
	line.points = PackedVector2Array([bottom, top])
	line.set_meta("from_floor", from_floor)
	line.set_meta("to_floor", to_floor)
	add_child(line)
	_risers[id] = line
	_restyle()


func riser_count() -> int:
	return _risers.size()


func connects_floors(id: String, a: int, b: int) -> bool:
	if not _risers.has(id):
		return false
	var line: Line2D = _risers[id]
	var f := int(line.get_meta("from_floor", 0))
	var t := int(line.get_meta("to_floor", 0))
	return (f == a and t == b) or (f == b and t == a)


func _restyle() -> void:
	if _palette == null:
		return
	var c: Color = _palette.get_color(&"ok", &"Palette")
	c.a = 0.85
	for id: Variant in _risers.keys():
		var line: Line2D = _risers[id]
		line.default_color = c
