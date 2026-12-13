extends SceneTree
## Exercise the same controls, port buttons and terminal used during play.
## Requires the Python package installed as described in the README.

const Session := preload("res://menu/menu_session.gd")
var main


func _initialize() -> void:
	run.call_deferred()


func create_mission() -> Node:
	var scene := preload("res://scenes/main.tscn").instantiate()
	if not RenderingServer.is_render_loop_enabled():
		scene._connection_timeout_msec = 60000
	return scene


func wait_for(predicate: Callable, label: String) -> void:
	# First-use shader compilation on CPU Vulkan can take longer than a game action.
	var timeout := 8000 if RenderingServer.is_render_loop_enabled() else 60000
	var deadline := Time.get_ticks_msec() + timeout
	while not predicate.call():
		if Time.get_ticks_msec() >= deadline:
			push_error("Live mission stalled at " + label)
			quit(1)
			await process_frame
			return
		await process_frame


func move_to(x: int, y: int) -> void:
	var pos: Vector3 = main.player.target_position
	while pos.x != x or pos.z != y:
		var action := "move_right" if pos.x < x else "move_left"
		if pos.x == x:
			action = "move_down" if pos.z < y else "move_up"
		Input.action_press(action)
		await wait_for(func(): return main.player.target_position != pos, "moving from " + str(pos))
		Input.action_release(action)
		pos = main.player.target_position
		await process_frame
	await wait_for(func(): return main.player.position == pos, "walking to " + str(pos))
	await process_frame


func tap(action: StringName) -> void:
	Input.action_press(action)
	await process_frame
	await process_frame
	Input.action_release(action)
	await process_frame


func press_tab(reverse := false) -> void:
	for down: bool in [true, false]:
		var key := InputEventKey.new()
		key.keycode = KEY_TAB
		key.shift_pressed = reverse
		key.pressed = down
		Input.parse_input_event(key)
		Input.flush_buffered_events()
	await process_frame


func run() -> void:
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	# A blank progress key keeps the player's actual campaign untouched.
	Session.begin_mission("", "blue", "scenarios/campaign/01-small-office-lan-and-cabling.yaml")
	main = create_mission()
	root.add_child(main)
	current_scene = main
	await wait_for(func(): return main.store.last_seq >= 0, "initial snapshot")
	Input.action_press("run")
	if not main.player.has_node("LeftArm/Elbow") or not main.player.has_node("RightLeg/Knee"):
		push_error("Missing operator joints")
		quit(1)
		return
	await move_to(19, 7)
	if main.model.phase <= 0 or main.interaction.get_prompt().id != "desk-pc":
		push_error("Movement did not update animation or interaction target")
		quit(1)
		return
	await tap("interact")
	await wait_for(func(): return "operator@" in main.terminal.prompt_text, "workstation prompt")
	var line: LineEdit = main.terminal.get_node("Body/InputRow/Input")
	line.text = "cat /etc/hos | head"
	line.caret_column = "cat /etc/hos".length()
	await press_tab()
	await wait_for(func(): return line.text == "cat /etc/hostname | head", "inline path completion")
	assert(line.has_focus() and line.is_editing())
	line.text = "ip "
	line.caret_column = line.text.length()
	await press_tab()
	await wait_for(func(): return main.terminal.get_completion_candidates().size() > 2, "argument suggestions")
	var options: Array = main.terminal.get_completion_candidates()
	await press_tab()
	assert(line.text == options[0])
	await press_tab(true)
	assert(line.text == options[-1] and line.is_editing())
	line.clear()
	main.bench._ports.get_child(0).pressed.emit()
	await wait_for(func(): return main.hand_lead.end_pinned, "first plug")
	assert(main.terminal.get_node("Body/InputRow/Input").is_editing())
	await tap("terminal_close")
	await move_to(19, 5)
	await tap("interact")
	main.bench._ports.get_child(0).pressed.emit()
	await wait_for(func(): return main.objectives.completed_count() == 2, "link up")
	await wait_for(func(): return main.wiring.is_plugged("desk-lead") and not main.hand_lead.visible, "lead routing")
	assert(main.wiring._rear.has("J1") and main.wiring._rear["J1"].linked)
	await tap("terminal_close")
	await move_to(7, 8)
	Input.action_release("run")
	await tap("interact")
	await wait_for(func(): return main.terminal.prompt_text == "SW1>", "switch prompt")
	var input: LineEdit = main.terminal.get_node("Body/InputRow/Input")
	input.text = "ena"
	input.caret_column = 3
	await press_tab()
	await wait_for(func(): return input.text.strip_edges() == "enable", "switch completion")
	input.text_submitted.emit(input.text)
	await wait_for(func(): return main.terminal.prompt_text == "SW1#", "enabled prompt")
	assert(input.is_editing() and input.has_focus())
	for cmd in ["configure terminal", "vlan 20", "exit", "interface Gi0/1", "switchport access vlan 20"]:
		await wait_for(func(): return main.terminal.get_ghost_text() == cmd, "suggestion for " + cmd)
		input.text_submitted.emit("")
	await wait_for(func(): return main._mission.outcome == "Won", "mission victory")
	await wait_for(func(): return current_scene != main and current_scene != null, "scene transition")
	if current_scene.current_screen() != "debrief":
		push_error("Mission did not return to the debrief")
		quit(1)
		return
	# The mixer releases the room loops after the scene has changed.
	await create_timer(.2).timeout
	print("Live mission passed")
	quit(0)
