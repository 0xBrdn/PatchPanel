class_name PacketInspectorOverlay
extends CanvasLayer

signal follow_stream(stream_id: String)
signal closed

var _palette: Theme
var _visible_ui: bool = false
var _packets: Array = []
var _protocol_filter: String = "any"
var _vlan_filter: int = -1
var _follow_id: String = ""
var _root: Control
var _title: Label
var _filters: Label
var _list: VBoxContainer
var _follow_view: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 42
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


func set_protocol_filter(protocol: String) -> void:
	_protocol_filter = protocol
	_rebuild()


func set_vlan_filter(vlan_id: int) -> void:
	_vlan_filter = vlan_id
	_rebuild()


func get_protocol_filter() -> String:
	return _protocol_filter


func get_vlan_filter() -> int:
	return _vlan_filter


func cycle_protocol_filter() -> void:
	var order := ["any", "TCP", "UDP", "ARP", "DHCP", "DNS", "ICMP", "EAPOL"]
	var idx := order.find(_protocol_filter)
	_protocol_filter = order[(max(idx, 0) + 1) % order.size()]
	_rebuild()


func push_packet(packet: Dictionary) -> void:
	_packets.push_front(packet)
	if _packets.size() > 300:
		_packets.resize(300)
	_rebuild()


func set_packets(packets: Array) -> void:
	_packets = packets.duplicate()
	_rebuild()


func filtered_packets() -> Array:
	var out: Array = []
	for p in _packets:
		if _protocol_filter != "any" and _protocol_filter not in p.get("layers",[p.get("protocol","")]):
			continue
		if _vlan_filter >= 0 and int(p.get("vlan", -1)) != _vlan_filter:
			continue
		if _follow_id != "" and str(p.get("stream_id", "")) != _follow_id:
			continue
		out.append(p)
	return out


func start_follow(stream_id: String) -> void:
	_follow_id = stream_id
	follow_stream.emit(stream_id)
	_rebuild()


func clear_follow() -> void:
	_follow_id = ""
	_rebuild()


func is_following() -> bool:
	return _follow_id != ""


func get_follow_id() -> String:
	return _follow_id


func follow_selected(index: int = 0) -> void:
	var rows := filtered_packets()
	if index < 0 or index >= rows.size():
		return
	var sid := str(rows[index].get("stream_id", ""))
	if sid != "":
		start_follow(sid)


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "PacketInspectorRoot"
	_root.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	_root.offset_left = 24
	_root.offset_top = 88
	_root.offset_right = 627
	_root.offset_bottom = -112
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "Packet Inspector"
	vbox.add_child(_title)
	_filters = Label.new()
	_filters.text = "protocol: any · vlan: any"
	vbox.add_child(_filters)
	_follow_view = Label.new()
	_follow_view.text = "Follow stream: off"
	vbox.add_child(_follow_view)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation",14)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_list)
	var hint := Label.new()
	hint.text = preload("res://input/input_layer.gd").shortcut("packets") + " close · Tab protocol · Enter follow stream"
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
	_filters.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))
	_follow_view.add_theme_color_override("font_color", _palette.get_color(&"info", &"Palette") if _palette.has_color(&"info", &"Palette") else _palette.get_color(&"accent", &"Palette"))


func _rebuild() -> void:
	for c in _list.get_children():
		c.queue_free()
	var vlan_txt := "any" if _vlan_filter < 0 else str(_vlan_filter)
	_filters.text = "protocol: %s · vlan: %s" % [_protocol_filter, vlan_txt]
	_follow_view.text = "Follow stream: %s" % ("off" if _follow_id == "" else _follow_id)
	var rows := filtered_packets()
	if rows.is_empty():
		var empty := Label.new()
		empty.text = "No matching frames"
		_list.add_child(empty)
	for p in rows:
		var row := Label.new()
		row.text = "%s vlan=%s %s -> %s" % [
			str(p.get("protocol", "?")),
			str(p.get("vlan", "-")),
			str(p.get("src", "")),
			str(p.get("dst", "")),
		]
		if p.has("summary"):
			row.text += "\n%s    /    %s" % [p.get("stream_id", ""), p.summary]
			var labels := PackedStringArray()
			for lead: Dictionary in p.get("path",[]):
				labels.append(str(lead.id))
			if not labels.is_empty():
				row.text += "\nCabling    /    " + "   ·   ".join(labels)
			row.custom_minimum_size.x = 365
			row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if _palette:
			row.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
		_list.add_child(row)
