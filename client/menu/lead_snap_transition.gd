class_name LeadSnapTransition
extends Control

signal finished(entry_id: StringName)

var duration: float = 0.5
var _running: bool = false
var _elapsed: float = 0.0
var _entry_id: StringName = &""
var _progress_bar: ProgressBar
var _label: Label
var _palette: Theme


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func play(entry_id: StringName, max_duration: float = 0.5) -> void:
	_entry_id = entry_id
	duration = minf(max_duration, 0.5)
	_elapsed = 0.0
	_running = true
	visible = true
	if _label != null:
		_label.text = "Plugging %s..." % str(entry_id).to_upper()
	if _progress_bar != null:
		_progress_bar.value = 0.0
	set_process(true)


func skip() -> void:
	if not _running:
		return
	_complete()


func is_running() -> bool:
	return _running


func get_progress() -> float:
	if duration <= 0.0:
		return 1.0
	return clampf(_elapsed / duration, 0.0, 1.0)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_label = Label.new()
	_label.name = "Status"
	_label.text = ""
	add_child(_label)
	_progress_bar = ProgressBar.new()
	_progress_bar.name = "Progress"
	_progress_bar.min_value = 0.0
	_progress_bar.max_value = 1.0
	_progress_bar.show_percentage = false
	_progress_bar.custom_minimum_size = Vector2(200.0, 12.0)
	add_child(_progress_bar)
	_apply_colors()
	set_process(false)


func _process(delta: float) -> void:
	if not _running:
		return
	_elapsed += delta
	if _progress_bar != null:
		_progress_bar.value = get_progress()
	if _elapsed >= duration:
		_complete()


func _complete() -> void:
	_running = false
	_elapsed = duration
	if _progress_bar != null:
		_progress_bar.value = 1.0
	visible = false
	set_process(false)
	finished.emit(_entry_id)


func _apply_colors() -> void:
	if _palette == null:
		return
	if _label != null:
		_label.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
