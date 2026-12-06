class_name WorkstationScreen
extends MeshInstance3D

enum ScreenState {
	OFF,
	LOCKED,
	LOGIN,
	DESKTOP,
	TERMINAL,
}

signal state_changed(new_state: ScreenState)

var current_state: ScreenState = ScreenState.OFF


func apply_state_name(state_name: String, palette: Theme = null) -> bool:
	match state_name.to_lower():
		"off":
			apply_state(ScreenState.OFF, palette)
			return true
		"locked":
			apply_state(ScreenState.LOCKED, palette)
			return true
		"login":
			apply_state(ScreenState.LOGIN, palette)
			return true
		"desktop":
			apply_state(ScreenState.DESKTOP, palette)
			return true
		"terminal":
			apply_state(ScreenState.TERMINAL, palette)
			return true
		_:
			return false


func apply_state(state: ScreenState, palette: Theme = null) -> void:
	current_state = state
	var mat := StandardMaterial3D.new()
	match state:
		ScreenState.OFF:
			mat.albedo_color = _token(palette, &"steel-900", Color(0.07, 0.1, 0.14))
			mat.emission_enabled = false
		ScreenState.LOCKED:
			var c := _token(palette, &"warn", Color(1.0, 0.69, 0.12))
			mat.albedo_color = c
			mat.emission_enabled = true
			mat.emission = c
			mat.emission_energy_multiplier = 1.2
		ScreenState.LOGIN:
			var c := _token(palette, &"blue-team", Color(0.16, 0.85, 1.0))
			mat.albedo_color = c
			mat.emission_enabled = true
			mat.emission = c
			mat.emission_energy_multiplier = 1.4
		ScreenState.DESKTOP:
			var c := _token(palette, &"ok", Color(0.24, 1.0, 0.63))
			mat.albedo_color = c
			mat.emission_enabled = true
			mat.emission = c
			mat.emission_energy_multiplier = 1.5
		ScreenState.TERMINAL:
			var c := _token(palette, &"blue-team", Color(0.16, 0.85, 1.0))
			mat.albedo_color = c
			mat.emission_enabled = true
			mat.emission = c
			mat.emission_energy_multiplier = 1.8
	material_override = mat
	state_changed.emit(state)


static func _token(palette: Theme, token_name: StringName, fallback: Color) -> Color:
	if palette != null and palette.has_color(token_name, &"Palette"):
		return palette.get_color(token_name, &"Palette")
	return fallback
