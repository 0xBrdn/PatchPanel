class_name HudLayout
extends MarginContainer

signal scale_changed(new_scale: float)

const MIN_SCALE := 0.80
const MAX_SCALE := 1.50
const SAFE_MARGIN_PX := 32

var ui_scale: float = 1.0


func _init() -> void:
	anchors_preset = PRESET_FULL_RECT
	mouse_filter = MOUSE_FILTER_IGNORE
	apply_safe_margins(SAFE_MARGIN_PX)


func set_ui_scale(value: float) -> float:
	ui_scale = clampf(value, MIN_SCALE, MAX_SCALE)
	apply_safe_margins(SAFE_MARGIN_PX)
	scale_changed.emit(ui_scale)
	return ui_scale


func apply_safe_margins(base_margin_px: int = SAFE_MARGIN_PX) -> void:
	var scaled := roundi(float(base_margin_px) * ui_scale)
	add_theme_constant_override(&"margin_left", scaled)
	add_theme_constant_override(&"margin_top", scaled)
	add_theme_constant_override(&"margin_right", scaled)
	add_theme_constant_override(&"margin_bottom", scaled)
