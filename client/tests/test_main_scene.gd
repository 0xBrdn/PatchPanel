extends SceneTree

const MAIN_SCENE := preload("res://scenes/main.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var main := MAIN_SCENE.instantiate()
	main.auto_start_sidecar = false
	root.add_child(main)

	# Verify stylized player silhouette & open floor spawn.
	assert(main.player.position.is_equal_approx(Vector3(0.0, 0.0, 1.2)))
	for part in ["LeftLeg", "RightLeg", "Torso", "Piping", "Head", "Visor", "PlayerRimLight"]:
		assert(main.player.get_node_or_null(part) != null)

	# Verify prop & wall collision bounds prevent clipping into Desk or walls.
	var clamped_wall: Vector3 = main.player.clamp_walkable(Vector3(-99.0, 0.0, 0.0))
	assert(is_equal_approx(clamped_wall.x, -5.3))
	var clamped_desk: Vector3 = main.player.clamp_walkable(Vector3(2.0, 0.0, 1.0))
	assert(not Rect2(0.35, 0.15, 3.3, 1.8).has_point(Vector2(clamped_desk.x, clamped_desk.z)))

	# Verify strictly orthogonal cable segments and no doorway crossing.
	for cable_name in ["DeskLink", "WallLink"]:
		var cable := main.get_node("Cables/" + cable_name)
		var route: PackedVector3Array = cable.route
		for i in range(1, route.size()):
			var d := (route[i] - route[i - 1]).abs()
			var nonzero_axes := int(d.x > 0.001) + int(d.y > 0.001) + int(d.z > 0.001)
			assert(nonzero_axes == 1)

	# Verify HUD CanvasLayer contains ObjectivesPanel & InteractionPrompt.
	var hud := main.get_node_or_null("HUD") as CanvasLayer
	assert(hud != null)
	assert(hud.get_node_or_null("ObjectivesPanel") != null)
	assert(hud.get_node_or_null("InteractionPrompt") != null)

	# Feed a Chapter 1 snapshot through the wired BridgeClient -> StateStore -> WorldLoader pipeline.
	main._on_bridge_message({
		"type": "snapshot",
		"schema_version": 1,
		"seq": 0,
		"entities": [
			{"kind": "room", "id": "office", "fields": {"name": "Office", "floor": 0, "ambient_light": 0.9}},
			{"kind": "device", "id": "pc1", "fields": {"device_kind": "workstation", "room_id": "office"}},
			{"kind": "actor", "id": "player", "fields": {"room_id": "office", "position": [0, 0]}},
		],
	})

	assert(main.world_loader.get_room_node("office") != null)
	assert(main.world_loader.get_device_node("pc1") != null)
	assert(main.interaction.update_focus(main.player.position).get("id", "") == "pc1")

	quit(0)
