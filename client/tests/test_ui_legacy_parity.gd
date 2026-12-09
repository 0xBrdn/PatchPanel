extends SceneTree

const UiParityManifest := preload("res://overlays/ui_parity_manifest.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")
const MapEditorOverlay := preload("res://overlays/map_editor_overlay.gd")
const SandboxOverlay := preload("res://overlays/sandbox_overlay.gd")
const PacketInspectorOverlay := preload("res://overlays/packet_inspector_overlay.gd")
const InventoryOverlay := preload("res://overlays/inventory_overlay.gd")
const GadgetWheelOverlay := preload("res://overlays/gadget_wheel_overlay.gd")
const CctvWallOverlay := preload("res://overlays/cctv_wall_overlay.gd")
const SiemConsoleOverlay := preload("res://overlays/siem_console_overlay.gd")
const SecurityPanelOverlay := preload("res://overlays/security_panel_overlay.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var required := UiParityManifest.required_legacy_screens()
	assert(required.size() >= 10)
	for screen in required:
		var target := UiParityManifest.v3_target(str(screen))
		assert(target != "", "missing v3 target for %s" % str(screen))

	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"ok", &"warn", &"alarm", &"accent", &"line", &"info"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))

	assert(MapEditorOverlay.new(palette) != null)
	assert(SandboxOverlay.new(palette) != null)
	assert(PacketInspectorOverlay.new(palette) != null)
	assert(InventoryOverlay.new(palette) != null)
	assert(GadgetWheelOverlay.new(palette) != null)
	assert(CctvWallOverlay.new(palette) != null)
	assert(SiemConsoleOverlay.new(palette) != null)
	assert(SecurityPanelOverlay.new(palette) != null)

	var mgr := OverlayManager.new(palette)
	root.add_child(mgr)
	assert(mgr.handle_key(KEY_F5))
	assert(mgr.map_editor.is_open())
	assert(mgr.handle_key(KEY_F6))
	assert(mgr.sandbox.is_open())
	assert(mgr.handle_key(KEY_P))
	assert(mgr.packets.is_open())
	assert(mgr.handle_key(KEY_I))
	assert(mgr.inventory.is_open())
	assert(mgr.handle_key(KEY_G))
	assert(mgr.gadgets.is_open())
	assert(mgr.handle_key(KEY_V))
	assert(mgr.cctv.is_open())
	assert(mgr.handle_key(KEY_F4))
	assert(mgr.siem.is_open())
	assert(mgr.handle_key(KEY_F3))
	assert(mgr.security.is_open())

	print("test_ui_legacy_parity OK")
	quit(0)
