extends SceneTree

const Terminal := preload("res://terminal/terminal_window.gd")


func _initialize() -> void:
	run.call_deferred()


func press(key: Key, unicode: int) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.unicode = unicode
	event.pressed = true
	Input.parse_input_event(event)
	await process_frame
	event = event.duplicate()
	event.pressed = false
	Input.parse_input_event(event)
	await process_frame


func run() -> void:
	var terminal := Terminal.new(root.get_node("Palette").theme)
	root.add_child(terminal)
	terminal.open_device("SW1", "SW1>")
	var field: LineEdit = terminal.get_node("Body/InputRow/Input")
	await process_frame
	await press(KEY_E, 101)
	await press(KEY_N, 110)
	await press(KEY_ENTER, 13)
	terminal.on_terminal_output("SW1", "", "SW1#", false)
	await press(KEY_S, 115)
	await press(KEY_H, 104)
	if not field.is_editing() or field.text != "sh" or terminal.history != ["en"]:
		push_error("Console lost focus across Enter or response: " + field.text + str(terminal.history))
		quit(1)
		return
	terminal.on_terminal_output("SW1", "delayed", "SW1#", false)
	await press(KEY_O, 111)
	await press(KEY_W, 119)
	await press(KEY_ENTER, 13)
	if terminal.history != ["en", "show"] or not field.is_editing():
		quit(1)
		return
	terminal.on_terminal_output("SW1","","Password: ",false)
	assert(field.secret)
	terminal.submit_line("test-value")
	terminal.on_terminal_output("SW1","","SW1#",false)
	assert(not field.secret and not terminal.history.has("test-value"))
	assert(not str(terminal.lines).contains("test-value"))
	terminal.open_device("pc","operator@pc:~$ ")
	assert(terminal.history.is_empty())
	terminal.open_device("SW1","SW1#")
	assert(terminal.history == ["en","show"])
	terminal.toggle_find()
	terminal.set_search("delayed")
	assert(terminal.get_visible_lines().size() == 1)
	terminal.toggle_find()
	await process_frame
	assert(field.is_editing())
	print("Continuous console input OK")
	quit(0)
