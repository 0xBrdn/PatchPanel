extends SceneTree

const Settings := preload("res://menu/settings_screen.gd")
const Controls := preload("res://input/input_layer.gd")
const Player := preload("res://world/player_controller.gd")


func _initialize() -> void:
	run.call_deferred()


func _key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func run() -> void:
	var colors: Theme = root.get_node("Palette").theme
	var style := preload("res://ui/ui_theme.gd").build_from_palette(colors)
	var original := ConfigFile.new()
	var had_settings := original.load(Settings.SAVE_PATH) == OK
	var settings := Settings.new(colors, style)
	root.add_child(settings)
	settings.size = Vector2(700, 820)
	settings.open()
	settings._reset_keys()
	settings.set_toggle("reduced_motion", true)
	settings.set_toggle("enhanced_lighting", false)
	settings._section.pressed.emit()
	assert(settings._keyboard.visible and settings._binding_buttons.size() == 17)
	settings._binding_buttons.move_right.pressed.emit()
	_key(KEY_I, true)
	_key(KEY_I, false)
	await process_frame
	assert(settings.get_binding("inventory") == "D" and settings.get_binding("move_right") == "I")
	settings.set_binding("interact", "Z")
	settings.set_binding("terminal_close", "F2")
	assert(Controls.shortcut("interact") == "Z")
	assert(not InputMap.action_get_events("move_up").any(func(e): return e is InputEventKey and e.keycode == KEY_Z))
	assert(InputMap.action_get_events("interact").any(func(e): return e is InputEventJoypadButton))
	var saved := Settings.new(colors, style)
	assert(saved.get_binding("pause") == "F2")
	assert(saved.get_binding("move_right") == "I")
	saved.free()
	settings.close()
	var main := preload("res://scenes/main.tscn").instantiate()
	main.auto_start_sidecar = false
	root.add_child(main)
	main._on_bridge_message({"type":"snapshot", "seq":0, "schema_version":1, "entities":[
		{"kind":"room","id":"lab","fields":{"bounds":[0,0,10,10],"obstacles":[[3,4]]}},
		{"kind":"actor","id":"player","fields":{"room_id":"lab","position":[4,4]}}
	]})
	await process_frame
	assert(not main._key_light.shadow_enabled)
	assert(main.world_loader.find_children("*", "GPUParticles3D", true, false).is_empty())
	assert(main._toolbar._buttons.inventory.text.begins_with("D"))
	_key(KEY_D, true)
	_key(KEY_D, false)
	await process_frame
	assert(main.overlays.inventory.is_open())
	_key(KEY_F2, true)
	await process_frame
	_key(KEY_F2, false)
	assert(not main.overlays.inventory.is_open())
	await process_frame
	var origin: Vector3 = main.player.position
	_key(KEY_I, true)
	await process_frame
	var first: Vector3 = main.player.position
	assert(first.x > origin.x and main.player.next_seq == 0)
	_key(KEY_I, false)
	await process_frame
	await process_frame
	assert(main.player.position == first)
	_key(KEY_I, true)
	_key(KEY_I, false)
	await process_frame
	assert(main.player.position.x > first.x)
	_key(KEY_I, false)
	var body := Player.new()
	body.apply_server_state({"room_id":"lab","position":[4,4]})
	body.configure_grid([0,0,10,10], [[3,4]])
	body.drive(Vector2.LEFT, "walk", .016)
	assert(body.position.x == 4.)
	body.drive(Vector2.RIGHT, "run", .001)
	assert(is_equal_approx(body.position.x, 4.0063))
	body.drive(Vector2.LEFT, "walk", .001)
	assert(is_equal_approx(body.position.x, 4.0023))
	for n in 20:
		body.drive(Vector2.RIGHT, "walk", .033)
	assert(body.next_seq == 1 and body.position.x < 5.)
	body.apply_server_state({"room_id":"lab","position":[4,4],"move_seq":0})
	assert(body.position.x == 4.)
	# Exact halfway positions never oscillate between two server cells.
	for n in 5:
		body.drive(Vector2.RIGHT, "sneak", .05)
	for n in 5:
		body.drive(Vector2.ZERO, "walk", .016)
	assert(body.next_seq == 1)
	body.free()
	for fps in [30, 60, 120, 144]:
		_check_rate(fps)
	settings._reset.pressed.emit()
	assert(Controls.shortcut("move_right") == "D" and Controls.shortcut("inventory") == "I")
	main.queue_free()
	if had_settings:
		original.save(Settings.SAVE_PATH)
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(Settings.SAVE_PATH))
	await create_timer(.2).timeout
	print("Binding capture, swap, persistence, HUD, first-frame input and collision passed")
	quit()


func _check_rate(fps: int) -> void:
	var player := Player.new()
	player.apply_server_state({"room_id":"lab", "position":[4,4]})
	player.configure_grid([0,0,20,20], [])
	player.intent_sent.connect(func(cmd: Dictionary) -> void:
		var dest := player._requested
		player.apply_server_state({"room_id":"lab","position":[dest.x,dest.y],"move_seq":cmd.seq})
	)
	for n in fps:
		player.drive(Vector2.RIGHT, "walk", 1.0/fps)
	assert(absf(player.position.x - 8.) < .01)
	assert(player.next_seq == 4)
	player.free()
