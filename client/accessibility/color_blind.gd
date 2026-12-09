class_name ColorBlindSupport
extends RefCounted

var enabled: bool = false


func set_enabled(value: bool) -> void:
	enabled = value


func sprite_suffix() -> String:
	return "_color_blind_safe" if enabled else ""


func resolve_sprite_key(base: String) -> String:
	if enabled:
		return base + "_color_blind_safe"
	return base


func vlan_pattern(vlan_id: int) -> String:
	var patterns := ["solid", "dash", "dot", "braid", "dash_dot"]
	return patterns[abs(vlan_id) % patterns.size()]


func vlan_legend_text(vlan_id: int) -> String:
	return "VLAN %d · %s" % [vlan_id, vlan_pattern(vlan_id)]


func encode_status(token: String) -> String:
	match token:
		"ok":
			return "ok·solid"
		"warn":
			return "warn·dash"
		"alarm":
			return "alarm·braid"
		_:
			return "%s·dot" % token
