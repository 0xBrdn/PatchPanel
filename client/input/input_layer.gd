class_name InputLayer
extends Node

enum DeviceKind {
	KEYBOARD_MOUSE,
	GAMEPAD,
}

signal device_kind_changed(kind: DeviceKind)
signal action_rebound(action: StringName)

const ACTIONS: Array[StringName] = [
	&"move_up",
	&"move_down",
	&"move_left",
	&"move_right",
	&"sneak",
	&"run",
	&"interact",
	&"gadget_wheel",
	&"terminal_close",
	&"toggle_terminal",
]

const GAMEPAD_GLYPHS := {
	JOY_BUTTON_A: "A",
	JOY_BUTTON_B: "B",
	JOY_BUTTON_X: "X",
	JOY_BUTTON_Y: "Y",
	JOY_BUTTON_LEFT_SHOULDER: "LB",
	JOY_BUTTON_RIGHT_SHOULDER: "RB",
	JOY_BUTTON_START: "Start",
	JOY_BUTTON_DPAD_UP: "D-Pad Up",
	JOY_BUTTON_DPAD_DOWN: "D-Pad Down",
	JOY_BUTTON_DPAD_LEFT: "D-Pad Left",
	JOY_BUTTON_DPAD_RIGHT: "D-Pad Right",
}

var active_device: DeviceKind = DeviceKind.KEYBOARD_MOUSE


func _ready() -> void:
	register_defaults()


func _input(event: InputEvent) -> void:
	observe_input(event)


func register_defaults() -> void:
	for action in ACTIONS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
	_apply_default_bindings()


func reset_defaults() -> void:
	for action in ACTIONS:
		if InputMap.has_action(action):
			InputMap.action_erase_events(action)
		else:
			InputMap.add_action(action)
	_apply_default_bindings()


func rebind_action(action: StringName, event: InputEvent) -> bool:
	if not InputMap.has_action(action) or event == null:
		return false
	InputMap.action_erase_events(action)
	InputMap.action_add_event(action, event)
	action_rebound.emit(action)
	return true


func observe_input(event: InputEvent) -> void:
	var next_device := active_device
	if event is InputEventKey or event is InputEventMouseButton:
		next_device = DeviceKind.KEYBOARD_MOUSE
	elif event is InputEventJoypadButton:
		next_device = DeviceKind.GAMEPAD
	elif event is InputEventJoypadMotion and absf(event.axis_value) > 0.2:
		next_device = DeviceKind.GAMEPAD
	if next_device != active_device:
		active_device = next_device
		device_kind_changed.emit(active_device)


func glyph_for_action(action: StringName) -> String:
	if not InputMap.has_action(action):
		return ""
	for event in InputMap.action_get_events(action):
		if active_device == DeviceKind.KEYBOARD_MOUSE and event is InputEventKey:
			return OS.get_keycode_string(event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode)
		if active_device == DeviceKind.GAMEPAD and event is InputEventJoypadButton:
			return GAMEPAD_GLYPHS.get(event.button_index, "Btn %d" % event.button_index)
	return ""


func movement_vector() -> Vector2:
	return Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")


func movement_mode() -> String:
	if Input.is_action_pressed(&"sneak"):
		return "sneak"
	if Input.is_action_pressed(&"run"):
		return "run"
	return "walk"


func _apply_default_bindings() -> void:
	_bind_if_empty(&"move_up", [_key(KEY_W), _key(KEY_Z), _key(KEY_UP), _joy(JOY_BUTTON_DPAD_UP)])
	_bind_if_empty(&"move_down", [_key(KEY_S), _key(KEY_DOWN), _joy(JOY_BUTTON_DPAD_DOWN)])
	_bind_if_empty(&"move_left", [_key(KEY_A), _key(KEY_Q), _key(KEY_LEFT), _joy(JOY_BUTTON_DPAD_LEFT)])
	_bind_if_empty(&"move_right", [_key(KEY_D), _key(KEY_RIGHT), _joy(JOY_BUTTON_DPAD_RIGHT)])
	_bind_if_empty(&"sneak", [_key(KEY_CTRL), _joy(JOY_BUTTON_B)])
	_bind_if_empty(&"run", [_key(KEY_SHIFT), _joy(JOY_BUTTON_X)])
	_bind_if_empty(&"interact", [_key(KEY_E), _joy(JOY_BUTTON_A)])
	_bind_if_empty(&"gadget_wheel", [_key(KEY_G), _joy(JOY_BUTTON_LEFT_SHOULDER)])
	_bind_if_empty(&"terminal_close", [_key(KEY_ESCAPE), _joy(JOY_BUTTON_START)])
	_bind_if_empty(&"toggle_terminal", [_key(KEY_F1), _key(KEY_TAB)])


func _bind_if_empty(action: StringName, events: Array[InputEvent]) -> void:
	if InputMap.action_get_events(action).is_empty():
		for event in events:
			InputMap.action_add_event(action, event)


static func _key(keycode: Key) -> InputEventKey:
	var ev := InputEventKey.new()
	ev.physical_keycode = keycode
	return ev


static func _joy(button: JoyButton) -> InputEventJoypadButton:
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	return ev
