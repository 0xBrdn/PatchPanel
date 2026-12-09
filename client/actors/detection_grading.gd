class_name DetectionGrading
extends CanvasLayer

signal grade_changed(grade: String)

const NORMAL := "normal"
const ELEVATED := "elevated"
const LOCKDOWN := "lockdown"

var _palette: Theme
var _grade: String = NORMAL
var _reduced_flashing: bool = false
var _vignette: ColorRect
var _pulse: float = 0.0


func _init(palette: Theme = null) -> void:
	_palette = palette
	_vignette = ColorRect.new()
	_vignette.name = "Vignette"
	_vignette.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_vignette)
	_apply()
	set_process(true)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply()


func set_reduced_flashing(enabled: bool) -> void:
	_reduced_flashing = enabled
	_apply()


func is_reduced_flashing() -> bool:
	return _reduced_flashing


func set_grade(grade: String) -> void:
	match grade:
		ELEVATED, LOCKDOWN:
			_grade = grade
		_:
			_grade = NORMAL
	_apply()
	grade_changed.emit(_grade)


func get_grade() -> String:
	return _grade


func is_strobing_enabled() -> bool:
	return _grade == LOCKDOWN and not _reduced_flashing


func _process(delta: float) -> void:
	if not is_strobing_enabled():
		return
	_pulse += delta * 6.0
	_apply_pulse()


func _apply() -> void:
	if _palette == null or _vignette == null:
		return
	var token := &"void"
	var alpha := 0.0
	match _grade:
		ELEVATED:
			token = &"warn"
			alpha = 0.12
		LOCKDOWN:
			token = &"alarm"
			alpha = 0.22 if not _reduced_flashing else 0.10
		_:
			token = &"void"
			alpha = 0.0
	var c: Color = _palette.get_color(token, &"Palette")
	c.a = alpha
	_vignette.color = c


func _apply_pulse() -> void:
	if _palette == null:
		return
	var c: Color = _palette.get_color(&"alarm", &"Palette")
	c.a = 0.12 + 0.12 * abs(sin(_pulse))
	_vignette.color = c
