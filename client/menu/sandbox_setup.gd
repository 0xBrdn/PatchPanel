class_name SandboxSetup
extends VBoxContainer

signal start_pressed(options: Dictionary)
signal back_pressed

const PRESETS: Array[Dictionary] = [
	{"id": "small_office", "label": "Small office"},
	{"id": "perimeter", "label": "Perimeter network"},
	{"id": "datacenter", "label": "Data center"},
]

var _palette: Theme
var _ui_theme: Theme
var _scenario: OptionButton
var _stealth: CheckBox
var _start: Button
var _back: Button
var _title: Label


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	name = "SandboxSetup"
	visible = false
	add_theme_constant_override(&"separation", 8)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_colors()


func open() -> void:
	visible = true


func get_options() -> Dictionary:
	var idx := maxi(_scenario.selected, 0)
	return {
		"scenario": str(PRESETS[idx]["id"]),
		"detection_enabled": _stealth.button_pressed,
	}


func _build() -> void:
	_title = Label.new()
	_title.name = "Title"
	_title.text = "SANDBOX"
	_title.add_theme_font_size_override("font_size",46)
	add_theme_constant_override("separation",19)
	add_child(_title)
	var description := Label.new()
	description.text = "Choose a network to explore at your own pace. Press F6 on the floor to save or load a slot."
	description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(description)

	_scenario = OptionButton.new()
	_scenario.name = "Scenario"
	for entry: Dictionary in PRESETS:
		_scenario.add_item(str(entry["label"]))
	add_child(_scenario)

	_stealth = CheckBox.new()
	_stealth.name = "Detection"
	_stealth.text = "Run a simulated incident in the SIEM"
	_stealth.button_pressed = false
	add_child(_stealth)

	_start = Button.new()
	_start.name = "Start"
	_start.text = "Start session    →"
	_start.custom_minimum_size.y = 58
	_start.pressed.connect(func() -> void: start_pressed.emit(get_options()))
	add_child(_start)

	_back = Button.new()
	_back.name = "Back"
	_back.text = "Back"
	_back.pressed.connect(func() -> void: back_pressed.emit())
	add_child(_back)
	_apply_colors()


func _apply_colors() -> void:
	if _palette != null and _title != null:
		_title.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
