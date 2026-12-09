extends SceneTree

const HudToolbar := preload("res://ui/hud_toolbar.gd")
const HudMinimap := preload("res://ui/hud_minimap.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	_test_toolbar(palette, ui_theme)
	_test_minimap(palette, ui_theme)
	_assert_no_hardcoded_colors()

	quit(0)


func _test_toolbar(palette: Theme, ui_theme: Theme) -> void:
	var toolbar := HudToolbar.new(palette, ui_theme)
	root.add_child(toolbar)

	var pressed: Array[StringName] = []
	toolbar.action_pressed.connect(func(aid: StringName) -> void:
		pressed.append(aid)
	)

	var ids := toolbar.get_action_ids()
	assert(ids.size() == 5)
	assert(toolbar.has_action(&"inventory"))
	assert(toolbar.has_action(&"siem"))
	assert(not toolbar.has_action(&"missing"))

	var inv: Button = toolbar.get_node("Btn_inventory")
	assert(inv.text.contains("Inventory"))
	inv.pressed.emit()
	assert(pressed == [&"inventory"])

	toolbar.get_node("Btn_cctv").pressed.emit()
	assert(pressed.size() == 2 and pressed[1] == &"cctv")


func _test_minimap(palette: Theme, ui_theme: Theme) -> void:
	var map := HudMinimap.new(palette, ui_theme)
	root.add_child(map)

	var pings: Array[Vector2] = []
	var rooms_clicked: Array[String] = []
	map.ping_requested.connect(func(x: float, y: float) -> void:
		pings.append(Vector2(x, y))
	)
	map.room_clicked.connect(func(rid: String) -> void:
		rooms_clicked.append(rid)
	)

	assert(map.room_count() == 0)
	assert(map.device_count() == 0)
	assert(not map.has_objective_arrow())

	var rooms: Array[Dictionary] = [
		{"id": "r1", "function": "office", "rect": Rect2(10, 10, 40, 30)},
		{"id": "r2", "function": "server", "rect": Rect2(60, 20, 50, 40)},
	]
	map.set_rooms(rooms)
	assert(map.room_count() == 2)

	var devices: Array[Dictionary] = [
		{"id": "sw1", "pos": Vector2(20, 20), "state": "up"},
		{"id": "cam1", "pos": Vector2(80, 40), "state": "down"},
	]
	map.set_devices(devices)
	assert(map.device_count() == 2)

	map.set_objective_edge(Vector2(1, 0))
	assert(map.has_objective_arrow())
	map.clear_objective()
	assert(not map.has_objective_arrow())
	map.set_objective_edge(Vector2(0, -1))
	assert(map.has_objective_arrow())

	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = Vector2(25, 20)
	map._on_gui_input(click)
	assert(pings.size() == 1)
	assert(rooms_clicked == ["r1"])


func _assert_no_hardcoded_colors() -> void:
	for path: String in [
		"res://ui/hud_toolbar.gd",
		"res://ui/hud_minimap.gd",
	]:
		var src := FileAccess.get_file_as_string(path)
		assert(src.find("Color(") == -1)
		assert(src.find("Color.html") == -1)
