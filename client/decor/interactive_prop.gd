class_name InteractiveProp
extends Node2D

signal state_changed(state: String)

const STATE_IDLE := "idle"
const STATE_HOVER := "hover_outline"
const STATE_ACTIVE := "active"
const STATE_BROKEN := "broken"
const STATE_ALERT := "alert"

var _palette: Theme
var _state: String = STATE_IDLE
var _body: Polygon2D
var _outline: Polygon2D
var _decor_id: String = ""


func _init(palette: Theme = null, decor_id: String = "") -> void:
	_palette = palette
	_decor_id = decor_id
	_body = Polygon2D.new()
	_body.name = "Body"
	_body.polygon = PackedVector2Array([
		Vector2(-12, 12), Vector2(12, 12), Vector2(12, -12), Vector2(-12, -12)
	])
	add_child(_body)
	_outline = Polygon2D.new()
	_outline.name = "Outline"
	_outline.polygon = PackedVector2Array([
		Vector2(-14, 14), Vector2(14, 14), Vector2(14, -14), Vector2(-14, -14)
	])
	_outline.visible = false
	add_child(_outline)
	_apply_state()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_state()


func set_state(state: String) -> void:
	match state:
		STATE_HOVER, STATE_ACTIVE, STATE_BROKEN, STATE_ALERT:
			_state = state
		_:
			_state = STATE_IDLE
	_apply_state()
	state_changed.emit(_state)


func get_state() -> String:
	return _state


func get_decor_id() -> String:
	return _decor_id


func _token_for_state() -> StringName:
	match _state:
		STATE_HOVER:
			return &"blue_team"
		STATE_ACTIVE:
			return &"ok"
		STATE_BROKEN:
			return &"warn"
		STATE_ALERT:
			return &"alarm"
		_:
			return &"steel_500"


func _apply_state() -> void:
	_outline.visible = (_state == STATE_HOVER)
	if _palette == null:
		return
	var c: Color = _palette.get_color(_token_for_state(), &"Palette")
	_body.color = c
	if _outline.visible:
		var o: Color = _palette.get_color(&"blue_team", &"Palette")
		o.a = 0.45
		_outline.color = o
