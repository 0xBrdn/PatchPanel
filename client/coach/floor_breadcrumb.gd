class_name FloorBreadcrumb
extends Node2D

signal path_updated(point_count: int)

enum Guidance { OFF, HINTS, FULL }

var _palette: Theme
var _guidance: Guidance = Guidance.FULL
var _points: PackedVector2Array = PackedVector2Array()
var _line: Line2D


func _init(palette: Theme = null) -> void:
	_palette = palette
	_line = Line2D.new()
	_line.name = "Path"
	_line.width = 2.0
	add_child(_line)
	_apply_color()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_color()


func set_guidance(mode: Guidance) -> void:
	_guidance = mode
	visible = mode != Guidance.OFF and _points.size() > 0
	if mode == Guidance.OFF:
		_line.points = PackedVector2Array()


func set_path(points: PackedVector2Array) -> void:
	_points = points
	if _guidance == Guidance.OFF:
		_line.points = PackedVector2Array()
		visible = false
	else:
		_line.points = points
		visible = points.size() > 0
	path_updated.emit(points.size())


func clear_path() -> void:
	set_path(PackedVector2Array())


func compute_astar_path(start: Vector2i, goal: Vector2i, walkable: Callable) -> PackedVector2Array:
	if start == goal:
		return PackedVector2Array([Vector2(goal)])
	var open: Array[Vector2i] = [start]
	var came_from: Dictionary = {}
	var g_score: Dictionary = {start: 0}
	var f_score: Dictionary = {start: _heuristic(start, goal)}
	var closed: Dictionary = {}
	var dirs: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	while not open.is_empty():
		var current: Vector2i = open[0]
		var best_i := 0
		for i in open.size():
			var cand: Vector2i = open[i]
			if float(f_score.get(cand, 1e9)) < float(f_score.get(current, 1e9)):
				current = cand
				best_i = i
		open.remove_at(best_i)
		if current == goal:
			return _reconstruct(came_from, current)
		closed[current] = true
		for d: Vector2i in dirs:
			var neighbor: Vector2i = current + d
			if closed.has(neighbor):
				continue
			if not bool(walkable.call(neighbor)):
				continue
			var tentative := int(g_score.get(current, 0)) + 1
			if tentative < int(g_score.get(neighbor, 1_000_000)):
				came_from[neighbor] = current
				g_score[neighbor] = tentative
				f_score[neighbor] = tentative + _heuristic(neighbor, goal)
				if not open.has(neighbor):
					open.append(neighbor)
	return PackedVector2Array()


func point_count() -> int:
	return _points.size()


func get_guidance() -> Guidance:
	return _guidance


func _heuristic(a: Vector2i, b: Vector2i) -> int:
	return abs(a.x - b.x) + abs(a.y - b.y)


func _reconstruct(came_from: Dictionary, current: Vector2i) -> PackedVector2Array:
	var path: Array[Vector2] = [Vector2(current)]
	while came_from.has(current):
		current = came_from[current]
		path.push_front(Vector2(current))
	return PackedVector2Array(path)


func _apply_color() -> void:
	if _palette == null or _line == null:
		return
	var c: Color = _palette.get_color(&"ok", &"Palette")
	c.a = 0.75
	_line.default_color = c
