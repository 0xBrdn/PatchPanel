extends SceneTree

const SiemConsoleOverlay := preload("res://overlays/siem_console_overlay.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"ok", &"warn", &"alarm"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))

	var console := SiemConsoleOverlay.new(palette)
	root.add_child(console)
	console.push_event({"severity": "warn", "message": "rogue DHCP", "source_id": "sw1"})
	console.push_event({"severity": "alarm", "message": "port flap", "source_id": "cam1"})
	console.push_event({"severity": "ok", "message": "link up", "source_id": "pc1"})
	assert(console.filtered_events().size() == 3)
	console.set_filter("alarm")
	assert(console.filtered_events().size() == 1)
	console.cycle_filter()
	assert(console.get_filter() != "alarm")

	var jumped := []
	console.jump_to_source.connect(func(id): jumped.append(id))
	console.set_filter("warn")
	console.activate_selected(0)
	assert(jumped == ["sw1"])

	var src := FileAccess.get_file_as_string("res://overlays/siem_console_overlay.gd")
	assert(src.find("Color(0.") == -1)

	var mgr := OverlayManager.new(palette)
	root.add_child(mgr)
	assert(mgr.handle_key(KEY_F4))
	assert(mgr.siem.is_open())

	print("test_siem_console_overlay OK")
	quit(0)
