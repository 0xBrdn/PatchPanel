class_name PlayerController
extends Node3D

signal intent_sent(command: Dictionary)

@export var actor_id: String = "player"
@export var interpolation_speed: float = 12.0
@export var rotation_speed: float = 12.0
@export var tile_size: float = 1.0

var target_position: Vector3 = Vector3.ZERO
var target_yaw: float = 0.0
var next_seq: int = 0
var bridge_client: Node = null
var room_bounds: Rect2 = Rect2(-5.3, -3.3, 10.7, 6.8)
var obstacle_rects: Array[Rect2] = []

var movement_mode := "walk"
var _has_server_state: bool = false


func _process(delta: float) -> void:
	step_interpolation(delta)


func clamp_walkable(pos: Vector3) -> Vector3:
	var clamped_x := clampf(pos.x, room_bounds.position.x, room_bounds.end.x)
	var clamped_z := clampf(pos.z, room_bounds.position.y, room_bounds.end.y)
	for rect: Rect2 in obstacle_rects:
		if rect.has_point(Vector2(clamped_x, clamped_z)):
			var dx_left := absf(clamped_x - rect.position.x)
			var dx_right := absf(rect.end.x - clamped_x)
			var dz_top := absf(clamped_z - rect.position.y)
			var dz_bot := absf(rect.end.y - clamped_z)
			var m := minf(minf(dx_left, dx_right), minf(dz_top, dz_bot))
			if m == dx_left:
				clamped_x = rect.position.x
			elif m == dx_right:
				clamped_x = rect.end.x
			elif m == dz_top:
				clamped_z = rect.position.y
			else:
				clamped_z = rect.end.y
	return Vector3(clamped_x, pos.y, clamped_z)


func face_direction(direction: Vector2, delta: float = 1.0) -> void:
	if direction.length_squared() > 0.001:
		target_yaw = atan2(direction.x, direction.y)
		rotation.y = lerp_angle(rotation.y, target_yaw, clampf(delta * rotation_speed, 0.0, 1.0))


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
	movement_mode = str(fields.get("movement_mode", movement_mode))
	var raw_pos: Variant = fields.get("position")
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
	var speed := 6.8 if movement_mode == "run" else (2.1 if movement_mode == "sneak" else 4.2)
	position = position.move_toward(target_position, delta * speed)
