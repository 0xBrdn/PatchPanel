class_name GadgetWheelOverlay
extends CanvasLayer

signal gadget_selected(gadget_id: String)
signal closed

var _palette: Theme
var _visible_ui: bool = false
var _gadgets: Array = []
var _index: int = 0
var _root: Control
var _title: Label
var _list: VBoxContainer
var _hint: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 43
	_build()
	set_visible_ui(false)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func set_visible_ui(show: bool) -> void:
	_visible_ui = show
	visible = show
	if _root:
		_root.visible = show


func is_open() -> bool:
	return _visible_ui


func toggle() -> void:
	set_visible_ui(not _visible_ui)


func set_gadgets(gadgets: Array) -> void:
	_gadgets = gadgets.duplicate()
	if _index >= _gadgets.size():
		_index = 0
	_rebuild()


func get_selected_id() -> String:
	if _gadgets.is_empty():
		return ""
	var g = _gadgets[_index]
	if typeof(g) == TYPE_DICTIONARY:
		return str(g.get("id", ""))
	return str(g)


func move_selection(delta: int) -> void:
	if _gadgets.is_empty():
		return
	_index = (_index + delta) % _gadgets.size()
	if _index < 0:
		_index += _gadgets.size()
	_rebuild()


func confirm_selection() -> void:
	var gid := get_selected_id()
	if gid != "":
		gadget_selected.emit(gid)
	set_visible_ui(false)
	closed.emit()


func select_at(index: int) -> void:
	if index < 0 or index >= _gadgets.size():
		return
	_index = index
	_rebuild()
	confirm_selection()


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "GadgetWheelRoot"
	_root.set_anchors_preset(Control.PRESET_CENTER)
	_root.offset_left = -160
	_root.offset_top = -140
	_root.offset_right = 160
	_root.offset_bottom = 140
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "Gadget Wheel"
	vbox.add_child(_title)
	_list = VBoxContainer.new()
	vbox.add_child(_list)
	_hint = Label.new()
	_hint.text = preload("res://input/input_layer.gd").shortcut("gadget_wheel") + " close · Up/Down · Enter select · Click slot"
	vbox.add_child(_hint)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var sb := StyleBoxFlat.new()
	sb.bg_color = _palette.get_color(&"panel", &"Palette")
	sb.set_content_margin_all(12)
	(_root as PanelContainer).add_theme_stylebox_override("panel", sb)
	_title.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_hint.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))


func _rebuild() -> void:
	for c in _list.get_children():
		c.queue_free()
	for i in _gadgets.size():
		var g = _gadgets[i]
		var gid := str(g.get("id", g)) if typeof(g) == TYPE_DICTIONARY else str(g)
		var label := str(g.get("label", gid)) if typeof(g) == TYPE_DICTIONARY else gid
		var row := Button.new()
		row.text = ("> " if i == _index else "  ") + label
		row.pressed.connect(func(): select_at(i))
		if _palette:
			var token := &"accent" if i == _index else &"ink"
			row.add_theme_color_override("font_color", _palette.get_color(token, &"Palette"))
		_list.add_child(row)
