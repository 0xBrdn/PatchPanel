extends SceneTree

const CutawayVisibility := preload("res://world/cutaway_visibility.gd")
const FloorStack := preload("res://world/floor_stack.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var cut := CutawayVisibility.new()
	cut.configure(palette)
	assert(cut.classify(1, 1) == "active")
	assert(cut.classify(2, 1) == "above")
	assert(cut.classify(0, 1) == "below")
	assert(cut.alpha_for("active") == 1.0)
	assert(cut.alpha_for("above") < cut.alpha_for("below"))

	var stack := FloorStack.new(palette)
	root.add_child(stack)
	stack.apply_snapshot_floors([{"number": 0}, {"number": 1}])
	stack.set_active_floor(1)
	var group := stack.get_floor_node(0)
	cut.apply_to_floor_group(group, "below", ["Cable"] as Array[String])

	var src := FileAccess.get_file_as_string("res://world/cutaway_visibility.gd")
	assert(src.find("Color(1") == -1)
	assert(src.find("Color(0") == -1)

	quit(0)
