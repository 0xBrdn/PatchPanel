extends SceneTree

const CableRenderer := preload("res://cables/cable_renderer.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var renderer := CableRenderer.new()
	root.add_child(renderer)

	var cables: Array[Dictionary] = [
		{
			"kind": "cable",
			"id": "c_plugged",
			"fields": {
				"endpoints": [
					{"owner_id": "sw1", "port_id": "Gi0/1"},
					{"owner_id": "jack1", "port_id": null},
				]
			},
		},
		{
			"kind": "cable",
			"id": "c_unplugged",
			"fields": {"endpoints": []},
		},
	]
	var positions := {
		"sw1:Gi0/1": Vector3(0, 1, 0),
		"jack1": Vector3(3, 1, 2),
	}
	renderer.sync_from_entities(cables, positions, {"c_plugged": 3})

	assert(renderer.is_plugged("c_plugged"))
	assert(not renderer.is_plugged("c_unplugged"))
	var node := renderer.get_cable_node("c_plugged")
	assert(node != null and node.vlan_slot == 3)

	quit(0)
