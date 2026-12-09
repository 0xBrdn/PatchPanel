class_name AssistPortPanel
extends PanelContainer

signal command_emitted(command: String)
signal closed

var _palette: Theme
var _ui_theme: Theme
var _port_label: Label
var _vlan_option: OptionButton
var _preview: Label
var _port_id: String = "Gi0/1"
var _vlans: Array[int] = [1, 10, 20, 30, 40, 50]


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_build()
	visible = false


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_colors()


func open_for_port(port_id: String, vlans: Array[int] = []) -> void:
	_port_id = port_id
	if not vlans.is_empty():
		_vlans = vlans.duplicate()
	_port_label.text = "Port: %s" % _port_id
	_vlan_option.clear()
	for vlan: int in _vlans:
		_vlan_option.add_item("VLAN %d" % vlan, vlan)
	if _vlan_option.item_count > 0:
		_vlan_option.select(0)
	_refresh_preview()
	visible = true


func get_port_id() -> String:
	return _port_id


func get_selected_vlan() -> int:
	if _vlan_option.item_count == 0:
		return 1
	return int(_vlan_option.get_item_id(_vlan_option.selected))


func build_cli_commands() -> Array[String]:
	var vlan := get_selected_vlan()
	return [
		"configure terminal",
		"interface %s" % _port_id,
		"switchport mode access",
		"switchport access vlan %d" % vlan,
		"no shutdown",
		"end",
	]


func apply_to_terminal() -> Array[String]:
	var cmds := build_cli_commands()
	for cmd: String in cmds:
		command_emitted.emit(cmd)
	return cmds


func handle_back() -> bool:
	if not visible:
		return false
	visible = false
	closed.emit()
	return true


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.add_theme_constant_override(&"separation", 8)

	var title := Label.new()
	title.name = "Title"
	title.text = "Assist · Port"
	vbox.add_child(title)

	_port_label = Label.new()
	_port_label.name = "Port"
	_port_label.text = "Port: —"
	vbox.add_child(_port_label)

	var vlan_lbl := Label.new()
	vlan_lbl.name = "VlanLabel"
	vlan_lbl.text = "Access VLAN"
	vbox.add_child(vlan_lbl)

	_vlan_option = OptionButton.new()
	_vlan_option.name = "VlanDropdown"
	_vlan_option.item_selected.connect(func(_i: int) -> void:
		_refresh_preview()
	)
	if _ui_theme != null:
		_vlan_option.theme = _ui_theme
	vbox.add_child(_vlan_option)

	_preview = Label.new()
	_preview.name = "Preview"
	_preview.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_preview)

	var apply_btn := Button.new()
	apply_btn.name = "Apply"
	apply_btn.text = "Write to terminal"
	apply_btn.pressed.connect(func() -> void:
		apply_to_terminal()
	)
	if _ui_theme != null:
		apply_btn.theme = _ui_theme
	vbox.add_child(apply_btn)

	var back := Button.new()
	back.name = "Back"
	back.text = "Back"
	back.pressed.connect(func() -> void:
		handle_back()
	)
	if _ui_theme != null:
		back.theme = _ui_theme
	vbox.add_child(back)

	add_child(vbox)
	_apply_colors()


func _refresh_preview() -> void:
	var cmds := build_cli_commands()
	_preview.text = "CLI:\n" + "\n".join(cmds)


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(12)
	add_theme_stylebox_override(&"panel", box)
	var text := _palette.get_color(&"text", &"Palette")
	var fog := _palette.get_color(&"fog", &"Palette")
	for path in ["Body/Title", "Body/Port", "Body/VlanLabel", "Body/Preview"]:
		var lbl: Label = get_node_or_null(path)
		if lbl != null:
			lbl.add_theme_color_override(&"font_color", text if path.ends_with("Title") else fog)
