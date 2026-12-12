class_name CoachPanel
extends PanelContainer

signal suggestion_accepted(command: String)
signal explain_pressed(topic: String)

const IDLE_SECONDS := 20.0

var _palette: Theme
var _ui_theme: Theme
var _objective_label: Label
var _suggestion_label: Label
var _explain_btn: Button
var _accept_btn: Button
var _objective: String = ""
var _suggestion: String = ""
var _idle: float = 0.0
var _idle_armed: bool = true
var _guidance_full: bool = true


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_build()
	set_process(true)


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_colors()


func set_objective(text: String) -> void:
	_objective = text
	_objective_label.text = "Objective: %s" % text
	_reset_idle()


func set_suggestion(command: String) -> void:
	if not _guidance_full:
		clear_suggestion()
		return
	_suggestion = command
	_update_suggestion_visibility(true)


func clear_suggestion() -> void:
	_suggestion = ""
	_suggestion_label.text = ""
	_suggestion_label.hide()
	_accept_btn.visible = false


func get_objective() -> String:
	return _objective


func get_suggestion() -> String:
	return _suggestion


func set_guidance_full(enabled: bool) -> void:
	_guidance_full = enabled
	if not enabled:
		clear_suggestion()
	_idle_armed = enabled


func notify_activity() -> void:
	_reset_idle()


func handle_explain() -> void:
	explain_pressed.emit(_objective if not _objective.is_empty() else "general")


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.add_theme_constant_override(&"separation", 6)

	_objective_label = Label.new()
	_objective_label.name = "Objective"
	_objective_label.text = "Objective: —"
	vbox.add_child(_objective_label)

	_suggestion_label = Label.new()
	_suggestion_label.name = "Suggestion"
	_suggestion_label.text = ""
	_suggestion_label.hide()
	vbox.add_child(_suggestion_label)

	var row := HBoxContainer.new()
	row.name = "Actions"
	row.add_theme_constant_override(&"separation", 8)
	_accept_btn = Button.new()
	_accept_btn.name = "Accept"
	_accept_btn.text = "Use suggestion"
	_accept_btn.visible = false
	_accept_btn.pressed.connect(func() -> void:
		if not _suggestion.is_empty():
			suggestion_accepted.emit(_suggestion)
			notify_activity()
	)
	_explain_btn = Button.new()
	_explain_btn.name = "Explain"
	_explain_btn.text = "Explain"
	_explain_btn.pressed.connect(func() -> void:
		handle_explain()
	)
	if _ui_theme != null:
		_accept_btn.theme = _ui_theme
		_explain_btn.theme = _ui_theme
	row.add_child(_accept_btn)
	row.add_child(_explain_btn)
	vbox.add_child(row)

	add_child(vbox)
	_apply_colors()


func _process(delta: float) -> void:
	if not _guidance_full or not _idle_armed:
		return
	if not _suggestion.is_empty():
		return
	_idle += delta
	if _idle >= IDLE_SECONDS:
		_idle = 0.0
		if not _objective.is_empty():
			set_suggestion(_default_suggestion_for(_objective))


func _default_suggestion_for(objective: String) -> String:
	var lower := objective.to_lower()
	if "enable" in lower:
		return "enable"
	if "vlan" in lower:
		return "switchport access vlan 20"
	if "plug" in lower or "cable" in lower:
		return "interact"
	return "help"


func _update_suggestion_visibility(force_show: bool = false) -> void:
	if _suggestion.is_empty():
		_suggestion_label.text = ""
		_accept_btn.visible = false
		return
	_suggestion_label.show()
	_suggestion_label.text = "Try: %s" % _suggestion
	_accept_btn.visible = true
	if force_show:
		pass


func _reset_idle() -> void:
	_idle = 0.0


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(10)
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	_objective_label.add_theme_color_override(&"font_color", text)
	_suggestion_label.add_theme_color_override(&"font_color", fog)
