extends SceneTree

const VerticalLandmarks := preload("res://world/vertical_landmarks.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var marks := VerticalLandmarks.new(palette)
	root.add_child(marks)

	marks.add_stairs("s1", Vector2(10, 20), "Stairs A")
	marks.add_elevator("e1", Vector2(40, 20), 0)
	assert(marks.stairs_count() == 1)
	assert(marks.elevator_count() == 1)
	assert(marks.get_node("e1/Label") != null)
	assert(marks.get_node("e1/Car").text == "0")
	marks.set_elevator_floor("e1", 2)
	assert(marks.get_elevator_floor("e1") == 2)
	assert(marks.get_node("e1/Car").text == "2")

	var src := FileAccess.get_file_as_string("res://world/vertical_landmarks.gd")
	assert(src.find("Color(") == -1)

	quit(0)
