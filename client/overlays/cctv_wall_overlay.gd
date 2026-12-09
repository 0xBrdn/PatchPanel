class_name CctvWallOverlay
extends CanvasLayer

signal camera_selected(camera_id: String)
signal closed

var _palette: Theme
var _visible_ui: bool = false
var _cameras: Array = []
var _active_index: int = 0
var _feeds: Dictionary = {}
var _status: Dictionary = {}
var _root: Control
var _title: Label
var _grid: GridContainer
var _badge: Label
var _hint: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 40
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


func set_cameras(cameras: Array) -> void:
	_cameras = cameras.duplicate()
	if _active_index >= _cameras.size():
		_active_index = 0
	_rebuild_grid()


func set_feed(camera_id: String, snapshot: ImageTexture) -> void:
	_feeds[camera_id] = snapshot
	_rebuild_grid()


func set_status(camera_id: String, status: String) -> void:
	_status[camera_id] = status
	_rebuild_grid()


func get_active_camera_id() -> String:
	if _cameras.is_empty():
		return ""
	var cam = _cameras[_active_index]
	if typeof(cam) == TYPE_DICTIONARY:
		return str(cam.get("id", ""))
	return str(cam)


func next_camera() -> void:
	if _cameras.is_empty():
		return
	_active_index = (_active_index + 1) % _cameras.size()
	camera_selected.emit(get_active_camera_id())
	_rebuild_grid()


func prev_camera() -> void:
	if _cameras.is_empty():
		return
	_active_index = (_active_index - 1 + _cameras.size()) % _cameras.size()
	camera_selected.emit(get_active_camera_id())
	_rebuild_grid()


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "CctvRoot"
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.offset_left = 48
	_root.offset_top = 48
	_root.offset_right = -48
	_root.offset_bottom = -48
	add_child(_root)

	var vbox := VBoxContainer.new()
	_root.add_child(vbox)

	_title = Label.new()
	_title.text = "CCTV Wall"
	vbox.add_child(_title)

	_badge = Label.new()
	_badge.text = "no feed"
	vbox.add_child(_badge)

	_grid = GridContainer.new()
	_grid.columns = 2
	_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(_grid)

	_hint = Label.new()
	_hint.text = "V close · Left/Right switch camera"
	vbox.add_child(_hint)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var panel_c: Color = _palette.get_color(&"panel", &"Palette")
	var ink_c: Color = _palette.get_color(&"ink", &"Palette")
	var mute_c: Color = _palette.get_color(&"mute", &"Palette")
	if _root is PanelContainer:
		var sb := StyleBoxFlat.new()
		sb.bg_color = panel_c
		sb.set_content_margin_all(12)
		(_root as PanelContainer).add_theme_stylebox_override("panel", sb)
	_title.add_theme_color_override("font_color", ink_c)
	_badge.add_theme_color_override("font_color", mute_c)
	_hint.add_theme_color_override("font_color", mute_c)


func _rebuild_grid() -> void:
	for child in _grid.get_children():
		child.queue_free()
	if _cameras.is_empty():
		_badge.text = "no cameras"
		return
	var active_id := get_active_camera_id()
	var st := str(_status.get(active_id, "unknown"))
	_badge.text = "%s · %s" % [active_id, st]
	for i in _cameras.size():
		var cam = _cameras[i]
		var cid := str(cam.get("id", cam)) if typeof(cam) == TYPE_DICTIONARY else str(cam)
		var cell := PanelContainer.new()
		var sb := StyleBoxFlat.new()
		if _palette:
			var token := &"accent" if cid == active_id else &"line"
			sb.bg_color = _palette.get_color(token, &"Palette")
			sb.bg_color.a = 0.25 if cid == active_id else 0.12
		sb.set_content_margin_all(6)
		cell.add_theme_stylebox_override("panel", sb)
		var box := VBoxContainer.new()
		cell.add_child(box)
		var name_l := Label.new()
		name_l.text = cid
		if _palette:
			name_l.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
		box.add_child(name_l)
		var status_l := Label.new()
		var feed_st := str(_status.get(cid, "idle"))
		status_l.text = feed_st
		if _palette:
			var st_token := &"ok"
			if feed_st in ["lost", "alarm", "tamper"]:
				st_token = &"alarm"
			elif feed_st in ["degraded", "warn"]:
				st_token = &"warn"
			status_l.add_theme_color_override("font_color", _palette.get_color(st_token, &"Palette"))
		box.add_child(status_l)
		if _feeds.has(cid):
			var tex := TextureRect.new()
			tex.texture = _feeds[cid]
			tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			tex.custom_minimum_size = Vector2(160, 90)
			box.add_child(tex)
		_grid.add_child(cell)
