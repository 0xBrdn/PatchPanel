class_name AssistAclBuilder
extends PanelContainer

signal command_emitted(command: String)
signal closed

var _palette: Theme
var _ui_theme: Theme
var _name_edit: LineEdit
var _action_option: OptionButton
var _proto_option: OptionButton
var _src_edit: LineEdit
var _dst_edit: LineEdit
var _preview: Label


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


func open_builder() -> void:
	visible = true
	_refresh_preview()


func build_cli_commands() -> Array[String]:
	var acl_name := _name_edit.text.strip_edges()
	if acl_name.is_empty():
		acl_name = "ASSIST_ACL"
	var action := "permit"
	if _action_option.selected == 1:
		action = "deny"
	var proto := "ip"
	match _proto_option.selected:
		1:
			proto = "tcp"
		2:
			proto = "udp"
		3:
			proto = "icmp"
	var src := _src_edit.text.strip_edges()
	var dst := _dst_edit.text.strip_edges()
	if src.is_empty():
		src = "any"
	if dst.is_empty():
		dst = "any"
	return [
		"configure terminal",
		"ip access-list extended %s" % acl_name,
		"%s %s %s %s" % [action, proto, src, dst],
		"exit",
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
	vbox.add_theme_constant_override(&"separation", 6)

	var title := Label.new()
	title.name = "Title"
	title.text = "Assist · ACL Builder"
	vbox.add_child(title)

	_name_edit = LineEdit.new()
	_name_edit.name = "AclName"
	_name_edit.placeholder_text = "ACL name"
	_name_edit.text = "STAFF_OUT"
	_name_edit.text_changed.connect(func(_t: String) -> void: _refresh_preview())
	vbox.add_child(_name_edit)

	_action_option = OptionButton.new()
	_action_option.name = "Action"
	_action_option.add_item("permit", 0)
	_action_option.add_item("deny", 1)
	_action_option.item_selected.connect(func(_i: int) -> void: _refresh_preview())
	vbox.add_child(_action_option)

	_proto_option = OptionButton.new()
	_proto_option.name = "Proto"
	_proto_option.add_item("ip", 0)
	_proto_option.add_item("tcp", 1)
	_proto_option.add_item("udp", 2)
	_proto_option.add_item("icmp", 3)
	_proto_option.item_selected.connect(func(_i: int) -> void: _refresh_preview())
	vbox.add_child(_proto_option)

	_src_edit = LineEdit.new()
	_src_edit.name = "Src"
	_src_edit.placeholder_text = "source (any or A.B.C.D)"
	_src_edit.text = "any"
	_src_edit.text_changed.connect(func(_t: String) -> void: _refresh_preview())
	vbox.add_child(_src_edit)

	_dst_edit = LineEdit.new()
	_dst_edit.name = "Dst"
	_dst_edit.placeholder_text = "destination"
	_dst_edit.text = "any"
	_dst_edit.text_changed.connect(func(_t: String) -> void: _refresh_preview())
	vbox.add_child(_dst_edit)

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
	vbox.add_child(apply_btn)

	var back := Button.new()
	back.name = "Back"
	back.text = "Back"
	back.pressed.connect(func() -> void:
		handle_back()
	)
	vbox.add_child(back)

	if _ui_theme != null:
		_name_edit.theme = _ui_theme
		_action_option.theme = _ui_theme
		_proto_option.theme = _ui_theme
		_src_edit.theme = _ui_theme
		_dst_edit.theme = _ui_theme
		apply_btn.theme = _ui_theme
		back.theme = _ui_theme

	add_child(vbox)
	_apply_colors()
	_refresh_preview()


func _refresh_preview() -> void:
	if _preview == null:
		return
	_preview.text = "CLI:\n" + "\n".join(build_cli_commands())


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
	for path in ["Body/Title", "Body/Preview"]:
		var lbl: Label = get_node_or_null(path)
		if lbl != null:
			lbl.add_theme_color_override(&"font_color", text if path.ends_with("Title") else fog)
