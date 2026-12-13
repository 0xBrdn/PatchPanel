class_name TerminalWindow
extends PanelContainer

signal command_submitted(command: Dictionary)
signal closed
signal completion_requested(prefix: String)
signal help_requested(token: String)
signal why_toggled(error_key: String, visible: bool)

const Patterns := preload("res://accessibility/vlan_pattern_draw.gd")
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
var _find := LineEdit.new()
var _scanlines: Control
var _input_line: LineEdit
var _prompt_label := Label.new()
var _station_title := Label.new()
var _mode := Label.new()
var _sessions := {}
var team_console := ""
var _shortcuts := HBoxContainer.new()
var _last_type := ""
var _waiting_prefix := ""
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
var _completion_index := -1
var _completion_suffix := ""
var _completion_text := ""
var _completion_caret := 0
var _completion_active := false
var _completion_hint := Label.new()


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
	if not device_id.is_empty():
		_sessions[device_id] = {"history":history, "lines":lines}
	device_id = target_device_id
	history = []
	lines = []
	if _sessions.has(device_id):
		history = _sessions[device_id].history
		lines = _sessions[device_id].lines
	_station_title.text = "  ●    " + device_id + "     /     CONSOLE"
	_input_line.secret = false
	prompt_text = initial_prompt
	_prompt_label.text = prompt_text
	hide_why()
	search_query = ""
	_find.clear()
	_find.hide()
	history_index = -1
	_draft = ""
	_ghost_text = ""
	_reset_completions()
	_update_ghost_label()
	visible = true
	_rebuild_output()
	_rebuild_diagram()
	if _input_line != null:
		_input_line.text = ""
		focus_input()


func focus_input() -> void:
	if not is_visible_in_tree() or not _input_line.is_inside_tree():
		return
	_input_line.grab_focus()
	_input_line.edit()


func _clear_output() -> void:
	lines.clear()
	_rebuild_output()
	clear_ghost_suggestion()
	focus_input.call_deferred()


func _set_shortcuts(is_ios: bool) -> void:
	var kind := "NetOS" if is_ios else "LINUX"
	var in_config := "(config" in prompt_text
	var key := kind + str(in_config) + team_console
	if key == _last_type:
		return
	_last_type = key
	for child in _shortcuts.get_children():
		_shortcuts.remove_child(child)
		child.queue_free()
	var choices := {"Interfaces":"show interfaces status", "VLANs":"show vlan brief", "Clock":"show clock"}
	if not is_ios:
		choices = {"Interfaces":"ip -br addr", "System":"uname -a", "Uptime":"uptime"}
		if team_console == "Sentinel":
			choices = {"Alerts":"soc alerts", "Health":"soc health", "Log":"soc timeline", "Help":"soc help"}
		elif team_console == "Phantom":
			choices = {"Intel":"op intel", "Map":"op map", "Kit":"op inventory", "Help":"op help"}
	for label: String in choices:
		var b := Button.new()
		b.text = label
		b.focus_mode = Control.FOCUS_NONE
		var cmd: String = ("do " if in_config else "") + str(choices[label])
		b.tooltip_text = cmd
		b.pressed.connect(func() -> void:
			if not _input_line.secret:
				_apply_completion(cmd)
				clear_ghost_suggestion()
				focus_input()
		)
		_shortcuts.add_child(b)


func submit_line(text: String) -> Dictionary:
	if device_id.is_empty():
		return {}
	var cleaned := sanitize_paste(text)
	if not _input_line.secret and cleaned.is_empty() and not _ghost_text.is_empty():
		cleaned = sanitize_paste(_ghost_text)
	if not _input_line.secret and not cleaned.is_empty():
		history.append(cleaned)
		if history.size() > MAX_SCROLLBACK:
			history.pop_front()
	if cleaned == "clear" and not _input_line.secret:
		_input_line.clear()
		_clear_output()
		return {}
	history_index = -1
	_draft = ""
	_ghost_text = ""
	_update_ghost_label()
	_reset_completions()
	var display := prompt_text + ("" if _input_line.secret else cleaned)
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
		focus_input.call_deferred()
	return command


func on_terminal_output(out_device_id: String, output: String, prompt: String, is_closed: bool) -> void:
	if out_device_id != device_id:
		return
	if not output.is_empty():
		_append_line(output)
	prompt_text = prompt
	_prompt_label.text = prompt_text
	_input_line.secret = prompt_text.strip_edges().to_lower().ends_with("password:")
	if _input_line.secret:
		clear_ghost_suggestion()
	var is_ios := not "@" in prompt_text and not prompt_text.ends_with("$ ")
	_mode.text = "LOCAL SHELL" if not is_ios else ("CONFIGURATION" if "(config" in prompt_text else ("PRIVILEGED" if "#" in prompt_text else "EXEC"))
	if not _input_line.secret and not prompt_text.is_empty() and prompt_text != "Confirm: ":
		if not team_console.is_empty() and not is_ios:
			_mode.text = team_console.to_upper()
			if _palette:
				_mode.add_theme_color_override("font_color", _palette.get_color(&"red_team" if team_console == "Phantom" else &"blue_team", &"Palette"))
		_set_shortcuts(is_ios)
	_shortcuts.visible = not _input_line.secret and not prompt_text.is_empty() and prompt_text != "Confirm: "
	if _input_line.secret or prompt_text == "Confirm: ":
		_mode.text = "AWAITING INPUT"
	if lines.is_empty():
		_rebuild_output()
	if is_closed:
		visible = false
		closed.emit()
	elif visible and _input_line.has_focus() and not _input_line.is_editing():
		focus_input.call_deferred()


func toggle_find() -> void:
	if _find.visible:
		_find.hide()
		clear_search()
		focus_input.call_deferred()
	else:
		_find.show()
		_find.grab_focus()
		_find.edit()
		_find.select_all()
		set_search(_find.text)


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
	if (not prompt_text.is_empty() and raw.begins_with(prompt_text)) or _looks_like_prompt_line(raw):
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
	if _input_line.secret:
		return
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


func _reset_completions() -> void:
	_completion_candidates.clear()
	_completion_index = -1
	_completion_active = false
	_completion_hint.hide()


func _insert_choice(value: String) -> void:
	if value.ends_with(" ") and _completion_suffix.begins_with(" "):
		value = value.trim_suffix(" ")
	_completion_text = value + _completion_suffix
	_completion_caret = value.length()
	_input_line.text = _completion_text
	_input_line.caret_column = _completion_caret
	clear_ghost_suggestion()
	focus_input()


func set_completion_candidates(candidates: Array[String]) -> void:
	_completion_candidates = candidates.duplicate()
	_completion_index = -1
	if candidates.size() == 1:
		_insert_choice(candidates[0])
		_completion_hint.hide()
		return
	if candidates.is_empty():
		_completion_hint.text = "No matching command or argument"
	else:
		var common := candidates[0]
		for candidate in candidates:
			while not candidate.begins_with(common):
				common = common.left(-1)
		if common.length() > _waiting_prefix.length():
			_insert_choice(common)
		_completion_hint.text = "Tab  ›    " + "     ·     ".join(candidates.slice(0, 5))
		_append_line("  ".join(candidates))
	_completion_hint.show()


func get_completion_candidates() -> Array[String]:
	return _completion_candidates.duplicate()


func request_tab_completion(reverse := false) -> void:
	if _input_line.secret or prompt_text == "Confirm: ":
		return
	if _completion_candidates.size() > 1 and _input_line.text == _completion_text and _input_line.caret_column == _completion_caret:
		if _completion_index < 0:
			_completion_index = _completion_candidates.size()-1 if reverse else 0
		else:
			_completion_index = posmod(_completion_index + (-1 if reverse else 1), _completion_candidates.size())
		_insert_choice(_completion_candidates[_completion_index])
		_completion_hint.text = "%d / %d     %s     ·     Tab / Shift+Tab" % [_completion_index+1, _completion_candidates.size(), _completion_candidates[_completion_index]]
		return
	_reset_completions()
	_completion_text = _input_line.text
	_completion_caret = _input_line.caret_column if bridge_client else _completion_text.length()
	var prefix := _completion_text.left(_completion_caret)
	var tail := _completion_text.substr(_completion_caret)
	# Replace the current word only, preserving the rest of the command.
	var end := 0
	while end < tail.length() and not tail[end] in " \t|;>":
		end += 1
	_completion_suffix = tail.substr(end)
	_waiting_prefix = prefix
	_completion_active = true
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
		lines.append(str(entry))
	if lines.size() > MAX_SCROLLBACK:
		lines.assign(lines.slice(-MAX_SCROLLBACK))
	_rebuild_output()


func on_completion_response(candidates: Array, prefix: Variant = null) -> void:
	if not visible or _input_line.secret or (prefix != null and prefix != _waiting_prefix):
		return
	if bridge_client and (not _completion_active or _input_line.text != _completion_text or _input_line.caret_column != _completion_caret):
		return
	_completion_active = false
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

	var header := HBoxContainer.new()
	_station_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_station_title.text = "CONSOLE"
	_station_title.add_theme_font_size_override("font_size", 22)
	header.add_child(_station_title)
	header.add_child(_mode)
	var clear_button := Button.new()
	clear_button.text = "Clear   ⌃L"
	clear_button.focus_mode = Control.FOCUS_NONE
	clear_button.pressed.connect(_clear_output)
	header.add_child(clear_button)
	if _palette:
		_station_title.add_theme_color_override("font_color", _palette.get_color(&"blue_team", &"Palette"))
		_mode.add_theme_color_override("font_color", _palette.get_color(&"fog", &"Palette"))
		_prompt_label.add_theme_color_override("font_color", _palette.get_color(&"ok", &"Palette"))
	header.add_theme_constant_override("separation", 20)
	var search := Button.new()
	search.text = "Find   ⌃F"
	search.focus_mode = Control.FOCUS_NONE
	search.pressed.connect(toggle_find)
	header.add_child(search)
	root_box.add_child(header)
	_find.name = "Find"
	_find.placeholder_text = "Filter console output    /    Enter to return"
	_find.text_changed.connect(set_search)
	_find.text_submitted.connect(func(_value: String) -> void: toggle_find())
	_find.hide()
	root_box.add_child(_find)
	root_box.add_child(HSeparator.new())
	var split := HSplitContainer.new()
	split.name = "Split"
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.split_offset = 220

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
	_output.add_theme_constant_override("line_separation",4)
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
	_diagram.custom_minimum_size = Vector2(258, 0.0)
	if _palette:
		var inset := StyleBoxFlat.new()
		inset.bg_color = _palette.get_color(&"ink", &"Palette")
		inset.set_content_margin_all(15)
		_diagram.add_theme_stylebox_override("normal", inset)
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
	var mono := SystemFont.new()
	mono.font_names = PackedStringArray(["JetBrains Mono", "Menlo", "Consolas", "DejaVu Sans Mono", "monospace"])
	_input_line.add_theme_font_override("font", mono)
	_prompt_label.add_theme_font_override("font", mono)
	_output.add_theme_font_override("normal_font", mono)
	_diagram.add_theme_font_override("normal_font", mono)
	_input_line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_input_line.placeholder_text = ""
	_input_line.keep_editing_on_text_submit = true
	_input_line.caret_blink = true
	_input_line.custom_minimum_size.y = 50
	_input_line.placeholder_text = "Type a command…"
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
		_reset_completions()
		if not _ghost_text.is_empty() and not _input_line.text.is_empty():
			clear_ghost_suggestion()
	)
	input_row.add_child(_prompt_label)
	input_row.add_child(_input_line)

	_ghost_label = Label.new()
	_ghost_label.name = "Ghost"
	_ghost_label.text = ""
	_ghost_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	input_row.add_child(_ghost_label)

	_completion_hint.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_completion_hint.clip_text = true
	_completion_hint.add_theme_font_size_override("font_size", 15)
	if _palette:
		_completion_hint.add_theme_color_override("font_color", _palette.get_color(&"blue_team", &"Palette"))
	_completion_hint.hide()
	root_box.add_child(_completion_hint)
	root_box.add_child(input_row)
	var help := HBoxContainer.new()
	_shortcuts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	help.add_child(_shortcuts)
	var keys := Label.new()
	keys.text = "Tab  Complete     ?  Help     ↑ ↓  History"
	if _palette:
		keys.add_theme_color_override("font_color", _palette.get_color(&"fog", &"Palette"))
	help.add_child(keys)
	root_box.add_child(help)
	root_box.add_theme_constant_override("separation", 12)
	add_child(root_box)
	_apply_text_colors()
	_rebuild_diagram()


func _apply_frame_style() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"void", &"Palette")
	box.border_color = _palette.get_color(&"blue_team", &"Palette")
	box.set_border_width_all(1)
	box.border_width_top = 3
	box.set_corner_radius_all(4)
	box.set_content_margin_all(20)
	box.shadow_color = _palette.get_color(&"blue_team", &"Palette")
	box.shadow_color.a = 0.12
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
		why_box.set_content_margin_all(20)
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
	if lines.size() > MAX_SCROLLBACK:
		lines.remove_at(0)
		_rebuild_output()
	elif lines.size() == 1 or not search_query.is_empty():
		_rebuild_output()
	else:
		_output.append_text(format_output_line(text) + "\n")


func _rebuild_output() -> void:
	if _output == null:
		return
	_output.clear()
	if lines.is_empty() and not device_id.is_empty() and _palette:
		var message := "Run ip -br addr to check the link. Type help for available commands." if "@" in prompt_text else "Run show interfaces status to check the link. Press ? for this mode."
		if "@" in prompt_text and team_console == "Sentinel":
			message = "Sentinel   /   soc alerts lists open reports. Use soc help or press Tab."
		elif "@" in prompt_text and team_console == "Phantom":
			message = "Phantom   /   op intel shows your route. Use op help or press Tab."
		_output.append_text("[color=%s]SESSION READY[/color]\n\n[color=%s]%s[/color]\n" % [_hex_token(&"ok"),_hex_token(&"fog"),message])
	for line: String in get_visible_lines():
		_output.append_text(format_output_line(line) + "\n")


func _rebuild_diagram() -> void:
	if _diagram == null:
		return
	_diagram.clear()
	var title_col := _hex_token(&"red_team" if team_console == "Phantom" else &"blue_team")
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
		var show_patterns := is_inside_tree() and bool(get_node("/root/Palette").color_blind_safe)
		for port: Dictionary in _ports:
			var name := str(port.get("name", "?"))
			var state := str(port.get("state", "unknown")).to_lower()
			var vlan := str(port.get("vlan", "-"))
			if show_patterns and vlan.is_valid_int():
				vlan += " · " + Patterns.pattern_for(int(vlan))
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
	if _ghost_text.is_empty() or not _input_line.text.is_empty():
		_ghost_label.text = ""
	else:
		_ghost_label.text = "  %s" % _ghost_text


func _input(event: InputEvent) -> void:
	if is_visible_in_tree() and _input_line.has_focus() and event is InputEventKey and event.keycode == KEY_TAB and event.pressed:
		get_viewport().set_input_as_handled()
		if not event.echo:
			_complete_tab(event.shift_pressed)


func _complete_tab(reverse: bool) -> void:
	if _input_line.secret or prompt_text == "Confirm: ":
		return
	if not _ghost_text.is_empty() and _input_line.text.is_empty() and not reverse:
		accept_ghost_suggestion()
	else:
		request_tab_completion(reverse)


func _on_input_gui(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if (key.ctrl_pressed or key.meta_pressed) and key.keycode == KEY_F:
			toggle_find()
			_input_line.accept_event()
		elif (key.ctrl_pressed or key.meta_pressed) and key.keycode == KEY_L:
			_clear_output()
			_input_line.accept_event()
		elif key.ctrl_pressed and key.keycode == KEY_U:
			_input_line.clear()
			clear_ghost_suggestion()
			_input_line.accept_event()
		elif _input_line.secret:
			return
		elif key.ctrl_pressed and key.keycode == KEY_R:
			for i in range(history.size()-1, -1, -1):
				if history[i].containsn(_input_line.text):
					_apply_completion(history[i])
					break
			_input_line.accept_event()
		elif key.keycode == KEY_UP:
			history_up()
			_input_line.accept_event()
		elif key.keycode == KEY_DOWN:
			history_down()
			_input_line.accept_event()
		elif key.keycode == KEY_TAB:
			_complete_tab(key.shift_pressed)
			_input_line.accept_event()
		elif key.keycode == KEY_V and (key.ctrl_pressed or key.meta_pressed):
			var clip := DisplayServer.clipboard_get()
			if not clip.is_empty():
				var sanitized := sanitize_paste(clip)
				_input_line.insert_text_at_caret(sanitized)
			_input_line.accept_event()
		elif key.unicode == 63:
			request_help(_input_line.text)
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
		c.a = 0.027
		var y := 0.0
		while y < size.y:
			draw_line(Vector2(0.0, y), Vector2(size.x, y), c, 1.0)
			y += 3.0
