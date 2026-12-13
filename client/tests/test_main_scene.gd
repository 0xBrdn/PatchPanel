extends SceneTree

const MAIN_SCENE := preload("res://scenes/main.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var main := MAIN_SCENE.instantiate()
	main.auto_start_sidecar = false
	root.add_child(main)

	assert(not main.player.visible)
	assert(not main.has_node("Props") and not main.has_node("Cables"))
	for part in ["LeftLeg", "RightLeg", "Torso", "Piping", "Head", "Visor", "PlayerRimLight"]:
		assert(main.player.get_node_or_null(part) != null)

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

	assert(main.player.visible)
	assert(main.world_loader.get_room_node("office") != null)
	assert(main.world_loader.get_device_node("pc1") != null)
	assert(main.interaction.update_focus(main.player.position).get("id", "") == "pc1")

	var key := InputEventKey.new()
	key.physical_keycode = KEY_K
	assert(main.input_layer.rebind_action(&"interact", key))
	assert(main.prompt_label.text.begins_with("[ K ]"))
	main.input_layer.observe_input(InputEventJoypadButton.new())
	var glyph: String = main.input_layer.glyph_for_action(&"interact")
	assert(not glyph.is_empty() and glyph != "K")
	assert(main.prompt_label.text.begins_with("[ %s ]" % glyph))
	main.input_layer.observe_input(key)
	assert(main.prompt_label.text.begins_with("[ K ]"))

	quit(0)
