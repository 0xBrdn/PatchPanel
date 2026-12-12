class_name CaptionService
extends CanvasLayer

signal caption_shown(text: String)

var _palette: Theme
var _enabled: bool = false
var _label: Label
var _queue: Array = []
var _timer: float = 0.0
const HOLD_SEC := 1.6

const CUE_TEXT := {
	"rj45_click_in": "Cable connected",
	"rj45_click_out": "Cable removed",
	"badge_beep_ok": "Badge accepted",
	"badge_beep_denied": "Badge denied",
	"alarm_security": "Security alarm",
	"siem_alert": "SIEM alert",
	"step_carpet": "Footstep",
	"step_tile": "Footstep",
	"step_metal": "Footstep",
	"jack_snap": "Jack snap",
	"lift_open": "Lift doors opening",
	"lift_close": "Lift doors closing",
	"lift_travel": "Lift moving",
	"lift_bell": "Lift arrived",
	"link_up": "Link up",
	"link_down": "Link down",
	"door_open": "Door opening",
	"door_close": "Door closing",
	"toast": "Notification",
	"ui_click": "Click",
	"objective_complete": "Objective complete",
}


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 60
	_label = Label.new()
	_label.name = "CaptionLabel"
	_label.visible = false
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_label.offset_left = -192
	_label.offset_right = 192
	_label.offset_top = -96
	_label.offset_bottom = -64
	add_child(_label)
	_apply_colors()
	set_process(true)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func set_enabled(value: bool) -> void:
	_enabled = value
	if not _enabled:
		_queue.clear()
		_label.visible = false


func is_enabled() -> bool:
	return _enabled


func show_cue(cue_id: String) -> void:
	if not _enabled:
		return
	var text := str(CUE_TEXT.get(cue_id, cue_id))
	# Keep short mechanical sequences aligned with their visible phase.
	if cue_id.begins_with("lift_") or cue_id == "alarm_security":
		_label.text = text
		_label.visible = true
		_timer = HOLD_SEC
		caption_shown.emit(text)
		return
	if text in _queue or (_label.visible and _label.text == text):
		return
	_queue.append(text)
	if not _label.visible:
		_pop_next()


func show_text(text: String) -> void:
	if not _enabled:
		return
	_queue.append(text)
	if not _label.visible:
		_pop_next()


func _pop_next() -> void:
	if _queue.is_empty():
		_label.visible = false
		return
	var text := str(_queue.pop_front())
	_label.text = text
	_label.visible = true
	_timer = HOLD_SEC
	caption_shown.emit(text)


func _process(delta: float) -> void:
	if not _label.visible:
		return
	_timer -= delta
	if _timer <= 0.0:
		_pop_next()


func _apply_colors() -> void:
	if _palette == null or _label == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.set_content_margin_all(6)
	_label.add_theme_stylebox_override("normal", box)
	_label.add_theme_color_override("font_color", _palette.get_color(&"text", &"Palette"))
