class_name SettingsScreen
extends PanelContainer

signal closed
signal settings_changed(settings: Dictionary)
signal toast_requested(message: String)

const Preview := preload("res://menu/operator_preview.gd")
const Mixer := preload("res://audio/interaction_audio.gd")
const Controls := preload("res://input/input_layer.gd")
var _binding_buttons := {}
var _alternate_labels := {}
var _listening := ""
var _reset := Button.new()
var _options := VBoxContainer.new()
var _keyboard := VBoxContainer.new()
var _scroll := ScrollContainer.new()
var _section := Button.new()
var _operator := VBoxContainer.new()
var _audio := VBoxContainer.new()
var _tabs: Array[Button] = []
var _preview: Preview
var _choices := {}
var operator_role := "blue"
var _sample := AudioStreamPlayer.new()
var _sample_fade: Tween
var _dragging_volume := false

const STYLES := preload("res://actors/operator_model.gd").STYLES
const VOLUMES := {"master": "Master", "effects": "Effects & alerts", "ambience": "Room ambience", "typing": "Keyboard"}

const SAVE_PATH := "user://patchbay_settings.cfg"
const SAVE_SECTION := "settings"
const MIN_SCALE := 0.80
const MAX_SCALE := 1.50

var _palette: Theme
var _ui_theme: Theme
var _settings: Dictionary = {
	"ui_scale": 1.0,
	"enhanced_lighting": true,
	"reduced_flashing": false,
	"reduced_motion": false,
	"color_blind": false,
	"dyslexia_font": false,
	"captions": false,
	"mute_sound": false,
	"bindings": {},
	"appearance": {},
	"volumes": {},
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
	_show_controls(false)
	visible = true
	_refresh_labels()


func close() -> void:
	_sample.stop()
	_listening = ""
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
	if not _toggles.has(key):
		return
	_settings[key] = enabled
	(_toggles[key] as CheckButton).set_pressed_no_signal(enabled)
	if key == "mute_sound" and enabled:
		_sample.stop()
	_persist_and_notify("Settings saved")


func set_binding(action: String, keycode: String) -> void:
	if action == "pause":
		action = "terminal_close"
	var code := OS.find_keycode_from_string(keycode)
	if not Controls.KEYS.has(action) or code == KEY_NONE:
		_toast_label.text = "Unknown key"
		return
	var bindings: Dictionary = _settings.bindings
	var old := Controls.primary(action, bindings)
	var notice := "Key saved"
	# Swap primary keys so even a complete layout change never strands an action.
	for other: String in Controls.KEYS:
		if other != action and Controls.primary(other, bindings) == code:
			bindings[other] = OS.get_keycode_string(old)
			notice = "Swapped with " + str(Controls.KEYS[other][0])
			break
	bindings[action] = OS.get_keycode_string(code)
	Controls.apply_keyboard(bindings)
	_refresh_keys()
	_persist_and_notify(notice)


func get_binding(action: String) -> String:
	if action == "pause":
		action = "terminal_close"
	if not Controls.KEYS.has(action):
		return ""
	return OS.get_keycode_string(Controls.primary(action, _settings.bindings))


func _show_controls(enabled: bool) -> void:
	_select_page(1 if enabled else 0)


func _select_page(index: int) -> void:
	_listening = ""
	_sample.stop()
	var pages := [_options, _keyboard, _operator, _audio]
	for i in pages.size():
		pages[i].visible = i == index
		_tabs[i].set_pressed_no_signal(i == index)
		if _palette:
			_tabs[i].add_theme_color_override("font_color", _palette.get_color(&"blue_team" if i == index else &"fog", &"Palette"))
	_reset.visible = _keyboard.visible
	_scroll.scroll_vertical = 0
	_toast_label.text = "Choose a key to change it. Shared keys swap." if index == 1 else ""
	_refresh_keys()
	if index == 2:
		_refresh_operator()


func _refresh_operator() -> void:
	if _palette == null:
		return
	if not _preview:
		_preview = Preview.new()
		_operator.add_child(_preview)
		_operator.move_child(_preview, 0)
	for key: String in STYLES:
		var index: int = STYLES[key].keys().find(_settings.appearance.get(key))
		_choices[key].select(maxi(index, 0))
	_preview.display(_palette, operator_role, _settings.appearance, _settings.reduced_motion)


func _choose_style(index: int, key: String) -> void:
	_settings.appearance[key] = STYLES[key].keys()[index]
	_refresh_operator()
	_persist_and_notify("Operator saved")


func _build_operator() -> void:
	_operator.add_theme_constant_override("separation", 9)
	var actions := HBoxContainer.new()
	actions.alignment = BoxContainer.ALIGNMENT_CENTER
	_operator.add_child(actions)
	for direction: int in [-1, 0, 1]:
		var button := Button.new()
		button.text = ["‹   Turn", "Walk", "Turn   ›"][direction + 1]
		if direction == 0:
			button.toggle_mode = true
			button.toggled.connect(func(on: bool) -> void:
				_preview.walking = on
				button.text = "Stand" if on else "Walk"
			)
		else:
			button.pressed.connect(func() -> void: _preview.turn(direction))
		actions.add_child(button)
	for key: String in STYLES:
		var row := HBoxContainer.new()
		_operator.add_child(row)
		var title := Label.new()
		title.text = key.capitalize()
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(title)
		var choice := OptionButton.new()
		choice.custom_minimum_size.x = 205
		for option: String in STYLES[key]:
			var description: String = STYLES[key][option]
			if key in ["lights", "jacket"] and option != "team" and _palette:
				var swatch := Image.create_empty(18, 14, false, Image.FORMAT_RGBA8)
				swatch.fill(_palette.get_color(option, &"Palette"))
				choice.add_icon_item(ImageTexture.create_from_image(swatch), description)
			else:
				choice.add_item(description)
		choice.item_selected.connect(_choose_style.bind(key))
		_choices[key] = choice
		row.add_child(choice)
	var reset := Button.new()
	reset.text = "Restore field uniform"
	reset.pressed.connect(func() -> void:
		_settings.appearance = {}
		_refresh_operator()
		_persist_and_notify("Field uniform restored")
	)
	_operator.add_child(reset)


func _test_level(group: String) -> void:
	_sample.stop()
	if _sample_fade:
		_sample_fade.kill()
	var gain := Mixer.level_for(_settings.volumes, group, _settings.mute_sound)
	if gain <= 0.:
		_toast_label.text = "Sound is muted" if _settings.mute_sound else "Level at zero"
		return
	var demos := {"master": "lift_bell", "effects": "rj45_click_in", "typing": "key_mech_1", "ambience": "server_fans"}
	var levels := {"master": -9., "effects": -9., "typing": -22., "ambience": -21.}
	_sample.stream = load("res://audio/" + str(demos[group]) + ".wav")
	_sample.volume_db = levels[group] + linear_to_db(gain)
	_sample.play()
	_sample_fade = create_tween()
	_sample_fade.tween_interval(1.45)
	_sample_fade.tween_property(_sample, "volume_db", -80., .36)
	_sample_fade.tween_callback(_sample.stop)


func _build_audio() -> void:
	add_child(_sample)
	_audio.add_theme_constant_override("separation", 12)
	for key: String in VOLUMES:
		var label := Label.new()
		var slider := HSlider.new()
		slider.name = key
		slider.custom_minimum_size.y = 32
		slider.step = 1
		slider.value = float(_settings.volumes.get(key, 1.)) * 100.
		var update := func(value: float) -> void:
			label.text = "%s     %d%%" % [VOLUMES[key], roundi(value)]
			_settings.volumes[key] = value / 100.
		update.call(slider.value)
		slider.drag_started.connect(func() -> void:
			_sample.stop()
			_dragging_volume = true
		)
		slider.value_changed.connect(func(value: float) -> void:
			update.call(value)
			if not _dragging_volume:
				_sample.stop()
				_persist_and_notify("Volume saved")
		)
		slider.drag_ended.connect(func(changed: bool) -> void:
			_dragging_volume = false
			if changed:
				_persist_and_notify("Volume saved")
		)
		var row := HBoxContainer.new()
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		row.add_child(label)
		var sample := Button.new()
		sample.text = "Test"
		sample.pressed.connect(_test_level.bind(key))
		row.add_child(sample)
		_audio.add_child(row)
		_audio.add_child(slider)


func _listen(action: String) -> void:
	_listening = "" if _listening == action else action
	_toast_label.text = "Press a key or click again to cancel." if _listening else ""
	_refresh_keys()


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree() or _listening.is_empty() or not event is InputEventKey:
		return
	get_viewport().set_input_as_handled()
	if event.pressed and not event.echo and event.keycode != KEY_NONE:
		var action := _listening
		_listening = ""
		set_binding(action, OS.get_keycode_string(event.keycode))


func _refresh_keys() -> void:
	for action: String in _binding_buttons:
		var button: Button = _binding_buttons[action]
		button.text = "Press key…" if action == _listening else get_binding(action)
		if _alternate_labels.has(action):
			var aliases := PackedStringArray()
			if Controls.primary(action, _settings.bindings) == Controls.KEYS[action][1]:
				for code: Key in Controls.ALIASES[action]:
					if not _is_primary(code):
						aliases.append(OS.get_keycode_string(code))
			_alternate_labels[action].text = "  /  ".join(aliases)
		if _palette:
			button.add_theme_color_override("font_color", _palette.get_color(&"warn" if action == _listening else &"blue_team", &"Palette"))


func _is_primary(code: Key) -> bool:
	for action: String in Controls.KEYS:
		if Controls.primary(action, _settings.bindings) == code:
			return true
	return false


func _reset_keys() -> void:
	_listening = ""
	_settings.bindings = {}
	Controls.apply_keyboard({})
	_refresh_keys()
	_persist_and_notify("Keyboard defaults restored")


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

	var tabs := HFlowContainer.new()
	vbox.add_child(tabs)
	for caption: String in ["General", "Controls", "Operator", "Audio"]:
		var button := _section if caption == "Controls" else Button.new()
		button.text = caption
		button.toggle_mode = true
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.pressed.connect(_select_page.bind(_tabs.size()))
		tabs.add_child(button)
		_tabs.append(button)
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.follow_focus = true
	vbox.add_child(_scroll)
	var pages := VBoxContainer.new()
	pages.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(pages)
	pages.add_child(_options)
	pages.add_child(_keyboard)
	pages.add_child(_operator)
	pages.add_child(_audio)
	_build_operator()
	_build_audio()
	_options.add_theme_constant_override("separation", 8)
	_keyboard.add_theme_constant_override("separation", 5)
	_scale_label = Label.new()
	_scale_label.name = "ScaleLabel"
	_options.add_child(_scale_label)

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
	_options.add_child(scale_row)

	for key in ["enhanced_lighting", "reduced_flashing", "reduced_motion", "color_blind", "dyslexia_font", "captions", "mute_sound"]:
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
		(_audio if key in ["captions", "mute_sound"] else _options).add_child(toggle)

	var groups := {"move_up":"MOVEMENT", "interact":"ACTIONS", "inventory":"TOOLS"}
	for action: String in Controls.KEYS:
		if groups.has(action):
			var heading := Label.new()
			heading.text = groups[action]
			heading.custom_minimum_size.y = 38
			heading.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			if _palette:
				heading.add_theme_color_override("font_color", _palette.get_color(&"fog", &"Palette"))
			_keyboard.add_child(heading)
		var row := HBoxContainer.new()
		var label := Label.new()
		label.text = Controls.KEYS[action][0]
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var button := Button.new()
		button.name = "Bind_" + action
		button.custom_minimum_size.x = 185
		button.pressed.connect(_listen.bind(action))
		_binding_buttons[action] = button
		row.add_child(label)
		if Controls.ALIASES.has(action):
			var alt := Label.new()
			alt.tooltip_text = "Additional keys available with the default binding"
			alt.add_theme_font_size_override("font_size", 15)
			if _palette:
				alt.add_theme_color_override("font_color", _palette.get_color(&"fog", &"Palette"))
			_alternate_labels[action] = alt
			row.add_child(alt)
		row.add_child(button)
		_keyboard.add_child(row)
	_reset.text = "Restore default keys"
	_reset.pressed.connect(_reset_keys)
	vbox.add_child(_reset)

	_toast_label = Label.new()
	_toast_label.name = "Toast"
	_toast_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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
	if cfg.save(SAVE_PATH) != OK:
		message = "Could not write settings"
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
	box.set_corner_radius_all(9)
	box.border_width_top = 3
	box.shadow_size = 18
	box.set_content_margin_all(24)
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	for node_name in ["Body/Title", "Body/Toast"]:
		var lbl: Label = get_node_or_null(node_name)
		if lbl != null:
			lbl.add_theme_color_override(&"font_color", text if node_name.ends_with("Title") else fog)
