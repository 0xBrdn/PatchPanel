extends Node

const SOURCE := "res://theme/v3.yaml"

var theme := Theme.new()
var color_blind_safe := false
var vlan_colors := PackedColorArray()
var _tokens: Dictionary
var _safe_tokens: Dictionary


func _ready() -> void:
	var document := JSON.new()
	if document.parse(FileAccess.get_file_as_string(SOURCE)) != OK:
		push_error("Cannot read palette: " + document.get_error_message())
		return
	_tokens = document.data["default"]
	_safe_tokens = document.data["color_blind_safe"]
	for hex in document.data["vlan"]:
		vlan_colors.append(Color.html(hex))
	set_color_blind_safe(false)


func set_color_blind_safe(enabled: bool) -> void:
	color_blind_safe = enabled
	for token in _tokens:
		var hex: String = _safe_tokens.get(token, _tokens[token]) if enabled else _tokens[token]
		theme.set_color(token.replace("-", "_"), &"Palette", Color.html(hex))
