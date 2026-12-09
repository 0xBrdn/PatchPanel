class_name FailureHandler
extends PanelContainer

signal retry_from_checkpoint
signal closed

var _palette: Theme
var _ui_theme: Theme
var _cause_label: Label
var _checkpoint_id: String = ""
var _cause: String = ""


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_build()
	visible = false


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_colors()


func show_failure(cause: String, checkpoint_id: String = "start") -> void:
	_cause = cause if not cause.is_empty() else "Mission failed."
	_checkpoint_id = checkpoint_id if not checkpoint_id.is_empty() else "start"
	_cause_label.text = "Cause: %s\nCheckpoint: %s" % [_cause, _checkpoint_id]
	visible = true


func get_cause() -> String:
	return _cause


func get_checkpoint_id() -> String:
	return _checkpoint_id


func is_showing() -> bool:
	return visible


func handle_back() -> bool:
	if not visible:
		return false
	visible = false
	closed.emit()
	return true


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.add_theme_constant_override(&"separation", 8)

	var title := Label.new()
	title.name = "Title"
	title.text = "Mission failed"
	vbox.add_child(title)

	_cause_label = Label.new()
	_cause_label.name = "Cause"
	_cause_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_cause_label.text = "Cause: —"
	vbox.add_child(_cause_label)

	var retry := Button.new()
	retry.name = "RetryCheckpoint"
	retry.text = "Retry from checkpoint"
	retry.pressed.connect(func() -> void:
		retry_from_checkpoint.emit()
		visible = false
	)
	if _ui_theme != null:
		retry.theme = _ui_theme
	vbox.add_child(retry)

	var back := Button.new()
	back.name = "Back"
	back.text = "Back"
	back.pressed.connect(func() -> void:
		handle_back()
	)
	if _ui_theme != null:
		back.theme = _ui_theme
	vbox.add_child(back)

	add_child(vbox)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"alarm", &"Palette")
	box.set_border_width_all(2)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(12)
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	var title: Label = get_node_or_null("Body/Title")
	if title != null:
		title.add_theme_color_override(&"font_color", _palette.get_color(&"alarm", &"Palette"))
	_cause_label.add_theme_color_override(&"font_color", text)
