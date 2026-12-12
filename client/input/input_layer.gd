class_name InputLayer
extends Node

enum DeviceKind {
	KEYBOARD_MOUSE,
	GAMEPAD,
}

signal device_kind_changed(kind: DeviceKind)
signal action_rebound(action: StringName)

# One source for settings, HUD legends, keyboard and controller defaults.
const KEYS := {
	"move_up": ["Move up", KEY_W, JOY_BUTTON_DPAD_UP],
	"move_down": ["Move down", KEY_S, JOY_BUTTON_DPAD_DOWN],
	"move_left": ["Move left", KEY_A, JOY_BUTTON_DPAD_LEFT],
	"move_right": ["Move right", KEY_D, JOY_BUTTON_DPAD_RIGHT],
	"run": ["Run", KEY_SHIFT, JOY_BUTTON_X],
	"sneak": ["Sneak", KEY_CTRL, JOY_BUTTON_B],
	"interact": ["Interact", KEY_E, JOY_BUTTON_A],
	"terminal_close": ["Close / return to menu", KEY_ESCAPE, JOY_BUTTON_START],
	"toggle_terminal": ["Toggle console", KEY_F1],
	"inventory": ["Inventory", KEY_I],
	"gadget_wheel": ["Gadgets", KEY_G, JOY_BUTTON_LEFT_SHOULDER],
	"packets": ["Packet inspector", KEY_P],
	"cctv": ["CCTV", KEY_V],
	"security": ["Security", KEY_F3],
	"siem": ["SIEM", KEY_F4],
	"map_editor": ["Map editor", KEY_F5],
	"sandbox": ["Sandbox slots", KEY_F6],
}
const ALIASES := {
	"move_up": [KEY_Z, KEY_UP], "move_down": [KEY_DOWN],
	"move_left": [KEY_Q, KEY_LEFT], "move_right": [KEY_RIGHT],
}
const PANELS := ["inventory", "gadget_wheel", "packets", "cctv", "security", "siem", "map_editor", "sandbox"]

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
	for action: String in KEYS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		if InputMap.action_get_events(action).is_empty():
			_bind_default(action)


func reset_defaults() -> void:
	for action: String in KEYS:
		if InputMap.has_action(action):
			InputMap.action_erase_events(action)
	register_defaults()


static func _bind_default(action: String) -> void:
	var spec: Array = KEYS[action]
	if spec.size() > 2:
		InputMap.action_add_event(action, _joy(spec[2]))
	InputMap.action_add_event(action, _key(spec[1]))
	for code: Key in ALIASES.get(action, []):
		InputMap.action_add_event(action, _key(code))


static func primary(action: String, bindings: Dictionary) -> Key:
	var saved := str(bindings.get(action, bindings.get("pause", "") if action == "terminal_close" else ""))
	var code := OS.find_keycode_from_string(saved) if not saved.is_empty() else KEY_NONE
	return KEYS[action][1] if code == KEY_NONE else code


static func apply_keyboard(bindings: Dictionary) -> void:
	var claimed := {}
	for action: String in KEYS:
		claimed[primary(action, bindings)] = true
	for action: String in KEYS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
			_bind_default(action)
		var code := primary(action, bindings)
		_replace_key(action, _key(code))
		if code == KEYS[action][1]:
			for alias: Key in ALIASES.get(action, []):
				if not claimed.has(alias):
					InputMap.action_add_event(action, _key(alias))


static func _replace_key(action: StringName, event: InputEventKey) -> void:
	for old in InputMap.action_get_events(action):
		if old is InputEventKey:
			InputMap.action_erase_event(action, old)
	InputMap.action_add_event(action, event)


func rebind_action(action: StringName, event: InputEvent) -> bool:
	if not InputMap.has_action(action) or event == null:
		return false
	if event is InputEventKey:
		_replace_key(action, event)
	else:
		for old in InputMap.action_get_events(action):
			if old is InputEventJoypadButton or old is InputEventJoypadMotion:
				InputMap.action_erase_event(action, old)
		InputMap.action_add_event(action, event)
	action_rebound.emit(action)
	return true


static func shortcut(action: String) -> String:
	if InputMap.has_action(action):
		for event in InputMap.action_get_events(action):
			if event is InputEventKey:
				return OS.get_keycode_string(event.keycode if event.keycode else event.physical_keycode)
	return OS.get_keycode_string(KEYS[action][1])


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
	var held := Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	if held != Vector2.ZERO:
		return held
	# A complete press/release pair between frames still produces one sample.
	var tap := Vector2(
		_tapped(&"move_right") - _tapped(&"move_left"),
		_tapped(&"move_down") - _tapped(&"move_up")
	)
	return tap.normalized()


static func _tapped(action: StringName) -> int:
	return int(Input.is_action_just_pressed(action) and Input.is_action_just_released(action))


func movement_mode() -> String:
	if Input.is_action_pressed(&"sneak"):
		return "sneak"
	if Input.is_action_pressed(&"run"):
		return "run"
	return "walk"


static func _key(keycode: Key) -> InputEventKey:
	var ev := InputEventKey.new()
	ev.keycode = keycode
	return ev


static func _joy(button: JoyButton) -> InputEventJoypadButton:
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	return ev
