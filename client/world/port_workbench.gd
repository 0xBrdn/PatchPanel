extends PanelContainer
## Contextual view of the physical ports at one fixture. Buttons request one
## cable endpoint at a time; the next snapshot supplies the confirmed state.

signal patch_requested(action: Dictionary)
signal lead_selected(id: String)
signal close_requested
signal port_hovered(id: String)

var rack_panel: RackPortPanel
var _pending := {}
var target := ""
var selected_lead := ""
var _store
var _title := Label.new()
var _leads := OptionButton.new()
var _ports := VBoxContainer.new()
var _scroll := ScrollContainer.new()


func _init() -> void:
	var body := VBoxContainer.new()
	body.add_theme_constant_override("separation", 10)
	add_child(body)
	_title.add_theme_font_size_override("font_size",19)
	body.add_child(_title)
	body.add_child(_leads)
	_leads.item_selected.connect(func(i: int) -> void:
		selected_lead = str(_leads.get_item_metadata(i))
		lead_selected.emit(selected_lead)
		refresh()
	)
	_scroll.follow_focus = true
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_ports.add_theme_constant_override("separation",7)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_ports.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(_scroll)
	_scroll.add_child(_ports)
	var close := Button.new()
	close.text = "Back to floor   ·   Esc"
	close.pressed.connect(func() -> void: close_requested.emit())
	body.add_child(close)
	hide()


func open_at(id: String, store, lead: String) -> void:
	target = id
	_store = store
	selected_lead = lead
	show()
	refresh()


func refresh() -> void:
	# A drag changes two endpoints. Wait for the first confirmed change before sending the second.
	if not _pending.is_empty():
		var from: Dictionary = _store.get_fields("port", _pending.from)
		if from.get("cable_id") == _pending.expected:
			var action: Dictionary = _pending.action
			_pending.clear()
			patch_requested.emit(action)
	if not visible or _store == null:
		return
	_title.text = "PATCH PORTS      /      Alt + number"
	var palette: Theme = get_node("/root/Palette").theme
	_title.add_theme_color_override("font_color",palette.get_color("blue_team","Palette"))
	_leads.clear()
	var choices: Array[String] = []
	for cable: Dictionary in _store.entities_of_kind("cable"):
		if cable.fields.get("endpoints", []).size() < 2:
			choices.append(str(cable.id))
	if not selected_lead in choices:
		selected_lead = choices[0] if not choices.is_empty() else ""
	for id: String in choices:
		_leads.add_item("Lead   /   " + id)
		_leads.set_item_metadata(_leads.item_count - 1, id)
	_leads.disabled = choices.is_empty()
	if choices.is_empty():
		_leads.add_item("All leads connected")
	else:
		_leads.select(choices.find(selected_lead))
	for child in _ports.get_children():
		_ports.remove_child(child)
		child.queue_free()
	var rack: Variant = _store.get_fields("device", target).get("rack_id")
	for item: Dictionary in _store.entities_of_kind("port"):
		var f: Dictionary = item.fields
		if f.owner_id != target and not (rack != null and rack == f.get("rack_id")):
			continue
		var inserted: String = str(f.cable_id) if f.get("cable_id") != null else ""
		var button := Button.new()
		var port_name := str(item.id)
		if f.get("wall_jack_id") != null:
			port_name += " → " + str(f.wall_jack_id)
		button.text = "%d    %s    ·    %s" % [_ports.get_child_count()+1, port_name, "Plug lead" if inserted.is_empty() else "Unplug " + inserted]
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		var up := bool(f.get("link_up", false))
		var status := "FREE" if inserted.is_empty() else ("LINK" if up else "PATCHED")
		if up and f.get("speed_mbps"):
			status = "%d Mb/s" % int(f.speed_mbps)
		button.tooltip_text = button.text + "   /   " + status
		button.text = "  " + button.text + "    ·    " + status
		if not inserted.is_empty():
			button.add_theme_color_override("font_color",palette.get_color("ok" if up else "blue_team","Palette"))
		button.disabled = inserted.is_empty() and selected_lead.is_empty()
		var action := {"type": "plug" if inserted.is_empty() else "unplug",
			"cable_id": selected_lead if inserted.is_empty() else inserted,
			"port": {"owner_id": f.owner_id, "port_id": f.get("port_id")}}
		if rack_panel:
			var vlan := int(f.vlan) if f.get("vlan") is float or f.get("vlan") is int else 0
			rack_panel.register_port(item.id, port_name, vlan, "up" if f.get("link_up", false) else "down")
			button.set_drag_forwarding(_drag.bind(item.id, action, button), _can_drop.bind(item.id), _drop.bind(item.id))
		var port_id := str(item.id)
		button.mouse_entered.connect(func() -> void: port_hovered.emit(port_id))
		button.mouse_exited.connect(func() -> void: port_hovered.emit(""))
		button.focus_entered.connect(func() -> void: port_hovered.emit(port_id))
		button.focus_exited.connect(func() -> void: port_hovered.emit(""))
		button.pressed.connect(func() -> void:
			if not _pending.is_empty():
				return
			button.disabled = true
			patch_requested.emit(action)
		)
		_ports.add_child(button)
	_scroll.custom_minimum_size.y = clampf(_ports.get_combined_minimum_size().y, 52.0, 192.0)


func use_port(index: int) -> void:
	if index < 0 or index >= _ports.get_child_count():
		return
	var button := _ports.get_child(index) as Button
	if not button.disabled:
		button.pressed.emit()


func cancel_patch() -> void:
	_pending.clear()
	if rack_panel:
		rack_panel.cancel_drag()


func _drag(_pos: Vector2, id: String, action: Dictionary, button: Button) -> Variant:
	if not _pending.is_empty() or button.disabled:
		return null
	if action.type == "plug" and not _store.get_fields("cable", action.cable_id).get("endpoints", []).is_empty():
		return null
	if not rack_panel.begin_drag(id, action.cable_id):
		return null
	var preview := Label.new()
	preview.text = "↔  " + str(action.cable_id)
	button.set_drag_preview(preview)
	return action


func _can_drop(_pos: Vector2, data: Variant, id: String) -> bool:
	return data is Dictionary and not rack_panel.dragging_from.is_empty() and id != rack_panel.dragging_from \
		and data.get("cable_id") == rack_panel.dragging_cable_id and _store.get_fields("port", id).get("cable_id") == null


func _drop(pos: Vector2, data: Variant, id: String) -> void:
	if not _can_drop(pos, data, id):
		return
	var source := rack_panel.dragging_from
	var command := rack_panel.complete_drag(id)
	if not command.is_empty():
		_pending = {"from":source, "expected":null if data.type == "unplug" else data.cable_id, "action":command.action}
		patch_requested.emit(data)


func _notification(what: int) -> void:
	if what == NOTIFICATION_DRAG_END and rack_panel:
		rack_panel.cancel_drag()
