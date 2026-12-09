class_name TextAccessibility
extends RefCounted

const MIN_BODY_PX := 16
const SCALE_MIN := 0.80
const SCALE_MAX := 1.50

var dyslexia_font: bool = false
var ui_scale: float = 1.0


func set_dyslexia_font(enabled: bool) -> void:
	dyslexia_font = enabled


func set_ui_scale(scale: float) -> void:
	ui_scale = clampf(scale, SCALE_MIN, SCALE_MAX)


func body_font_size() -> int:
	return int(round(maxf(float(MIN_BODY_PX), float(MIN_BODY_PX) * ui_scale)))


func briefing_font_size() -> int:
	return body_font_size() + (2 if dyslexia_font else 0)


func font_path() -> String:
	if dyslexia_font:
		return "res://assets/fonts/dyslexia_body.ttf"
	return "res://assets/fonts/default_body.ttf"


func contrast_ok(fg: Color, bg: Color) -> bool:
	var l1 := _rel_luminance(fg)
	var l2 := _rel_luminance(bg)
	var brighter := maxf(l1, l2)
	var darker := minf(l1, l2)
	if darker <= 0.0:
		return brighter > 0.0
	return (brighter + 0.05) / (darker + 0.05) >= 4.5


func _rel_luminance(c: Color) -> float:
	return 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b


func apply_to_label(label: Label, palette: Theme, role: String = "body") -> void:
	if label == null:
		return
	var size := briefing_font_size() if role == "briefing" else body_font_size()
	label.add_theme_font_size_override("font_size", size)
	if palette:
		label.add_theme_color_override("font_color", palette.get_color(&"ink", &"Palette"))
