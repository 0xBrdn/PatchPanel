extends SceneTree

const RiserConduits := preload("res://world/riser_conduits.gd")
const CampusView := preload("res://world/campus_view.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var risers := RiserConduits.new(palette)
	root.add_child(risers)
	risers.add_riser("r1", Vector2(0, 0), Vector2(0, -96), 0, 2)
	assert(risers.riser_count() == 1)
	assert(risers.connects_floors("r1", 0, 2))
	assert(not risers.connects_floors("r1", 0, 1))

	var campus := CampusView.new(palette)
	root.add_child(campus)
	campus.apply_floors([{"number": 0}, {"number": 1}])
	campus.set_active_floor(1)
	assert(campus.stack.get_active_floor() == 1)

	var src := FileAccess.get_file_as_string("res://world/riser_conduits.gd")
	assert(src.find("Color(") == -1)

	quit(0)
