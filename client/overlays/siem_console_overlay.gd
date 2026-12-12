class_name SiemConsoleOverlay
extends CanvasLayer

signal jump_to_source(source_id: String)
signal closed
signal isolate_requested(host: String)

var _palette: Theme
var _visible_ui: bool = false
var _events: Array = []
var _filter: String = "all"
var _root: Control
var _list: VBoxContainer
var _filter_label: Label
var _title: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 41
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


func set_filter(severity: String) -> void:
	_filter = severity
	_rebuild()


func get_filter() -> String:
	return _filter


func cycle_filter() -> void:
	var order := ["all", "ok", "warn", "alarm"]
	var idx := order.find(_filter)
	_filter = order[(idx + 1) % order.size()]
	_rebuild()


func push_event(event: Dictionary) -> void:
	_events.push_front(event)
	if _events.size() > 200:
		_events.resize(200)
	_rebuild()


func set_events(events: Array) -> void:
	_events = events.duplicate()
	_rebuild()


func filtered_events() -> Array:
	if _filter == "all":
		return _events
	var out: Array = []
	for e in _events:
		if str(e.get("severity", "")) == _filter:
			out.append(e)
	return out


func activate_selected(index: int = 0) -> void:
	var rows := filtered_events()
	if index < 0 or index >= rows.size():
		return
	var src := str(rows[index].get("source_id", rows[index].get("source", "")))
	if src != "":
		jump_to_source.emit(src)


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "SiemRoot"
	_root.set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	_root.offset_left = -420
	_root.offset_top = 88
	_root.offset_right = -24
	_root.offset_bottom = -112
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "SIEM Console"
	vbox.add_child(_title)
	_filter_label = Label.new()
	_filter_label.text = "filter: all"
	vbox.add_child(_filter_label)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_list = VBoxContainer.new()
	scroll.add_child(_list)
	var hint := Label.new()
	hint.name = "Hint"
	hint.text = preload("res://input/input_layer.gd").shortcut("siem") + " close · Tab cycle severity · Enter jump to source"
	vbox.add_child(hint)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var sb := StyleBoxFlat.new()
	sb.bg_color = _palette.get_color(&"panel", &"Palette")
	sb.set_content_margin_all(10)
	(_root as PanelContainer).add_theme_stylebox_override("panel", sb)
	_title.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_filter_label.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))


func _rebuild() -> void:
	for c in _list.get_children():
		c.queue_free()
	_filter_label.text = "filter: %s" % _filter
	var endpoints := {}
	var rows := filtered_events()
	if rows.is_empty():
		var empty := Label.new()
		empty.text = "No matching alerts"
		_list.add_child(empty)
	for e in rows:
		var row := Label.new()
		var sev := str(e.get("severity", "info"))
		row.text = "[%s] %s" % [sev, str(e.get("message", e.get("rule", "")))]
		if _palette:
			var token := &"ink"
			if sev == "ok":
				token = &"ok"
			elif sev == "warn":
				token = &"warn"
			elif sev == "alarm":
				token = &"alarm"
			row.add_theme_color_override("font_color", _palette.get_color(token, &"Palette"))
		_list.add_child(row)
		var host := str(e.get("source_id", ""))
		if e.get("source") == "edr" and not endpoints.has(host):
			endpoints[host] = true
			var isolate := Button.new()
			isolate.disabled = e.get("isolated", false)
			isolate.text = ("Isolated    /    " if isolate.disabled else "Isolate    /    ") + host
			isolate.pressed.connect(func() -> void: isolate_requested.emit(host))
			_list.add_child(isolate)
