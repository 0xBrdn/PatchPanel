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
	mouse_filter = Control.MOUSE_FILTER_STOP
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
	var root_box := VBoxContainer.new()
	root_box.name = "Root"
	root_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root_box.add_theme_constant_override(&"separation", 16)

	_title = Label.new()
	_title.name = "Title"
	_title.text = "PATCH BAY"
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	root_box.add_child(_title)

	var stage := HBoxContainer.new()
	stage.name = "Stage"
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stage.add_theme_constant_override(&"separation", 24)

	_desk = PanelContainer.new()
	_desk.name = "Desk"
	var desk_body := VBoxContainer.new()
	desk_body.name = "DeskBody"
	var desk_lbl := Label.new()
	desk_lbl.name = "DeskLabel"
	desk_lbl.text = "DESK"
	desk_body.add_child(desk_lbl)
	_role_cards = RoleKeycards.new(_palette, _ui_theme)
	_role_cards.name = "RoleKeycards"
	_role_cards.role_changed.connect(func(role: StringName) -> void:
		role_changed.emit(role)
	)
	desk_body.add_child(_role_cards)
	_desk.add_child(desk_body)
	stage.add_child(_desk)

	_rack = PanelContainer.new()
	_rack.name = "Rack"
	_rack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var rack_body := VBoxContainer.new()
	rack_body.name = "RackBody"
	rack_body.add_theme_constant_override(&"separation", 8)
	var rack_lbl := Label.new()
	rack_lbl.name = "RackLabel"
	rack_lbl.text = "PATCH PANEL"
	rack_body.add_child(rack_lbl)

	for entry: Dictionary in ENTRIES:
		var id: StringName = entry["id"]
		var label_text: String = entry["label"]
		_focus_order.append(id)
		var jack := Button.new()
		jack.name = "Jack_" + str(id)
		jack.text = label_text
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
	var token := get_jack_glow_token(entry_id)
	var col := _palette.get_color(token, &"Palette")
	jack.add_theme_color_override(&"font_color", col)
	jack.add_theme_color_override(&"font_hover_color", col)
	jack.add_theme_color_override(&"font_pressed_color", _palette.get_color(&"ok", &"Palette"))
	jack.add_theme_color_override(&"font_focus_color", _palette.get_color(&"blue_team", &"Palette"))


func _apply_colors() -> void:
	if _palette == null:
		return
	if _title != null:
		_title.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
	for id: StringName in _focus_order:
		_refresh_jack_style(id)
	if _desk != null:
		var desk_box := StyleBoxFlat.new()
		desk_box.bg_color = _palette.get_color(&"ink", &"Palette")
		desk_box.border_color = _palette.get_color(&"steel_500", &"Palette")
		desk_box.set_border_width_all(1)
		desk_box.set_corner_radius_all(4)
		desk_box.set_content_margin_all(12)
		_desk.add_theme_stylebox_override(&"panel", desk_box)
	if _rack != null:
		var rack_box := StyleBoxFlat.new()
		rack_box.bg_color = _palette.get_color(&"steel_900", &"Palette")
		rack_box.border_color = _palette.get_color(&"steel_500", &"Palette")
		rack_box.set_border_width_all(1)
		rack_box.set_corner_radius_all(4)
		rack_box.set_content_margin_all(12)
		_rack.add_theme_stylebox_override(&"panel", rack_box)
