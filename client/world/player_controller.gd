class_name PlayerController
extends Node3D

signal intent_sent(command: Dictionary)

@export var actor_id: String = "player"
@export var interpolation_speed: float = 12.0
@export var tile_size: float = 1.0

var target_position: Vector3 = Vector3.ZERO
var next_seq: int = 0
var bridge_client: Node = null

var _has_server_state: bool = false


func _process(delta: float) -> void:
	step_interpolation(delta)


func send_move_intent(direction: Vector2, mode: String = "walk") -> Dictionary:
	var command := {
		"type": "command",
		"schema_version": 1,
		"seq": next_seq,
		"action": {
			"type": "move_intent",
			"direction": [direction.x, direction.y],
			"mode": mode,
		},
	}
	next_seq += 1
	intent_sent.emit(command)
	if bridge_client != null and bridge_client.has_method("send_message"):
		bridge_client.call("send_message", command)
	return command


func apply_server_state(fields: Dictionary) -> void:
	var raw_pos: Variant = fields.get("position", [0, 0])
	if typeof(raw_pos) != TYPE_ARRAY:
		return
	var pos: Array = raw_pos
	if pos.size() < 2:
		return
	target_position = Vector3(float(pos[0]) * tile_size, 0.0, float(pos[1]) * tile_size)
	if not _has_server_state:
		_has_server_state = true
		position = target_position


func step_interpolation(delta: float) -> void:
	if not _has_server_state or delta <= 0.0:
		return
	var alpha := clampf(delta * interpolation_speed, 0.0, 1.0)
	position = position.lerp(target_position, alpha)
