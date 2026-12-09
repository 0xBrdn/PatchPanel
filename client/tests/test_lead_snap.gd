extends SceneTree

const PatchBayMenu := preload("res://menu/patch_bay_menu.gd")
const LeadSnapTransition := preload("res://menu/lead_snap_transition.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var menu := PatchBayMenu.new(palette, ui_theme)
	root.add_child(menu)

	assert(menu.get_transition_duration() <= 0.5)

	var started: Array[StringName] = []
	var finished: Array[StringName] = []
	menu.transition_started.connect(func(id: StringName) -> void:
		started.append(id)
	)
	menu.transition_finished.connect(func(id: StringName) -> void:
		finished.append(id)
	)

	menu.start_lead_snap(&"missions")
	assert(menu.is_transition_running())
	assert(started == [&"missions"])
	assert(menu.get_transition_duration() <= 0.5)

	menu.skip_transition()
	assert(not menu.is_transition_running())
	assert(finished == [&"missions"])

	var snap := LeadSnapTransition.new()
	root.add_child(snap)
	snap.configure(palette)
	snap.play(&"quit", 0.8)
	assert(snap.duration <= 0.5)
	assert(snap.is_running())
	snap.skip()
	assert(not snap.is_running())

	var src := FileAccess.get_file_as_string("res://menu/lead_snap_transition.gd")
	assert(src.find("Color(") == -1)

	quit(0)
