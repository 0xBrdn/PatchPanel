class_name NpcActor
extends Node2D

const NpcConfig := preload("res://actors/npc_config.gd")

const BUBBLES: Array[String] = ["!", "?", "coffee", "phone"]

var _palette: Theme
var _role: String = "employee"
var _from: Vector2 = Vector2.ZERO
var _to: Vector2 = Vector2.ZERO
var _t: float = 1.0
var _body: Polygon2D
var _bubble: Label
var _bubble_kind: String = ""


func _init(palette: Theme = null, role: String = "employee") -> void:
	_palette = palette
	if NpcConfig.is_valid_role(role):
		_role = role
	_build()
	set_process(true)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_role()


func set_role(role: String) -> void:
	if NpcConfig.is_valid_role(role):
		_role = role
		_apply_role()


func get_role() -> String:
	return _role


func set_target_position(world_pos: Vector2, instant: bool = false) -> void:
	if instant:
		_from = world_pos
		_to = world_pos
		_t = 1.0
		position = world_pos
	else:
		_from = position
		_to = world_pos
		_t = 0.0


func set_bubble(kind: String) -> void:
	if kind.is_empty():
		_bubble_kind = ""
		_bubble.visible = false
		_bubble.text = ""
		return
	if kind not in BUBBLES:
		kind = "!"
	_bubble_kind = kind
	_bubble.visible = true
	match kind:
		"coffee":
			_bubble.text = "☕"
		"phone":
			_bubble.text = "☎"
		_:
			_bubble.text = kind


func get_bubble() -> String:
	return _bubble_kind


func _process(delta: float) -> void:
	if _t >= 1.0:
		return
	_t = minf(1.0, _t + delta * 4.0)
	position = _from.lerp(_to, _t)


func _build() -> void:
	_body = Polygon2D.new()
	_body.name = "Body"
	_body.polygon = PackedVector2Array([
		Vector2(-7, 10), Vector2(7, 10), Vector2(7, -10), Vector2(-7, -10)
	])
	add_child(_body)
	_bubble = Label.new()
	_bubble.name = "Bubble"
	_bubble.position = Vector2(-6, -30)
	_bubble.visible = false
	add_child(_bubble)
	_apply_role()


func _apply_role() -> void:
	if _palette == null or _body == null:
		return
	_body.color = _palette.get_color(NpcConfig.token_for(_role), &"Palette")
	_bubble.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
