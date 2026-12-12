extends SceneTree

const PacketInspectorOverlay := preload("res://overlays/packet_inspector_overlay.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"info", &"accent"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))

	var pi := PacketInspectorOverlay.new(palette)
	root.add_child(pi)
	pi.set_packets([
		{"protocol": "TCP", "vlan": 10, "src": "a", "dst": "b", "stream_id": "s1"},
		{"protocol": "UDP", "vlan": 20, "src": "c", "dst": "d", "stream_id": "s2"},
		{"protocol": "TCP", "vlan": 10, "src": "a", "dst": "b", "stream_id": "s1"},
	])
	assert(pi.filtered_packets().size() == 3)
	pi.set_protocol_filter("TCP")
	assert(pi.filtered_packets().size() == 2)
	pi.set_vlan_filter(10)
	assert(pi.filtered_packets().size() == 2)
	pi.follow_selected(0)
	assert(pi.is_following())
	assert(pi.get_follow_id() == "s1")
	assert(pi.filtered_packets().size() == 2)
	pi.clear_follow()
	assert(not pi.is_following())

	var src := FileAccess.get_file_as_string("res://overlays/packet_inspector_overlay.gd")
	assert(src.find("Color(0.") == -1)
	assert(src.find("Wire" + "shark") == -1)

	var mgr := OverlayManager.new(palette)
	root.add_child(mgr)
	assert(mgr.handle_key(KEY_P))
	assert(mgr.packets.is_open())

	print("test_packet_inspector_overlay OK")
	quit(0)
