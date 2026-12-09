extends SceneTree

const FloorStack := preload("res://world/floor_stack.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var stack := FloorStack.new(palette)
	root.add_child(stack)

	stack.apply_snapshot_floors([
		{"number": 0, "label": "Ground"},
		{"number": 1, "label": "One"},
		{"number": 2, "label": "Two"},
	])
	assert(stack.floor_count() == 3)
	assert(stack.has_floor(1))
	assert(stack.get_floor_node(0) != null)
	assert(stack.get_floor_node(0).name == "Floor_0")
	assert(stack.set_active_floor(1))
	assert(stack.get_active_floor() == 1)
	assert(stack.floor_numbers() == [0, 1, 2])

	var src := FileAccess.get_file_as_string("res://world/floor_stack.gd")
	assert(src.find("Color(") == -1)

	quit(0)
