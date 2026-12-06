extends SceneTree

const BridgeEventDispatcher := preload("res://bridge/event_dispatcher.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var dispatcher := BridgeEventDispatcher.new()
	var seen: Array[String] = []

	dispatcher.bridge_event.connect(func(name: String, _f: Dictionary, seq: int) -> void:
		seen.append("%d:%s" % [seq, name])
	)
	dispatcher.cable_plugged.connect(func(cable_id: String, port: Dictionary) -> void:
		assert(cable_id == "c1" and port.get("owner_id") == "sw1")
		seen.append("signal:cable_plugged")
	)
	dispatcher.alert_raised.connect(func(witness_id: String, trigger: String, room_id: String, _f: Dictionary) -> void:
		assert(witness_id == "guard1" and trigger == "footstep" and room_id == "server_room")
		seen.append("signal:alert_raised")
	)
	dispatcher.terminal_output.connect(func(dev: String, out: String, prompt: String, closed: bool) -> void:
		assert(dev == "pc1" and out == "operator\n" and prompt == "operator@pc1:~$ " and not closed)
		seen.append("signal:terminal_output")
	)

	assert(not dispatcher.dispatch_message({"type": "snapshot", "schema_version": 1, "seq": 0}))
	assert(dispatcher.dispatch_message({
		"type": "event", "schema_version": 1, "seq": 0, "name": "CablePlugged",
		"fields": {"cable_id": "c1", "port": {"owner_id": "sw1", "port_id": "Gi0/1"}},
	}))
	assert(dispatcher.dispatch_message({
		"type": "event", "schema_version": 1, "seq": 1, "name": "AlertRaised",
		"fields": {"witness_id": "guard1", "trigger": "footstep", "room_id": "server_room"},
	}))
	assert(dispatcher.dispatch_message({
		"type": "event", "schema_version": 1, "seq": 2, "name": "TerminalOutput",
		"fields": {"device_id": "pc1", "output": "operator\n", "prompt": "operator@pc1:~$ ", "closed": false},
	}))

	assert(seen == [
		"0:CablePlugged", "signal:cable_plugged",
		"1:AlertRaised", "signal:alert_raised",
		"2:TerminalOutput", "signal:terminal_output",
	])
	quit(0)
