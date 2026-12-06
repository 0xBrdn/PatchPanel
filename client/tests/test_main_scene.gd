extends SceneTree

const MAIN_SCENE := preload("res://scenes/main.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var main := MAIN_SCENE.instantiate()
	main.auto_start_sidecar = false
	root.add_child(main)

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
