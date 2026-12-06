extends SceneTree

const InputLayer := preload("res://input/input_layer.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var layer := InputLayer.new()
	root.add_child(layer)
	layer.register_defaults()

	assert(layer.active_device == InputLayer.DeviceKind.KEYBOARD_MOUSE)
	assert(layer.glyph_for_action(&"interact") == "E")
	assert(layer.glyph_for_action(&"move_up") == "W")

	var changes: Array[int] = []
	layer.device_kind_changed.connect(func(kind: int) -> void: changes.append(kind))

	var joy_btn := InputEventJoypadButton.new()
	joy_btn.button_index = JOY_BUTTON_A
	layer.observe_input(joy_btn)
	assert(layer.active_device == InputLayer.DeviceKind.GAMEPAD)
	assert(layer.glyph_for_action(&"interact") == "A")
	assert(changes == [InputLayer.DeviceKind.GAMEPAD])

	var key_ev := InputEventKey.new()
	key_ev.physical_keycode = KEY_F
	layer.observe_input(key_ev)
	assert(layer.active_device == InputLayer.DeviceKind.KEYBOARD_MOUSE)
	assert(layer.rebind_action(&"interact", key_ev))
	assert(layer.glyph_for_action(&"interact") == "F")
	assert(not layer.rebind_action(&"unknown_action", key_ev))

	layer.reset_defaults()
	assert(layer.glyph_for_action(&"interact") == "E")
	quit(0)
