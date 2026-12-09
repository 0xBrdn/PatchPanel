class_name RoleKeycards
extends HBoxContainer

signal role_changed(role: StringName)

const SAVE_PATH := "user://patchbay_role.cfg"
const SAVE_SECTION := "role"
const SAVE_KEY := "selected"

var _palette: Theme
var _ui_theme: Theme
var _role: StringName = &"blue"
var _blue_btn: Button
var _red_btn: Button


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	add_theme_constant_override(&"separation", 12)
	_build()
	_load_persisted()
	_refresh()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_refresh()


func get_role() -> StringName:
	return _role


func set_role(role: StringName) -> void:
	var next := &"blue"
	if str(role).to_lower() == "red":
		next = &"red"
	if next == _role:
		_refresh()
		return
	_role = next
	_persist()
	_refresh()
	role_changed.emit(_role)


func is_blue() -> bool:
	return _role == &"blue"


func is_red() -> bool:
	return _role == &"red"


func _build() -> void:
	_blue_btn = Button.new()
	_blue_btn.name = "BlueCard"
	_blue_btn.text = "BLUE"
	_blue_btn.focus_mode = Control.FOCUS_ALL
	_blue_btn.pressed.connect(func() -> void:
		set_role(&"blue")
	)
	add_child(_blue_btn)

	_red_btn = Button.new()
	_red_btn.name = "RedCard"
	_red_btn.text = "RED"
	_red_btn.focus_mode = Control.FOCUS_ALL
	_red_btn.pressed.connect(func() -> void:
		set_role(&"red")
	)
	add_child(_red_btn)


func _refresh() -> void:
	if _palette == null:
		return
	var blue := _palette.get_color(&"blue_team", &"Palette")
	var red := _palette.get_color(&"red_team", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	var text := _palette.get_color(&"text", &"Palette")
	if _blue_btn != null:
		_blue_btn.add_theme_color_override(&"font_color", blue if _role == &"blue" else fog)
		_blue_btn.add_theme_color_override(&"font_pressed_color", blue)
		_blue_btn.add_theme_color_override(&"font_hover_color", text)
	if _red_btn != null:
		_red_btn.add_theme_color_override(&"font_color", red if _role == &"red" else fog)
		_red_btn.add_theme_color_override(&"font_pressed_color", red)
		_red_btn.add_theme_color_override(&"font_hover_color", text)


func _persist() -> void:
	var cfg := ConfigFile.new()
	cfg.load(SAVE_PATH)
	cfg.set_value(SAVE_SECTION, SAVE_KEY, str(_role))
	cfg.save(SAVE_PATH)


func _load_persisted() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) != OK:
		_role = &"blue"
		return
	var stored := str(cfg.get_value(SAVE_SECTION, SAVE_KEY, "blue")).to_lower()
	_role = &"red" if stored == "red" else &"blue"
