extends SceneTree

const MinimapMultiFloor := preload("res://world/minimap_multi_floor.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var map := MinimapMultiFloor.new(palette)
	root.add_child(map)

	var pings: Array = []
	map.ping_requested.connect(func(floor_number: int, pos: Vector2) -> void:
		pings.append({"floor": floor_number, "pos": pos})
	)

	map.set_floors([0, 1] as Array[int])
	assert(map.floor_count() == 2)
	assert(map.set_active_floor(1))
	assert(map.get_active_floor() == 1)
	assert(map.get_node("Layers/Layer_1").visible)
	assert(not map.get_node("Layers/Layer_0").visible)

	map.ping_at(Vector2(40, 40))
	assert(pings.size() == 1)
	assert(pings[0]["floor"] == 1)

	var src := FileAccess.get_file_as_string("res://world/minimap_multi_floor.gd")
	assert(src.find("Color(") == -1)

	quit(0)
