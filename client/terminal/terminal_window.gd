class_name TerminalWindow
extends PanelContainer

signal command_submitted(command: Dictionary)
signal closed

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
var _draft: String = ""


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


func open_device(target_device_id: String, initial_prompt: String = "> ") -> void:
	device_id = target_device_id
	prompt_text = initial_prompt
	lines.clear()
	search_query = ""
	history_index = -1
	_draft = ""
	visible = true
	_rebuild_output()
	if _input_line != null:
		_input_line.text = ""
		_input_line.grab_focus()


func submit_line(text: String) -> Dictionary:
	if device_id.is_empty():
		return {}
	var cleaned := sanitize_paste(text)
	if not cleaned.is_empty():
		history.append(cleaned)
	history_index = -1
	_draft = ""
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
		return "[color=%s]%s[/color]" % [_hex_token(&"alarm"), escaped]
	if lower.contains("success") or lower.contains(" ok") or (lower.contains("up") and lower.contains("line protocol")):
		return "[color=%s]%s[/color]" % [_hex_token(&"ok"), escaped]
	return _colorize_keywords(escaped)


func is_bbcode_enabled() -> bool:
	return _output != null and _output.bbcode_enabled


func is_text_crisp() -> bool:
	return _output != null and not _output.fit_content


func has_scanlines() -> bool:
	return _scanlines != null and is_instance_valid(_scanlines)


func _build_skin() -> void:
	_apply_frame_style()

	var root_box := VBoxContainer.new()
	root_box.name = "Body"
	root_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root_box.add_theme_constant_override(&"separation", 4)

	var frame := Control.new()
	frame.name = "ScreenFrame"
	frame.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.clip_contents = true

	_output = RichTextLabel.new()
	_output.name = "Output"
	_output.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_output.bbcode_enabled = true
	_output.scroll_following = true
	_output.fit_content = false
	_output.selection_enabled = true
	_output.mouse_filter = Control.MOUSE_FILTER_STOP
	frame.add_child(_output)

	_scanlines = _ScanlineOverlay.new()
	_scanlines.name = "Scanlines"
	_scanlines.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_scanlines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _palette != null:
		(_scanlines as _ScanlineOverlay).set_line_color(_palette.get_color(&"fog", &"Palette"))
	frame.add_child(_scanlines)

	root_box.add_child(frame)

	_input_line = LineEdit.new()
	_input_line.name = "Input"
	_input_line.placeholder_text = ""
	_input_line.caret_blink = true
	if _ui_theme != null:
		_input_line.theme = _ui_theme
	_input_line.text_submitted.connect(func(t: String) -> void:
		submit_line(t)
	)
	_input_line.gui_input.connect(_on_input_gui)
	root_box.add_child(_input_line)

	add_child(root_box)
	_apply_text_colors()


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


func _apply_text_colors() -> void:
	if _palette == null or _output == null:
		return
	_output.add_theme_color_override(&"default_color", _palette.get_color(&"text", &"Palette"))
	if _input_line != null:
		_input_line.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
		_input_line.add_theme_color_override(&"caret_color", _palette.get_color(&"blue_team", &"Palette"))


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


func _on_input_gui(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if key.keycode == KEY_UP:
			history_up()
			_input_line.accept_event()
		elif key.keycode == KEY_DOWN:
			history_down()
			_input_line.accept_event()
		elif key.keycode == KEY_V and key.ctrl_pressed:
			var clip := DisplayServer.clipboard_get()
			if not clip.is_empty():
				var sanitized := sanitize_paste(clip)
				_input_line.text = _input_line.text + sanitized
				_input_line.caret_column = _input_line.text.length()
			_input_line.accept_event()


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
