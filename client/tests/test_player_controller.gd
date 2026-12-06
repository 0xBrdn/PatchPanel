extends SceneTree

const PlayerController := preload("res://world/player_controller.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var player := PlayerController.new()
	player.tile_size = 2.0
	player.interpolation_speed = 10.0
	root.add_child(player)

	var sent: Array[Dictionary] = []
	player.intent_sent.connect(func(cmd: Dictionary) -> void: sent.append(cmd))

	var cmd0 := player.send_move_intent(Vector2(1.0, 0.0), "sneak")
	var cmd1 := player.send_move_intent(Vector2(0.0, -1.0), "run")
	assert(sent.size() == 2)
	assert(cmd0["seq"] == 0 and cmd0["action"]["type"] == "move_intent")
	assert(cmd0["action"]["direction"] == [1.0, 0.0] and cmd0["action"]["mode"] == "sneak")
	assert(cmd1["seq"] == 1 and cmd1["action"]["mode"] == "run")

	# First server state snaps immediately.
	player.apply_server_state({"position": [1, 2]})
	assert(player.position.is_equal_approx(Vector3(2.0, 0.0, 4.0)))

	# Subsequent server state interpolates smoothly toward target_position.
	player.apply_server_state({"position": [3, 2]})
	assert(player.target_position.is_equal_approx(Vector3(6.0, 0.0, 4.0)))
	player.step_interpolation(0.05)
	assert(player.position.x > 2.0 and player.position.x < 6.0)
	for _i in 20:
		player.step_interpolation(0.1)
	assert(player.position.is_equal_approx(Vector3(6.0, 0.0, 4.0)))

	quit(0)
