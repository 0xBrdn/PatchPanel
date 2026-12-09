extends SceneTree

const DebriefScreen := preload("res://menu/debrief_screen.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var screen := DebriefScreen.new(palette, ui_theme)
	root.add_child(screen)

	assert(not screen.visible)
	var retries := [0]
	var nexts := [0]
	var maps := [0]
	screen.retry_pressed.connect(func() -> void: retries[0] += 1)
	screen.next_pressed.connect(func() -> void: nexts[0] += 1)
	screen.map_pressed.connect(func() -> void: maps[0] += 1)

	screen.open_result({
		"score": 87,
		"stealth": 0.8,
		"alert_fatigue": 0.3,
		"objectives": [
			{"id": "a", "label": "Plug lead", "completed": true},
			{"id": "b", "label": "Set VLAN", "completed": false},
		],
		"events": [
			{"id": "e1", "label": "Alert", "t": "00:12", "detail": "Camera CAM-1"},
		],
	})
	assert(screen.visible)
	assert(screen.get_score() == 87)
	assert(screen.objective_count() == 2)
	assert(screen.get_node("Body/Score").text.contains("87"))
	assert(screen.get_node("Body/StealthBar").value == 80.0)
	assert(screen.get_node("Body/AlertBar").value == 30.0)

	screen.get_node("Body/Actions/Retry").pressed.emit()
	screen.get_node("Body/Actions/Next").pressed.emit()
	screen.get_node("Body/Actions/MissionMap").pressed.emit()
	assert(retries[0] == 1 and nexts[0] == 1 and maps[0] == 1)

	assert(screen.handle_back())
	assert(not screen.visible)

	var src := FileAccess.get_file_as_string("res://menu/debrief_screen.gd")
	assert(src.find("Color(") == -1)

	quit(0)
