class_name BootSplash
extends PanelContainer

signal finished

var _palette: Theme
var _content := Control.new()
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
	add_child(_content)
	var logo := TextureRect.new()
	logo.name = "Title"
	logo.texture = preload("res://brand/patchpanel-logo.png")
	var matte := ShaderMaterial.new()
	matte.shader = preload("res://brand/wordmark.gdshader")
	logo.material = matte
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.anchor_left = .185
	logo.anchor_right = .815
	logo.anchor_top = .22
	logo.anchor_bottom = .68
	_content.add_child(logo)
	_progress.anchor_left = .33
	_progress.anchor_right = .67
	_progress.anchor_top = .71
	_progress.anchor_bottom = .71
	_progress.custom_minimum_size.y = 5
	_progress.show_percentage = false
	_content.add_child(_progress)
	_progress.offset_bottom = 6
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
	var box := StyleBoxFlat.new()
	box.bg_color = ProjectSettings.get_setting("application/boot_splash/bg_color")
	box.set_content_margin_all(0)
	add_theme_stylebox_override(&"panel", box)
	if _palette != null:
		_progress.add_theme_stylebox_override(&"fill", _progress_fill())


func _progress_fill() -> StyleBoxFlat:
	var fill := StyleBoxFlat.new()
	fill.bg_color = _palette.get_color(&"blue_team", &"Palette")
	return fill
