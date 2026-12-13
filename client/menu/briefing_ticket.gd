class_name BriefingTicket
extends PanelContainer

signal start_pressed
signal learn_first_pressed
signal back_pressed

var _palette: Theme
var _ui_theme: Theme
var _accent := &"blue_team"
var _mission_id: String = ""
var _title: Label
var _reporter: Label
var _priority: Label
var _description: Label
var _acceptance: VBoxContainer
var _chips: HFlowContainer
var _tooltip: Label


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


func open_from_node(node: Dictionary) -> void:
	_mission_id = str(node.get("id", ""))
	_title.text = str(node.get("title", _mission_id))
	var role := str(node.get("role", "Blue"))
	var track := str(node.get("track", "Classics"))
	_accent = &"red_team" if role == "Red" else &"blue_team"
	_reporter.text = "%s    /    %s TEAM" % [track.to_upper() if node.has("track") else "Network Ops", role.to_upper()]
	var start := get_node("Body/Actions/Start") as Button
	start.text = "Play as %s    →" % role
	get_node("Body/Actions/LearnFirst").visible = not node.has("track")
	if _palette:
		var accent := _palette.get_color(&"red_team" if role == "Red" else &"blue_team", &"Palette")
		_reporter.add_theme_color_override("font_color", accent)
		var style := start.get_theme_stylebox("normal").duplicate() as StyleBoxFlat
		if style:
			style.bg_color = accent
			start.add_theme_stylebox_override("normal", style)
	var difficulty := str(node.get("difficulty", "Standard"))
	_priority.text = "Priority    /    %s" % difficulty
	var goal := str(node.get("plain_goal", ""))
	if goal.is_empty():
		goal = str(node.get("briefing", "Complete the mission objectives."))
	_description.text = goal
	var details := str(node.get("briefing", "")).strip_edges()
	if not details.is_empty() and details != goal:
		_description.text += "\n\n" + details
	for child in _acceptance.get_children():
		_acceptance.remove_child(child)
		child.queue_free()
	var criteria: Variant = node.get("acceptance", [])
	if typeof(criteria) != TYPE_ARRAY or (criteria as Array).is_empty():
		criteria = ["Complete all listed objectives", "Stay within detection limits"]
	for item: Variant in criteria:
		var row := Label.new()
		row.text = "%02d      %s" % [_acceptance.get_child_count()+1, str(item)]
		row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		row.size.x = maxf(300.,_acceptance.size.x)
		if _palette != null:
			row.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
		_acceptance.add_child(row)
	for child in _chips.get_children():
		_chips.remove_child(child)
		child.queue_free()
	var chips: Variant = node.get("concept_chips", [])
	if typeof(chips) == TYPE_ARRAY:
		for chip: Variant in chips:
			var chip_btn := Button.new()
			chip_btn.text = str(chip)
			if _ui_theme != null:
				chip_btn.theme = _ui_theme
			var chip_name := str(chip)
			chip_btn.mouse_entered.connect(func() -> void:
				_tooltip.text = "Concept: %s" % chip_name
				_tooltip.visible = true
			)
			chip_btn.mouse_exited.connect(func() -> void:
				_tooltip.visible = false
			)
			_chips.add_child(chip_btn)
	_apply_colors()
	visible = true


func get_mission_id() -> String:
	return _mission_id


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.add_theme_constant_override(&"separation", 15)
	var strap := Label.new()
	strap.text = "MISSION   /   BRIEFING"
	if _palette:
		strap.add_theme_color_override("font_color",_palette.get_color("blue_team","Palette"))
	vbox.add_child(strap)

	_title = Label.new()
	_title.name = "Title"
	_title.add_theme_font_size_override("font_size", 42)
	_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_title.text = "Briefing"
	vbox.add_child(_title)

	_reporter = Label.new()
	_reporter.name = "Reporter"
	_reporter.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_reporter)

	_priority = Label.new()
	_priority.name = "Priority"
	vbox.add_child(_priority)

	_description = Label.new()
	_description.name = "Description"
	_description.add_theme_font_size_override("font_size",20)
	_description.add_theme_constant_override("line_spacing",5)
	_description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_description)

	var acc_title := Label.new()
	acc_title.name = "AcceptanceTitle"
	acc_title.text = "OBJECTIVES"
	if _palette:
		acc_title.add_theme_color_override("font_color",_palette.get_color("blue_team","Palette"))
	vbox.add_child(HSeparator.new())
	vbox.add_child(acc_title)

	_acceptance = VBoxContainer.new()
	_acceptance.name = "Acceptance"
	_acceptance.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_acceptance.add_theme_constant_override("separation",7)
	vbox.add_child(_acceptance)

	_chips = HFlowContainer.new()
	_chips.name = "Chips"
	vbox.add_child(_chips)

	_tooltip = Label.new()
	_tooltip.name = "Tooltip"
	_tooltip.visible = false
	vbox.add_child(_tooltip)

	var actions := HBoxContainer.new()
	actions.name = "Actions"
	actions.add_theme_constant_override(&"separation", 8)
	var start := Button.new()
	start.name = "Start"
	start.text = "Start mission     →"
	start.custom_minimum_size.y = 56
	start.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if _palette:
		var action := StyleBoxFlat.new()
		action.bg_color = _palette.get_color("blue_team","Palette")
		action.set_corner_radius_all(6)
		start.add_theme_stylebox_override("normal",action)
		start.add_theme_color_override("font_color",_palette.get_color("ink","Palette"))
	start.pressed.connect(func() -> void: start_pressed.emit())
	var learn := Button.new()
	learn.name = "LearnFirst"
	learn.text = "Learn first"
	learn.pressed.connect(func() -> void: learn_first_pressed.emit())
	var back := Button.new()
	back.name = "Back"
	back.text = "Back"
	back.pressed.connect(func() -> void:
		visible = false
		back_pressed.emit()
	)
	if _ui_theme != null:
		start.theme = _ui_theme
		learn.theme = _ui_theme
		back.theme = _ui_theme
	actions.add_child(start)
	actions.add_child(learn)
	actions.add_child(back)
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
	box.set_content_margin_all(36)
	box.border_width_top = 4
	box.border_color = _palette.get_color(_accent,"Palette")
	box.shadow_size = 26
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	_title.add_theme_color_override(&"font_color", text)
	_reporter.add_theme_color_override(&"font_color", _palette.get_color(_accent, &"Palette"))
	_priority.add_theme_color_override(&"font_color", fog)
	_description.add_theme_color_override(&"font_color", text)
	_tooltip.add_theme_color_override(&"font_color", _palette.get_color(&"blue_team", &"Palette"))
