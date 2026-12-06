extends SceneTree

const TerminalWindow := preload("res://terminal/terminal_window.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var term := TerminalWindow.new()
	root.add_child(term)

	var submitted: Array[Dictionary] = []
	var closed_events: Array[bool] = []
	term.command_submitted.connect(func(cmd: Dictionary) -> void: submitted.append(cmd))
	term.closed.connect(func() -> void: closed_events.append(true))

	term.open_device("sw1", "sw1>")
	var cmd := term.submit_line("enable")
	assert(submitted.size() == 1)
	assert(cmd["action"]["type"] == "terminal_input" and cmd["action"]["device_id"] == "sw1" and cmd["action"]["text"] == "enable")
	assert(term.history == ["enable"])

	term.on_terminal_output("other", "ignored", "other>", true)
	assert(closed_events.is_empty() and term.visible)

	term.on_terminal_output("sw1", "", "sw1#", false)
	assert(term.prompt_text == "sw1#")

	term.on_terminal_output("sw1", "bye", "", true)
	assert(closed_events.size() == 1 and not term.visible)

	quit(0)
