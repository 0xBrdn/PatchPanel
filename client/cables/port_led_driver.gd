class_name PortLedDriver
extends RefCounted

enum LedState {
	DOWN,
	UP,
	ACTIVE,
	ERR_DISABLED,
}

var _leds: Dictionary = {}
var _states: Dictionary = {}


func register_led(port_key: String, mesh: MeshInstance3D) -> void:
	if port_key.is_empty() or mesh == null:
		return
	_leds[port_key] = mesh
	if not _states.has(port_key):
		_states[port_key] = LedState.DOWN


func get_state(port_key: String) -> LedState:
	return _states.get(port_key, LedState.DOWN)


func on_link_state_changed(port: Dictionary, link_up: bool, palette: Theme = null) -> void:
	var key := _port_key(port)
	if key.is_empty():
		return
	var next_state := LedState.UP if link_up else LedState.DOWN
	_states[key] = next_state
	_apply_visual(key, next_state, 0.0, palette)


func on_link_activity(port_key: String, activity: float, palette: Theme = null) -> void:
	var curr: LedState = get_state(port_key)
	if curr == LedState.DOWN or curr == LedState.ERR_DISABLED:
		return
	var clamped := clampf(activity, 0.0, 1.0)
	var next_state := LedState.ACTIVE if clamped > 0.05 else LedState.UP
	_states[port_key] = next_state
	_apply_visual(port_key, next_state, clamped, palette)


func set_err_disabled(port_key: String, palette: Theme = null) -> void:
	_states[port_key] = LedState.ERR_DISABLED
	_apply_visual(port_key, LedState.ERR_DISABLED, 0.0, palette)


func _apply_visual(port_key: String, state: LedState, activity: float, palette: Theme) -> void:
	if not _leds.has(port_key):
		return
	var mesh: MeshInstance3D = _leds[port_key]
	var mat := StandardMaterial3D.new()
	match state:
		LedState.DOWN:
			mat.albedo_color = _token(palette, &"steel-500", Color(0.18, 0.24, 0.31))
			mat.emission_enabled = false
		LedState.UP, LedState.ACTIVE:
			var c := _token(palette, &"ok", Color(0.24, 1.0, 0.63))
			mat.albedo_color = c
			mat.emission_enabled = true
			mat.emission = c
			mat.emission_energy_multiplier = 1.2 + activity * 1.5
		LedState.ERR_DISABLED:
			var c := _token(palette, &"alarm", Color(1.0, 0.23, 0.31))
			mat.albedo_color = c
			mat.emission_enabled = true
			mat.emission = c
			mat.emission_energy_multiplier = 2.0
	mesh.material_override = mat


static func _port_key(port: Dictionary) -> String:
	var owner_id: String = str(port.get("owner_id", ""))
	var port_id: Variant = port.get("port_id", null)
	if owner_id.is_empty():
		return ""
	if port_id == null or str(port_id).is_empty():
		return owner_id
	return "%s:%s" % [owner_id, str(port_id)]


static func _token(palette: Theme, token_name: StringName, fallback: Color) -> Color:
	if palette != null and palette.has_color(token_name, &"Palette"):
		return palette.get_color(token_name, &"Palette")
	return fallback
