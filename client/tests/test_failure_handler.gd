extends SceneTree

const FailureHandler := preload("res://coach/failure_handler.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var panel := FailureHandler.new(palette, null)
	root.add_child(panel)

	assert(not panel.is_showing())
	var retries := [0]
	panel.retry_from_checkpoint.connect(func() -> void:
		retries[0] += 1
	)

	panel.show_failure("Detection budget exceeded", "after_patch")
	assert(panel.is_showing())
	assert(panel.get_cause() == "Detection budget exceeded")
	assert(panel.get_checkpoint_id() == "after_patch")
	assert(panel.get_node("Body/Cause").text.contains("Detection budget exceeded"))

	panel.get_node("Body/RetryCheckpoint").pressed.emit()
	assert(retries[0] == 1)
	assert(not panel.is_showing())

	panel.show_failure("Link stayed down", "start")
	assert(panel.handle_back())
	assert(not panel.is_showing())

	var src := FileAccess.get_file_as_string("res://coach/failure_handler.gd")
	assert(src.find("Color(") == -1)

	quit(0)
