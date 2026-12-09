extends SceneTree

const WhiteboardDiagram := preload("res://decor/whiteboard_diagram.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var board := WhiteboardDiagram.new(palette)
	root.add_child(board)
	board.rebuild_from_topology({
		"nodes": [
			{"id": "SW1", "x": -20, "y": 0},
			{"id": "PC1", "x": 20, "y": 0},
		],
		"links": [{"a": "SW1", "b": "PC1"}],
	})
	assert(board.node_count() == 2)
	assert(board.is_accurate())
	board.set_accurate(false)
	assert(not board.is_accurate())
	board.rebuild_from_topology({
		"nodes": [{"id": "SW1", "x": 0, "y": 0}],
		"links": [],
	})
	assert(board.node_count() == 1)

	var src := FileAccess.get_file_as_string("res://decor/whiteboard_diagram.gd")
	assert(src.find("Color(") == -1)

	quit(0)
