class_name MissionMap
extends VBoxContainer

signal mission_selected(mission_id: String)
signal start_briefing(mission_id: String)

var _palette: Theme
var _ui_theme: Theme
var _nodes: Array[Dictionary] = []
var _links: Array[Dictionary] = []
var _list: GridContainer
var _selected_id: String = ""


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	add_theme_constant_override(&"separation", 8)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_rebuild()


func apply_campaign_progress(data: Dictionary) -> void:
	_nodes.clear()
	_links.clear()
	var raw_nodes: Variant = data.get("nodes", [])
	if typeof(raw_nodes) == TYPE_ARRAY:
		for entry: Variant in raw_nodes:
			if typeof(entry) == TYPE_DICTIONARY:
				_nodes.append(entry)
	var raw_links: Variant = data.get("links", [])
	if typeof(raw_links) == TYPE_ARRAY:
		for entry: Variant in raw_links:
			if typeof(entry) == TYPE_DICTIONARY:
				_links.append(entry)
	_rebuild()


func node_count() -> int:
	return _nodes.size()


func link_count() -> int:
	return _links.size()


func get_selected_id() -> String:
	return _selected_id


func get_node_data(mission_id: String) -> Dictionary:
	for n: Dictionary in _nodes:
		if str(n.get("id", "")) == mission_id:
			return n.duplicate(true)
	return {}


func is_link_ok(source: String, target: String) -> bool:
	for link: Dictionary in _links:
		if str(link.get("source", "")) == source and str(link.get("target", "")) == target:
			return str(link.get("state", "")) == "ok"
	return false


func _build() -> void:
	var title := Label.new()
	title.name = "Title"
	title.text = "MISSION MAP"
	add_child(title)
	title.add_theme_font_size_override("font_size",40)
	_list = GridContainer.new()
	_list.columns = 3
	resized.connect(func() -> void: _list.columns = clampi(int(size.x/480.),1,3))
	_list.name = "Nodes"
	_list.add_theme_constant_override("h_separation", 18)
	_list.add_theme_constant_override("v_separation", 18)
	add_child(_list)
	_apply_title_color()


func _rebuild() -> void:
	for child in _list.get_children():
		_list.remove_child(child)
		child.queue_free()
	for node: Dictionary in _nodes:
		_list.add_child(_make_card(node))
	_apply_title_color()


func _make_card(node: Dictionary) -> PanelContainer:
	var id := str(node.get("id", ""))
	var unlocked := bool(node.get("unlocked", false))
	var completed := bool(node.get("completed", false))
	var panel := PanelContainer.new()
	panel.name = "Node_" + id
	if _ui_theme != null:
		panel.theme = _ui_theme
	var box := StyleBoxFlat.new()
	if _palette != null:
		box.bg_color = _palette.get_color(&"ink", &"Palette")
		var border_token := &"steel_500"
		if completed:
			border_token = &"ok"
		elif unlocked:
			border_token = &"blue_team"
		box.border_color = _palette.get_color(border_token, &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(21)
	box.border_width_top = 4
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.add_theme_stylebox_override(&"panel", box)

	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	var title := Label.new()
	title.name = "Title"
	title.text = str(node.get("title", id))
	title.add_theme_font_size_override("font_size",24)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_theme_constant_override("separation",10)
	if _palette != null:
		title.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
	vbox.add_child(title)

	var goal := Label.new()
	goal.name = "Goal"
	goal.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	goal.size_flags_vertical = Control.SIZE_EXPAND_FILL
	goal.text = str(node.get("plain_goal", ""))
	if _palette != null:
		goal.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
	vbox.add_child(goal)

	var meta := Label.new()
	meta.name = "Meta"
	meta.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	meta.text = "%s · %d min · %s" % [
		str(node.get("difficulty", "Standard")),
		int(node.get("estimated_minutes", 0)),
		str(node.get("role", "-")),
	]
	if _palette != null:
		meta.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
	vbox.add_child(meta)

	var chips_row := HFlowContainer.new()
	chips_row.name = "Chips"
	var chips: Variant = node.get("concept_chips", [])
	if typeof(chips) == TYPE_ARRAY:
		for chip: Variant in chips:
			var chip_lbl := Label.new()
			chip_lbl.text = "[%s]" % str(chip)
			if _palette != null:
				chip_lbl.add_theme_color_override(&"font_color", _palette.get_color(&"blue_team", &"Palette"))
			chips_row.add_child(chip_lbl)
	vbox.add_child(chips_row)

	var score := Label.new()
	score.name = "Score"
	score.text = "Best %d · Stealth %d" % [int(node.get("best_score", 0)), int(node.get("best_stealth", 0))]
	if _palette != null:
		score.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
	vbox.add_child(score)

	if unlocked:
		var btn := Button.new()
		btn.name = "Select"
		btn.text = "Replay   →" if completed else "Open briefing   →"
		if _ui_theme != null:
			btn.theme = _ui_theme
		btn.pressed.connect(func() -> void:
			_selected_id = id
			mission_selected.emit(id)
			start_briefing.emit(id)
		)
		vbox.add_child(btn)
	else:
		var locked := Label.new()
		locked.name = "Locked"
		locked.text = "Locked    /    Finish the previous mission"
		locked.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if _palette != null:
			locked.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
		vbox.add_child(locked)

	panel.add_child(vbox)
	return panel


func _apply_title_color() -> void:
	if _palette == null:
		return
	var title: Label = get_node_or_null("Title")
	if title != null:
		title.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
