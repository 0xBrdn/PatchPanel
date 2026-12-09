extends SceneTree

const DebriefTimeline := preload("res://menu/debrief_timeline.gd")
const DebriefScreen := preload("res://menu/debrief_screen.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var timeline := DebriefTimeline.new(palette, ui_theme)
	root.add_child(timeline)

	var selected: Array[String] = []
	timeline.event_selected.connect(func(id: String) -> void:
		selected.append(id)
	)

	var events: Array[Dictionary] = [
		{"id": "e1", "label": "Scan", "t": "00:05", "detail": "Badge reader"},
		{"id": "e2", "label": "Alert", "t": "00:20", "detail": "Camera loop"},
	]
	timeline.set_events(events)
	assert(timeline.event_count() == 2)
	assert(timeline.get_node("Event_e1") != null)

	timeline.get_node("Event_e2").pressed.emit()
	assert(selected == ["e2"])
	assert(timeline.get_detail_text().contains("Camera loop"))

	var debrief := DebriefScreen.new(palette, ui_theme)
	root.add_child(debrief)
	var from_debrief: Array[String] = []
	debrief.timeline_event_selected.connect(func(id: String) -> void:
		from_debrief.append(id)
	)
	debrief.open_result({"score": 1, "objectives": [], "events": events})
	debrief.get_node("Body/Timeline/Event_e1").pressed.emit()
	assert(from_debrief == ["e1"])

	var src := FileAccess.get_file_as_string("res://menu/debrief_timeline.gd")
	assert(src.find("Color(") == -1)

	quit(0)
