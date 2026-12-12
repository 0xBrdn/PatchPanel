class_name UiParityManifest
extends RefCounted

const LEGACY_TO_V3 := {
	"menu": "client/ui/menu (V3 hub) + overlays via OverlayManager",
	"room_map": "client world view + actors/fx overlays",
	"editor": "client/overlays/map_editor_overlay.gd",
	"preferences": "client preferences / settings UI",
	"linux_console": "client device console (Linux)",
	"ios_console": "client device console (switch OS)",
	"packet_inspector": "client/overlays/packet_inspector_overlay.gd",
	"briefing": "client briefing ticket UI",
	"inventory": "client/overlays/inventory_overlay.gd",
	"gadget_wheel": "client/overlays/gadget_wheel_overlay.gd",
	"cctv": "client/overlays/cctv_wall_overlay.gd",
	"siem": "client/overlays/siem_console_overlay.gd",
	"security": "client/overlays/security_panel_overlay.gd",
	"sandbox": "client/overlays/sandbox_overlay.gd",
}


static func required_legacy_screens() -> Array:
	return LEGACY_TO_V3.keys()


static func v3_target(legacy_name: String) -> String:
	return str(LEGACY_TO_V3.get(legacy_name, ""))


static func discover_legacy_screens(legacy_root: String = "res://../src/patchpanel/ui") -> Array:
	var found: Array = []
	var dir := DirAccess.open(legacy_root)
	if dir == null:
		dir = DirAccess.open("res://../../src/patchpanel/ui")
	if dir == null:
		return required_legacy_screens()
	dir.list_dir_begin()
	var entry: String = dir.get_next()
	while entry != "":
		if not dir.current_is_dir() and entry.ends_with(".py") and not entry.begins_with("_"):
			found.append(entry.replace(".py", ""))
		entry = dir.get_next()
	dir.list_dir_end()
	if found.is_empty():
		return required_legacy_screens()
	return found
