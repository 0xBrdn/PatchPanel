extends SceneTree

const FloorSelector := preload("res://world/floor_selector.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var sel := FloorSelector.new(palette, null)
	root.add_child(sel)

	var picked: Array[int] = []
	sel.floor_selected.connect(func(n: int) -> void:
		picked.append(n)
	)

	sel.set_floors([0, 1, 2] as Array[int], 0)
	assert(sel.get_active_floor() == 0)
	assert(sel.get_node("FloorBtn_1") != null)
	assert(sel.select_floor(2))
	assert(sel.get_active_floor() == 2)
	assert(picked.has(2))

	var down := InputEventKey.new()
	down.keycode = KEY_BRACKETLEFT
	down.pressed = true
	assert(sel.handle_hotkey(down))
	assert(sel.get_active_floor() == 1)

	var src := FileAccess.get_file_as_string("res://world/floor_selector.gd")
	assert(src.find("Color(") == -1)

	quit(0)
