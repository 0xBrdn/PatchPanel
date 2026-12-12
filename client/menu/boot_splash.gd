class_name BootSplash
extends PanelContainer

signal finished

var _palette: Theme
var _label: Label
var _progress := ProgressBar.new()
var _running: bool = false
var _elapsed: float = 0.0
var duration: float = 1.2


func _init(palette: Theme = null) -> void:
	_palette = palette
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build()
	visible = true


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func start(max_duration: float = 1.2) -> void:
	duration = maxf(0.1, max_duration)
	_elapsed = 0.0
	_running = true
	visible = true
	set_process(true)


func skip() -> void:
	if not _running:
		return
	_complete()


func is_running() -> bool:
	return _running


func _build() -> void:
	_label = Label.new()
	_label.name = "Title"
	_label.text = "P A T C H P A N E L"
	_label.add_theme_font_size_override("font_size",56)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_label)
	_progress.anchor_left = .33
	_progress.anchor_right = .67
	_progress.anchor_top = .56
	_progress.anchor_bottom = .56
	_progress.custom_minimum_size.y = 5
	_progress.show_percentage = false
	_label.add_child(_progress)
	_progress.offset_top = 54
	_progress.offset_bottom = 60
	_apply_colors()
	set_process(false)


func _process(delta: float) -> void:
	if not _running:
		return
	_elapsed += delta
	_progress.value = clampf(_elapsed/duration,0,1)*100.
	if _elapsed >= duration:
		_complete()


func _complete() -> void:
	_running = false
	visible = false
	set_process(false)
	finished.emit()


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"void", &"Palette")
	box.set_content_margin_all(0)
	add_theme_stylebox_override(&"panel", box)
	_label.add_theme_color_override(&"font_color", _palette.get_color(&"blue_team", &"Palette"))
