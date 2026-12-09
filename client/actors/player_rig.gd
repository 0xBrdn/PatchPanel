class_name PlayerRig
extends Node2D

const ANIMATIONS: Array[String] = [
	"idle", "walk", "sneak", "run", "typing",
	"plug", "swipe", "rack_open", "tablet", "carry",
]

signal animation_changed(state: String)

var _palette: Theme
var _role: String = "blue-team"
var _anim: String = "idle"
var _body: Polygon2D
var _label: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	_build()


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_role_tint()


func set_role(role: String) -> void:
	if role in ["red-team", "red", "Red"]:
		_role = "red-team"
	else:
		_role = "blue-team"
	_apply_role_tint()


func get_role() -> String:
	return _role


func play(state: String) -> void:
	if state not in ANIMATIONS:
		state = "idle"
	if _anim == state:
		return
	_anim = state
	_label.text = state
	animation_changed.emit(_anim)


func current_animation() -> String:
	return _anim


func animation_list() -> Array[String]:
	return ANIMATIONS.duplicate()


func _build() -> void:
	_body = Polygon2D.new()
	_body.name = "Body"
	_body.polygon = PackedVector2Array([
		Vector2(-8, 12), Vector2(8, 12), Vector2(8, -12), Vector2(-8, -12)
	])
	add_child(_body)
	_label = Label.new()
	_label.name = "AnimLabel"
	_label.position = Vector2(-20, -28)
	_label.text = _anim
	add_child(_label)
	_apply_role_tint()


func _apply_role_tint() -> void:
	if _palette == null or _body == null:
		return
	var token := &"blue_team" if _role == "blue-team" else &"red_team"
	_body.color = _palette.get_color(token, &"Palette")
	_label.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
