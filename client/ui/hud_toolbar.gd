class_name HudToolbar
extends HBoxContainer

signal action_pressed(action_id: StringName)

const ACTIONS: Array[Dictionary] = [
	{"id": &"inventory", "label": "Inventory"},
	{"id": &"gadgets", "label": "Gadgets"},
	{"id": &"packets", "label": "Packets"},
	{"id": &"cctv", "label": "CCTV"},
	{"id": &"siem", "label": "SIEM"},
]

var _palette: Theme
var _ui_theme: Theme
var _buttons: Dictionary = {}


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override(&"separation", 8)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_apply_colors()


func configure_team(role: String, operation: bool) -> void:
	_buttons[&"siem"].visible = role != "Red"
	_buttons[&"cctv"].visible = role != "Red" or not operation
	_buttons[&"gadgets"].visible = operation or role != "Blue"
	if operation:
		var bind := preload("res://input/input_layer.gd").shortcut("gadget_wheel")
		_buttons[&"gadgets"].text = "%s  %s" % [bind, "Dispatch" if role == "Blue" else "Field kit"]


func get_action_ids() -> Array[StringName]:
	var ids: Array[StringName] = []
	for entry: Dictionary in ACTIONS:
		ids.append(entry["id"])
	return ids


func has_action(action_id: StringName) -> bool:
	return _buttons.has(action_id)


func _build() -> void:
	for entry: Dictionary in ACTIONS:
		var action_id: StringName = entry["id"]
		var btn := Button.new()
		btn.name = "Btn_" + str(action_id)
		var action := "gadget_wheel" if action_id == &"gadgets" else str(action_id)
		btn.text = "%s  %s" % [preload("res://input/input_layer.gd").shortcut(action), entry["label"]]
		btn.focus_mode = Control.FOCUS_ALL
		if _ui_theme != null:
			btn.theme = _ui_theme
		btn.pressed.connect(func() -> void:
			action_pressed.emit(action_id)
		)
		_buttons[action_id] = btn
		add_child(btn)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var text_col := _palette.get_color(&"text", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	for btn: Button in _buttons.values():
		btn.add_theme_color_override(&"font_color", text_col)
		btn.add_theme_color_override(&"font_hover_color", text_col)
		btn.add_theme_color_override(&"font_pressed_color", _palette.get_color(&"blue_team", &"Palette"))
		btn.add_theme_color_override(&"font_focus_color", text_col)
		btn.add_theme_color_override(&"font_disabled_color", fog)
