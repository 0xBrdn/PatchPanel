extends PanelContainer
## Hand control to the cabin camera once a destination is selected.
signal selected(room_id: String)

var busy := false
var _title := Label.new()
var _caption := Label.new()
var _stops := VBoxContainer.new()
var _cancel := Button.new()
var _palette: Theme
var _motion := true
var _shade := ColorRect.new()
var _fade: Tween


func _init(colors: Theme, style: Theme, motion: bool) -> void:
	name = "LiftSelector"
	_shade.name = "LiftShade"
	_shade.color = colors.get_color(&"void", &"Palette")
	_shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_shade.modulate.a = 0.
	_shade.hide()
	theme = style
	_palette = colors
	_motion = motion
	set_anchors_preset(Control.PRESET_CENTER)
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	grow_vertical = Control.GROW_DIRECTION_BOTH
	custom_minimum_size.x = 516
	offset_left = -258
	offset_right = 258
	var panel := StyleBoxFlat.new()
	panel.bg_color = colors.get_color(&"ink", &"Palette")
	panel.border_color = colors.get_color(&"steel_500", &"Palette")
	panel.set_border_width_all(2)
	panel.set_corner_radius_all(10)
	panel.set_content_margin_all(26)
	panel.shadow_size = 24
	add_theme_stylebox_override("panel", panel)
	var body := VBoxContainer.new()
	body.add_theme_constant_override("separation", 14)
	add_child(body)
	var kicker := Label.new()
	kicker.text = "VERTICAL TRANSIT     /     CAR  A"
	kicker.add_theme_color_override("font_color", colors.get_color(&"blue_team", &"Palette"))
	body.add_child(kicker)
	_title.add_theme_font_size_override("font_size", 32)
	body.add_child(_title)
	_stops.add_theme_constant_override("separation", 8)
	body.add_child(_stops)
	body.add_child(_caption)
	_cancel.text = "Back to floor"
	_cancel.pressed.connect(cancel)
	body.add_child(_cancel)
	hide()


func mount(hud: CanvasLayer) -> void:
	hud.add_child(_shade)
	hud.add_child(self)


func _dim(alpha: float, duration: float) -> void:
	if _fade:
		_fade.kill()
	_shade.show()
	_shade.mouse_filter = Control.MOUSE_FILTER_STOP if alpha > 0 else Control.MOUSE_FILTER_IGNORE
	if _motion:
		_fade = create_tween().set_trans(Tween.TRANS_SINE)
		_fade.tween_property(_shade, "modulate:a", alpha, duration)
		if alpha == 0:
			_fade.tween_callback(_shade.hide)
	else:
		_shade.modulate.a = alpha
		_shade.visible = alpha > 0


static func deck(number: int) -> String:
	return "B%d" % -number if number < 0 else ("G" if number == 0 else "L%d" % number)


func open(stops: Array, current: String, store) -> void:
	for child in _stops.get_children():
		_stops.remove_child(child)
		child.queue_free()
	var first: Button
	for id: String in stops:
		var room: Dictionary = store.get_fields("room", id)
		var button := Button.new()
		var level := int(room.floor)
		button.name = id
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.custom_minimum_size.y = 63
		button.text = "  %-3s   /   %s" % [deck(level), room.name]
		if id == current:
			button.disabled = true
			button.text += "     •  HERE"
			button.add_theme_color_override("font_disabled_color", _palette.get_color(&"ok", &"Palette"))
		elif first == null:
			first = button
		button.pressed.connect(_board.bind(id))
		_stops.add_child(button)
	_title.text = "Select a floor"
	_caption.text = "↑  ↓     Choose a stop      ·      Enter     Ride"
	_stops.show()
	_cancel.show()
	busy = false
	_dim(.45, .16)
	show()
	if first:
		first.grab_focus()
	if _motion:
		modulate.a = 0
		create_tween().tween_property(self, "modulate:a", 1., .13)


func _board(id: String) -> void:
	if busy:
		return
	busy = true
	hide()
	_dim(0., .13)
	selected.emit(id)


func finish() -> void:
	hide()
	_dim(0., .12)
	busy = false


func cancel() -> void:
	if not busy:
		finish()
