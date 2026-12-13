class_name DebriefScreen
extends PanelContainer

const DebriefTimeline := preload("res://menu/debrief_timeline.gd")

signal retry_pressed
signal next_pressed
signal map_pressed
signal closed
signal timeline_event_selected(event_id: String)

var _palette: Theme
var _ui_theme: Theme
var _score_label: Label
var _objectives: VBoxContainer
var _stealth_bar: ProgressBar
var _alert_bar: ProgressBar
var _timeline: DebriefTimeline
var _score: int = 0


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
	if _timeline != null:
		_timeline.configure(palette, ui_theme)
	_apply_colors()


func open_result(data: Dictionary) -> void:
	_score = int(data.get("score", 0))
	_score_label.text = "%s   ·   Score %d" % [str(data.get("outcome", "Mission complete")), _score]
	for child in _objectives.get_children():
		_objectives.remove_child(child)
		child.queue_free()
	var objs: Variant = data.get("objectives", [])
	if typeof(objs) == TYPE_ARRAY:
		for entry: Variant in objs:
			if typeof(entry) != TYPE_DICTIONARY:
				continue
			var row := Label.new()
			var done := bool(entry.get("completed", false))
			row.text = ("%s %s" % ["✔" if done else "✖", str(entry.get("label", entry.get("id", "")))])
			if _palette != null:
				var token := &"ok" if done else &"alarm"
				row.add_theme_color_override(&"font_color", _palette.get_color(token, &"Palette"))
			_objectives.add_child(row)
	_stealth_bar.value = clampf(float(data.get("stealth", 0.0)), 0.0, 1.0) * 100.0
	_alert_bar.value = clampf(float(data.get("alert_fatigue", 0.0)), 0.0, 1.0) * 100.0
	var op: Dictionary = data.get("operation", {})
	var scored: bool = not op.get("score", {}).is_empty()
	for node in [_stealth_bar, _alert_bar, $Body/StealthLabel, $Body/AlertLabel]:
		node.visible = not scored
	if scored:
		_score_label.text = "%s    /    %s    ·    %d / 100" % [op.track, data.outcome, _score]
		var parts := PackedStringArray()
		for key: String in op.score:
			parts.append("%s +%d" % [key, op.score[key]])
		var metrics := Label.new()
		metrics.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		metrics.text = "    ·    ".join(parts)
		if _palette:
			metrics.add_theme_color_override("font_color", _palette.get_color(&"red_team" if op.track == "Phantom" else &"blue_team", &"Palette"))
		_objectives.add_child(metrics)
		if op.has("medal"):
			metrics.text += "\nCommendation    /    " + str(op.medal)
	if not data.get("saved", true):
		_score_label.text += "    ·    Progress could not be saved"
		_score_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var events: Variant = data.get("events", [])
	if typeof(events) == TYPE_ARRAY:
		var typed: Array[Dictionary] = []
		for e: Variant in events:
			if typeof(e) == TYPE_DICTIONARY:
				typed.append(e)
		_timeline.set_events(typed)
	visible = true


func get_score() -> int:
	return _score


func objective_count() -> int:
	return _objectives.get_child_count()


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

	_score_label = Label.new()
	_score_label.name = "Score"
	_score_label.add_theme_font_size_override("font_size",39)
	_score_label.text = "Score 0"
	vbox.add_child(_score_label)

	var obj_title := Label.new()
	obj_title.name = "ObjectivesTitle"
	obj_title.text = "Objectives"
	vbox.add_child(obj_title)

	_objectives = VBoxContainer.new()
	_objectives.name = "Objectives"
	vbox.add_child(_objectives)
	vbox.add_child(HSeparator.new())

	var stealth_lbl := Label.new()
	stealth_lbl.name = "StealthLabel"
	stealth_lbl.text = "Stealth"
	vbox.add_child(stealth_lbl)
	_stealth_bar = ProgressBar.new()
	_stealth_bar.name = "StealthBar"
	_stealth_bar.min_value = 0.0
	_stealth_bar.max_value = 100.0
	_stealth_bar.show_percentage = false
	_stealth_bar.custom_minimum_size = Vector2(180.0, 12.0)
	vbox.add_child(_stealth_bar)

	var alert_lbl := Label.new()
	alert_lbl.name = "AlertLabel"
	alert_lbl.text = "Alert fatigue"
	vbox.add_child(alert_lbl)
	_alert_bar = ProgressBar.new()
	_alert_bar.name = "AlertBar"
	_alert_bar.min_value = 0.0
	_alert_bar.max_value = 100.0
	_alert_bar.show_percentage = false
	_alert_bar.custom_minimum_size = Vector2(180.0, 12.0)
	vbox.add_child(_alert_bar)

	_timeline = DebriefTimeline.new(_palette, _ui_theme)
	_timeline.name = "Timeline"
	_timeline.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_timeline.event_selected.connect(func(event_id: String) -> void:
		timeline_event_selected.emit(event_id)
	)
	var caption := Label.new()
	caption.text = "SESSION TIMELINE"
	if _palette:
		caption.add_theme_color_override("font_color",_palette.get_color("blue_team","Palette"))
	vbox.add_child(HSeparator.new())
	vbox.add_child(caption)
	vbox.add_child(_timeline)

	var actions := HBoxContainer.new()
	actions.name = "Actions"
	actions.add_theme_constant_override(&"separation", 8)
	var retry := Button.new()
	retry.name = "Retry"
	retry.text = "Retry"
	retry.pressed.connect(func() -> void: retry_pressed.emit())
	var next_btn := Button.new()
	next_btn.name = "Next"
	next_btn.text = "Next mission    →"
	next_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	next_btn.custom_minimum_size.y = 54
	next_btn.pressed.connect(func() -> void: next_pressed.emit())
	var map_btn := Button.new()
	map_btn.name = "MissionMap"
	map_btn.text = "Mission Map"
	map_btn.pressed.connect(func() -> void: map_pressed.emit())
	if _ui_theme != null:
		retry.theme = _ui_theme
		next_btn.theme = _ui_theme
		map_btn.theme = _ui_theme
	actions.add_child(retry)
	actions.add_child(next_btn)
	actions.add_child(map_btn)
	vbox.add_child(actions)

	add_child(vbox)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(32)
	box.border_width_top = 4
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	_score_label.add_theme_color_override(&"font_color", text)
