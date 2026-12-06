extends SceneTree

const RackPortPanel := preload("res://world/rack_port_panel.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var panel := RackPortPanel.new()
	panel.register_port("sw1:Gi0/1", "Gi0/1", 10, "up")
	panel.register_port("pp1:p1", "PP1-01", 10, "down")

	var info := panel.get_port_info("sw1:Gi0/1")
	assert(info["label"] == "Gi0/1" and info["vlan"] == 10 and info["state"] == "up")

	var patched: Array[String] = []
	panel.lead_patched.connect(func(c: String, a: String, b: String) -> void:
		patched.append("%s:%s->%s" % [c, a, b])
	)

	assert(panel.begin_drag("sw1:Gi0/1", "c1"))
	var cmd := panel.complete_drag("pp1:p1")
	assert(patched == ["c1:sw1:Gi0/1->pp1:p1"])
	assert(cmd["action"]["type"] == "plug" and cmd["action"]["cable_id"] == "c1")
	assert(cmd["action"]["port"]["owner_id"] == "pp1" and cmd["action"]["port"]["port_id"] == "p1")

	# Dropping on same port cancels cleanly.
	assert(panel.begin_drag("sw1:Gi0/1", "c1"))
	assert(panel.complete_drag("sw1:Gi0/1").is_empty())

	quit(0)
