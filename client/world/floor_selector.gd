class_name FloorSelector
extends VBoxContainer

signal floor_selected(floor_number: int)

var _palette: Theme
var _ui_theme: Theme
var _buttons: Dictionary = {}
var _active: int = 0


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	add_theme_constant_override(&"separation", 4)
	name = "FloorSelector"


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_restyle()


func set_floors(floor_numbers: Array[int], active: int = 0) -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_buttons.clear()
	var ordered := floor_numbers.duplicate()
	ordered.sort()
	ordered.reverse()
	for n: int in ordered:
		var btn := Button.new()
		btn.name = "FloorBtn_%d" % n
		btn.text = str(n)
		btn.focus_mode = Control.FOCUS_ALL
		if _ui_theme != null:
			btn.theme = _ui_theme
		var captured := n
		btn.pressed.connect(func() -> void:
			select_floor(captured)
		)
		add_child(btn)
		_buttons[n] = btn
	if _buttons.has(active):
		_active = active
	elif not ordered.is_empty():
		_active = ordered[ordered.size() - 1]
	_restyle()


func select_floor(floor_number: int) -> bool:
	if not _buttons.has(floor_number):
		return false
	_active = floor_number
	_restyle()
	floor_selected.emit(_active)
	return true


func get_active_floor() -> int:
	return _active


func handle_hotkey(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if key.keycode == KEY_BRACKETRIGHT or key.keycode == KEY_PERIOD:
			return _step(1)
		if key.keycode == KEY_BRACKETLEFT or key.keycode == KEY_COMMA:
			return _step(-1)
	return false


func _step(delta: int) -> bool:
	var nums: Array[int] = []
	for k: Variant in _buttons.keys():
		nums.append(int(k))
	nums.sort()
	if nums.is_empty():
		return false
	var idx := nums.find(_active)
	if idx < 0:
		idx = 0
	idx = clampi(idx + delta, 0, nums.size() - 1)
	return select_floor(nums[idx])


func _restyle() -> void:
	if _palette == null:
		return
	for num: Variant in _buttons.keys():
		var n := int(num)
		var btn: Button = _buttons[n]
		var token := &"fog"
		if n == _active:
			token = &"blue_team"
		btn.add_theme_color_override(&"font_color", _palette.get_color(token, &"Palette"))
