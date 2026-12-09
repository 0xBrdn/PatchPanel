extends SceneTree

const AlertToastStack := preload("res://ui/alert_toast_stack.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var stack := AlertToastStack.new(palette, ui_theme)
	root.add_child(stack)

	var jumps: Array[String] = []
	stack.jump_to_source.connect(func(sid: String) -> void:
		jumps.append(sid)
	)

	assert(stack.toast_count() == 0)

	var t1 := stack.push_alert("Link up", "Port Gi0/1 is up", &"ok", "dev-switch-1")
	assert(stack.toast_count() == 1)
	assert(stack.severity_of(0) == &"ok")
	assert(stack.source_id_of(0) == "dev-switch-1")
	assert(t1.get_node("Row/Content/Title").text == "Link up")
	assert(t1.get_node("Row/Content/Body").text == "Port Gi0/1 is up")
	assert(t1.get_node("Row/Icon").text == "●")

	stack.push_alert("Elevated", "Camera CAM-03 alerted", &"warn", "cam-03")
	stack.push_alert("Lockdown", "Door lock engaged", &"alarm", "door-b2")
	assert(stack.toast_count() == 3)
	assert(stack.severity_of(1) == &"warn")
	assert(stack.severity_of(2) == &"alarm")
	assert(stack.source_id_of(2) == "door-b2")

	stack.push_alert("Unknown", "Mystery event", &"purple", "x")
	assert(stack.severity_of(3) == &"warn")

	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	t1.gui_input.emit(click)
	assert(jumps == ["dev-switch-1"])

	for i in range(6):
		stack.push_alert("Flood", "msg %d" % i, &"warn", "flood-%d" % i)
	assert(stack.toast_count() == AlertToastStack.MAX_VISIBLE)

	var src := FileAccess.get_file_as_string("res://ui/alert_toast_stack.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	var before := stack.toast_count()
	stack.dismiss_at(0)
	assert(stack.toast_count() == before - 1)

	stack.clear()
	assert(stack.toast_count() == 0)

	quit(0)
