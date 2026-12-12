class_name InventoryOverlay
extends CanvasLayer

signal item_used(item_id: String)
signal closed

var _palette: Theme
var _visible_ui: bool = false
var _items: Array = []
var _index: int = 0
var _root: Control
var _title: Label
var _list: VBoxContainer
var _hint: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 44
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


func set_items(items: Array) -> void:
	_items = items.duplicate()
	if _index >= _items.size():
		_index = 0
	_rebuild()


func get_selected_id() -> String:
	if _items.is_empty():
		return ""
	var it = _items[_index]
	if typeof(it) == TYPE_DICTIONARY:
		return str(it.get("id", ""))
	return str(it)


func move_selection(delta: int) -> void:
	if _items.is_empty():
		return
	_index = (_index + delta) % _items.size()
	if _index < 0:
		_index += _items.size()
	_rebuild()


func quick_use() -> void:
	var iid := get_selected_id()
	if iid != "":
		item_used.emit(iid)


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "InventoryRoot"
	_root.set_anchors_preset(Control.PRESET_CENTER)
	_root.offset_left = -200
	_root.offset_top = -240
	_root.offset_right = 200
	_root.offset_bottom = 240
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "Inventory"
	vbox.add_child(_title)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_list = VBoxContainer.new()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_list)
	_hint = Label.new()
	_hint.text = preload("res://input/input_layer.gd").shortcut("inventory") + " close · Up/Down · Enter quick-use"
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
	for i in _items.size():
		var it = _items[i]
		var iid := str(it.get("id", it)) if typeof(it) == TYPE_DICTIONARY else str(it)
		var label := str(it.get("label", iid)) if typeof(it) == TYPE_DICTIONARY else iid
		var dur := ""
		if typeof(it) == TYPE_DICTIONARY and it.has("durability"):
			dur = " (%d%%)" % int(it.get("durability"))
		var row := Button.new()
		row.alignment = HORIZONTAL_ALIGNMENT_LEFT
		row.pressed.connect(func() -> void:
			_index = i
			quick_use()
		)
		row.text = ("> " if i == _index else "  ") + label + dur
		if _palette:
			var token := &"accent" if i == _index else &"ink"
			row.add_theme_color_override("font_color", _palette.get_color(token, &"Palette"))
		_list.add_child(row)
