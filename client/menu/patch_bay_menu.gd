class_name PatchBayMenu
extends Control

const LeadSnapTransition := preload("res://menu/lead_snap_transition.gd")
const RoleKeycards := preload("res://menu/role_keycards.gd")

signal entry_activated(entry_id: StringName)
signal focus_changed(entry_id: StringName)
signal transition_started(entry_id: StringName)
signal transition_finished(entry_id: StringName)
signal role_changed(role: StringName)

const ENTRIES: Array[Dictionary] = [
	{"id": &"continue", "label": "CONTINUE"},
	{"id": &"missions", "label": "MISSIONS"},
	{"id": &"sandbox", "label": "SANDBOX"},
	{"id": &"editor", "label": "EDITOR"},
	{"id": &"settings", "label": "SETTINGS"},
	{"id": &"quit", "label": "QUIT"},
]

const TRANSITION_MAX_SEC := 0.5

var _palette: Theme
var _ui_theme: Theme
var _jacks: Dictionary = {}
var _focus_order: Array[StringName] = []
var _focus_index: int = 0
var _ambient_phase: float = 0.0
var _ambient_running: bool = true
var _transition: LeadSnapTransition
var _role_cards: RoleKeycards
var _desk: PanelContainer
var _rack: PanelContainer
var _title: Label


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_apply_colors()
	if _role_cards != null:
		_role_cards.configure(palette, ui_theme)
	if _transition != null:
		_transition.configure(palette)


func get_entry_ids() -> Array[StringName]:
	return _focus_order.duplicate()


func entry_count() -> int:
	return _focus_order.size()


func get_focused_id() -> StringName:
	if _focus_order.is_empty():
		return &""
	return _focus_order[_focus_index]


func focus_entry(entry_id: StringName) -> bool:
	var idx := _focus_order.find(entry_id)
	if idx < 0:
		return false
	_set_focus_index(idx)
	return true


func focus_next() -> StringName:
	if _focus_order.is_empty():
		return &""
	_set_focus_index((_focus_index + 1) % _focus_order.size())
	return get_focused_id()


func focus_prev() -> StringName:
	if _focus_order.is_empty():
		return &""
	_set_focus_index((_focus_index - 1 + _focus_order.size()) % _focus_order.size())
	return get_focused_id()


func activate_focused() -> void:
	var id := get_focused_id()
	if id == &"":
		return
	entry_activated.emit(id)
	start_lead_snap(id)


func is_jack_hovered(entry_id: StringName) -> bool:
	if not _jacks.has(entry_id):
		return false
	return bool(_jacks[entry_id].get("hovered", false))


func is_jack_focused(entry_id: StringName) -> bool:
	return get_focused_id() == entry_id


func get_jack_glow_token(entry_id: StringName) -> StringName:
	if is_jack_focused(entry_id) or is_jack_hovered(entry_id):
		return &"blue_team"
	return &"steel_500"


func set_jack_hovered(entry_id: StringName, hovered: bool) -> void:
	if not _jacks.has(entry_id):
		return
	_jacks[entry_id]["hovered"] = hovered
	_refresh_jack_style(entry_id)


func handle_nav_event(event: InputEvent) -> bool:
	if _transition != null and _transition.is_running():
		if event.is_pressed():
			_transition.skip()
			return true
		return false
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if key.keycode == KEY_DOWN or key.keycode == KEY_RIGHT or key.keycode == KEY_S or key.keycode == KEY_D:
			focus_next()
			return true
		if key.keycode == KEY_UP or key.keycode == KEY_LEFT or key.keycode == KEY_W or key.keycode == KEY_A:
			focus_prev()
			return true
		if key.keycode == KEY_ENTER or key.keycode == KEY_SPACE:
			activate_focused()
			return true
	if event is InputEventJoypadButton and event.pressed:
		var jb := event as InputEventJoypadButton
		if jb.button_index == JOY_BUTTON_DPAD_DOWN or jb.button_index == JOY_BUTTON_DPAD_RIGHT:
			focus_next()
			return true
		if jb.button_index == JOY_BUTTON_DPAD_UP or jb.button_index == JOY_BUTTON_DPAD_LEFT:
			focus_prev()
			return true
		if jb.button_index == JOY_BUTTON_A or jb.button_index == JOY_BUTTON_START:
			activate_focused()
			return true
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		return false
	return false


func start_lead_snap(entry_id: StringName) -> void:
	if _transition == null:
		return
	transition_started.emit(entry_id)
	_transition.play(entry_id, TRANSITION_MAX_SEC)


func is_transition_running() -> bool:
	return _transition != null and _transition.is_running()


func get_transition_duration() -> float:
	if _transition == null:
		return 0.0
	return _transition.duration


func skip_transition() -> void:
	if _transition != null:
		_transition.skip()


func get_role() -> StringName:
	if _role_cards == null:
		return &"blue"
	return _role_cards.get_role()


func set_role(role: StringName) -> void:
	if _role_cards != null:
		_role_cards.set_role(role)


func ambient_tick(delta: float) -> void:
	if not _ambient_running:
		return
	_ambient_phase += delta
	if _title != null and _palette != null:
		var pulse := 0.5 + 0.5 * sin(_ambient_phase * 1.5)
		var fog := _palette.get_color(&"fog", &"Palette")
		var text := _palette.get_color(&"text", &"Palette")
		_title.add_theme_color_override(&"font_color", text.lerp(fog, 0.25 * (1.0 - pulse)))


func set_ambient_running(running: bool) -> void:
	_ambient_running = running


func _build() -> void:
	var root_box := Control.new()
	root_box.name = "Root"
	root_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var stage := Control.new()
	stage.name = "Stage"
	stage.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var callsign := _caption(root_box,"",.076,.093,18,&"blue_team")
	_title = _caption(root_box,"PATCHPANEL",.073,.121,78,&"text")
	_title.name = "Title"
	var display := FontVariation.new()
	display.base_font = ThemeDB.fallback_font
	display.variation_embolden = .94
	display.spacing_glyph = 2
	_title.add_theme_font_override("font",display)
	_desk = PanelContainer.new()
	_desk.name = "Desk"
	_desk.anchor_left = .076
	_desk.anchor_top = .252
	var desk_body := HBoxContainer.new()
	desk_body.name = "DeskBody"
	desk_body.add_theme_constant_override("separation",18)
	var desk_lbl := Label.new()
	desk_lbl.name = "DeskLabel"
	desk_lbl.text = "TEAM"
	desk_body.add_child(desk_lbl)
	_role_cards = RoleKeycards.new(_palette, _ui_theme)
	_role_cards.name = "RoleKeycards"
	var show_team := func(role: StringName) -> void:
		callsign.text = "PHANTOM    /    COLLECT + EXTRACT" if role == &"red" else "SENTINEL    /    DEFEND + RESTORE"
		if _palette:
			callsign.add_theme_color_override("font_color", _palette.get_color(&"red_team" if role == &"red" else &"blue_team",&"Palette"))
	show_team.call(get_role())
	_role_cards.role_changed.connect(func(role: StringName) -> void:
		show_team.call(role)
		role_changed.emit(role)
	)
	for card: Button in _role_cards.get_children():
		card.custom_minimum_size.x = 115
	desk_body.add_child(_role_cards)
	_desk.add_child(desk_body)
	stage.add_child(_desk)
	_rack = PanelContainer.new()
	_rack.name = "Rack"
	_rack.anchor_left = .076
	_rack.anchor_top = .342
	_rack.anchor_right = .359
	_rack.anchor_bottom = .81
	var rack_body := VBoxContainer.new()
	rack_body.name = "RackBody"
	rack_body.add_theme_constant_override(&"separation", 10)
	_caption(root_box,"↑   ↓    Navigate       Enter    Select",.076,.888,17,&"fog")
	_caption(root_box,"01    /    PATCH   BAY",.506,.093,17,&"blue_team")
	_caption(root_box,"Drag to rotate      •      Scroll to zoom",.608,.888,17,&"fog")

	for entry: Dictionary in ENTRIES:
		var id: StringName = entry["id"]
		var label_text: String = entry["label"]
		_focus_order.append(id)
		var jack := Button.new()
		jack.name = "Jack_" + str(id)
		jack.text = "   %02d       %s" % [_focus_order.size(),label_text]
		jack.size_flags_vertical = Control.SIZE_EXPAND_FILL
		jack.alignment = HORIZONTAL_ALIGNMENT_LEFT
		jack.add_theme_font_size_override("font_size",22)
		jack.focus_mode = Control.FOCUS_ALL
		if _ui_theme != null:
			jack.theme = _ui_theme
		jack.mouse_entered.connect(func() -> void:
			set_jack_hovered(id, true)
			focus_entry(id)
		)
		jack.mouse_exited.connect(func() -> void:
			set_jack_hovered(id, false)
		)
		jack.pressed.connect(func() -> void:
			focus_entry(id)
			activate_focused()
		)
		_jacks[id] = {"button": jack, "hovered": false}
		rack_body.add_child(jack)

	_rack.add_child(rack_body)
	stage.add_child(_rack)
	root_box.add_child(stage)

	_transition = LeadSnapTransition.new()
	_transition.name = "LeadSnap"
	_transition.configure(_palette)
	_transition.finished.connect(func(entry_id: StringName) -> void:
		transition_finished.emit(entry_id)
	)
	root_box.add_child(_transition)

	add_child(root_box)
	_apply_colors()
	if not _focus_order.is_empty():
		_set_focus_index(0)


func _set_focus_index(idx: int) -> void:
	_focus_index = idx
	for i in _focus_order.size():
		_refresh_jack_style(_focus_order[i])
	focus_changed.emit(get_focused_id())


func _refresh_jack_style(entry_id: StringName) -> void:
	if not _jacks.has(entry_id) or _palette == null:
		return
	var jack: Button = _jacks[entry_id]["button"]
	var selected := is_jack_focused(entry_id) or is_jack_hovered(entry_id)
	var cyan := _palette.get_color(&"blue_team",&"Palette")
	var ink := _palette.get_color(&"ink",&"Palette")
	var bg := StyleBoxFlat.new()
	bg.bg_color = cyan if selected else _palette.get_color(&"steel_900",&"Palette")
	bg.border_color = cyan if selected else _palette.get_color(&"steel_500",&"Palette")
	bg.set_border_width_all(1)
	bg.border_width_left = 5
	bg.set_corner_radius_all(7)
	bg.content_margin_left = 18 if selected else 10
	if selected:
		bg.shadow_size = 12
		bg.shadow_color = cyan * .18
	for state in ["normal","pressed","hover","focus"]:
		jack.add_theme_stylebox_override(state,bg)
	for key in ["font_color","font_hover_color","font_focus_color","font_pressed_color"]:
		jack.add_theme_color_override(key,ink if selected else _palette.get_color(&"text",&"Palette"))


func _caption(parent: Control, content: String, x: float, y: float, pt: int, token: StringName) -> Label:
	var label := Label.new()
	label.text = content
	label.anchor_left = x
	label.anchor_top = y
	label.add_theme_font_size_override("font_size",pt)
	if _palette:
		label.add_theme_color_override("font_color",_palette.get_color(token,&"Palette"))
	parent.add_child(label)
	return label


func _apply_colors() -> void:
	if _palette == null:
		return
	for id: StringName in _focus_order:
		_refresh_jack_style(id)
	_desk.add_theme_stylebox_override("panel",StyleBoxEmpty.new())
	_rack.add_theme_stylebox_override("panel",StyleBoxEmpty.new())
