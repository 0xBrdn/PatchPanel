class_name CutawayVisibility
extends RefCounted

const STATE_ACTIVE := "active"
const STATE_ABOVE := "above"
const STATE_BELOW := "below"

var _palette: Theme


func configure(palette: Theme) -> void:
	_palette = palette


func classify(floor_number: int, active_floor: int) -> String:
	if floor_number == active_floor:
		return STATE_ACTIVE
	if floor_number > active_floor:
		return STATE_ABOVE
	return STATE_BELOW


func alpha_for(state: String) -> float:
	match state:
		STATE_ACTIVE:
			return 1.0
		STATE_ABOVE:
			return 0.22
		STATE_BELOW:
			return 0.50
		_:
			return 1.0


func color_token_for(state: String) -> StringName:
	match state:
		STATE_ACTIVE:
			return &"text"
		STATE_ABOVE:
			return &"fog"
		STATE_BELOW:
			return &"steel_700"
		_:
			return &"text"


func modulate_for(state: String) -> Color:
	var token := color_token_for(state)
	if _palette == null:
		return Color.WHITE
	var c: Color = _palette.get_color(token, &"Palette")
	c.a = alpha_for(state)
	return c


func apply_to_floor_group(group: Node2D, state: String, keep_cable_names: Array[String] = []) -> void:
	var mod := modulate_for(state)
	for child in group.get_children():
		if child is CanvasItem:
			var ci := child as CanvasItem
			var keep := false
			for name: String in keep_cable_names:
				if str(ci.name).begins_with(name):
					keep = true
					break
			if keep and state != STATE_ACTIVE:
				var cable_mod := mod
				cable_mod.a = maxf(mod.a, 0.80)
				ci.modulate = cable_mod
			else:
				ci.modulate = mod
