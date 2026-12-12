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

# The renderer owns sub-tile motion. Only the simulation can confirm a new cell.
var in_transit := false
var _room := ""
var _cell := Vector2.ZERO
var _pending := -1
var _requested := Vector2.ZERO
var _bounds := Rect2()
var _blocked := {}
var _carry := Vector2.ZERO
var _driving := false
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
		rotation.y = target_yaw if _driving else lerp_angle(rotation.y, target_yaw, clampf(delta * rotation_speed, 0.0, 1.0))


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
		if bridge_client.call("send_message", command) != OK:
			_pending = -1
			position = Vector3(_cell.x, 0, _cell.y) * tile_size
	return command


func configure_grid(bounds: Array, obstacles: Array) -> void:
	_driving = true
	set_process(false)
	_bounds = Rect2()
	if bounds.size() == 4:
		_bounds = Rect2(bounds[0]+1, bounds[1]+1, bounds[2]-2, bounds[3]-2)
	_blocked.clear()
	for tile: Array in obstacles:
		_blocked[Vector2(tile[0], tile[1])] = true


func _walkable(cell: Vector2) -> bool:
	return (not _bounds.has_area() or _bounds.has_point(cell)) and not _blocked.has(cell)


func drive(direction: Vector2, mode: String, delta: float) -> void:
	if not _has_server_state or in_transit:
		return
	movement_mode = mode
	var speed := 6.3 if mode == "run" else (2.0 if mode == "sneak" else 4.0)
	var step := direction.limit_length() * speed * minf(delta, .05)
	var point := Vector2(position.x, position.z) / tile_size
	# Stop at cell centres for one sample, carrying fractional frame time only
	# while the same direction is held. Never glide or queue moves on release.
	for axis in 2:
		if signf(step[axis]) == signf(_carry[axis]):
			step[axis] += _carry[axis]
		_carry[axis] = 0
		if is_zero_approx(step[axis]):
			continue
		var candidate := point[axis] + step[axis]
		var neighbour := _cell
		neighbour[axis] += signf(step[axis])
		if not _walkable(neighbour):
			candidate = minf(candidate, _cell[axis]) if step[axis] > 0 else maxf(candidate, _cell[axis])
		# At most one unconfirmed cardinal move, even on a stalled connection.
		candidate = clampf(candidate, _cell[axis] - .98, _cell[axis] + .98)
		var other := 1 - axis
		if absf(point[other] - _cell[other]) > .49:
			var corner := neighbour
			corner[other] = roundf(point[other])
			if not _walkable(corner):
				candidate = clampf(candidate, _cell[axis] - .49, _cell[axis] + .49)
		if (candidate - _cell[axis]) * (point[axis] - _cell[axis]) < 0:
			_carry[axis] = candidate - _cell[axis]
			candidate = _cell[axis]
		point[axis] = candidate
	position = Vector3(point.x, 0, point.y) * tile_size
	if point == _cell:
		target_position = position
	var offset := point - _cell
	# At exactly half a tile stay with the current cell. Otherwise a stationary
	# actor on the boundary could repeatedly send a step and its inverse.
	var axis := offset.abs().max_axis_index()
	if _pending >= 0 or absf(offset[axis]) <= .5:
		return
	var cardinal := Vector2.ZERO
	cardinal[axis] = signf(offset[axis])
	_requested = _cell + cardinal
	if _walkable(_requested):
		_pending = next_seq
		if bridge_client and bridge_client.has_method("next_command_seq"):
			_pending = bridge_client.next_command_seq()
		send_move_intent(cardinal, mode)


func apply_server_state(fields: Dictionary) -> void:
	in_transit = fields.get("in_transit", false)
	if not _driving:
		movement_mode = str(fields.get("movement_mode", movement_mode))
	var raw_pos: Variant = fields.get("position")
	if typeof(raw_pos) != TYPE_ARRAY:
		return
	var pos: Array = raw_pos
	if pos.size() < 2:
		return
	var room := str(fields.get("room_id", ""))
	var cell := Vector2(pos[0], pos[1])
	var confirmed := Vector3(cell.x, 0, cell.y) * tile_size
	var relocated := not _has_server_state or room != _room
	if _driving and _pending >= 0 and (cell == _requested or int(fields.get("move_seq", -1)) >= _pending):
		relocated = relocated or cell != _requested
		_pending = -1
	elif _driving and cell != _cell:
		relocated = true
	_room = room
	_cell = cell
	_has_server_state = true
	if relocated:
		_pending = -1
		_carry = Vector2.ZERO
		position = confirmed
	if relocated or not _driving:
		target_position = confirmed


func step_interpolation(delta: float) -> void:
	if not _has_server_state or delta <= 0.0:
		return
	var speed := 6.8 if movement_mode == "run" else (2.1 if movement_mode == "sneak" else 4.2)
	position = position.move_toward(target_position, delta * speed)
