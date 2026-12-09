extends SceneTree

const SecurityPanelOverlay := preload("res://overlays/security_panel_overlay.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"warn", &"alarm"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))

	var panel := SecurityPanelOverlay.new(palette)
	root.add_child(panel)
	panel.set_accounts([{"account": "alice", "state": "enabled"}])
	panel.set_ad_events([{"event": "kerberos_tgs", "account": "bob"}])
	panel.set_firewall_alerts([{"action": "block", "rule": "deny outbound"}])
	assert(panel.get_tab() == "directory")
	panel.cycle_tab()
	assert(panel.get_tab() == "ad")
	panel.cycle_tab()
	assert(panel.get_tab() == "firewall")

	var src := FileAccess.get_file_as_string("res://overlays/security_panel_overlay.gd")
	assert(src.find("Color(0.") == -1)

	var mgr := OverlayManager.new(palette)
	root.add_child(mgr)
	assert(mgr.handle_key(KEY_F3))
	assert(mgr.security.is_open())
	assert(mgr.handle_key(KEY_V))
	assert(mgr.cctv.is_open())
	assert(mgr.handle_key(KEY_F4))
	assert(mgr.siem.is_open())
	assert(mgr.handle_key(KEY_P))
	assert(mgr.packets.is_open())
	assert(mgr.handle_key(KEY_G))
	assert(mgr.gadgets.is_open())
	assert(mgr.handle_key(KEY_I))
	assert(mgr.inventory.is_open())

	print("test_security_panel_overlay OK")
	quit(0)
