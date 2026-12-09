class_name TerminalWindow
extends PanelContainer

signal command_submitted(command: Dictionary)
signal closed
signal completion_requested(prefix: String)
signal help_requested(token: String)
signal why_toggled(error_key: String, visible: bool)

const MAX_SCROLLBACK := 500
const KEYWORDS: Array[String] = [
	"show", "configure", "interface", "vlan", "trunk", "access",
	"ip", "address", "shutdown", "no", "exit", "end", "write",
	"enable", "disable", "password", "hostname", "banner",
]

var device_id: String = ""
var prompt_text: String = "> "
var next_seq: int = 0
var history: Array[String] = []
var history_index: int = -1
var lines: Array[String] = []
var search_query: String = ""
var bridge_client: Node = null
var _palette: Theme = null
var _ui_theme: Theme = null
var _output: RichTextLabel
var _scanlines: Control
var _input_line: LineEdit
var _ghost_label: Label
var _diagram: RichTextLabel
var _why_panel: PanelContainer
var _why_label: Label
var _draft: String = ""
var _ghost_text: String = ""
var _ports: Array[Dictionary] = []
var _topology_nodes: Array[Dictionary] = []
var _explanations: Dictionary = {}
var _why_visible_key: String = ""
var _completion_candidates: Array[String] = []


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_STOP
	if _ui_theme != null:
		theme = _ui_theme
	_build_skin()
	visible = false


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_frame_style()
	_apply_text_colors()
	_rebuild_output()
	_rebuild_diagram()


func open_device(target_device_id: String, initial_prompt: String = "> ") -> void:
	device_id = target_device_id
	prompt_text = initial_prompt
	lines.clear()
	search_query = ""
	history_index = -1
	_draft = ""
	_ghost_text = ""
	_completion_candidates.clear()
	_update_ghost_label()
	visible = true
	_rebuild_output()
	_rebuild_diagram()
	if _input_line != null:
		_input_line.text = ""
		_input_line.grab_focus()


func submit_line(text: String) -> Dictionary:
	if device_id.is_empty():
		return {}
	var cleaned := sanitize_paste(text)
	if cleaned.is_empty() and not _ghost_text.is_empty():
		cleaned = sanitize_paste(_ghost_text)
	if not cleaned.is_empty():
		history.append(cleaned)
	history_index = -1
	_draft = ""
	_ghost_text = ""
	_update_ghost_label()
	_completion_candidates.clear()
	var display := "%s%s" % [prompt_text, cleaned]
	_append_line(display)
	var command := {
		"type": "command",
		"schema_version": 1,
		"seq": next_seq,
		"action": {
			"type": "terminal_input",
			"device_id": device_id,
			"text": cleaned,
		},
	}
	next_seq += 1
	command_submitted.emit(command)
	if bridge_client != null and bridge_client.has_method("send_message"):
		bridge_client.call("send_message", command)
	if _input_line != null:
		_input_line.text = ""
	return command


func on_terminal_output(out_device_id: String, output: String, prompt: String, is_closed: bool) -> void:
	if out_device_id != device_id:
		return
	if not output.is_empty():
		_append_line(output)
	prompt_text = prompt
	if is_closed:
		visible = false
		closed.emit()
	else:
		_rebuild_output()


func set_search(query: String) -> void:
	search_query = query
	_rebuild_output()


func clear_search() -> void:
	search_query = ""
	_rebuild_output()


func history_up() -> String:
	if history.is_empty():
		return _input_line.text if _input_line != null else ""
	if history_index < 0:
		_draft = _input_line.text if _input_line != null else ""
		history_index = history.size() - 1
	elif history_index > 0:
		history_index -= 1
	var text := history[history_index]
	if _input_line != null:
		_input_line.text = text
		_input_line.caret_column = text.length()
	return text


func history_down() -> String:
	if history.is_empty() or history_index < 0:
		return _input_line.text if _input_line != null else ""
	if history_index < history.size() - 1:
		history_index += 1
		var text := history[history_index]
		if _input_line != null:
			_input_line.text = text
			_input_line.caret_column = text.length()
		return text
	history_index = -1
	if _input_line != null:
		_input_line.text = _draft
		_input_line.caret_column = _draft.length()
	return _draft


static func sanitize_paste(raw: String) -> String:
	var out := ""
	for i in raw.length():
		var ch := raw.unicode_at(i)
		if ch == 9:
			out += " "
		elif ch >= 32 and ch != 127:
			out += String.chr(ch)
	return out.strip_edges()


func scrollback_count() -> int:
	return lines.size()


func get_visible_lines() -> Array[String]:
	if search_query.is_empty():
		return lines.duplicate()
	var filtered: Array[String] = []
	var q := search_query.to_lower()
	for line: String in lines:
		if line.to_lower().contains(q):
			filtered.append(line)
	return filtered


func format_output_line(raw: String) -> String:
	var escaped := _escape_bbcode(raw)
	if raw.begins_with(prompt_text) or _looks_like_prompt_line(raw):
		return "[color=%s]%s[/color]" % [_hex_token(&"blue_team"), escaped]
	var lower := raw.to_lower()
	if lower.begins_with("%") or lower.contains("error") or lower.contains("invalid") or lower.contains("denied"):
		var colored := "[color=%s]%s[/color]" % [_hex_token(&"alarm"), escaped]
		var key := _error_key_for(raw)
		if not key.is_empty():
			colored += " [url=why:%s][color=%s]Why?[/color][/url]" % [key, _hex_token(&"fog")]
		return colored
	if lower.contains("success") or lower.contains(" ok") or (lower.contains("up") and lower.contains("line protocol")):
		return "[color=%s]%s[/color]" % [_hex_token(&"ok"), escaped]
	return _colorize_keywords(escaped)


func is_bbcode_enabled() -> bool:
	return _output != null and _output.bbcode_enabled


func is_text_crisp() -> bool:
	return _output != null and not _output.fit_content


func has_scanlines() -> bool:
	return _scanlines != null and is_instance_valid(_scanlines)


func has_split_view() -> bool:
	return _diagram != null and is_instance_valid(_diagram)


func set_ports(ports: Array[Dictionary]) -> void:
	_ports = ports.duplicate(true)
	_rebuild_diagram()


func set_topology(nodes: Array[Dictionary]) -> void:
	_topology_nodes = nodes.duplicate(true)
	_rebuild_diagram()


func get_diagram_text() -> String:
	if _diagram == null:
		return ""
	return _diagram.get_parsed_text()


func port_count() -> int:
	return _ports.size()


func topology_count() -> int:
	return _topology_nodes.size()


func set_ghost_suggestion(text: String) -> void:
	_ghost_text = text.strip_edges()
	_update_ghost_label()


func clear_ghost_suggestion() -> void:
	_ghost_text = ""
	_update_ghost_label()


func get_ghost_text() -> String:
	return _ghost_text


func accept_ghost_suggestion() -> String:
	if _ghost_text.is_empty():
		return ""
	var accepted := _ghost_text
	if _input_line != null:
		_input_line.text = accepted
		_input_line.caret_column = accepted.length()
	_ghost_text = ""
	_update_ghost_label()
	return accepted


func load_explanations(data: Dictionary) -> void:
	_explanations = data.duplicate(true)


func load_explanations_from_yaml(path: String) -> bool:
	if not FileAccess.file_exists(path):
		_explanations.clear()
		return false
	var raw := FileAccess.get_file_as_string(path)
	if raw.is_empty():
		_explanations.clear()
		return false
	var parser := JSON.new()
	if parser.parse(raw) != OK:
		_explanations.clear()
		return false
	if typeof(parser.data) != TYPE_DICTIONARY:
		_explanations.clear()
		return false
	_explanations = parser.data
	return true


func explanation_for(error_key: String) -> String:
	if _explanations.has(error_key):
		return str(_explanations[error_key])
	if _explanations.has("default"):
		return str(_explanations["default"])
	return "No explanation available for this message."


func show_why(error_key: String) -> void:
	_why_visible_key = error_key
	if _why_panel != null:
		_why_panel.visible = true
	if _why_label != null:
		_why_label.text = explanation_for(error_key)
	why_toggled.emit(error_key, true)


func hide_why() -> void:
	var key := _why_visible_key
	_why_visible_key = ""
	if _why_panel != null:
		_why_panel.visible = false
	if _why_label != null:
		_why_label.text = ""
	if not key.is_empty():
		why_toggled.emit(key, false)


func is_why_visible() -> bool:
	return _why_panel != null and _why_panel.visible


func set_completion_candidates(candidates: Array[String]) -> void:
	_completion_candidates = candidates.duplicate()
	if _completion_candidates.size() == 1:
		_apply_completion(_completion_candidates[0])
	elif _completion_candidates.size() > 1:
		_append_line("-- completions: " + ", ".join(_completion_candidates))


func get_completion_candidates() -> Array[String]:
	return _completion_candidates.duplicate()


func request_tab_completion() -> void:
	var prefix := ""
	if _input_line != null:
		prefix = _input_line.text
	completion_requested.emit(prefix)
	if bridge_client != null and bridge_client.has_method("send_message"):
		var command := {
			"type": "command",
			"schema_version": 1,
			"seq": next_seq,
			"action": {
				"type": "terminal_complete",
				"device_id": device_id,
				"prefix": prefix,
			},
		}
		next_seq += 1
		bridge_client.call("send_message", command)


func request_help(token: String = "") -> void:
	var q := token
	if q.is_empty() and _input_line != null:
		q = _input_line.text.strip_edges()
	if q.is_empty():
		q = "?"
	help_requested.emit(q)
	if bridge_client != null and bridge_client.has_method("send_message"):
		var command := {
			"type": "command",
			"schema_version": 1,
			"seq": next_seq,
			"action": {
				"type": "terminal_help",
				"device_id": device_id,
				"token": q,
			},
		}
		next_seq += 1
		bridge_client.call("send_message", command)


func on_help_response(lines_in: Array) -> void:
	for entry in lines_in:
		_append_line(str(entry))


func on_completion_response(candidates: Array) -> void:
	var typed: Array[String] = []
	for c in candidates:
		typed.append(str(c))
	set_completion_candidates(typed)


func _build_skin() -> void:
	_apply_frame_style()

	var root_box := VBoxContainer.new()
	root_box.name = "Body"
	root_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root_box.add_theme_constant_override(&"separation", 4)

	var split := HSplitContainer.new()
	split.name = "Split"
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.split_offset = 420

	var left := Control.new()
	left.name = "ScreenFrame"
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	left.clip_contents = true

	_output = RichTextLabel.new()
	_output.name = "Output"
	_output.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_output.bbcode_enabled = true
	_output.scroll_following = true
	_output.fit_content = false
	_output.selection_enabled = true
	_output.mouse_filter = Control.MOUSE_FILTER_STOP
	_output.meta_clicked.connect(_on_meta_clicked)
	left.add_child(_output)

	_scanlines = _ScanlineOverlay.new()
	_scanlines.name = "Scanlines"
	_scanlines.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_scanlines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _palette != null:
		(_scanlines as _ScanlineOverlay).set_line_color(_palette.get_color(&"fog", &"Palette"))
	left.add_child(_scanlines)

	split.add_child(left)

	_diagram = RichTextLabel.new()
	_diagram.name = "Diagram"
	_diagram.bbcode_enabled = true
	_diagram.fit_content = false
	_diagram.scroll_active = true
	_diagram.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_diagram.custom_minimum_size = Vector2(180.0, 0.0)
	split.add_child(_diagram)

	root_box.add_child(split)

	_why_panel = PanelContainer.new()
	_why_panel.name = "WhyPanel"
	_why_panel.visible = false
	_why_label = Label.new()
	_why_label.name = "WhyText"
	_why_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_why_panel.add_child(_why_label)
	root_box.add_child(_why_panel)

	var input_row := HBoxContainer.new()
	input_row.name = "InputRow"
	input_row.add_theme_constant_override(&"separation", 6)

	_input_line = LineEdit.new()
	_input_line.name = "Input"
	_input_line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_input_line.placeholder_text = ""
	_input_line.caret_blink = true
	if _ui_theme != null:
		_input_line.theme = _ui_theme
	_input_line.text_submitted.connect(func(t: String) -> void:
		if t.is_empty() and not _ghost_text.is_empty():
			accept_ghost_suggestion()
			submit_line(_input_line.text)
		else:
			submit_line(t)
	)
	_input_line.gui_input.connect(_on_input_gui)
	_input_line.text_changed.connect(func(_t: String) -> void:
		if not _ghost_text.is_empty() and not _input_line.text.is_empty():
			clear_ghost_suggestion()
	)
	input_row.add_child(_input_line)

	_ghost_label = Label.new()
	_ghost_label.name = "Ghost"
	_ghost_label.text = ""
	_ghost_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	input_row.add_child(_ghost_label)

	root_box.add_child(input_row)
	add_child(root_box)
	_apply_text_colors()
	_rebuild_diagram()


func _apply_frame_style() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"void", &"Palette")
	box.border_color = _palette.get_color(&"blue_team", &"Palette")
	box.set_border_width_all(2)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(8)
	box.shadow_color = _palette.get_color(&"blue_team", &"Palette")
	box.shadow_color.a = 0.35
	box.shadow_size = 6
	add_theme_stylebox_override(&"panel", box)
	if _scanlines is _ScanlineOverlay and _palette != null:
		(_scanlines as _ScanlineOverlay).set_line_color(_palette.get_color(&"fog", &"Palette"))
	if _why_panel != null:
		var why_box := StyleBoxFlat.new()
		why_box.bg_color = _palette.get_color(&"ink", &"Palette")
		why_box.border_color = _palette.get_color(&"warn", &"Palette")
		why_box.set_border_width_all(1)
		why_box.set_corner_radius_all(4)
		why_box.set_content_margin_all(8)
		_why_panel.add_theme_stylebox_override(&"panel", why_box)


func _apply_text_colors() -> void:
	if _palette == null:
		return
	if _output != null:
		_output.add_theme_color_override(&"default_color", _palette.get_color(&"text", &"Palette"))
	if _diagram != null:
		_diagram.add_theme_color_override(&"default_color", _palette.get_color(&"text", &"Palette"))
	if _input_line != null:
		_input_line.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
		_input_line.add_theme_color_override(&"caret_color", _palette.get_color(&"blue_team", &"Palette"))
	if _ghost_label != null:
		_ghost_label.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
	if _why_label != null:
		_why_label.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))


func _append_line(text: String) -> void:
	lines.append(text)
	while lines.size() > MAX_SCROLLBACK:
		lines.remove_at(0)
	_rebuild_output()


func _rebuild_output() -> void:
	if _output == null:
		return
	_output.clear()
	for line: String in get_visible_lines():
		_output.append_text(format_output_line(line) + "\n")


func _rebuild_diagram() -> void:
	if _diagram == null:
		return
	_diagram.clear()
	var title_col := _hex_token(&"blue_team")
	var fog_col := _hex_token(&"fog")
	var ok_col := _hex_token(&"ok")
	var alarm_col := _hex_token(&"alarm")
	var warn_col := _hex_token(&"warn")
	_diagram.append_text("[color=%s]TOPOLOGY[/color]\n" % title_col)
	if _topology_nodes.is_empty() and _ports.is_empty():
		_diagram.append_text("[color=%s](no data)[/color]\n" % fog_col)
		return
	for node: Dictionary in _topology_nodes:
		var nid := str(node.get("id", "?"))
		var ntype := str(node.get("type", "device"))
		_diagram.append_text("• %s [%s]\n" % [_escape_bbcode(nid), _escape_bbcode(ntype)])
	if not _ports.is_empty():
		_diagram.append_text("\n[color=%s]PORTS[/color]\n" % title_col)
		for port: Dictionary in _ports:
			var name := str(port.get("name", "?"))
			var state := str(port.get("state", "unknown")).to_lower()
			var vlan := str(port.get("vlan", "-"))
			var col := fog_col
			if state == "up":
				col = ok_col
			elif state == "down":
				col = alarm_col
			elif state == "degraded":
				col = warn_col
			_diagram.append_text("[color=%s]%s[/color]  vlan %s  (%s)\n" % [
				col, _escape_bbcode(name), _escape_bbcode(vlan), _escape_bbcode(state)
			])


func _update_ghost_label() -> void:
	if _ghost_label == null:
		return
	if _ghost_text.is_empty():
		_ghost_label.text = ""
	else:
		_ghost_label.text = "  %s" % _ghost_text


func _on_input_gui(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if key.keycode == KEY_UP:
			history_up()
			_input_line.accept_event()
		elif key.keycode == KEY_DOWN:
			history_down()
			_input_line.accept_event()
		elif key.keycode == KEY_TAB:
			if not _ghost_text.is_empty() and (_input_line.text.is_empty() or _input_line.text == _ghost_text):
				accept_ghost_suggestion()
			else:
				request_tab_completion()
			_input_line.accept_event()
		elif key.keycode == KEY_V and key.ctrl_pressed:
			var clip := DisplayServer.clipboard_get()
			if not clip.is_empty():
				var sanitized := sanitize_paste(clip)
				_input_line.text = _input_line.text + sanitized
				_input_line.caret_column = _input_line.text.length()
			_input_line.accept_event()
		elif key.unicode == 63:
			if _input_line.text.ends_with("?") or _input_line.text.strip_edges().is_empty():
				request_help(_input_line.text.strip_edges())
				_input_line.accept_event()


func _on_meta_clicked(meta: Variant) -> void:
	var s := str(meta)
	if s.begins_with("why:"):
		var key := s.substr(4)
		if is_why_visible() and _why_visible_key == key:
			hide_why()
		else:
			show_why(key)


func _apply_completion(candidate: String) -> void:
	if _input_line == null:
		return
	_input_line.text = candidate
	_input_line.caret_column = candidate.length()


func _error_key_for(raw: String) -> String:
	var lower := raw.to_lower()
	if lower.contains("invalid"):
		return "invalid_input"
	if lower.contains("denied"):
		return "access_denied"
	if lower.contains("error"):
		return "generic_error"
	if lower.begins_with("%"):
		return "ios_percent"
	return ""


func _looks_like_prompt_line(raw: String) -> bool:
	return raw.ends_with(">") or raw.ends_with("#") or raw.ends_with("$")


func _colorize_keywords(escaped: String) -> String:
	var result := escaped
	var fog_hex := _hex_token(&"fog")
	for kw: String in KEYWORDS:
		var pattern := "(?i)\\b%s\\b" % kw
		var regex := RegEx.new()
		if regex.compile(pattern) == OK:
			result = regex.sub(result, "[color=%s]%s[/color]" % [fog_hex, kw], true)
	return result


func _hex_token(token: StringName) -> String:
	if _palette == null:
		return ""
	var c: Color = _palette.get_color(token, &"Palette")
	return "#%02X%02X%02X" % [int(c.r * 255.0), int(c.g * 255.0), int(c.b * 255.0)]


func _escape_bbcode(text: String) -> String:
	var out := ""
	for i in text.length():
		var ch := text[i]
		if ch == "[":
			out += "[lb]"
		elif ch == "]":
			out += "[rb]"
		else:
			out += ch
	return out


class _ScanlineOverlay:
	extends Control

	var line_color: Color
	var _ready_color: bool = false

	func set_line_color(c: Color) -> void:
		line_color = c
		_ready_color = true
		queue_redraw()

	func _draw() -> void:
		if not _ready_color:
			return
		var c := line_color
		c.a = 0.08
		var y := 0.0
		while y < size.y:
			draw_line(Vector2(0.0, y), Vector2(size.x, y), c, 1.0)
			y += 3.0
