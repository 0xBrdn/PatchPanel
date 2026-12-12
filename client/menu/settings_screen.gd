class_name SettingsScreen
extends PanelContainer

signal closed
signal settings_changed(settings: Dictionary)
signal toast_requested(message: String)

const SAVE_PATH := "user://patchbay_settings.cfg"
const SAVE_SECTION := "settings"
const MIN_SCALE := 0.80
const MAX_SCALE := 1.50

var _palette: Theme
var _ui_theme: Theme
var _settings: Dictionary = {
	"ui_scale": 1.0,
	"reduced_flashing": false,
	"reduced_motion": false,
	"color_blind": false,
	"dyslexia_font": false,
	"captions": false,
	"mute_sound": false,
	"bindings": {},
}
var _scale_label: Label
var _toast_label: Label
var _toggles: Dictionary = {}


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_load()
	_build()
	visible = false


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_colors()


func open() -> void:
	visible = true
	_refresh_labels()


func close() -> void:
	visible = false
	closed.emit()


func get_settings() -> Dictionary:
	return _settings.duplicate(true)


func set_ui_scale(value: float) -> float:
	_settings["ui_scale"] = clampf(value, MIN_SCALE, MAX_SCALE)
	_persist_and_notify("UI scale saved")
	_refresh_labels()
	return float(_settings["ui_scale"])


func set_toggle(key: String, enabled: bool) -> void:
	if not _settings.has(key):
		return
	_settings[key] = enabled
	if _toggles.has(key):
		(_toggles[key] as CheckButton).button_pressed = enabled
	_persist_and_notify("Settings saved")


func set_binding(action: String, keycode: String) -> void:
	var bindings: Dictionary = _settings["bindings"]
	bindings[action] = keycode
	_settings["bindings"] = bindings
	_persist_and_notify("Binding saved")


func get_binding(action: String) -> String:
	var bindings: Dictionary = _settings["bindings"]
	return str(bindings.get(action, ""))


func handle_back() -> bool:
	if not visible:
		return false
	close()
	return true


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.add_theme_constant_override(&"separation", 8)

	var title := Label.new()
	title.name = "Title"
	title.text = "SETTINGS"
	title.add_theme_font_size_override("font_size",32)
	vbox.add_child(title)

	_scale_label = Label.new()
	_scale_label.name = "ScaleLabel"
	vbox.add_child(_scale_label)

	var scale_row := HBoxContainer.new()
	scale_row.name = "ScaleRow"
	var dec := Button.new()
	dec.name = "ScaleDown"
	dec.text = "-"
	dec.pressed.connect(func() -> void:
		set_ui_scale(float(_settings["ui_scale"]) - 0.10)
	)
	var inc := Button.new()
	inc.name = "ScaleUp"
	inc.text = "+"
	inc.pressed.connect(func() -> void:
		set_ui_scale(float(_settings["ui_scale"]) + 0.10)
	)
	if _ui_theme != null:
		dec.theme = _ui_theme
		inc.theme = _ui_theme
	scale_row.add_child(dec)
	scale_row.add_child(inc)
	vbox.add_child(scale_row)

	for key in ["reduced_flashing", "reduced_motion", "color_blind", "dyslexia_font", "captions", "mute_sound"]:
		var toggle := CheckButton.new()
		toggle.name = "Toggle_" + key
		toggle.text = key.replace("_", " ").capitalize()
		toggle.button_pressed = bool(_settings[key])
		if _ui_theme != null:
			toggle.theme = _ui_theme
		var captured: String = str(key)
		toggle.toggled.connect(func(on: bool) -> void:
			set_toggle(captured, on)
		)
		_toggles[key] = toggle
		vbox.add_child(toggle)

	var bind_lbl := Label.new()
	bind_lbl.name = "BindHint"
	bind_lbl.text = "Rebind: Interact / Pause stored on change"
	vbox.add_child(bind_lbl)

	var bind_row := HBoxContainer.new()
	bind_row.name = "BindRow"
	var interact := Button.new()
	interact.name = "BindInteract"
	interact.text = "Bind Interact=E"
	interact.pressed.connect(func() -> void:
		set_binding("interact", "E")
	)
	var pause := Button.new()
	pause.name = "BindPause"
	pause.text = "Bind Pause=Esc"
	pause.pressed.connect(func() -> void:
		set_binding("pause", "Escape")
	)
	if _ui_theme != null:
		interact.theme = _ui_theme
		pause.theme = _ui_theme
	bind_row.add_child(interact)
	bind_row.add_child(pause)
	vbox.add_child(bind_row)

	_toast_label = Label.new()
	_toast_label.name = "Toast"
	_toast_label.text = ""
	vbox.add_child(_toast_label)

	var back := Button.new()
	back.name = "Back"
	back.text = "Back"
	if _ui_theme != null:
		back.theme = _ui_theme
	back.pressed.connect(func() -> void:
		close()
	)
	vbox.add_child(back)

	add_child(vbox)
	_apply_colors()
	_refresh_labels()


func _refresh_labels() -> void:
	if _scale_label != null:
		_scale_label.text = "UI scale: %d%%" % int(round(float(_settings["ui_scale"]) * 100.0))


func _persist_and_notify(message: String) -> void:
	var cfg := ConfigFile.new()
	cfg.load(SAVE_PATH)
	for key in _settings.keys():
		cfg.set_value(SAVE_SECTION, str(key), _settings[key])
	cfg.save(SAVE_PATH)
	settings_changed.emit(get_settings())
	if _toast_label != null:
		_toast_label.text = message
	toast_requested.emit(message)


func _load() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) != OK:
		return
	for key in _settings.keys():
		if cfg.has_section_key(SAVE_SECTION, str(key)):
			_settings[key] = cfg.get_value(SAVE_SECTION, str(key), _settings[key])
	_settings["ui_scale"] = clampf(float(_settings["ui_scale"]), MIN_SCALE, MAX_SCALE)


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(24)
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	for node_name in ["Body/Title", "Body/ScaleLabel", "Body/BindHint", "Body/Toast"]:
		var lbl: Label = get_node_or_null(node_name)
		if lbl != null:
			lbl.add_theme_color_override(&"font_color", text if node_name.ends_with("Title") else fog)
