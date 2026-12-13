extends CanvasLayer
## Portable mission log. The simulation owns every value and accepts/rejects kit changes.
signal kit_requested(kit: String)

var _heading := Label.new()
var _body := Label.new()
var _status := Label.new()
var _details := Label.new()
var _guide := Label.new()
var _log := Label.new()
var _kits := HBoxContainer.new()
var _frame := PanelContainer.new()
var _palette: Theme


func _init(palette: Theme) -> void:
	layer = 44
	_palette = palette
	_frame.name = "FieldBoard"
	_frame.set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	_frame.offset_left = -540
	_frame.offset_right = -24
	_frame.offset_top = 82
	_frame.offset_bottom = -92
	add_child(_frame)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	_frame.add_child(scroll)
	var stack := VBoxContainer.new()
	stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stack.add_theme_constant_override("separation", 14)
	scroll.add_child(stack)
	for item in [_heading, _status, _kits, HSeparator.new(), _body, _details, _guide, HSeparator.new(), _log]:
		if item is Label:
			item.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			item.add_theme_constant_override("line_spacing", 4)
		stack.add_child(item)
	_heading.add_theme_font_size_override("font_size", 26)
	for kit: String in ["courier", "scout"]:
		var button := Button.new()
		button.text = "Courier   /   3 charges" if kit == "courier" else "Scout   /   2 boosts"
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.pressed.connect(func() -> void: kit_requested.emit(kit))
		_kits.add_child(button)
	var close := Button.new()
	close.text = "Return to floor"
	close.pressed.connect(hide)
	stack.add_child(close)
	hide()


func apply_mission(mission: Dictionary) -> void:
	var op: Dictionary = mission.operation
	var blue: bool = mission.role == "Blue"
	if _heading.text.is_empty():
		var accent := _palette.get_color(&"blue_team" if blue else &"red_team", &"Palette")
		var style := StyleBoxFlat.new()
		style.bg_color = _palette.get_color(&"ink", &"Palette")
		style.border_color = accent
		style.border_width_left = 4
		style.set_content_margin_all(20)
		_frame.add_theme_stylebox_override("panel", style)
		_heading.add_theme_color_override("font_color", accent)
		_status.add_theme_color_override("font_color", accent)
		_log.add_theme_color_override("font_color", _palette.get_color(&"fog", &"Palette"))
		_heading.text = "SENTINEL    /    Dispatch" if blue else "PHANTOM    /    Field kit"
		_body.text = str(mission.briefing).strip_edges()
		_guide.text = ("At a workstation, use soc inspect <host>. Dismiss authorized work. For a fault, isolate, patch or restore locally, release, then resolve. Tab completes commands." if blue
			else "Running raises suspicion. Use op intel at any workstation. Spend a charge with op boost or claim the optional stamp with op stamp at %s." % op.bonus_target)
	_kits.visible = not blue and op.get("kit_open", false)
	if blue:
		_status.text = "%d open    /    %d isolated    /    %d%% uptime" % [op.open, op.isolated, op.uptime]
		var rows := PackedStringArray()
		for event: Dictionary in op.reports:
			rows.append(event.message)
		_details.text = "\n".join(rows)
	else:
		_status.text = "%s   /   %d charges   /   %d%% of %d%% heat" % [str(op.kit).to_upper(), op.charges, mission.detection, op.heat_limit]
		_details.text = "%d passes    /    %d seals    /    Stamp %s\nVisited    %s" % [op.passes, op.seals, "collected" if op.stamp else "pending", ", ".join(op.visited)]
		if not op.tiles.is_empty():
			_details.text += "\nStriped tiles    +%d%% suspicion per step" % op.tile_cost
	_log.text = "\n".join(op.log.slice(-6))


func is_open() -> bool:
	return visible


func toggle() -> void:
	visible = not visible
