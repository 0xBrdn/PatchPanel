class_name WhiteboardDiagram
extends Node2D

signal diagram_rebuilt(node_count: int, accurate: bool)

var _palette: Theme
var _board: Polygon2D
var _lines: Node2D
var _labels: Node2D
var _accurate: bool = true
var _node_count: int = 0


func _init(palette: Theme = null) -> void:
	_palette = palette
	_board = Polygon2D.new()
	_board.name = "Board"
	_board.polygon = PackedVector2Array([
		Vector2(-60, -40), Vector2(60, -40), Vector2(60, 40), Vector2(-60, 40)
	])
	add_child(_board)
	_lines = Node2D.new()
	_lines.name = "Links"
	add_child(_lines)
	_labels = Node2D.new()
	_labels.name = "Nodes"
	add_child(_labels)
	_apply_board()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_board()


func set_accurate(accurate: bool) -> void:
	_accurate = accurate
	_apply_board()


func is_accurate() -> bool:
	return _accurate


func rebuild_from_topology(topology: Dictionary) -> void:
	for child in _lines.get_children():
		_lines.remove_child(child)
		child.queue_free()
	for child in _labels.get_children():
		_labels.remove_child(child)
		child.queue_free()
	var nodes: Variant = topology.get("nodes", [])
	var links: Variant = topology.get("links", [])
	_node_count = 0
	if typeof(nodes) == TYPE_ARRAY:
		var i := 0
		for n: Variant in nodes:
			if typeof(n) != TYPE_DICTIONARY:
				continue
			var id := str(n.get("id", "n%d" % i))
			var pos := Vector2(float(n.get("x", (i % 4) * 24 - 36)), float(n.get("y", (i / 4) * 20 - 20)))
			if not _accurate:
				pos += Vector2(6, -4)
			var dot := Polygon2D.new()
			dot.name = id
			dot.polygon = PackedVector2Array([
				Vector2(-3, -3), Vector2(3, -3), Vector2(3, 3), Vector2(-3, 3)
			])
			dot.position = pos
			_labels.add_child(dot)
			_node_count += 1
			i += 1
	if typeof(links) == TYPE_ARRAY:
		for link: Variant in links:
			if typeof(link) != TYPE_DICTIONARY:
				continue
			var a := str(link.get("a", ""))
			var b := str(link.get("b", ""))
			var na: Node2D = _labels.get_node_or_null(a)
			var nb: Node2D = _labels.get_node_or_null(b)
			if na == null or nb == null:
				continue
			var line := Line2D.new()
			line.width = 1.5
			line.points = PackedVector2Array([na.position, nb.position])
			_lines.add_child(line)
	_style_diagram()
	diagram_rebuilt.emit(_node_count, _accurate)


func node_count() -> int:
	return _node_count


func _apply_board() -> void:
	if _palette == null:
		return
	var token := &"fog" if _accurate else &"warn"
	var c: Color = _palette.get_color(token, &"Palette")
	c.a = 0.35
	_board.color = c
	_style_diagram()


func _style_diagram() -> void:
	if _palette == null:
		return
	var node_tok := &"ok" if _accurate else &"steel_500"
	var link_tok := &"blue_team" if _accurate else &"fog"
	for child in _labels.get_children():
		if child is Polygon2D:
			(child as Polygon2D).color = _palette.get_color(node_tok, &"Palette")
	for child in _lines.get_children():
		if child is Line2D:
			var lc: Color = _palette.get_color(link_tok, &"Palette")
			lc.a = 0.8
			(child as Line2D).default_color = lc
