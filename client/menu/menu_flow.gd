class_name MenuFlow
extends Control

const BootSplash := preload("res://menu/boot_splash.gd")
const SettingsScreen := preload("res://menu/settings_screen.gd")
const DebriefScreen := preload("res://menu/debrief_screen.gd")

signal back_navigated(screen: String)

var _palette: Theme
var _ui_theme: Theme
var _splash: BootSplash
var _settings: SettingsScreen
var _debrief: DebriefScreen
var _stack: Array[String] = []


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _splash != null:
		_splash.configure(palette)
	if _settings != null:
		_settings.configure(palette, ui_theme)
	if _debrief != null:
		_debrief.configure(palette, ui_theme)


func start_boot() -> void:
	_stack.clear()
	_stack.append("splash")
	_splash.start(1.2)


func open_settings() -> void:
	_settings.open()
	_push("settings")


func open_debrief(data: Dictionary) -> void:
	_debrief.open_result(data)
	_push("debrief")


func current_screen() -> String:
	if _stack.is_empty():
		return "patch_bay"
	return _stack[_stack.size() - 1]


func handle_back_event(event: InputEvent) -> bool:
	if not _is_back_event(event):
		return false
	return go_back()


func go_back() -> bool:
	var screen := current_screen()
	if screen == "splash" and _splash.is_running():
		_splash.skip()
		back_navigated.emit("splash")
		return true
	if screen == "settings":
		if _settings.handle_back():
			_pop()
			back_navigated.emit("settings")
			return true
	if screen == "debrief":
		if _debrief.handle_back():
			_pop()
			back_navigated.emit("debrief")
			return true
	return false


func _build() -> void:
	_splash = BootSplash.new(_palette)
	_splash.name = "BootSplash"
	_splash.finished.connect(func() -> void:
		if not _stack.is_empty() and _stack[_stack.size() - 1] == "splash":
			_pop()
		_push("patch_bay")
	)
	add_child(_splash)

	_settings = SettingsScreen.new(_palette, _ui_theme)
	_settings.name = "Settings"
	_settings.closed.connect(func() -> void:
		if current_screen() == "settings":
			_pop()
	)
	_settings.anchor_left = .29
	_settings.anchor_right = .71
	_settings.anchor_top = .08
	_settings.anchor_bottom = .92
	add_child(_settings)

	_debrief = DebriefScreen.new(_palette, _ui_theme)
	_debrief.name = "Debrief"
	_debrief.closed.connect(func() -> void:
		if current_screen() == "debrief":
			_pop()
	)
	_debrief.anchor_left = .22
	_debrief.anchor_right = .78
	_debrief.anchor_top = .08
	_debrief.anchor_bottom = .92
	add_child(_debrief)


func _push(name: String) -> void:
	if _stack.is_empty() or _stack[_stack.size() - 1] != name:
		_stack.append(name)


func _pop() -> void:
	if not _stack.is_empty():
		_stack.pop_back()


func _is_back_event(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if key.keycode == KEY_ESCAPE or key.keycode == KEY_B:
			return true
	if event is InputEventJoypadButton and event.pressed:
		var jb := event as InputEventJoypadButton
		if jb.button_index == JOY_BUTTON_B:
			return true
	return false
