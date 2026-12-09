class_name DetectionVignetteFx
extends CanvasLayer

## Detection vignette intensity + music-state hooks for §9 / M42.5.
## Grades: normal -> tension -> critical (maps elevated/lockdown from sim).

signal grade_changed(grade: String)
signal music_state_changed(state: String)
signal vignette_intensity_changed(intensity: float)

const GRADE_NORMAL := "normal"
const GRADE_TENSION := "tension"
const GRADE_CRITICAL := "critical"

var _palette: Theme
var _grade: String = GRADE_NORMAL
var _reduced_flashing: bool = false
var _reduced_motion: bool = false
var _vignette: ColorRect
var _intensity: float = 0.0
var _target_intensity: float = 0.0
var _pulse: float = 0.0
var _music_state: String = "normal"


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 50
	_vignette = ColorRect.new()
	_vignette.name = "DetectionVignette"
	_vignette.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vignette.color = Color(0, 0, 0, 0)
	add_child(_vignette)
	set_process(true)
	_apply_immediate()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_immediate()


func set_accessibility(reduced_motion: bool, reduced_flashing: bool) -> void:
	_reduced_motion = reduced_motion
	_reduced_flashing = reduced_flashing
	if _reduced_flashing and _grade == GRADE_CRITICAL:
		_target_intensity = 0.10
	_apply_immediate()


func on_detection_level_changed(payload: Dictionary) -> void:
	var tier := str(payload.get("tier", payload.get("level", payload.get("grade", "normal")))).to_lower()
	match tier:
		"elevated", "tension", "warn":
			set_grade(GRADE_TENSION)
		"lockdown", "critical", "alarm":
			set_grade(GRADE_CRITICAL)
		_:
			set_grade(GRADE_NORMAL)


func set_grade(grade: String) -> void:
	var prev := _grade
	match grade:
		GRADE_TENSION:
			_grade = GRADE_TENSION
			_target_intensity = 0.14
			_music_state = "tension"
		GRADE_CRITICAL:
			_grade = GRADE_CRITICAL
			_target_intensity = 0.22 if not _reduced_flashing else 0.10
			_music_state = "critical"
		_:
			_grade = GRADE_NORMAL
			_target_intensity = 0.0
			_music_state = "normal"
	if prev != _grade:
		grade_changed.emit(_grade)
		music_state_changed.emit(_music_state)
	if _reduced_motion:
		_intensity = _target_intensity
		_apply_color()
	vignette_intensity_changed.emit(_intensity)


func get_grade() -> String:
	return _grade


func get_music_state() -> String:
	return _music_state


func get_intensity() -> float:
	return _intensity


func is_strobing_enabled() -> bool:
	return _grade == GRADE_CRITICAL and not _reduced_flashing


func _process(delta: float) -> void:
	var speed := 3.0 if not _reduced_motion else 100.0
	_intensity = lerpf(_intensity, _target_intensity, clampf(delta * speed, 0.0, 1.0))
	if is_strobing_enabled():
		_pulse += delta * 6.0
		_apply_pulse()
	else:
		_apply_color()
	if absf(_intensity - _target_intensity) > 0.001:
		vignette_intensity_changed.emit(_intensity)


func _apply_immediate() -> void:
	_intensity = _target_intensity
	if is_strobing_enabled():
		_apply_pulse()
	else:
		_apply_color()


func _apply_color() -> void:
	if _palette == null or _vignette == null:
		return
	var token := &"void"
	match _grade:
		GRADE_TENSION:
			token = &"warn"
		GRADE_CRITICAL:
			token = &"alarm"
		_:
			token = &"void"
	var c: Color = _palette.get_color(token, &"Palette")
	c.a = _intensity
	_vignette.color = c


func _apply_pulse() -> void:
	if _palette == null or _vignette == null:
		return
	var c: Color = _palette.get_color(&"alarm", &"Palette")
	c.a = 0.10 + 0.12 * absf(sin(_pulse))
	_vignette.color = c
